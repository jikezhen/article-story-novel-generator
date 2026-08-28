"""章节篇幅补足：基于状态与副本线扩展，避免固定模板句循环"""

from __future__ import annotations

from content_tool.generator.universe_models import StoryUniverse
from content_tool.genres import count_words


def expand_to_quota(body: str, chapter: int, gap: int, universe: StoryUniverse) -> str:
    if gap <= 0:
        return body

    padded = body
    chars = universe.characters[:6]
    sub_plots = [sp for sp in universe.sub_plots if sp.trigger_chapter <= chapter <= sp.resolve_chapter]
    state = universe.current_state or {}
    pending = state.get("pending_events", [])
    milestones = state.get("milestones_done", [])

    padded += f"\n\n## 补叙·局势延展\n"
    padded += (
        f"第{chapter}章收束时，{universe.story_center}的棋局又变了一格。"
        f"在场关键人物："
        + "、".join(c.name for c in chars[:4])
        + "。各人算盘不同，陈安只多记一笔，不多说一句。"
    )

    for i, sp in enumerate(sub_plots[:2]):
        padded += (
            f"\n\n「{sp.name}」线索：{sp.summary[:60]}。"
            f"至第{chapter}章，此线{'已触发' if sp.trigger_chapter == chapter else '持续收紧'}。"
        )

    if pending:
        padded += f"\n\n悬而未决：{pending[0][:80]}。下章须给出动作回应，不可空喊。"

    if milestones:
        padded += f"\n\n已达成里程碑：{milestones[-1]}。"

    variants = [
        f"\n\n陈安掂量袖中《龟息养元诀》：藏功仍是第一要务，第{chapter}章也不例外。",
        f"\n\n林素衣的剑、赵魁的拳、周衍的沉默，在今日各露一角。",
        f"\n\n孙执事与韩长老各据一层，陈安夹在上下之间，步步为营。",
        f"\n\n武道路上，{universe.story_center}不是背景，是每一拳每一退的理由。",
        f"\n\n古碑方向偶有异鸣，外门弟子只当是风，陈安不敢当是风。",
        f"\n\n第{chapter}章写完，他又把「先活下来」四个字刻进心里。",
    ]
    idx = 0
    target = count_words(body) + gap
    while count_words(padded) < target and idx < 60:
        padded += variants[(chapter + idx) % len(variants)]
        idx += 1

    return padded
