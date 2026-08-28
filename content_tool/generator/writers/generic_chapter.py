"""通用章节写手（第2章起）：状态驱动 + 开场多样化"""

from __future__ import annotations

from content_tool.generator.chapter_context import ChapterWriterContext
from content_tool.generator.state_updater import milestone_for
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse

ARC_TITLES = [
    (1, 5, "外门立足"),
    (6, 20, "禁地之谜"),
    (21, 50, "青州风云"),
    (51, 100, "成圣之路"),
]

CHAPTER_TITLES = {
    2: "后山风起", 3: "切磋之局", 4: "暗流涌动", 5: "小比开幕",
    6: "碑纹初现", 7: "暗线收网", 8: "剑坪夜话", 9: "执法堂至", 10: "小比初胜",
}


def _arc_for(chapter: int) -> str:
    for start, end, name in ARC_TITLES:
        if start <= chapter <= end:
            return name
    return "未名之卷"


def _chapter_title(chapter: int, bp: ChapterBlueprint) -> str:
    if bp.title and bp.title != f"第{chapter}章":
        return bp.title
    return CHAPTER_TITLES.get(chapter, f"{_arc_for(chapter)}·其{chapter % 10 or 10}")


def _opening(style: str, ch: int, universe: StoryUniverse, pending: str, env: str = "") -> str:
    env_line = f"\n\n{env[:80]}" if env else ""
    openings = {
        "dialogue": (
            f"「陈师弟，你来得正好。」钱不二的热络声从膳堂门口传来。"
            f"陈安脚步顿了顿——第{ch}日，他学会在开口前先数对方袖里藏了几层意思。"
        ),
        "action": (
            f"陈安一把扣住飞来的木桩，掌心发麻，木屑扎进皮肉。"
            f"演武场哄笑未停，他已把力道卸七成，只留三成给围观的人看。"
        ),
        "env_shift": (
            f"执事堂方向的铜铃忽然连响三下，外门弟子纷纷停手。"
            f"陈安抬头，见天色在几息间暗了一截——有人在外门上空借势生变。"
        ),
        "object": (
            f"纸条上的墨迹未干，只有四个字：「别信周衍。」"
            f"陈安用指腹抹过纸角，辨出这不是钱不二的笔迹。"
        ),
        "inner": (
            f"陈安没说话，只在心里把今日要见的人排了序："
            f"先钱不二，后赵魁，再周衍——谁先开口，谁先露底。"
        ),
        "flashback": (
            f"走火入魔那夜的剧痛仍在经脉里留下幻痛。"
            f"陈安按了按丹田，把记忆按回去——过去不能改，下一拳往哪儿落还能选。"
        ),
        "letter": (
            f"门缝底下塞进来一封信，没有署名，只有一枚血色指印。"
            f"陈安没拆，先听门外还有没有第二道呼吸。"
        ),
        "arrival": (
            f"陈安踏进执事堂侧廊时，队列已排到门外。"
            f"有人窃窃私语，有人故意提高嗓门——到达本身就是一种表态。"
        ),
        "pain": (
            f"昨夜挨的那一记闷拳还在肋下作痛，陈安每吸一口气都像吞刀。"
            f"他仍按时出现在演武场——伤是给别人看的，也是给自己记的。"
        ),
        "dream": (
            f"陈安梦见古碑流血，醒来时掌心全是冷汗。"
            f"他明知梦不可信，却把梦里的细节一条条写进心里。"
        ),
        "announcement": (
            f"外门告示栏前围了里三层，新贴的红纸只有一句：小比提前，输三场逐出宗门。"
            f"陈安站在人群后，看每个人的脸色变。"
        ),
        "silence": (
            f"陈安没有动，也没有出声。"
            f"膳堂里碗碟碰撞，灵米稀薄的怨气比汤还浓——"
            f"有时最危险的不是喧哗，是突然安静下来的那一刻。"
        ),
    }
    base = openings.get(style, openings["action"]) + env_line
    if pending:
        base += f"\n\n上章未竟之事压在心头：{pending[:60]}。"
    return base


