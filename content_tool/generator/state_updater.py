"""逐章状态更新：每章生成后写入 StoryUniverse.current_state"""

from __future__ import annotations

from content_tool.generator.hooks.models import ChapterHook
from content_tool.generator.state_models import ChapterStateDelta, StoryCurrentState
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse

MILESTONE_TABLE: dict[int, str] = {
    1: "穿越觉醒，确立苟道策略",
    2: "孙执事登门施压，后山约战确立",
    3: "后山切磋险胜，发现赵魁禁地线索",
    4: "钱不二与周衍情报战，信任裂痕",
    5: "外门小比抽签危机，十年前惨案线索",
    10: "外门小比首轮过关",
    20: "禁地古碑第二道碑纹亮起",
    30: "血煞盟标记首次出现",
    50: "内门关注，身份濒临曝光",
    75: "古碑选子真相浮出水面",
    100: "成圣之路终局",
}

RELATION_PROGRESSION: list[tuple[int, str, str]] = [
    (2, "赵魁", "由嚣张转为忌惮"),
    (3, "林素衣", "由旁观转为主动试探"),
    (4, "钱不二", "由拉拢转为互相提防"),
    (5, "周衍", "由沉默转为有限合作"),
    (10, "孙执事", "由漠视转为暗中打压"),
    (20, "韩长老", "由扫地僧转为点拨者"),
    (30, "血煞盟", "由潜伏转为接触"),
]


def init_state(universe: StoryUniverse) -> StoryCurrentState:
    chars = {c.name: c.public_identity or c.role for c in universe.characters[:6]}
    return StoryCurrentState(
        chapter_completed=0,
        active_conflicts=[universe.main_plotline.core_goal or universe.story_center],
        character_status=chars,
        faction_balance={
            "外门": "赵魁派系占优",
            "内门": "观望",
            "暗处": "血煞盟潜伏",
        },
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
    if ms and ms not in (universe.current_state or {}).get("milestones_done", []):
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
            unresolved.append(hook.cliff_question[:40])
        if hook.ending_hook:
            for line in reversed(hook.ending_hook.split("\n")):
                line = line.strip().strip("*").strip()
                if len(line) > 10:
                    new_facts.append(line[:50])
                    break

    if blueprint.main_plot_progress:
        new_facts.append(blueprint.main_plot_progress[:40])

    return ChapterStateDelta(
        chapter_number=chapter,
        new_facts=new_facts[:3],
        relationship_changes=rel_changes[:2],
        unresolved_hooks=unresolved[:2],
        milestone_reached=ms,
    )


def apply_delta(universe: StoryUniverse, delta: ChapterStateDelta, hook: ChapterHook | None = None) -> None:
    raw = universe.current_state or {}
    state = StoryCurrentState(**raw) if raw else init_state(universe)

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

    state.pending_events = delta.unresolved_hooks[:3]
    if hook and hook.action_required:
        state.pending_events = [hook.action_required] + [
            e for e in state.pending_events if e != hook.action_required
        ][:2]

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

    universe.current_state = state.model_dump()
