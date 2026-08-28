"""关键词 → 24 分类判定"""

from __future__ import annotations

from dataclasses import dataclass

from content_tool.genres.registry import GenreConfig, GenreRegistry


@dataclass
class GenreClassification:
    primary_genre_id: str
    primary_genre_name: str
    confidence: float
    secondary_genre_ids: list[str]
    entry_hook: str
    story_center: str
    match_scores: dict[str, float]


class GenreClassifier:
    """根据关键词判定所属分类（可复合，取主分类）"""

    def classify(self, keyword: str) -> GenreClassification:
        kw = keyword.replace(" ", "").lower()
        kw_raw = keyword.strip()
        genres = GenreRegistry.all_genres()
        scores: dict[str, float] = {}

        for gid, g in genres.items():
            score = 0.0
            for term in g.match_terms:
                if term in kw or term in kw_raw:
                    score += 2.0 if len(term) >= 2 else 1.0
            scores[gid] = score

        # 复合题材加权：武道+苟 → 玄幻主、武侠次
        if "武道" in kw or "成圣" in kw:
            scores["xuanhuan"] = scores.get("xuanhuan", 0) + 3
            scores["wuxia"] = scores.get("wuxia", 0) + 1
        if "苟" in kw:
            scores["xuanhuan"] = scores.get("xuanhuan", 0) + 2
            scores["system"] = scores.get("system", 0) + 0.5
        if "穿越" in kw or "来到" in kw:
            scores["transmigration"] = scores.get("transmigration", 0) + 2

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        primary_id = ranked[0][0] if ranked and ranked[0][1] > 0 else "xuanhuan"
        primary = genres[primary_id]
        max_score = ranked[0][1] if ranked else 1
        confidence = min(1.0, round(max_score / 6, 2))

        secondary = [gid for gid, s in ranked[1:4] if s > 0]

        entry_hook = self._build_entry_hook(kw_raw, primary)
        story_center = primary.story_centers[0] if primary.story_centers else "人物命运与世界变局"

        return GenreClassification(
            primary_genre_id=primary_id,
            primary_genre_name=primary.name,
            confidence=confidence,
            secondary_genre_ids=secondary,
            entry_hook=entry_hook,
            story_center=story_center,
            match_scores=scores,
        )

    def _build_entry_hook(self, keyword: str, genre: GenreConfig) -> str:
        kw = keyword.replace(" ", "")
        hooks = {
            "xuanhuan": f"一个不起眼的少年，意外卷入{genre.story_centers[0]}的漩涡",
            "wuxia": "江湖一夜风雨，小人物被卷入门派纷争",
            "xianxia": "灵根觉醒之夜，命运齿轮开始转动",
            "transmigration": "一觉醒来，已身在异世",
        }
        return hooks.get(genre.id, f"以「{kw[:12]}」为引，展开{genre.name}故事")
