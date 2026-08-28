"""章间钩子链规划：为每一章生成章末钩子和下章开篇承接"""

from __future__ import annotations

from content_tool.generator.hooks.models import HOOK_TYPES, ChapterHook
from content_tool.generator.universe_models import StoryUniverse

# 前 20 章精心设计的钩子链（玄幻长篇）
ARC_HOOKS: dict[int, dict] = {
    1: {
        "hook_type": "crisis",
        "ending_hook": (
            "陈安刚答完那声「敢」，门外又响起第二道脚步声——比赵魁更重、更稳。"
            "赵魁的声音忽然低了下去，带着一丝他从未听过的敬畏：「孙执事，您怎么亲自来了？」\n\n"
            "陈安背脊瞬间冰凉。孙执事亲自登门，绝不会是为了一介杂役——"
            "除非，有人把「古碑异动」的消息，捅到了上面。\n\n"
            "**门缝下，一道阴影缓缓渗入。陈安攥紧拳头，指甲掐进掌心：明日后山之约，怕是假；今夜这一关，才是真的。**"
        ),
        "next_opening": "门被推开时，陈安没有起身。他低着头，余光却看清了三双鞋——赵魁、钱不二，以及那双绣着金线的官靴。",
        "cliff_question": "孙执事深夜登门，究竟要陈安的命，还是要他身上的秘密？",
        "action_required": "孙执事当面逼问古碑异动，陈安须当场应对",
    },
    2: {
        "hook_type": "threat",
        "ending_hook": (
            "孙执事走后，陈安刚松一口气，窗外却传来林素衣清冷的声音：「你以为躲得掉？」\n\n"
            "他猛地抬头。白衣少女立在月下，剑未出鞘，目光却像已经把他看了个通透。"
            "「明日后山，」她淡淡道，「我会看着。你若死，我只当看一场笑话；你若活……」\n\n"
            "她顿了顿，转身没入夜色，只留下半句话，像刀锋横在陈安喉间——\n\n"
            "**「……我就得重新想，你到底是谁。」**"
        ),
        "next_opening": "后山的风比外门更冷。陈安提前半个时辰到了约定之地，却发现赵魁早已等在那里——身边不止一个人。",
        "cliff_question": "林素衣为何要在切磋前夜现身？她是护他，还是要亲手试他？",
        "action_required": "后山约战提前，赵魁带人围堵，林素衣旁观",
    },
    3: {
        "hook_type": "reversal",
        "ending_hook": (
            "赵魁一拳轰来，陈安侧身，故意慢了半拍，挨了一记闷拳，嘴角渗血——演给所有人看。\n\n"
            "就在众人哄笑时，他借倒地之势，看清了赵魁靴底沾着的一片暗红：不是泥，是血，新血。\n\n"
            "赵魁昨夜，去过禁地方向。\n\n"
            "陈安爬起来，擦去嘴角血迹，声音平静得可怕：「赵师兄，继续。」\n\n"
            "而此刻后山深处，古碑第二道碑纹彻底亮起。藏经阁里，韩长老放下扫帚，轻声道：**「开始了。」**"
        ),
        "next_opening": "那一拳之后，外门再无人敢当面喊陈安「废物」。可他知道，真正的杀机，从来不在拳脚上。",
        "cliff_question": "赵魁靴底的血从何而来？他与禁地古碑，究竟有何关联？",
        "action_required": "追查赵魁靴底血迹来源，古碑第二道碑纹亮起",
    },
    4: {
        "hook_type": "suspense",
        "ending_hook": (
            "切磋结束，陈安险胜。赵魁离去时，回头看了他一眼，那眼神里没有恨，只有一种古怪的……解脱？\n\n"
            "钱不二凑上来恭喜，手却悄悄往他袖里塞了一张纸条。陈安没当场打开。"
            "回房后展开，只有四个字，墨迹潦草：**「别信周衍。」**\n\n"
            "他正要烧掉纸条，门外响起周衍标志性的沉默——然后，是敲门声。\n\n"
            "**两下。很轻。像催命。**"
        ),
        "next_opening": "陈安把纸条揉进掌心，开门。周衍站在门外，目光落在他沾血的衣襟上，开口第一句却是：「赵魁昨夜去了禁地，你知道吗？」",
        "cliff_question": "钱不二与周衍，到底谁在说真话？",
        "action_required": "周衍登门对质，钱不二纸条真伪须当场验证",
    },
    5: {
        "hook_type": "revelation",
        "ending_hook": (
            "周衍留下一句「明日小比抽签，小心被动手脚」便消失在夜里。"
            "陈安独坐灯下，把近日所有线索在脑中串线——灵米、禁地、古碑、孙执事、林素衣……"
            "忽然，他想起原主记忆里一段被忽略的细节：十年前，青云宗曾死过一批外门弟子，死因，官方说是「试炼意外」。\n\n"
            "而那一批人，都曾「无意中」靠近过后山。\n\n"
            "门外风声骤紧。陈安抬头，看见门缝下多了一封信，信封上没有署名，只有一枚血色指印。\n\n"
            "**信上二字：逃命。**"
        ),
        "next_opening": "信纸薄得像一片刃。陈安没有逃——他把信烧了，把灰吞进肚里，像吞下一枚定心丸：敌人要他逃，说明他手里有他们怕的东西。",
        "cliff_question": "十年前外门惨案的真相，与古碑选中他，是同一条线吗？",
        "action_required": "血色指印密信「逃命」送达，陈安须决定留或走",
    },
}