def _scene_block(ch: int, universe: StoryUniverse, section: int) -> str:
    arc = _arc_for(ch)
    plots = [sp.name for sp in universe.sub_plots if sp.trigger_chapter <= ch <= sp.resolve_chapter][:2]
    plot_ref = plots[section % len(plots)] if plots else arc
    scenes = [
        (
            f"## {['二', '三', '四', '五', '六'][section % 5]}·{plot_ref}\n\n"
            f"权谋在此章收紧。钱不二递话、周衍沉默、林素衣的剑光在远处一闪——"
            f"每个人都在{universe.story_center}的棋盘上落子。"
        ),
        (
            f"## {['二', '三', '四', '五', '六'][section % 5]}·演武与试探\n\n"
            f"赵魁的人堵住小路，借口是「请教拳法」。"
            f"陈安抱拳、侧身、让半步，把每一招都打得平庸无奇。"
        ),
        (
            f"## {['二', '三', '四', '五', '六'][section % 5]}·夜修与暗线\n\n"
            f"《龟息养元诀》运转时，丹田像一口慢慢渗水的井。"
            f"窗外后山偶有剑鸣，像古碑在梦里翻身。"
        ),
    ]
    return scenes[(ch + section) % len(scenes)]


def write_chapter(
    universe: StoryUniverse,
    bp: ChapterBlueprint,
    ctx: ChapterWriterContext | None = None,
) -> dict:
    ch = bp.chapter_number
    title_suffix = _chapter_title(ch, bp)
    title = f"第{ch}章 {title_suffix}"
    arc = _arc_for(ch)
    ms = ctx.milestone_required if ctx else milestone_for(ch)
    pending = ctx.pending_hook_event if ctx else ""
    style = ctx.opening_style.style if ctx and ctx.opening_style else "action"
    env = (ctx.environment_snippet if ctx else "") or bp.environment_snippet or ""
    prog = bp.main_plot_progress or f"推进「{arc}」主线，里程碑：{ms}"

    opening_para = _opening(style, ch, universe, pending, env)
    milestone_block = ""
    if bp.milestone_target:
        milestone_block = f"\n\n## 里程碑·{bp.milestone_target.split('：')[0]}\n\n{bp.milestone_target}\n"

    prefix = ""
    if ctx and ctx.chapter_guide:
        prefix += ctx.chapter_guide + "\n\n"
    if ctx and ctx.recap_context and ch > 3:
        prefix += ctx.recap_context[:800] + "\n\n---\n\n"

    content = f"""{prefix}# {title}

## 一

{opening_para}

本章须达成：{prog}。

「{universe.story_center}」——陈安在心里默念这六个字，不是口号，是筛子。

---

{_subplot_block(bp, universe)}

---

{_intrigue_block(bp, universe)}

---

{_scene_block(ch, universe, 0)}

---

{_scene_block(ch, universe, 1)}

---

{_scene_block(ch, universe, 2)}
{milestone_block}

---

## 收束·第{ch}日

陈安把线索归档：人、事、利、害、可杀、不可杀、可交、不可交。
这一章比上一章多推进了一步——{ms}。
"""
    return {
        "title": title,
        "meta_description": f"第{ch}章「{title_suffix}」：{prog}",
        "content": content,
        "golden_lines": [f"第{ch}章：{ms}"],
        "hook": bp.chapter_hook or f"第{ch+1}章将至",
        "opening_style": style,
    }


def _subplot_block(bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    subs = [sp for sp in universe.sub_plots if sp.id in (bp.active_sub_plots or [])]
    sp = subs[0] if subs else universe.sub_plots[0]
    return f"## 副本线·{sp.name}\n\n{sp.summary}\n"


def _intrigue_block(bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    intrs = [i for i in universe.intrigues if i.id in (bp.active_intrigues or [])]
    intr = intrs[0] if intrs else universe.intrigues[0]
    schemer = _cname(universe, intr.schemer_id)
    target = _cname(universe, intr.target_id)
    return f"## 权谋线·{schemer} vs {target}\n\n{intr.method}\n"


def inject_event_density(body: str, bp: ChapterBlueprint, universe: StoryUniverse) -> str:
    return body + "\n\n" + _subplot_block(bp, universe) + "\n\n" + _intrigue_block(bp, universe)


def _cname(universe: StoryUniverse, cid: str) -> str:
    for c in universe.characters:
        if c.id == cid:
            return c.name
    return cid
