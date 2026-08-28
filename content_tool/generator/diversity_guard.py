"""DiversityGuard：Writer 生成前置防重复门禁"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from content_tool.models import Content

DEFAULT_BLACKLIST = [
    "寒夜", "霉味", "睁开眼", "风声", "回想此前种种",
    "醒来时", "第一件事是听", "青云宗外门的日子，像一条磨人的河",
    "陈安站在河心", "钓鱼要耐，收网要狠", "后山的风还在吹",
]

OPENING_STYLES = [
    "dialogue",      # 对话开场
    "action",        # 动作开场
    "artifact",      # 物证/书信
    "witness",       # 他人口吻/旁观
    "location_shift",  # 场景切换
    "time_skip",     # 时间跳跃
    "conflict_now",  # 冲突正在进行
    "letter",        # 密信/告示
    "memory_flash",  # 闪回（禁止醒来式）
    "weather_event", # 天象异变
    "market_noise",  # 市集/膳堂喧闹
    "night_patrol",  # 夜巡/值更
]

FORBIDDEN_OPENING_PATTERNS = [
    r"醒来时",
    r"睁开眼",
    r"第一件事是听",
    r"回想此前种种",
    r"回想昨夜",
    r"青云宗外门，第\d+日",
]


@dataclass
class DiversityGuardResult:
    blacklisted_phrases: list[str] = field(default_factory=list)
    forbidden_opening_patterns: list[str] = field(default_factory=list)
    required_opening_style: str = "action"
    used_opening_snippets: list[str] = field(default_factory=list)
    instruction: str = ""


def _first_paragraphs(body: str, count: int = 3) -> str:
    parts = re.split(r"\n\s*\n", body)
    return "\n\n".join(p.strip() for p in parts[:count] if p.strip())


def _last_paragraph(body: str) -> str:
    parts = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    for p in reversed(parts):
        if p.startswith("## 章末") or p.startswith("## 钩续"):
            continue
        return p[:200]
    return ""


def _extract_phrases(text: str, min_len: int = 4) -> list[str]:
    found: list[str] = []
    for phrase in DEFAULT_BLACKLIST:
        if phrase in text:
            found.append(phrase)
    # 重复出现的 6+ 字片段
    for m in re.finditer(r"[\u4e00-\u9fff]{6,12}", text):
        found.append(m.group())
    return found


class DiversityGuard:
    def scan(self, existing_chapters: list[Content], next_chapter: int) -> DiversityGuardResult:
        blacklist = set(DEFAULT_BLACKLIST)
        used_snippets: list[str] = []

        for ch in sorted(existing_chapters, key=lambda c: c.chapter_number or 0):
            body = ch.body or ""
            head = _first_paragraphs(body, 3)
            tail = _last_paragraph(body)
            used_snippets.append(head[:100])
            for phrase in _extract_phrases(head + tail):
                if phrase in DEFAULT_BLACKLIST or len(phrase) >= 8:
                    blacklist.add(phrase)

        style = OPENING_STYLES[(next_chapter - 1) % len(OPENING_STYLES)]
        instruction = (
            f"禁止重复以下词汇组合：{list(blacklist)[:12]}。"
            f"禁止使用与前章相同的开场白句式（如「醒来」「风声」「回想起昨夜」）。"
            f"本章开场风格强制为：{style}。"
            f"每章开场必须切换场景、时间线或视角人物。"
        )
        return DiversityGuardResult(
            blacklisted_phrases=sorted(blacklist)[:20],
            forbidden_opening_patterns=FORBIDDEN_OPENING_PATTERNS,
            required_opening_style=style,
            used_opening_snippets=used_snippets[-5:],
            instruction=instruction,
        )
