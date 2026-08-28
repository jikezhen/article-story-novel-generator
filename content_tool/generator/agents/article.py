"""SEO 文章 Agent（复用文章生成智能体 Prompt）"""

from __future__ import annotations

from content_tool.llm import LLMClient
from content_tool.models import ContentProfile


SYSTEM_PROMPT = """你是一个专业的中文网文/SEO内容创作专家。
根据《内容画像》生成高质量、有共鸣、可分享的内容。
原则：用户价值第一、情绪共鸣、爽点放大、自然 SEO。"""


class ArticleAgent:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    def generate(self, profile: ContentProfile) -> tuple[dict, int]:
        semantics = profile.semantics
        article = profile.article
        target_len = article.get("target_length", {}).get("value", 2500)
        structure = article.get("structure", {}).get("value", [])

        user = f"""根据以下内容画像生成 SEO 文章：

关键词：{profile.source_keyword}
品类：{semantics.get('category', '')}
套路：{semantics.get('tropes', [])}
受众：{profile.audience}
情节梗概：{profile.plot.get('premise', {})}
共鸣主题：{profile.resonance.get('theme', {})}
目标字数：{target_len}
建议结构：{structure}

输出 JSON：
{{
  "title": "标题",
  "meta_description": "140-155字描述",
  "content": "Markdown正文",
  "author_bio": "作者简介",
  "internal_links": ["内链1"],
  "image_suggestions": [{{"alt":"", "position":""}}]
}}"""
        data, tokens, _ = self._client().chat_json(SYSTEM_PROMPT, user)
        return data, tokens
