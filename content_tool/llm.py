"""LLM 客户端封装"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from openai import OpenAI

from content_tool.config import settings


class LLMClient:
    def __init__(self):
        settings.validate_api_key()
        if settings.openai_api_key:
            self.client = OpenAI(api_key=settings.openai_api_key)
            self.model = settings.openai_model
            self.provider = "openai"
        else:
            self.client = OpenAI(
                api_key=settings.deepseek_api_key,
                base_url="https://api.deepseek.com",
            )
            self.model = settings.deepseek_model
            self.provider = "deepseek"

    def chat_json(
        self,
        system: str,
        user: str,
        temperature: float = 0.7,
        max_tokens: int = 8000,
    ) -> tuple[dict[str, Any], int, int]:
        start = time.time()
        params: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if "gpt" in self.model.lower():
            params["response_format"] = {"type": "json_object"}

        response = self.client.chat.completions.create(**params)
        raw = response.choices[0].message.content or "{}"
        duration_ms = int((time.time() - start) * 1000)
        tokens = response.usage.total_tokens if response.usage else 0

        data = self._parse_json(raw)
        return data, tokens, duration_ms

    def chat_text(
        self,
        system: str,
        user: str,
        temperature: float = 0.8,
        max_tokens: int = 8000,
    ) -> tuple[str, int, int]:
        start = time.time()
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        duration_ms = int((time.time() - start) * 1000)
        tokens = response.usage.total_tokens if response.usage else 0
        return response.choices[0].message.content or "", tokens, duration_ms

    @staticmethod
    def _parse_json(content: str) -> dict[str, Any]:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {"raw": content}
