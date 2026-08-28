"""EventDensityCalculator：事件密度硬性门禁"""

from __future__ import annotations

import re

from content_tool.genres import count_words

# 有效新信息信号
SIGNAL_PATTERNS = {
    "new_character": r"(?:出现|来了|现身|登门|拦路)[^。]{0,20}(?:弟子|执事|长老|盟|少女|老人)",
    "new_scene": r"(?:执事堂|后山|剑坪|膳堂|私库|禁地|藏经阁|杂居房|演武场|崖边)",
    "relationship_change": r"(?:关系|信任|忌惮|合作|背叛|试探|提防|结盟|决裂)",
    "new_secret": r"(?:秘密|真相|线索|发现|察觉|原来|竟是|隐藏)",
    "new_conflict": r"(?:冲突|对峙|约战|围堵|执法|搜查|逼问|威胁)",
    "subplot_progress": r"(?:副本|贪污|古碑|小比|灵米|血煞)",
    "main_milestone": r"(?:里程碑|首次出手|收束|转折|布局|终局|突破)",
}

MIN_POINTS_PER_1000 = 3


class EventDensityCalculator:
    def calculate(self, body: str, blueprint_events: list[str] | None = None) -> dict:
        words = max(count_words(body), 1)
        found: dict[str, int] = {}
        for name, pattern in SIGNAL_PATTERNS.items():
            matches = set(re.findall(pattern, body))
            if matches:
                found[name] = min(len(matches), 3)

        # 施工单声明的事件 +1
        if blueprint_events:
            found["blueprint_events"] = min(len(blueprint_events), 3)

        total_points = sum(found.values())
        required = max(MIN_POINTS_PER_1000, int(words / 1000 * MIN_POINTS_PER_1000))
        passed = total_points >= required

        return {
            "passed": passed,
            "total_points": total_points,
            "required_points": required,
            "words": words,
            "density_per_1000": round(total_points / words * 1000, 2),
            "breakdown": found,
        }

    def expansion_hint(self, result: dict) -> str:
        missing = result["required_points"] - result["total_points"]
        hints = [
            "引入新场景或新角色登场",
            "揭示一条新秘密或关系变化",
            "推进至少一条副本/权谋线并产生冲突结果",
            "明确标注主线里程碑推进",
        ]
        return "；".join(hints[: max(missing, 1)])
