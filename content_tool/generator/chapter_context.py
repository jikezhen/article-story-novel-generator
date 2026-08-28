"""章节写作上下文：State Delta + OpeningStyleRotator + current_state"""

from __future__ import annotations

from dataclasses import dataclass, field

from content_tool.generator.diversity_guard import DiversityGuard
from content_tool.generator.opening_style_rotator import OpeningStyleRotator, OpeningStyleResult
from content_tool.generator.state_models import ChapterStateDelta, StoryCurrentState
from content_tool.generator.universe_models import StoryUniverse
from content_tool.models import Content


@dataclass
class ChapterWriterContext:
    chapter_number: int
    state_delta_prev: str = ""
    current_state_snapshot: dict = field(default_factory=dict)
    opening_style: OpeningStyleResult | None = None
    diversity: object | None = None
    pending_hook_event: str = ""
    milestone_required: str = ""
    milestone_target: str = ""
    environment_snippet: str = ""
    chapter_guide: str = ""
    recap_context: str = ""
    writer_constraints: list[str] = field(default_factory=list)

    def constraint_block(self) -> str:
        lines = [
            "【写作硬约束】",
            self.opening_style.instruction if self.opening_style else "",
        ]
        if self.diversity and hasattr(self.diversity, "instruction"):
            lines.append(self.diversity.instruction)
        lines.append(f"本章必须比上一章推进至少1个里程碑：{self.milestone_required or '主线局势升级'}")
        if self.milestone_target:
            lines.append(f"临近里程碑节点，须向此事件靠拢：{self.milestone_target}")
        if self.pending_hook_event:
            lines.append(f"必须承接并推进上章钩子事件：{self.pending_hook_event}")
        if self.environment_snippet:
            lines.append(f"环境描写须基于原创环境（禁止模板原句）：{self.environment_snippet[:120]}")
        if self.state_delta_prev:
            lines.append(f"前一章 State Delta（JSON）：{self.state_delta_prev}")
        if self.current_state_snapshot:
            lines.append(f"当前世界状态：{self.current_state_snapshot}")
        lines.extend(self.writer_constraints)
        return "\n".join(l for l in lines if l)


def build_writer_context(
    universe: StoryUniverse,
    existing_chapters: list[Content],
    chapter_number: int,
    blueprint=None,
) -> ChapterWriterContext:
    from content_tool.generator.state_updater import milestone_for

    raw = universe.current_state or {}
    state = StoryCurrentState(**raw) if raw else StoryCurrentState()

    delta_prev = ""
    if state.recent_deltas:
        last = state.recent_deltas[-1]
        delta_prev = ChapterStateDelta(**last).to_json_compact(150)

    recent_styles = []
    for ch in sorted(existing_chapters, key=lambda c: c.chapter_number or 0):
        meta = getattr(ch, "opening_style", None)
        if meta:
            recent_styles.append(meta)

    rotator = OpeningStyleRotator()
    opening = rotator.pick(chapter_number, recent_styles)
    diversity = DiversityGuard().scan(existing_chapters, chapter_number)

    pending = state.pending_events[0] if state.pending_events else ""
    milestone_target = blueprint.milestone_target if blueprint else ""
    env_snippet = blueprint.environment_snippet if blueprint else ""

    return ChapterWriterContext(
        chapter_number=chapter_number,
        state_delta_prev=delta_prev,
        current_state_snapshot=state.snapshot_dict(),
        opening_style=opening,
        diversity=diversity,
        pending_hook_event=pending,
        milestone_required=milestone_for(chapter_number),
        milestone_target=milestone_target,
        environment_snippet=env_snippet,
        chapter_guide=state.chapter_guide or "",
        recap_context=state.recap_full or "",
        writer_constraints=[
            "禁止照搬模板环境描写原句。",
            "每章至少推进1条副本线和1条权谋线。",
        ],
    )
