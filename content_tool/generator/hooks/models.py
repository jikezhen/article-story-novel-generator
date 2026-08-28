"""章间钩子数据模型"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChapterHook(BaseModel):
    """单章钩子：本章末埋下，下章初承接"""
    chapter_number: int
    hook_type: str = "suspense"  # suspense|crisis|reversal|question|threat|revelation
    ending_hook: str = ""        # 章末正文（须含具体动作或新信息揭示）
    next_opening: str = ""       # 下章开篇承接句（下章第一段）
    cliff_question: str = ""     # 抛给读者的悬念问句
    action_required: str = ""    # 下章必须承接并解决的具体事件（写入 current_state）


HOOK_TYPES = ("suspense", "crisis", "reversal", "question", "threat", "revelation")
