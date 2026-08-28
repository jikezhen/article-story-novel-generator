"""故事宇宙数据模型"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


def new_id() -> str:
    return uuid4().hex[:12]


class CharacterNode(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    role: str = "supporting"
    public_identity: str = ""
    secret: str = ""
    traits: list[str] = Field(default_factory=list)
    goal: str = ""
    fear: str = ""
    arc: str = ""
    first_appearance_chapter: int = 1
    speech_style: str = ""


class Relationship(BaseModel):
    from_id: str
    to_id: str
    type: str = "rival"
    surface: str = ""
    reality: str = ""
    tension: int = 5


class Milestone(BaseModel):
    chapter_range: str = ""
    title: str = ""
    summary: str = ""
    emotional_peak: str = ""


class MainPlotline(BaseModel):
    core_goal: str = ""
    stakes: str = ""
    milestones: list[Milestone] = Field(default_factory=list)
    climax_chapters: list[int] = Field(default_factory=list)
    ending_direction: str = ""


class SubPlot(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    layer: int = 1
    parent_id: Optional[str] = None
    trigger_chapter: int = 1
    resolve_chapter: int = 10
    summary: str = ""
    linked_characters: list[str] = Field(default_factory=list)
    merge_to_main: str = ""
    status: str = "planted"


class EmotionBeat(BaseModel):
    chapter: int = 1
    emotion: str = ""
    intensity: int = 5
    trigger: str = ""


class EmotionThread(BaseModel):
    character_id: str
    thread_name: str = ""
    beats: list[EmotionBeat] = Field(default_factory=list)


class IntrigueEscalation(BaseModel):
    chapter: int = 1
    action: str = ""
    result: str = ""


class Intrigue(BaseModel):
    id: str = Field(default_factory=new_id)
    schemer_id: str
    target_id: str
    motive: str = ""
    method: str = ""
    info_asymmetry: str = ""
    chapter_planted: int = 1
    chapter_reveal: int = 5
    collateral: list[str] = Field(default_factory=list)
    escalation: list[IntrigueEscalation] = Field(default_factory=list)


class SceneBlueprint(BaseModel):
    number: int = 1
    location: str = ""
    characters_present: list[str] = Field(default_factory=list)
    purpose: str = ""
    conflict: str = ""
    outcome: str = ""
    foreshadowing: list[str] = Field(default_factory=list)
    dialogue_notes: str = ""


class ChapterBlueprint(BaseModel):
    chapter_number: int = 1
    title: str = ""
    main_plot_progress: str = ""
    active_sub_plots: list[str] = Field(default_factory=list)
    active_intrigues: list[str] = Field(default_factory=list)
    emotion_beats: list[str] = Field(default_factory=list)
    scenes: list[SceneBlueprint] = Field(default_factory=list)
    dialogue_notes: str = ""           # 本章出场角色说话风格（Architect 注入）
    chapter_hook: str = ""
    shareable_moment: str = ""
    opening_from_prev_hook: str = ""   # 承接上章钩子的开篇
    hook_type: str = ""
    cliff_question: str = ""
    milestone_target: str = ""         # 临近里程碑目标
    environment_snippet: str = ""    # EnvironmentGenerator 产出
    chapter_guide: str = ""            # Recap-Then-Generate 本章导读
    recap_context: str = ""            # 前情提要（单章模式）
    is_valid: bool = True
    validation_errors: list[str] = Field(default_factory=list)


class StoryUniverse(BaseModel):
    id: str = Field(default_factory=new_id)
    profile_id: str
    source_keyword: str
    genre_id: str = "xuanhuan"
    genre_name: str = "玄幻"
    secondary_genres: list[str] = Field(default_factory=list)
    entry_hook: str = ""          # 关键词切入点（不在正文复读）
    story_center: str = ""        # 故事真正的面（叙事主轴）
    content_type: str = "novel_long"
    content_quota: dict[str, Any] = Field(default_factory=dict)
    generation_plan: dict[str, Any] = Field(default_factory=dict)
    target_chapters: int = 100
    created_at: datetime = Field(default_factory=datetime.utcnow)
    world_bible: dict[str, Any] = Field(default_factory=dict)
    characters: list[CharacterNode] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)
    main_plotline: MainPlotline = Field(default_factory=MainPlotline)
    sub_plots: list[SubPlot] = Field(default_factory=list)
    emotion_threads: list[EmotionThread] = Field(default_factory=list)
    intrigues: list[Intrigue] = Field(default_factory=list)
    chapter_blueprints: list[ChapterBlueprint] = Field(default_factory=list)
    hook_chain: list[dict[str, Any]] = Field(default_factory=list)
    current_state: dict[str, Any] = Field(default_factory=dict)
    milestone_route: list[dict[str, Any]] = Field(default_factory=list)
    setting_placeholder: bool = False
