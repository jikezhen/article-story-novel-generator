"""通用章节写手：严格执行施工单（钩子承接+里程碑动作+地名+说话风格）"""

from __future__ import annotations

from content_tool.generator.chapter_context import ChapterWriterContext
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.state_updater import milestone_for
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.generator.writer_agent import build_system_prompt, format_dialogue
from content_tool.models import ContentProfile

CHAPTER_TITLES = {
    2: "后山风起", 3: "切磋之局", 4: "暗流涌动", 5: "小比开幕",
    6: "碑纹初现", 7: "暗线收网", 8: "剑坪夜话", 9: "执法堂至", 10: "小比初胜",
}


def _geo(universe: StoryUniverse, idx: int) -> tuple[str, str]:
    geo = (universe.world_bible or {}).get("geography", [])
    if isinstance(geo, list) and geo:
        g = geo[idx % len(geo)]
        return g.get("name", "外门"), g.get("visual", "")
    return "外门", ""


def _render_hook_scene(scene, universe: StoryUniverse, bp: ChapterBlueprint) -> str:
    loc = scene.location
    event = scene.purpose.replace("承接上章钩子：", "")
    chars = scene.characters_present
    lines = [f"## 一·{loc}\n", f"**{scene.purpose}**\n"]
    if "孙执事" in event or "登门" in event:
        lines.append(
            f"门被推开时，陈安没有起身。余光看清三双鞋——"
            f"赵魁、钱不二，以及那双绣着金线的官靴。\n\n"
            f"{format_dialogue('孙执事', '陈安，古碑的事，你最好有个说法', '')}\n\n"
            f"陈安背脊冰凉。{event}——这不是后山之约，是今夜这一关。\n"
        )
    elif "后山" in event or "切磋" in event:
        lines.append(
            f"后山的风比外门更冷。陈安提前到了约定之地，赵魁已等在那里——身边不止一个人。\n\n"
            f"{format_dialogue('赵魁', '来了？', '')}\n\n"
            f"林素衣立在远处崖边，剑未出鞘，目光却像已经把他看了个通透。\n"
        )
    else:
        lines.append(
            f"陈安在{loc}等候多时。{event}的余波仍未散尽，"
            f"在场者：{'、'.join(chars)}。\n\n"
            f"他必须在这一场景内给出回应，不能另起炉灶。\n"
        )
    return "".join(lines)


def _render_milestone_action(action: str, universe: StoryUniverse, bp: ChapterBlueprint, section: int) -> str:
    loc, visual = _geo(universe, bp.chapter_number + section)
    return (
        f"## 里程碑动作·{section + 1}\n\n"
        f"场景：{loc}。{visual}\n\n"
        f"**必须执行：** {action}\n\n"
        f"陈安按此动作推进——这不是可选情节，是本章硬性任务。"
        f"他想起终局目标：{universe.main_plotline.ending_direction[:30]}……"
        f"眼前这一步，躲不掉。\n"
    )


def _render_subplot(bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    subs = [sp for sp in universe.sub_plots if sp.id in (bp.active_sub_plots or [])]
    sp = subs[0] if subs else universe.sub_plots[0]
    loc, visual = _geo(universe, bp.chapter_number + 2)
    return (
        f"## 副本线·{sp.name}\n\n"
        f"地点：{loc}。{visual}\n\n"
        f"新秘密：{sp.summary}\n"
        f"关系变化：陈安与钱不二由表面热络转为互相提防。\n"
        f"{format_dialogue('钱不二', '师兄，这事儿你别管', '')}\n"
    )


def _render_intrigue(bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    intrs = [i for i in universe.intrigues if i.id in (bp.active_intrigues or [])]
    intr = intrs[0] if intrs else universe.intrigues[0]
    schemer = _cname(universe, intr.schemer_id)
    target = _cname(universe, intr.target_id)
    loc, visual = _geo(universe, bp.chapter_number + 3)
    return (
        f"## 权谋线·{schemer} vs {target}\n\n"
        f"地点：{loc}。{visual}\n\n"
        f"新冲突：{intr.method}\n"
        f"信息不对称：{intr.info_asymmetry}\n"
        f"{format_dialogue(schemer, '这一局，你逃不掉', '')}\n"
    )


def _render_world_rule(universe: StoryUniverse, idx: int) -> str:
    rules = (universe.world_bible or {}).get("world_rules", [])
    if rules:
        return f"\n> 世界规则：{rules[idx % len(rules)]}\n"
    return ""


def write_chapter(
    universe: StoryUniverse,
    bp: ChapterBlueprint,
    ctx: ChapterWriterContext | None = None,
    profile: ContentProfile | None = None,
) -> dict:
    ch = bp.chapter_number
    title = f"第{ch}章 {bp.title or CHAPTER_TITLES.get(ch, f'续·{ch}')}"
    system_prompt = build_system_prompt(universe, profile, bp)

    # 里程碑动作：优先施工单，否则从 MilestonePlanner 补全
    milestone_text = bp.milestone_target
    if not milestone_text:
        planner = MilestonePlanner()
        node = planner.target_for_chapter(universe, ch) or planner.nearest_unfinished(universe, ch)
        if node and node.get("actions"):
            milestone_text = MilestonePlanner.format_actions(node)
            bp.milestone_target = milestone_text

    sections = [f"<!-- Writer System Prompt -->\n{system_prompt}\n"]

    # 首场景：钩子承接或风格开场
    if bp.scenes and bp.scenes[0].purpose.startswith("承接上章钩子"):
        sections.append(_render_hook_scene(bp.scenes[0], universe, bp))
    else:
        pending = ctx.pending_hook_event if ctx else ""
        style = ctx.opening_style.style if ctx and ctx.opening_style else "action"
        loc, visual = _geo(universe, ch)
        sections.append(
            f"## 一·{loc}\n\n{visual}\n\n"
            f"（开场风格：{style}）\n"
            + (f"承接：{pending}\n" if pending else "")
        )

    # 里程碑 3 动作（硬性，Writer 无自由发挥空间）
    if milestone_text:
        for i, line in enumerate(milestone_text.split("\n")):
            if line.strip():
                action = line.lstrip("1234567890. ")
                sections.append(_render_milestone_action(action, universe, bp, i))

    sections.append(_render_subplot(bp, universe))
    sections.append(_render_intrigue(bp, universe))

    # 额外场景（施工单）
    for scene in bp.scenes[1:4]:
        sections.append(
            f"## {scene.location}\n\n"
            f"目的：{scene.purpose}\n"
            f"冲突：{scene.conflict}\n"
            f"结果：{scene.outcome}\n"
            + _render_world_rule(universe, scene.number)
        )

    sections.append(
        f"\n## 收束\n\n"
        f"陈安对照三要素自检：终局、恐惧、悬疑——本章至少推进了一项。"
        f"{milestone_for(ch)}。\n"
    )

    prefix = ""
    if ctx and ctx.chapter_guide:
        prefix = ctx.chapter_guide + "\n\n"

    content = prefix + f"# {title}\n\n" + "\n\n---\n\n".join(sections)

    return {
        "title": title,
        "meta_description": bp.main_plot_progress,
        "content": content,
        "golden_lines": [universe.main_plotline.ending_direction[:30]],
        "hook": bp.chapter_hook,
        "opening_style": ctx.opening_style.style if ctx and ctx.opening_style else "",
    }


def inject_event_density(body: str, bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    return body + "\n\n" + _render_subplot(bp, universe) + "\n\n" + _render_intrigue(bp, universe)


def _cname(universe: StoryUniverse, cid: str) -> str:
    for c in universe.characters:
        if c.id == cid:
            return c.name
    return cid
