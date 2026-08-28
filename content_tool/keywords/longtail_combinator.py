"""长尾组合器 KM-F"""

from __future__ import annotations

PREFIXES = ["最好看的", "推荐的", "热门的", "经典的", "免费的", "完结的", "好看的"]
SUFFIXES = [
    "推荐", "排行榜", "合集", "在线阅读", "全文", "免费阅读",
    "有哪些", "怎么写", "是什么意思", "第1章", "结局",
]
MODIFIERS = ["甜宠", "虐恋", "逆袭", "重生", "都市", "校园", "豪门", "短篇", "长篇"]


class LongtailCombinator:
    def expand(self, seed: str, max_count: int = 50) -> list[str]:
        results: list[str] = []
        seen = {seed}

        def add(kw: str):
            kw = kw.strip()
            if kw and kw not in seen and len(kw) <= 30:
                seen.add(kw)
                results.append(kw)

        add(seed)
        for p in PREFIXES:
            add(f"{p}{seed}")
        for s in SUFFIXES:
            add(f"{seed}{s}")
        for m in MODIFIERS:
            if m not in seed:
                add(f"{m}{seed}")
                add(f"{seed}{m}")
        for p in PREFIXES[:3]:
            for s in SUFFIXES[:4]:
                add(f"{p}{seed}{s}")

        return results[:max_count]
