"""24 大分类体系"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from content_tool.config import settings

ROOT = Path(__file__).resolve().parent.parent.parent
REGISTRY_PATH = ROOT / "data" / "genres" / "registry.yaml"


@dataclass
class GenreConfig:
    id: str
    name: str
    match_terms: list[str] = field(default_factory=list)
    story_centers: list[str] = field(default_factory=list)
    tone: str = ""


@dataclass
class ContentQuota:
    content_type: str
    min_words: int = 0
    max_words: int = 0
    min_chapters: int = 1
    max_chapters: int = 1
    words_per_chapter: tuple[int, int] = (2500, 3500)
    description: str = ""


class GenreRegistry:
    _cache: dict[str, Any] | None = None

    @classmethod
    def load(cls) -> dict[str, Any]:
        if cls._cache is None:
            with open(REGISTRY_PATH, encoding="utf-8") as f:
                cls._cache = yaml.safe_load(f)
        return cls._cache

    @classmethod
    def all_genres(cls) -> dict[str, GenreConfig]:
        data = cls.load()["genres"]
        return {
            gid: GenreConfig(id=gid, name=g["name"], match_terms=g.get("match_terms", []),
                             story_centers=g.get("story_centers", []), tone=g.get("tone", ""))
            for gid, g in data.items()
        }

    @classmethod
    def get_genre(cls, genre_id: str) -> GenreConfig | None:
        return cls.all_genres().get(genre_id)

    @classmethod
    def get_quota(cls, content_type: str) -> ContentQuota:
        quotas = cls.load()["content_quotas"]
        q = quotas.get(content_type, quotas.get("novel_long", {}))
        wpc = q.get("words_per_chapter", [3000, 4000])
        return ContentQuota(
            content_type=content_type,
            min_words=q.get("min_words", 0),
            max_words=q.get("max_words", 0),
            min_chapters=q.get("min_chapters", 1),
            max_chapters=q.get("max_chapters", q.get("min_chapters", 1)),
            words_per_chapter=(wpc[0], wpc[1]),
            description=q.get("description", ""),
        )

    @classmethod
    def resolve_novel_quota(cls, target_chapters: int) -> ContentQuota:
        if target_chapters >= 100:
            return cls.get_quota("novel_long")
        return cls.get_quota("novel_short")
