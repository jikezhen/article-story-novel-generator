"""章间钩子质量校验"""

from __future__ import annotations

import re

HOOK_ENDING_MARKER = "## 章末·下文钩子"
HOOK_OPENING_MARKER = "## 钩续·承上启下"

# 纯心理感叹式钩子（禁止）
WEAK_HOOK_PATTERNS = [
    r"他该怎么办",
    r"她该怎么办",
    r"该如何是好",
    r"明天.*见分晓$",
    r"一切尚未可知$",
]


def validate_chapter_hooks(chapters: list, hook_chain: list[dict]) -> dict:
    """校验每章是否有章末钩子、下章承接、具体动作钩子"""
    issues: list[str] = []
    passed = 0
    hook_map = {h["chapter_number"]: h for h in hook_chain}

    sorted_chs = sorted(chapters, key=lambda c: c.chapter_number or 0)
    for ch in sorted_chs:
        num = ch.chapter_number or 0
        body = ch.body or ""

        if HOOK_ENDING_MARKER not in body:
            issues.append(f"第{num}章缺少章末下文钩子")
            continue

        hook = hook_map.get(num)
        if hook:
            if hook.get("cliff_question") and hook["cliff_question"] not in body:
                issues.append(f"第{num}章未包含悬念问句")
                continue
            action = hook.get("action_required", "")
            ending = hook.get("ending_hook", "")
            if action and not _has_concrete_action(ending):
                issues.append(f"第{num}章钩子缺少具体动作或新信息揭示")
                continue
            if _is_weak_hook(ending):
                issues.append(f"第{num}章钩子过于心理感叹式，须含具体动作")
                continue

        if num > 1 and HOOK_OPENING_MARKER not in body:
            issues.append(f"第{num}章缺少承接上章钩子的开篇")
            continue

        passed += 1

    return {
        "passed": len(issues) == 0,
        "chapters_with_hooks": passed,
        "total_chapters": len(sorted_chs),
        "issues": issues[:20],
    }


def _has_concrete_action(text: str) -> bool:
    action_signals = ("推门", "脚步", "剑", "血", "信", "碑", "钟鸣", "执法", "跪", "亮", "出现", "传来", "塞", "烧", "逃命")
    return any(s in text for s in action_signals)


def _is_weak_hook(text: str) -> bool:
    for pat in WEAK_HOOK_PATTERNS:
        if re.search(pat, text):
            return True
    return False
