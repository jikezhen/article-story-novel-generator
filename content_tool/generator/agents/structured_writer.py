"""结构化写手：按分类+施工单生成，校验体量保底"""

from __future__ import annotations

from content_tool.generator.chapter_context import ChapterWriterContext
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.models import ContentProfile
from content_tool.generator.writers import GenreWriterRouter


class StructuredWriter:
    def __init__(self):
        self.router = GenreWriterRouter()

    def write_chapter(
        self,
        universe: StoryUniverse,
        blueprint: ChapterBlueprint,
        ctx: ChapterWriterContext | None = None,
        profile: ContentProfile | None = None,
    ) -> dict:
        return self.router.write_chapter(universe, blueprint, ctx, profile)
