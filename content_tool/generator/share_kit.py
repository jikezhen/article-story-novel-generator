"""分享素材生成 ShareKit"""

from __future__ import annotations

from content_tool.llm import LLMClient
from content_tool.models import ShareKit


class ShareKitGenerator:
    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    def generate(
        self, title: str, body: str, keyword: str, golden_lines: list[str] | None = None
    ) -> tuple[ShareKit, int]:
        user = f"""为以下内容生成分享素材：

标题：{title}
关键词：{keyword}
金句候选：{golden_lines or []}
正文摘要区：{body[:1500]}

输出 JSON：
{{
  "title": "分享标题",
  "summary": "100字摘要",
  "golden_lines": ["金句"],
  "share_hooks": ["朋友圈文案", "微博文案"],
  "social_captions": ["短视频文案"]
}}"""
        system = "你是 viral 内容运营专家，擅长制造分享冲动。"
        data, tokens, _ = self._client().chat_json(system, user, temperature=0.8)
        kit = ShareKit(
            title=data.get("title", title),
            summary=data.get("summary", ""),
            golden_lines=data.get("golden_lines", golden_lines or []),
            share_hooks=data.get("share_hooks", []),
            social_captions=data.get("social_captions", []),
        )
        return kit, tokens
