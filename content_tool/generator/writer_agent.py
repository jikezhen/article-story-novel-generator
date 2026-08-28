"""Writer Agent 系统提示词构建"""

from __future__ import annotations

from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.models import ContentProfile

ROLE_DEFAULT_SPEECH = {
    "protagonist": "沉稳内敛，少废话，关键处一针见血",
    "antagonist": "语气带威胁感，短句为主，咄咄逼人",
    "supporting": "关切中带试探，话里有话",
    "hidden": "慢条斯理，常讲古训，点到为止",
}

FORBIDDEN_DIALOGUE = ("你好", "多谢", "告辞", "在下", "久仰", "失礼")


def build_system_prompt(
    universe: StoryUniverse,
    profile: ContentProfile | None,
    blueprint: ChapterBlueprint,
) -> str:
    protagonist = next(
        (c for c in universe.characters if c.role == "protagonist"),
        universe.characters[0] if universe.characters else None,
    )
    ending = universe.main_plotline.ending_direction or "主线终局收束"
    fear = protagonist.fear if protagonist else "未知"
    pending = (universe.current_state or {}).get("pending_events", [])[:3]
    pending_str = "；".join(pending) if pending else "暂无"

    dialogue_block = blueprint.dialogue_notes or _build_dialogue_notes(universe, blueprint)

    return f"""【全书三要素·最高优先级·不可被覆盖】
全书终局目标：{ending}
主角当前的核心恐惧：{protagonist.name if protagonist else '主角'}怕{fear}
当前未解的3大悬疑：{pending_str}

硬约束：每生成一段正文前，必须对照三要素——
1) 这段内容是否在朝向终局推进？
2) 是否触及主角恐惧？
3) 是否与未解悬疑有关？

【对话风格·严格执行】
{dialogue_block}

严禁使用「{'」「'.join(FORBIDDEN_DIALOGUE)}」等通用礼貌用语。
所有对话必须严格模仿 dialogue_notes 中指定的说话风格。
"""


def _build_dialogue_notes(universe: StoryUniverse, blueprint: ChapterBlueprint) -> str:
    if blueprint.dialogue_notes:
        return blueprint.dialogue_notes
    names: set[str] = set()
    for scene in blueprint.scenes:
        names.update(scene.characters_present)
    lines = []
    for c in universe.characters:
        if c.name in names or not names:
            style = c.speech_style or ROLE_DEFAULT_SPEECH.get(c.role, "符合身份的自然口语")
            lines.append(f"{c.name}：{style}")
    return "\n".join(lines) if lines else "按角色身份区分语气"


def format_dialogue(name: str, line: str, speech_style: str) -> str:
    """按角色风格格式化单句对话"""
    if name == "钱不二":
        return f"「{line}，陈师弟啊。」钱不二笑眯眯道。"
    if name == "赵魁":
        return f"「哼，{line}。」赵魁冷笑。"
    if name == "周衍":
        return f"周衍只说了两个字：「{line}。」"
    if name == "林素衣":
        return f"林素衣淡淡道：「{line}。」"
    if name == "孙执事":
        return f"孙执事皮笑肉不笑：「{line}。」"
    return f"{name}道：「{line}。」"
