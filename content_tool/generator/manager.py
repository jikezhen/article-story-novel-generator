"""内容生成管理器"""

from __future__ import annotations

import time

from content_tool.config import settings
from content_tool.db import db
from content_tool.generator.agents.article import ArticleAgent
from content_tool.generator.agents.critic import CriticAgent
from content_tool.generator.agents.novel import NovelAgent
from content_tool.generator.agents.story import StoryAgent
from content_tool.generator.agents.structured_writer import StructuredWriter
from content_tool.generator.full_work_generator import FullWorkGenerator, FullWorkResult
from content_tool.generator.work_planner import plan_from_profile
from content_tool.research.scope_resolver import GenerationScope
from content_tool.generator.share_kit import ShareKitGenerator
from content_tool.llm import LLMClient
from content_tool.models import Content, ContentProfile, ContentType, GenerationLog, ShareKit


class GenerationManager:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm
        self._article: ArticleAgent | None = None
        self._story: StoryAgent | None = None
        self._novel: NovelAgent | None = None
        self._critic: CriticAgent | None = None
        self._share_kit: ShareKitGenerator | None = None

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    @property
    def article(self) -> ArticleAgent:
        if not self._article:
            self._article = ArticleAgent(self.llm)
        return self._article

    @property
    def story(self) -> StoryAgent:
        if not self._story:
            self._story = StoryAgent(self.llm)
        return self._story

    @property
    def novel(self) -> NovelAgent:
        if not self._novel:
            self._novel = NovelAgent(self.llm)
        return self._novel

    @property
    def critic(self) -> CriticAgent:
        if not self._critic:
            self._critic = CriticAgent(self.llm)
        return self._critic

    @property
    def share_kit(self) -> ShareKitGenerator:
        if not self._share_kit:
            self._share_kit = ShareKitGenerator(self.llm)
        return self._share_kit

    def generate_work(
        self,
        profile: ContentProfile,
        content_type: ContentType | None = None,
        skip_critic: bool = False,
        offline: bool = False,
        explicit_scope: str | None = None,
        explicit_chapter: int | None = None,
        max_chapters: int | None = None,
    ) -> FullWorkResult:
        """按调研计划生成：默认完整作品，显式指定时仅生成单章"""
        plan = plan_from_profile(profile, explicit_scope, explicit_chapter, max_chapters)
        return FullWorkGenerator(offline=offline).generate(profile, plan, content_type)

    def generate(
        self,
        profile: ContentProfile,
        content_type: ContentType | None = None,
        chapter: int = 1,
        skip_critic: bool = False,
        offline: bool = False,
        explicit_scope: str | None = None,
        explicit_chapter: int | None = None,
    ) -> Content:
        """兼容旧接口：返回作品首章或单章"""
        if explicit_scope == "single" or explicit_chapter is not None:
            result = self.generate_work(
                profile, content_type, skip_critic, offline,
                explicit_scope="single", explicit_chapter=explicit_chapter or chapter,
            )
        else:
            plan = plan_from_profile(profile)
            if plan.scope == GenerationScope.SINGLE_CHAPTER:
                result = self.generate_work(profile, content_type, skip_critic, offline)
            else:
                result = self.generate_work(profile, content_type, skip_critic, offline)
        return result.chapters[0] if result.chapters else self._empty_content(profile)

    @staticmethod
    def _infer_type(profile: ContentProfile) -> ContentType:
        form = profile.semantics.get("content_form", "article")
        mapping = {
            "article": ContentType.ARTICLE,
            "story": ContentType.STORY,
            "novel": ContentType.NOVEL,
            "chapter": ContentType.CHAPTER,
            "category_page": ContentType.ARTICLE,
        }
        return mapping.get(form, ContentType.ARTICLE)

    @staticmethod
    def _empty_content(profile: ContentProfile) -> Content:
        return Content(
            profile_id=profile.id,
            keyword=profile.source_keyword,
            content_type=ContentType.ARTICLE,
            title="生成失败",
            body="",
        )
