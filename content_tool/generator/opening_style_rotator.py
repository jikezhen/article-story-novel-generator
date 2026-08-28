"""OpeningStyleRotator：开篇风格强制轮换（12种，5章内不重复）"""

from __future__ import annotations

from dataclasses import dataclass

# 12 种开场风格
OPENING_STYLES = [
    "dialogue",       # 对话
    "action",         # 动作
    "env_shift",      # 环境突变
    "object",         # 物品特写
    "inner",          # 内心独白
    "flashback",      # 闪回
    "letter",         # 信件
    "arrival",        # 到达
    "pain",           # 伤痛
    "dream",          # 梦境
    "announcement",   # 公告
    "silence",        # 静默
]

STYLE_LABELS = {
    "dialogue": "对话开场",
    "action": "动作开场",
    "env_shift": "环境突变",
    "object": "物品特写",
    "inner": "内心独白",
    "flashback": "闪回",
    "letter": "信件",
    "arrival": "到达",
    "pain": "伤痛",
    "announcement": "公告",
    "silence": "静默",
    "dream": "梦境",
}


@dataclass
class OpeningStyleResult:
    style: str
    label: str
    forbidden_recent: list[str]
    instruction: str


class OpeningStyleRotator:
    WINDOW = 5  # 连续5章内不得重复

    def pick(self, chapter_number: int, recent_styles: list[str]) -> OpeningStyleResult:
        forbidden = recent_styles[-self.WINDOW + 1:] if recent_styles else []
        for offset in range(len(OPENING_STYLES)):
            style = OPENING_STYLES[(chapter_number + offset) % len(OPENING_STYLES)]
            if style not in forbidden:
                return OpeningStyleResult(
                    style=style,
                    label=STYLE_LABELS.get(style, style),
                    forbidden_recent=forbidden,
                    instruction=(
                        f"本章开场风格强制为「{STYLE_LABELS.get(style, style)}」。"
                        f"近{self.WINDOW}章已用风格禁止重复：{forbidden or '无'}。"
                    ),
                )
        # 兜底
        style = OPENING_STYLES[chapter_number % len(OPENING_STYLES)]
        return OpeningStyleResult(
            style=style,
            label=STYLE_LABELS.get(style, style),
            forbidden_recent=forbidden,
            instruction=f"本章开场风格：{STYLE_LABELS.get(style, style)}。",
        )
