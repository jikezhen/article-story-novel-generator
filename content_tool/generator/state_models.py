"""故事世界状态与章间状态变更摘要"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field


class ChapterStateDelta(BaseModel):
    """前一章状态变更摘要（结构化，禁止叙述性原文）"""
    chapter_number: int
    new_facts: list[str] = Field(default_factory=list, max_length=3)
    relationship_changes: list[str] = Field(default_factory=list, max_length=2)
    unresolved_hooks: list[str] = Field(default_factory=list, max_length=2)
    milestone_reached: str = ""

    def to_json_compact(self, max_chars: int = 150) -> str:
        payload = {
            "章": self.chapter_number,
            "新信息": self.new_facts[:2],
            "关系变": self.relationship_changes[:1],
            "未解钩": self.unresolved_hooks[:1],
            "里程碑": self.milestone_reached[:30] if self.milestone_reached else "",
        }
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return text[:max_chars]


class StoryCurrentState(BaseModel):
    """逐章强制更新的世界状态快照"""
    chapter_completed: int = 0
    story_summary_300: str = ""
    active_conflicts: list[str] = Field(default_factory=list)
    character_status: dict[str, str] = Field(default_factory=dict)
    faction_balance: dict[str, str] = Field(default_factory=dict)
    hidden_clues: list[str] = Field(default_factory=list)
    pending_events: list[str] = Field(default_factory=list)
    resolved_events: list[str] = Field(default_factory=list)
    milestones_done: list[str] = Field(default_factory=list)
    recent_deltas: list[dict[str, Any]] = Field(default_factory=list)
    recap_full: str = ""
    chapter_guide: str = ""

    def snapshot_dict(self) -> dict[str, Any]:
        return {
            "已完成章": self.chapter_completed,
            "活跃冲突": self.active_conflicts[:4],
            "人物状态": dict(list(self.character_status.items())[:6]),
            "势力平衡": dict(list(self.faction_balance.items())[:4]),
            "隐藏线索": self.hidden_clues[:4],
            "待承接事件": self.pending_events[:3],
            "已完成里程碑": self.milestones_done[-5:],
        }
