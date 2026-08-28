"""从调研计划构建 GenerationPlan 对象"""

from __future__ import annotations

from content_tool.models import ContentProfile
from content_tool.research.scope_resolver import GenerationPlan, GenerationScope, WorkType


def plan_from_profile(
    profile: ContentProfile,
    explicit_scope: str | None = None,
    explicit_chapter: int | None = None,
    max_chapters: int | None = None,
) -> GenerationPlan:
    from content_tool.research.keyword_decomposer import KeywordDecomposer
    from content_tool.research.scope_resolver import ScopeResolver

    if explicit_scope or explicit_chapter is not None:
        d = KeywordDecomposer().decompose(profile.source_keyword)
        return ScopeResolver().resolve(
            profile.source_keyword, d,
            explicit_scope=explicit_scope,
            explicit_chapter=explicit_chapter,
        )

    gp = profile.generation_plan
    if gp and gp.get("work_type"):
        plan = GenerationPlan(
            scope=GenerationScope(gp.get("scope", "full_work")),
            work_type=WorkType(gp["work_type"]),
            total_chapters=int(gp.get("total_chapters", 1)),
            words_per_chapter_min=int(gp.get("words_per_chapter_min", 2500)),
            words_per_chapter_max=int(gp.get("words_per_chapter_max", 4000)),
            total_words_min=int(gp.get("total_words_min", 2500)),
            target_chapter=gp.get("target_chapter"),
            reason=gp.get("reason", ""),
        )
        if max_chapters and plan.scope == GenerationScope.FULL_WORK:
            plan.total_chapters = min(plan.total_chapters, max_chapters)
            plan.reason += f"（调试截断至{plan.total_chapters}章）"
        return plan

    d = KeywordDecomposer().decompose(profile.source_keyword)
    plan = ScopeResolver().resolve(profile.source_keyword, d)
    if max_chapters and plan.scope == GenerationScope.FULL_WORK:
        plan.total_chapters = min(plan.total_chapters, max_chapters)
        plan.reason += f"（调试截断至{plan.total_chapters}章）"
    return plan