def _arc_for_chapter(chapter: int, universe: StoryUniverse) -> str:
    for ms in universe.main_plotline.milestones:
        rng = ms.chapter_range.replace("章", "")
        if "-" in rng:
            a, b = rng.split("-")
            if int(a) <= chapter <= int(b):
                return ms.title
    return "青云风云"


def _generated_hook(chapter: int, universe: StoryUniverse) -> ChapterHook:
    arc = _arc_for_chapter(chapter, universe)
    hook_type = HOOK_TYPES[chapter % len(HOOK_TYPES)]
    nxt = chapter + 1

    endings = {
        "suspense": (
            f"第{chapter}章将尽，陈安忽然意识到——{arc}的棋局里，自己从来不是棋子，而是那个被多方争夺的「棋眼」。"
            f"而棋眼，从来活不过终局……除非，先掀了棋盘。\n\n"
            f"**远处传来一声钟鸣。外门小比，提前了。**"
        ),
        "crisis": (
            f"血煞盟的标记，第一次出现在陈安的枕下。不是威胁，是邀请。"
            f"邀请他做一个选择：站宗门，还是站暗处。\n\n"
            f"**他还没来得及选，门外已响起整齐的脚步声——执法堂来了。**"
        ),
        "reversal": (
            f"林素衣递来一枚玉佩，只说「拿着」。陈安接过，玉佩温热，内侧刻着两个字：剑峰。"
            f"内门身份，就这样被塞进一个外门「废物」手里。\n\n"
            f"**而下一秒，孙执事的声音在楼下响起：「搜！有人私通邪道！」**"
        ),
        "question": (
            f"韩长老终于开口，第一句话却是问：「你怕死吗？」陈安答：「怕。」老人笑了：「怕就好。不怕的人，死得最快。」"
            f"\n\n**临走前，韩长老留下半句未说完的话，像钩子钩住陈安的魂——**"
            f"\n\n**「古碑选你，不是因为你能成圣，而是因为……」**"
        ),
        "threat": (
            f"赵魁回来了。不是一个人——他带着血煞盟的人，堵住了后山小路。"
            f"陈安退无可退，却听见身后剑鸣：林素衣的剑，第一次为他出鞘。\n\n"
            f"**而天空骤然暗了下来。有人在外门上空，破境。**"
        ),
        "revelation": (
            f"禁地石碑上，浮现出陈安的名字。不是刻上去的，是碑文在流血，血凝成字。"
            f"全宗能看见，除了还在装傻的陈安本人。\n\n"
            f"**孙执事跪在主峰，声音发颤：「请老祖定夺——此子，留还是杀？」**"
        ),
    }

    ending = endings.get(hook_type, endings["suspense"])
    action_required = f"第{nxt}章须回应：{arc}中突发变局（具体动作，非心理感叹）"
    opening_styles = [
        f"铜铃未歇，陈安已被叫去执事堂——{arc}的下一幕，不给他准备时间。",
        f"后山小径的脚印比昨日多了一倍。陈安蹲下辨认，心里已有数：{arc}的局，又紧了。",
        f"「陈师弟。」钱不二笑吟吟拦路，袖中却藏着昨日那封信的同款墨迹。",
        f"林素衣的剑鞘轻响，陈安抬头，知道试探从今夜正式开始。",
        f"执法堂灯笼照进门缝，陈安把呼吸压到最浅，等第二声敲门。",
    ]
    opening = opening_styles[chapter % len(opening_styles)]
    question = f"第{nxt}章，{arc}中哪一方会先出手？"

    return ChapterHook(
        chapter_number=chapter,
        hook_type=hook_type,
        ending_hook=ending,
        next_opening=opening,
        cliff_question=question,
        action_required=action_required,
    )


class HookPlanner:
    """为全本每一章规划章末钩子与下章开篇承接"""

    def plan_chain(self, universe: StoryUniverse, total_chapters: int) -> list[ChapterHook]:
        hooks: list[ChapterHook] = []
        for ch in range(1, total_chapters + 1):
            if ch in ARC_HOOKS:
                h = ARC_HOOKS[ch]
                hooks.append(ChapterHook(
                    chapter_number=ch,
                    hook_type=h["hook_type"],
                    ending_hook=h["ending_hook"],
                    next_opening=h["next_opening"],
                    cliff_question=h["cliff_question"],
                    action_required=h.get("action_required", ""),
                ))
            elif ch == total_chapters:
                hooks.append(self._finale_hook(ch, universe))
            else:
                hooks.append(_generated_hook(ch, universe))
        return hooks

    def _finale_hook(self, chapter: int, universe: StoryUniverse) -> ChapterHook:
        return ChapterHook(
            chapter_number=chapter,
            hook_type="revelation",
            ending_hook=(
                "陈安站在青云宗之巅，回望来路——外门的屈辱、后山的血、古碑的光，都成了脚下尘埃。"
                "他没有成圣的狂喜，只有一句轻叹：**「原来苟到最后，不是躲，是等。」**\n\n"
                "古碑碑文彻底亮起，天地灵气倒灌而入。全宗仰望，不知这是终结，还是另一段传奇的开始。\n\n"
                "**（全书完）**"
            ),
            next_opening="",
            cliff_question="",
        )

    def get_hook(self, hooks: list[ChapterHook], chapter: int) -> ChapterHook | None:
        for h in hooks:
            if h.chapter_number == chapter:
                return h
        return None
