"""数据模型"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


def new_id() -> str:
    return uuid4().hex[:16]


class SourcedValue(BaseModel):
    value: Any = None
    confidence: float = 0.0
    sources: list[str] = Field(default_factory=list)


class KeywordStatus(str, Enum):
    PENDING = "pending"
    RESEARCHING = "researching"
    GENERATING = "generating"
    SEO = "seo"
    PUBLISHED = "published"
    INDEXED = "indexed"
    FAILED = "failed"
    BLOCKED = "blocked"


class ContentType(str, Enum):
    ARTICLE = "article"
    STORY = "story"
    NOVEL = "novel"
    CHAPTER = "chapter"
    CATEGORY_PAGE = "category_page"


class KeywordTask(BaseModel):
    id: str = Field(default_factory=new_id)
    keyword: str
    keyword_type: str = "long_tail"
    monthly_volume: int = 0
    competition: float = 0.0
    kqs_score: float = 0.0
    source_channel: str = "KM-F"
    parent_keyword: str = ""
    intent: str = "reading"
    content_type: ContentType = ContentType.ARTICLE
    priority: int = 50
    status: KeywordStatus = KeywordStatus.PENDING
    profile_id: Optional[str] = None
    content_id: Optional[str] = None
    url: Optional[str] = None
    gsc_impressions: int = 0
    gsc_clicks: int = 0
    retry_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ContentProfile(BaseModel):
    id: str = Field(default_factory=new_id)
    source_keyword: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    research_mode: str = "sparse"
    confidence_score: float = 0.5
    semantics: dict[str, Any] = Field(default_factory=dict)
    audience: dict[str, Any] = Field(default_factory=dict)
    world: dict[str, Any] = Field(default_factory=dict)
    characters: list[dict[str, Any]] = Field(default_factory=list)
    plot: dict[str, Any] = Field(default_factory=dict)
    article: dict[str, Any] = Field(default_factory=dict)
    resonance: dict[str, Any] = Field(default_factory=dict)
    generation_plan: dict[str, Any] = Field(default_factory=dict)


class ShareKit(BaseModel):
    title: str = ""
    summary: str = ""
    golden_lines: list[str] = Field(default_factory=list)
    share_hooks: list[str] = Field(default_factory=list)
    social_captions: list[str] = Field(default_factory=list)


class WorkBundle(BaseModel):
    """完整作品（多章打包）"""
    id: str = Field(default_factory=new_id)
    profile_id: str
    keyword: str
    work_type: str
    scope: str
    title: str
    total_chapters: int
    total_words: int = 0
    chapter_ids: list[str] = Field(default_factory=list)
    output_path: Optional[str] = None
    status: str = "draft"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Content(BaseModel):
    id: str = Field(default_factory=new_id)
    profile_id: str
    keyword: str
    content_type: ContentType
    title: str
    meta_description: str = ""
    body: str
    share_kit: ShareKit = Field(default_factory=ShareKit)
    critic_scores: dict[str, float] = Field(default_factory=dict)
    critic_total: float = 0.0
    status: str = "draft"
    url: Optional[str] = None
    chapter_number: Optional[int] = None
    work_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GenerationLog(BaseModel):
    id: str = Field(default_factory=new_id)
    task_id: Optional[str] = None
    content_id: Optional[str] = None
    step: str
    model: str = ""
    tokens: int = 0
    duration_ms: int = 0
    success: bool = True
    message: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
