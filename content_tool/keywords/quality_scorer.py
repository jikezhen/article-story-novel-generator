"""关键词质量评分 KQS"""

from __future__ import annotations

import re

from content_tool.config import settings


class QualityScorer:
    def score(
        self,
        keyword: str,
        monthly_volume: int = 0,
        competition: float = 0.0,
        intent: str = "reading",
    ) -> float:
        score = 0.0

        # 搜索量 (40%)
        if monthly_volume >= 10000:
            score += 40
        elif monthly_volume >= 5000:
            score += 35
        elif monthly_volume >= 1000:
            score += 28
        elif monthly_volume >= 500:
            score += 18
        else:
            score += 8

        # 竞争度 (20%) — 越低越好
        if competition <= 0.3:
            score += 20
        elif competition <= 0.5:
            score += 15
        elif competition <= 0.7:
            score += 10
        else:
            score += 5

        # 意图匹配 (20%)
        if intent in ("reading", "informational"):
            score += 18
        else:
            score += 10

        # 长尾质量 (20%)
        length = len(keyword)
        if 4 <= length <= 12:
            score += 15
        elif 13 <= length <= 20:
            score += 18
        else:
            score += 10

        if re.search(r"第\d+章", keyword):
            score += 5

        return min(100.0, round(score, 1))

    def passes(self, score: float, volume: int) -> bool:
        return score >= settings.min_kqs_score and volume >= settings.min_keyword_volume
