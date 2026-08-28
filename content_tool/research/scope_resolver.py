"""生成范围判定：默认完整作品，仅显式要求时生成单章"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from content_tool.genres import GenreRegistry
from content_tool.research.keyword_decomposer import DecomposedKeyword


class GenerationScope(str, Enum):
    FULL_WORK = "full_work"          # 默认：生成完整一份
    SINGLE_CHAPTER = "single_chapter"  # 仅生成某一章（需显式指定）


class WorkType(str, Enum):
    ARTICLE = "article"
    STORY_SHORT = "story_short"
    STORY_MEDIUM = "story_medium"
    NOVEL_SHORT = "novel_short"
    NOVEL_LONG = "novel_long"


@dataclass
class GenerationPlan:
    """调研阶段产出的生成计划"""
    scope: GenerationScope
    work_type: WorkType
    total_chapters: int
    words_per_chapter_min: int
    words_per_chapter_max: int
    total_words_min: int
    target_chapter: int | None = None  # single_chapter 时指定章号
    requires_context_build: bool = False
    recap_then_generate: bool = False  # N>3 单章长尾词
    reason: str = ""

    def chapters_to_generate(self) -> list[int]:
        if self.scope == GenerationScope.SINGLE_CHAPTER:
            return [self.target_chapter or 1]
        return list(range(1, self.total_chapters + 1))


class ScopeResolver:
    """
    SR-01~05 生成范围判定

    默认：完整作品（full_work）
    例外：CLI 显式 --chapter / --scope single，或关键词明确只要某一章
    """

    def resolve(
        self,
        keyword: str,
        decomposed: DecomposedKeyword,
        explicit_scope: str | None = None,
        explicit_chapter: int | None = None,
    ) -> GenerationPlan:
        # 显式覆盖（生成时的要求）
        if explicit_scope == "single" or explicit_chapter is not None:
            wt = self._infer_work_type(keyword, decomposed)
            quota = GenreRegistry.resolve_novel_quota(
                100 if wt == WorkType.NOVEL_LONG else 30
            )
            ch = explicit_chapter or self._extract_chapter_number(keyword) or 1
            return GenerationPlan(
                scope=GenerationScope.SINGLE_CHAPTER,
                work_type=wt,
                total_chapters=1,
                words_per_chapter_min=quota.words_per_chapter[0],
                words_per_chapter_max=quota.words_per_chapter[1],
                total_words_min=quota.words_per_chapter[0],
                target_chapter=ch,
                requires_context_build=ch > 1,
                recap_then_generate=ch > 3,
                reason=(
                    "用户显式指定仅生成单章"
                    + ("（Recap-Then-Generate：800-1000字前情提要）" if ch > 3 else "")
                ),
            )

        # 关键词是否只要某一章（如「XXX第3章」且无完整作品信号）
        ch_num = self._extract_chapter_number(keyword)
        if ch_num and self._is_chapter_only_keyword(keyword, decomposed):
            quota = GenreRegistry.resolve_novel_quota(100)
            return GenerationPlan(
                scope=GenerationScope.SINGLE_CHAPTER,
                work_type=WorkType.NOVEL_LONG,
                total_chapters=1,
                words_per_chapter_min=quota.words_per_chapter[0],
                words_per_chapter_max=quota.words_per_chapter[1],
                total_words_min=quota.words_per_chapter[0],
                target_chapter=ch_num,
                requires_context_build=ch_num > 1,
                recap_then_generate=ch_num > 3,
                reason=(
                    f"关键词「{keyword.strip()}第{ch_num}章」→ Recap-Then-Generate"
                    if ch_num > 3
                    else f"关键词指向第{ch_num}章：构建前情后生成指定章"
                ),
            )

        # 默认：完整作品
        work_type = self._infer_work_type(keyword, decomposed)
        return self._plan_full_work(work_type, keyword, decomposed)

    def _infer_work_type(self, keyword: str, d: DecomposedKeyword) -> WorkType:
        kw = keyword.replace(" ", "")

        if d.content_form in ("article", "category_page"):
            return WorkType.ARTICLE
        if d.intent == "informational" and d.content_form not in ("novel", "story", "chapter"):
            return WorkType.ARTICLE

        if "短篇" in kw or (d.content_form == "story" and "长篇" not in kw):
            return WorkType.STORY_SHORT

        if d.content_form == "story":
            return WorkType.STORY_MEDIUM

        if "中篇" in kw:
            return WorkType.NOVEL_SHORT

        if "长篇" in kw or d.content_form == "novel":
            # 玄幻/武道类默认长篇
            if any(t in kw for t in ("武道", "苟", "成圣", "修仙", "玄幻")):
                return WorkType.NOVEL_LONG
            if "短篇" in kw:
                return WorkType.NOVEL_SHORT
            return WorkType.NOVEL_LONG

        if d.content_form == "chapter":
            return WorkType.NOVEL_LONG

        return WorkType.ARTICLE

    def _plan_full_work(
        self, work_type: WorkType, keyword: str, d: DecomposedKeyword
    ) -> GenerationPlan:
        if work_type == WorkType.ARTICLE:
            q = GenreRegistry.get_quota("article")
            return GenerationPlan(
                scope=GenerationScope.FULL_WORK,
                work_type=work_type,
                total_chapters=1,
                words_per_chapter_min=q.min_words,
                words_per_chapter_max=q.max_words,
                total_words_min=q.min_words,
                reason="资讯/文章类：生成完整一篇文章",
            )

        if work_type == WorkType.STORY_SHORT:
            q = GenreRegistry.get_quota("story_short")
            return GenerationPlan(
                scope=GenerationScope.FULL_WORK,
                work_type=work_type,
                total_chapters=1,
                words_per_chapter_min=q.min_words,
                words_per_chapter_max=q.max_words,
                total_words_min=q.min_words,
                reason="短篇故事：单篇完整完结",
            )

        if work_type == WorkType.STORY_MEDIUM:
            q = GenreRegistry.get_quota("story_medium")
            wpc = q.words_per_chapter
            return GenerationPlan(
                scope=GenerationScope.FULL_WORK,
                work_type=work_type,
                total_chapters=q.min_chapters,
                words_per_chapter_min=wpc[0],
                words_per_chapter_max=wpc[1],
                total_words_min=q.min_words,
                reason=f"中短篇故事：完整{q.min_chapters}章",
            )

        if work_type == WorkType.NOVEL_SHORT:
            q = GenreRegistry.get_quota("novel_short")
            wpc = q.words_per_chapter
            return GenerationPlan(
                scope=GenerationScope.FULL_WORK,
                work_type=work_type,
                total_chapters=q.min_chapters,
                words_per_chapter_min=wpc[0],
                words_per_chapter_max=wpc[1],
                total_words_min=q.min_chapters * wpc[0],
                reason=f"中长篇小说：完整{q.min_chapters}章",
            )

        # NOVEL_LONG
        q = GenreRegistry.get_quota("novel_long")
        wpc = q.words_per_chapter
        return GenerationPlan(
            scope=GenerationScope.FULL_WORK,
            work_type=work_type,
            total_chapters=q.min_chapters,
            words_per_chapter_min=wpc[0],
            words_per_chapter_max=wpc[1],
            total_words_min=q.min_chapters * wpc[0],
            reason=f"长篇小说：完整{q.min_chapters}章，每章{wpc[0]}-{wpc[1]}字",
        )

    @staticmethod
    def _extract_chapter_number(keyword: str) -> int | None:
        m = re.search(r"第(\d+)章", keyword.replace(" ", ""))
        return int(m.group(1)) if m else None

    @staticmethod
    def _is_chapter_only_keyword(keyword: str, d: DecomposedKeyword) -> bool:
        """关键词是否仅要某一章（而非整部作品的标题）"""
        kw = keyword.replace(" ", "")
        if not re.search(r"第\d+章", kw):
            return False
        # 有「全文」「完本」「小说」等完整作品信号 → 仍生成全本，第一章含该章
        full_signals = ("全文", "完本", "整本", "全本", "目录")
        if any(s in kw for s in full_signals):
            return False
        # 「XXX第3章」短尾 → 单章
        if re.search(r"第\d+章$", kw) and len(kw) < 25:
            return True
        return d.content_form == "chapter" and d.intent != "reading"
