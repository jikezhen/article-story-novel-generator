"""关键词任务队列"""

from __future__ import annotations

from content_tool.config import settings
from content_tool.db import db
from content_tool.keywords.baidu_miner import BaiduMiner
from content_tool.keywords.longtail_combinator import LongtailCombinator
from content_tool.keywords.quality_scorer import QualityScorer
from content_tool.models import ContentType, KeywordStatus, KeywordTask


class KeywordQueue:
    def __init__(self):
        self.baidu = BaiduMiner()
        self.combinator = LongtailCombinator()
        self.scorer = QualityScorer()

    def mine(
        self,
        seeds: list[str],
        expand: bool = True,
        channels: list[str] | None = None,
    ) -> list[KeywordTask]:
        channels = channels or ["KM-A", "KM-F"]
        tasks: list[KeywordTask] = []

        for seed in seeds:
            candidates: list[dict] = [{"keyword": seed, "monthly_volume": 8000, "competition": 0.4}]

            if "KM-A" in channels:
                candidates.extend(self.baidu.expand(seed, 30))
            if expand and "KM-F" in channels:
                for kw in self.combinator.expand(seed, 40):
                    candidates.append({"keyword": kw, "monthly_volume": 3000, "competition": 0.35})

            seen = set()
            for item in candidates:
                kw = item["keyword"]
                if kw in seen:
                    continue
                seen.add(kw)

                volume = int(item.get("monthly_volume", 0))
                competition = float(item.get("competition", 0.5))
                kqs = self.scorer.score(kw, volume, competition)
                if not self.scorer.passes(kqs, volume):
                    continue

                content_type = self._infer_content_type(kw)
                task = KeywordTask(
                    keyword=kw,
                    keyword_type=self._infer_keyword_type(kw),
                    monthly_volume=volume,
                    competition=competition,
                    kqs_score=kqs,
                    source_channel="KM-A" if kw == seed else "KM-F",
                    parent_keyword=seed if kw != seed else "",
                    content_type=content_type,
                    priority=min(100, int(kqs)),
                    status=KeywordStatus.PENDING,
                )
                db.save_keyword_task(task)
                tasks.append(task)

        return tasks

    def expand_only(self, keyword: str) -> list[str]:
        return self.combinator.expand(keyword)

    def list_queue(self, status: str | None = None, limit: int = 100) -> list[KeywordTask]:
        return db.list_keyword_tasks(status=status, limit=limit)

    @staticmethod
    def _infer_content_type(keyword: str) -> ContentType:
        if "第" in keyword and "章" in keyword:
            return ContentType.CHAPTER
        if "小说" in keyword:
            return ContentType.NOVEL
        if "故事" in keyword:
            return ContentType.STORY
        if any(x in keyword for x in ("推荐", "排行", "有哪些")):
            return ContentType.ARTICLE
        return ContentType.ARTICLE

    @staticmethod
    def _infer_keyword_type(keyword: str) -> str:
        if len(keyword) <= 4:
            return "head"
        if len(keyword) <= 8:
            return "mid"
        return "long_tail"
