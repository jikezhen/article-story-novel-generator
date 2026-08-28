"""StoryRecap：章节型长尾词 Recap-Then-Generate 模式"""

from __future__ import annotations

from content_tool.generator.state_models import StoryCurrentState
from content_tool.generator.state_updater import init_state, milestone_for
from content_tool.generator.universe_models import StoryUniverse


def build_recap_then_generate(universe: StoryUniverse, target_chapter: int) -> dict:
    """
    Recap-Then-Generate：
    1. 800-1000 字前情提要
    2. 100-200 字本章导读
    3. 前 N-1 章状态回溯
    """
    state = init_state(universe)
    kw = universe.source_keyword.replace(" ", "")
    protagonist = universe.characters[0].name if universe.characters else "主角"

    for ch in range(1, target_chapter):
        ms = milestone_for(ch)
        if ms and ms not in state.milestones_done:
            state.milestones_done.append(ms)

    state.chapter_completed = target_chapter - 1
    recap = _build_recap(universe, protagonist, kw, target_chapter, state)
    guide = _build_chapter_guide(universe, target_chapter, state)

    state.story_summary_300 = recap[:300]
    universe.current_state = state.model_dump()

    return {
        "recap_text": recap,
        "chapter_guide": guide,
        "target_chapter": target_chapter,
        "mode": "recap_then_generate",
    }


def build_single_chapter_context(universe: StoryUniverse, target_chapter: int) -> StoryCurrentState:
    """兼容旧接口：N<=3 用短摘要，N>3 用 Recap-Then-Generate"""
    if target_chapter > 3:
        data = build_recap_then_generate(universe, target_chapter)
        state = StoryCurrentState(**universe.current_state)
        state.recap_full = data["recap_text"]
        state.chapter_guide = data["chapter_guide"]
        universe.current_state = state.model_dump()
        return state

    state = init_state(universe)
    kw = universe.source_keyword.replace(" ", "")
    protagonist = universe.characters[0].name if universe.characters else "主角"
    state.story_summary_300 = _short_summary(universe, protagonist, kw)[:300]
    state.chapter_completed = max(0, target_chapter - 1)
    for ch in range(1, target_chapter):
        ms = milestone_for(ch)
        if ms and ms not in state.milestones_done:
            state.milestones_done.append(ms)
    universe.current_state = state.model_dump()
    return state


def _short_summary(universe: StoryUniverse, protagonist: str, kw: str) -> str:
    center = universe.story_center or "宗门权力博弈"
    sub_names = "、".join(sp.name for sp in universe.sub_plots[:3]) or "外门小比"
    return (
        f"《{kw}》讲述{protagonist}穿越后以苟道求生，卷入{center}。"
        f"副本线包括{sub_names}，逐步揭开古碑与暗势力阴谋。"
    )


def _build_recap(
    universe: StoryUniverse,
    protagonist: str,
    kw: str,
    target: int,
    state: StoryCurrentState,
) -> str:
    """800-1000 字前情提要"""
    center = universe.story_center or "宗门权力博弈"
    subs = universe.sub_plots[:4]
    chars = universe.characters[:5]
    milestones = state.milestones_done or [milestone_for(i) for i in range(1, min(target, 11))]

    parts = [
        f"# 前情提要（第1—{target - 1}章）\n",
        f"《{kw}》以{protagonist}为主角。{protagonist}穿越武道世界后，"
        f"以「先活下来」为底线，低调修炼，却反复被卷入{center}。\n",
        f"## 人物现状\n",
    ]
    for c in chars:
        status = state.character_status.get(c.name, c.public_identity or c.role)
        parts.append(f"- **{c.name}**：{status}。{c.goal[:30] if c.goal else ''}\n")

    parts.append(f"\n## 已推进副本与权谋\n")
    for sp in subs:
        status = "进行中" if sp.trigger_chapter < target <= sp.resolve_chapter else "已触发" if sp.trigger_chapter < target else "未启"
        parts.append(f"- **{sp.name}**（{status}）：{sp.summary[:80]}\n")

    parts.append(f"\n## 关键里程碑\n")
    for ms in milestones[-8:]:
        parts.append(f"- {ms}\n")

    parts.append(
        f"\n## 当前局势\n"
        f"外门派系斗争加剧，内门开始关注，暗处血煞盟蠢蠢欲动。"
        f"古碑异动已将{protagonist}推至风口浪尖。"
        f"至第{target - 1}章末，{protagonist}仍在隐藏实力，"
        f"但各方试探已步步紧逼——第{target}章将是新的分水岭。\n"
    )

    text = "".join(parts)
    # 补足到 800 字左右
    while len(text) < 800:
        text += (
            f"\n回顾第{max(1, target - 5)}—{target - 1}章："
            f"{protagonist}在权谋与武道间反复权衡，"
            f"每一次小胜都换来更大的风险。"
            f"灵米贪污、外门小比、古碑封印三条线交织，"
            f"孙执事、赵魁、林素衣、周衍各怀心思。"
        )
    return text[:1000]


def _build_chapter_guide(universe: StoryUniverse, target: int, state: StoryCurrentState) -> str:
    """100-200 字本章导读"""
    ms = milestone_for(target)
    pending = state.pending_events[0] if state.pending_events else f"第{target}章主线推进"
    guide = (
        f"## 本章导读\n\n"
        f"第{target}章承接前文：{pending[:40]}。"
        f"本章将推进「{ms or universe.story_center}」，"
        f"至少一条副本线与一条权谋线同时收紧。"
        f"若你刚点开本章，可先读上方前情提要，再进入正文。"
    )
    return guide[:200]
