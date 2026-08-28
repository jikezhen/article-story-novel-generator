"""故事/短篇 Agent"""

from __future__ import annotations

from content_tool.llm import LLMClient
from content_tool.models import ContentProfile


class StoryAgent:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    def generate(self, profile: ContentProfile) -> tuple[dict, int]:
        user = f"""根据内容画像写一篇完整短篇故事（3000-5000字）：

关键词：{profile.source_keyword}
画像：{profile.model_dump_json()}

执行扩展·延伸·放大指令：{profile.resonance.get('amplify_instructions', [])}

输出 JSON：
{{
  "title": "故事标题",
  "meta_description": "简介",
  "content": "正文Markdown",
  "golden_lines": ["金句1", "金句2"]
}}"""
        system = "你是擅长情绪共鸣的网文作家，写出让读者想分享的故事。"
        data, tokens, _ = self._client().chat_json(system, user, temperature=0.85)
        return data, tokens
