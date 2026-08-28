"""逐章状态更新：含 pending_events 清理逻辑"""

from __future__ import annotations

from content_tool.generator.hooks.models import ChapterHook
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.state_models import ChapterStateDelta, StoryCurrentState
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse

MILESTONE_TABLE: dict[int, str] = {
    1: "穿越觉醒，确立苟道策略",
    2: "孙执事登门施压，后山约战确立",
    3: "后山切磋险胜，发现赵魁禁地线索",
    4: "钱不二与周衍情报战，信任裂痕",
    5: "外门小比抽签危机",
    10: "外门小比首轮过关",
    25: "灵米贪污案收束",
    50: "古碑选子曝光",
    75: "主动布局反杀",
    100: "成圣终局",
}

RELATION_PROGRESSION: list[tuple[int, str, str]] = [
    (2, "赵魁", "由嚣张转为忌惮"),
    (3, "林素衣", "由旁观转为主动试探"),
    (4, "钱不二", "由拉拢转为互相提防"),
    (5, "周衍", "由沉默转为有限合作"),
    (10, "孙执事", "由漠视转为暗中打压"),
]


def init_state(universe: StoryUniverse) -> StoryCurrentState:
    chars = {c.name: c.public_identity or c.role for c in universe.characters[:6]}
    return StoryCurrentState(
        chapter_completed=0,
        active_conflicts=[universe.main_plotline.core_goal or universe.story_center],
        character_status=chars,
        faction_balance={"外门": "赵魁派系占优", "内门": "观望", "暗处": "血煞盟潜伏"},
        hidden_clues=["古碑异动", "灵米贪污"],
    )


def milestone_for(chapter: int) -> str:
    best = ""
    for ch, ms in sorted(MILESTONE_TABLE.items()):
        if ch <= chapter:
            best = ms
    return best


def extract_delta(
    chapter: int,
    blueprint: ChapterBlueprint,
    hook: ChapterHook | None,
    universe: StoryUniverse,
) -> ChapterStateDelta:
    new_facts: list[str] = []
    rel_changes: list[str] = []
    unresolved: list[str] = []

    ms = milestone_for(chapter)
    if ms:
        new_facts.append(f"第{chapter}章达成：{ms}")

    for ch, name, change in RELATION_PROGRESSION:
        if ch == chapter:
            rel_changes.append(f"{name}：{change}")

    for sp in universe.sub_plots:
        if sp.trigger_chapter == chapter:
            new_facts.append(f"副本线启动：{sp.name}")
        if sp.resolve_chapter == chapter:
            new_facts.append(f"副本线收束：{sp.name}")

    if hook:
        if hook.action_required:
            unresolved.append(hook.action_required)
        elif hook.cliff_question:
            unresolved.append(hook.cliff_question[:60])

    if blueprint.main_plot_progress:
        new_facts.append(blueprint.main_plot_progress[:50])

    return ChapterStateDelta(
        chapter_number=chapter,
        new_facts=new_facts[:3],
        relationship_changes=rel_changes[:2],
        unresolved_hooks=unresolved[:2],
        milestone_reached=ms,
    )


def apply_delta(
    universe: StoryUniverse,
    delta: ChapterStateDelta,
    hook: ChapterHook | None = None,
    chapter_body: str = "",
    blueprint: ChapterBlueprint | None = None,
) -> None:
    raw = universe.current_state or {}
    state = StoryCurrentState(**raw) if raw else init_state(universe)

    # 清理已承接的 pending_events
    if chapter_body and state.pending_events:
        resolved = list(state.resolved_events)
        remaining = []
        for event in state.pending_events:
            if _event_addressed(event, chapter_body, blueprint):
                if event not in resolved:
                    resolved.append(event)
            else:
                remaining.append(event)
        state.pending_events = remaining
        state.resolved_events = resolved[-10:]

    state.chapter_completed = delta.chapter_number
    if delta.milestone_reached and delta.milestone_reached not in state.milestones_done:
        state.milestones_done.append(delta.milestone_reached)

    for fact in delta.new_facts:
        if fact not in state.hidden_clues:
            state.hidden_clues.append(fact)
    state.hidden_clues = state.hidden_clues[-8:]

    for rel in delta.relationship_changes:
        if "：" in rel:
            name, status = rel.split("：", 1)
            state.character_status[name] = status

    # 新钩子写入 pending（在清理之后）
    new_pending = list(state.pending_events)
    for u in delta.unresolved_hooks:
        if u and u not in new_pending:
            new_pending.append(u)
    if hook and hook.action_required and hook.action_required not in new_pending:
        new_pending.insert(0, hook.action_required)
    state.pending_events = new_pending[:3]

    deltas = list(state.recent_deltas)
    deltas.append(delta.model_dump())
    state.recent_deltas = deltas[-3:]

    ch = delta.chapter_number
    if ch >= 5:
        state.faction_balance["外门"] = "派系斗争白热化"
    if ch >= 20:
        state.faction_balance["内门"] = "开始介入外门事务"
    if ch >= 30:
        state.faction_balance["暗处"] = "血煞盟浮出水面"

    # 里程碑完成标记：仅在本章号 >= 里程碑章号且三个动作均落地时
    planner = MilestonePlanner()
    node = planner.target_for_chapter(universe, ch)
    if node and chapter_body and ch >= node["chapter"]:
        actions = node.get("actions", [])
        if actions and all(a[:25] in chapter_body for a in actions):
            planner.mark_completed(universe, node["chapter"])

    universe.current_state = state.model_dump()


def _event_addressed(event: str, body: str, blueprint: ChapterBlueprint | None) -> bool:
    if blueprint and blueprint.scenes:
        first = blueprint.scenes[0].purpose
        if first.startswith("承接上章钩子") and event[:15] in first:
            return True
    keywords = [w for w in event.replace("，", " ").split() if len(w) >= 2]
    if not keywords:
        keywords = [event[:8]]
    hits = sum(1 for k in keywords if k in body)
    return hits >= max(1, len(keywords) // 2)
