"""小说章节 Agent"""

from __future__ import annotations

from content_tool.llm import LLMClient
from content_tool.models import ContentProfile


class NovelAgent:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    def generate_chapter(
        self, profile: ContentProfile, chapter_number: int = 1
    ) -> tuple[dict, int]:
        outlines = profile.plot.get("chapter_outlines", [])
        outline = next(
            (o for o in outlines if o.get("number") == chapter_number),
            {"title": f"第{chapter_number}章", "summary": profile.plot.get("premise", {})},
        )

        user = f"""根据内容画像写小说第 {chapter_number} 章（2500-3500字）：

关键词：{profile.source_keyword}
章节大纲：{outline}
人物：{profile.characters}
世界观：{profile.world}
情绪节拍：{profile.resonance.get('emotion_map', [])}
放大指令：{profile.resonance.get('amplify_instructions', [])}

输出 JSON：
{{
  "title": "章节标题",
  "meta_description": "章节简介",
  "content": "正文Markdown",
  "hook": "章末钩子",
  "golden_lines": ["金句"]
}}"""
        system = "你是网文大神，擅长爽点节奏和章末钩子。"
        data, tokens, _ = self._client().chat_json(system, user, temperature=0.85)
        return data, tokens
