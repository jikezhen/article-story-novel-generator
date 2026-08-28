"""关键词五层拆解 KD-01~05"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class DecomposedKeyword:
    raw: str
    category: str = ""
    tropes: list[str] = field(default_factory=list)
    intent: str = "reading"
    emotions: list[str] = field(default_factory=list)
    content_form: str = "article"

    GENRE_MAP = {
        "小说": "novel",
        "故事": "story",
        "短篇": "story",
        "长篇": "novel",
        "文章": "article",
        "推荐": "article",
        "排行榜": "category_page",
        "合集": "category_page",
    }

    TROPE_PATTERNS = [
        "四爱", "重生", "穿越", "甜宠", "虐恋", "逆袭", "豪门", "校园",
        "都市", "玄幻", "仙侠", "悬疑", "复仇", "打脸", "先婚后爱",
        "姐弟恋", "霸总", "庶女", "战神", "赘婿",
        "武道", "修仙", "苟", "成圣", "修真",
    ]

    EMOTION_PATTERNS = [
        "甜", "虐", "爽", "治愈", "热血", "催泪", "搞笑", "悬疑",
    ]

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "tropes": self.tropes,
            "intent": self.intent,
            "emotions": self.emotions,
            "content_form": self.content_form,
        }


class KeywordDecomposer:
    """KD-01~05 五层拆解"""

    def decompose(self, keyword: str) -> DecomposedKeyword:
        kw = keyword.strip().replace(" ", "")
        result = DecomposedKeyword(raw=keyword)

        # KD-01 品类层
        for marker, form in DecomposedKeyword.GENRE_MAP.items():
            if marker in kw:
                result.content_form = form
                result.category = kw.replace(marker, "").strip() or marker
                break
        if not result.category:
            result.category = kw

        # KD-02 套路层（去空格后匹配）
        result.tropes = [t for t in DecomposedKeyword.TROPE_PATTERNS if t in kw]

        # KD-03 意图层
        if any(x in kw for x in ("怎么", "是什么", "推荐", "排行", "有哪些")):
            result.intent = "informational"
        elif any(x in kw for x in ("在线", "免费", "阅读", "全文")):
            result.intent = "reading"
        else:
            result.intent = "reading" if result.content_form in ("novel", "story", "chapter") else "informational"

        # 玄幻/武道等题材词默认按阅读型小说处理
        if result.content_form == "novel" and any(
            t in result.tropes for t in ("武道", "苟", "成圣", "修仙", "玄幻")
        ):
            result.intent = "reading"

        # KD-04 情绪层
        result.emotions = [e for e in DecomposedKeyword.EMOTION_PATTERNS if e in kw]
        if not result.emotions and result.tropes:
            result.emotions = ["爽", "甜"] if "甜宠" in result.tropes else ["共鸣"]

        # KD-05 内容形态
        if re.search(r"第\d+章", kw):
            result.content_form = "chapter"
        elif "小说" in kw and result.intent == "reading":
            result.content_form = "novel"
        elif any(t in kw for t in ("武道", "修仙", "玄幻", "苟", "成圣")):
            result.content_form = "novel"
            if not result.tropes:
                result.tropes = [t for t in ("武道", "苟", "成圣") if t in kw]
            if not result.emotions:
                result.emotions = ["爽", "热血"]

        return result
