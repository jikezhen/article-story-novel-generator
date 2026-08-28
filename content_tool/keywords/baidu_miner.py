"""百度关键词扩展 KM-A（可对接外部工具）"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from content_tool.config import settings


class BaiduMiner:
    def expand(self, seed: str, limit: int = 30) -> list[dict]:
        tool_path = settings.baidu_keyword_tool_path
        if tool_path:
            script = Path(tool_path) / "baidu_keyword_tool.py"
            if script.exists():
                return self._call_external(script, seed, limit)

        return self._builtin_expand(seed, limit)

    def _call_external(self, script: Path, seed: str, limit: int) -> list[dict]:
        try:
            result = subprocess.run(
                [sys.executable, str(script), "--keyword", seed, "--limit", str(limit)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                return self._builtin_expand(seed, limit)
            import json
            data = json.loads(result.stdout)
            return data if isinstance(data, list) else []
        except Exception:
            return self._builtin_expand(seed, limit)

    def _builtin_expand(self, seed: str, limit: int) -> list[dict]:
        from content_tool.keywords.longtail_combinator import LongtailCombinator

        variants = LongtailCombinator().expand(seed, limit)
        return [
            {
                "keyword": kw,
                "monthly_volume": max(500, 5000 - i * 80),
                "competition": 0.3 + (i % 5) * 0.1,
            }
            for i, kw in enumerate(variants)
        ]
