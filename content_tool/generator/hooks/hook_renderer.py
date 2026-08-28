"""章间钩子渲染：章末下钩 + 下章开篇承接"""

from __future__ import annotations

from content_tool.generator.hooks.models import ChapterHook


def render_hook_opening(hook: ChapterHook | None) -> str:
    """下章开篇：承接上章钩子"""
    if not hook or not hook.next_opening:
        return ""
    return f"""## 钩续·承上启下

{hook.next_opening}

---

"""


def render_hook_ending(hook: ChapterHook | None, is_finale: bool = False) -> str:
    """章末：悬念钩子（读者最后读到的内容）"""
    if not hook:
        return "\n\n---\n\n**（未完待续）**\n"
    parts = [
        "\n\n---\n\n",
        "## 章末·下文钩子\n\n",
        hook.ending_hook,
        "\n\n",
    ]
    if hook.cliff_question:
        parts.append(f"> **{hook.cliff_question}**\n\n")
    if is_finale:
        parts.append(f"（第{hook.chapter_number}章完·全书终）\n")
    else:
        parts.append(f"（第{hook.chapter_number}章完·待续）\n")
    return "".join(parts)


def strip_old_ending(content: str) -> str:
    """移除旧的平淡结尾标记，避免与钩子重复"""
    for marker in ("（第一章完）", "（第", "章完）", "## 本章叙事备忘", "## 章末\n\n章末。"):
        if marker in content:
            idx = content.find("## 本章叙事备忘")
            if idx > 0:
                content = content[:idx].rstrip()
            idx2 = content.rfind("（第")
            if idx2 > 0 and "章完" in content[idx2:idx2 + 20]:
                content = content[:idx2].rstrip()
            break
    # 去掉 generic 的平淡章末
    if "## 六·外门纪事" in content:
        # 保留纪事但去掉最后的平淡收尾
        pass
    return content.rstrip()
