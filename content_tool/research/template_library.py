"""题材模板库 RS-60~62 — 结构体量兜底（非文本填充）"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from content_tool.config import settings
from content_tool.research.keyword_decomposer import DecomposedKeyword


class TemplateLibrary:
    def __init__(self, templates_dir: Path | None = None):
        self.templates_dir = templates_dir or settings.templates_path
        self._cache: dict[str, dict] = {}

    def load_all(self) -> dict[str, dict]:
        if self._cache:
            return self._cache
        for path in self.templates_dir.glob("*.yaml"):
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data and "id" in data:
                    self._cache[data["id"]] = data
        return self._cache

    def match(self, decomposed: DecomposedKeyword) -> dict[str, Any] | None:
        templates = self.load_all()
        best: dict | None = None
        best_score = 0
        for tpl in templates.values():
            score = 0
            for trope in decomposed.tropes:
                if trope in tpl.get("match_tropes", []):
                    score += 2
            if decomposed.category and decomposed.category in tpl.get("match_categories", []):
                score += 1
            if decomposed.content_form == tpl.get("default_content_form"):
                score += 1
            if score > best_score:
                best_score = score
                best = tpl
        return best or templates.get("default")

    def apply(self, template: dict, keyword: str, decomposed: DecomposedKeyword) -> dict[str, Any]:
        """
        仅填充结构体量字段；环境/对话须由 LLM 原创，严禁照搬模板原句。
        """
        def sv(value, confidence=0.5, sources=None):
            return {"value": value, "confidence": confidence, "sources": sources or ["template_structure"]}

        quota = template.get("quota", {})
        conflict_types = template.get("conflict_types", template.get("must_include", []))
        emotion_beats = template.get("emotion_beats", template.get("emotion_map", []))

        chars = []
        for c in template.get("characters", []):
            chars.append({
                "name": sv(c.get("name", "主角")),
                "role": c.get("role", "protagonist"),
                "traits": sv(c.get("traits", [])),
                "goal": sv(c.get("goal", "")),
                "arc": sv(c.get("arc", "")),
            })

        return {
            "semantics": {
                "category": decomposed.category or template.get("category", keyword),
                "tropes": decomposed.tropes or template.get("match_tropes", []),
                "intent": decomposed.intent,
                "emotions": decomposed.emotions or template.get("emotions", []),
                "content_form": decomposed.content_form or template.get("default_content_form", "article"),
                "structure_only": template.get("structure_only", True),
                "setting_placeholder": template.get("setting_placeholder", True),
            },
            "audience": {
                "persona": sv(template.get("audience_persona", "网文读者")),
                "emotional_needs": sv(template.get("emotional_needs", ["共鸣", "爽感"])),
                "must_include": sv(conflict_types),
                "must_avoid": sv(template.get("must_avoid", [])),
                "reader_quotes": sv([]),
            },
            "world": {
                "setting": sv(
                    ["需根据当前分类和关键词，原创环境描写"]
                    if template.get("setting_placeholder", True)
                    else "[需LLM基于品类原创环境，禁止照搬模板]"
                ),
                "rules": sv(template.get("rules", [])),
                "tone": sv(template.get("tone", "按品类推断")),
                "platform_style": sv(template.get("platform_style", "中文网文")),
            },
            "characters": chars,
            "plot": {
                "premise": sv(f"围绕{keyword}展开，冲突类型：{', '.join(conflict_types[:3]) if conflict_types else '主线推进'}"),
                "main_conflict": sv(template.get("main_conflict", "主角目标 vs 外部阻力")),
                "acts": template.get("acts", []),
                "chapter_outlines": template.get("chapter_outlines", []),
                "target_chapters": sv(quota.get("target_chapters", template.get("target_chapters", 30))),
                "words_per_chapter": sv(quota.get("words_per_chapter", template.get("words_per_chapter", 2500))),
                "hooks": sv(template.get("hooks", [])),
                "foreshadowing": sv([]),
                "conflict_types": sv(conflict_types),
                "emotion_beats": sv(emotion_beats),
            },
            "article": {
                "target_length": sv(quota.get("article_length", template.get("article_length", 2500))),
                "structure": sv(template.get("article_structure", [])),
                "keyword_density": [1.8, 2.5],
            },
            "resonance": {
                "theme": sv(template.get("theme", "")),
                "emotion_map": emotion_beats,
                "amplify_instructions": template.get("amplify_instructions", []),
                "shareable_moments": sv(template.get("shareable_moments", [])),
                "golden_line_directions": sv(template.get("golden_line_directions", [])),
            },
        }
