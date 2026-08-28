"""内容体量检测与补足"""

from __future__ import annotations

import re

from content_tool.genres.registry import ContentQuota


def count_words(text: str) -> int:
    """统计中文为主的内容字数"""
    text = re.sub(r"[#*|\-\s]", "", text)
    return len(text)


class QuotaChecker:
    def check(self, body: str, quota: ContentQuota) -> dict:
        wc = count_words(body)
        min_w = quota.words_per_chapter[0] if quota.words_per_chapter[0] else quota.min_words
        passed = wc >= min_w
        return {
            "word_count": wc,
            "min_required": min_w,
            "max_allowed": quota.words_per_chapter[1] or quota.max_words or 99999,
            "passed": passed,
            "gap": max(0, min_w - wc),
        }

    def pad_notice(self, body: str, gap: int, universe_summary: str) -> str:
        """离线模式下字数不足时追加场景（由 writer 主逻辑处理，此处为兜底）"""
        if gap <= 0:
            return body
        return body + f"\n\n---\n\n*（本章篇幅 {count_words(body)} 字，目标尚需扩展 {gap} 字）*\n"
