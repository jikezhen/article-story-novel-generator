"""调研引擎：关键词 → ContentProfile"""

from __future__ import annotations

import time
from typing import Any

from content_tool.db import db
from content_tool.llm import LLMClient
from content_tool.models import ContentProfile, GenerationLog
from content_tool.research.factor_merger import FactorMerger
from content_tool.research.keyword_decomposer import KeywordDecomposer
from content_tool.research.template_library import TemplateLibrary


class ResearchEngine:
    def __init__(self, llm: LLMClient | None = None):
        self.decomposer = KeywordDecomposer()
        self.templates = TemplateLibrary()
        self.merger = FactorMerger()
        self.llm = llm

    def run(self, keyword: str, use_llm: bool = True) -> ContentProfile:
        start = time.time()
        decomposed = self.decomposer.decompose(keyword)

        template = self.templates.match(decomposed)
        template_layer = self.templates.apply(template or {}, keyword, decomposed)

        llm_layer: dict[str, Any] = {}
        tokens = 0
        if use_llm:
            llm_layer, tokens, _ = self._llm_enrich(keyword, decomposed.to_dict(), template_layer)

        merged = self.merger.merge(template_layer, llm_layer)
        confidence = self.merger.confidence_score(merged)
        research_mode = "full" if confidence >= 0.65 else "sparse"

        # GC-01: 24 分类判定
        from content_tool.genres import GenreClassifier
        clf = GenreClassifier().classify(keyword)
        merged.setdefault("semantics", {})["genre_id"] = clf.primary_genre_id
        merged["semantics"]["genre_name"] = clf.primary_genre_name
        merged["semantics"]["entry_hook"] = clf.entry_hook
        merged["semantics"]["story_center"] = clf.story_center

        # SR-01~05: 生成范围判定（默认完整作品）
        from content_tool.research.scope_resolver import ScopeResolver
        plan = ScopeResolver().resolve(keyword, decomposed)
        generation_plan = {
            "scope": plan.scope.value,
            "work_type": plan.work_type.value,
            "total_chapters": plan.total_chapters,
            "words_per_chapter_min": plan.words_per_chapter_min,
            "words_per_chapter_max": plan.words_per_chapter_max,
            "total_words_min": plan.total_words_min,
            "target_chapter": plan.target_chapter,
            "reason": plan.reason,
        }

        profile = ContentProfile(
            source_keyword=keyword,
            research_mode=research_mode,
            confidence_score=confidence,
            semantics=merged.get("semantics", {}),
            audience=merged.get("audience", {}),
            world=merged.get("world", {}),
            characters=merged.get("characters", []),
            plot=merged.get("plot", {}),
            article=merged.get("article", {}),
            resonance=merged.get("resonance", {}),
            generation_plan=generation_plan,
        )
        db.save_profile(profile)

        # UE-01~07: 故事宇宙七层扩展（小说/故事模式必做）
        form = profile.semantics.get("content_form", "article")
        if form in ("novel", "story", "chapter"):
            from content_tool.generator.story_bible import StoryBibleService
            StoryBibleService().build_universe(profile)

        duration_ms = int((time.time() - start) * 1000)
        db.save_log(GenerationLog(
            step="research",
            model=self.llm.model if self.llm else "template-only",
            tokens=tokens,
            duration_ms=duration_ms,
            message=f"profile={profile.id} mode={research_mode}",
        ))
        return profile

    def _llm_enrich(
        self, keyword: str, semantics: dict, template_layer: dict
    ) -> tuple[dict, int, int]:
        if not self.llm:
            self.llm = LLMClient()

        system = (
            "你是网文/故事内容调研专家。根据关键词和已有模板草稿，"
            "补全受众洞察、情节梗概、共鸣点。输出 JSON，字段结构与 ContentProfile 一致，"
            "每个字段用 {value, confidence, sources} 包装，confidence 0-1。"
        )
        user = f"关键词：{keyword}\n语义拆解：{semantics}\n模板草稿：{template_layer}\n请补全并增强画像。"
        data, tokens, _ = self.llm.chat_json(system, user, temperature=0.5)
        return data, tokens, 0
