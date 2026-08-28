"""分类专属写手路由"""

from __future__ import annotations

from content_tool.genres import GenreRegistry, QuotaChecker
from content_tool.generator.chapter_context import ChapterWriterContext
from content_tool.generator.hooks.hook_renderer import render_hook_opening
from content_tool.generator.hooks.models import ChapterHook
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.models import ContentProfile
from content_tool.generator.writers.generic_chapter import write_chapter as generic_chapter
from content_tool.generator.writers.xuanhuan_ch1 import write_chapter_one as xuanhuan_ch1


class GenreWriterRouter:
    def write_chapter(
        self,
        universe: StoryUniverse,
        blueprint: ChapterBlueprint,
        ctx: ChapterWriterContext | None = None,
        profile: ContentProfile | None = None,
    ) -> dict:
        opening = ""
        if blueprint.chapter_number > 1:
            prev = _get_hook(universe, blueprint.chapter_number - 1)
            if prev:
                opening = render_hook_opening(prev)

        if blueprint.chapter_number == 1 and universe.genre_id in (
            "xuanhuan", "wuxia", "xianxia", "transmigration", "system"
        ):
            result = xuanhuan_ch1(universe, blueprint)
        elif universe.genre_id in (
            "xuanhuan", "wuxia", "xianxia", "transmigration", "system"
        ):
            result = generic_chapter(universe, blueprint, ctx, profile)
        else:
            result = generic_chapter(universe, blueprint, ctx, profile)

        if opening:
            result["content"] = opening + result.get("content", "")

        quota = GenreRegistry.resolve_novel_quota(universe.target_chapters)
        check = QuotaChecker().check(result["content"], quota)
        result["word_count"] = check["word_count"]
        result["quota_passed"] = check["passed"]
        result["quota_min"] = check["min_required"]
        return result


def _get_hook(universe: StoryUniverse, chapter: int) -> ChapterHook | None:
    for h in universe.hook_chain:
        if h.get("chapter_number") == chapter:
            return ChapterHook(**h)
    return None
