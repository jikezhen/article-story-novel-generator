"""离线模板写手：无 API Key 时根据内容画像生成章节"""

from __future__ import annotations

from content_tool.models import ContentProfile


def _val(field) -> str:
    if isinstance(field, dict):
        return str(field.get("value", ""))
    return str(field or "")


def _val_list(field) -> list:
    if isinstance(field, dict):
        v = field.get("value", [])
        return v if isinstance(v, list) else [v]
    return field if isinstance(field, list) else []


class TemplateNovelWriter:
    def generate_chapter(self, profile: ContentProfile, chapter_number: int = 1) -> dict:
        keyword = profile.source_keyword.replace(" ", "")
        protagonist = "陈安"
        antagonist = "赵魁"
        setting = _val(profile.world.get("setting", "武道世界"))
        premise = _val(profile.plot.get("premise", "")) or f"主角在{keyword}的世界里选择低调修炼"
        theme = _val(profile.resonance.get("theme", "以苟道智慧成圣"))

        if chapter_number == 1:
            title = f"第{chapter_number}章 武道世界，先苟三年"
            content = f"""# {title}

## 一、穿越

陈安睁开眼的时候，首先闻到的是霉味和汗味。

木床、草席、漏风的窗——这不是他熟悉的出租屋，而是一间狭窄的外门弟子杂居房。脑子里涌入的记忆告诉他：这具身体也叫陈安，青云宗外门杂役，武道境界停留在**淬体三重**已经两年，是公认的"废物"。

而原主昨夜修炼走火入魔，一命呜呼，给他腾了位置。

"武道世界……"陈安望着房梁，缓缓吐出四个字。

记忆里的世界残酷得直白：宗门垄断资源，世家把持功法，弱者如草芥。强者为尊不是口号，是每天都能看到血的规则。

他想起自己穿越前看过的无数小说，总结出一条铁律——

**出头椽子先烂。**

"既然来了，"陈安握紧拳头，骨节微响，"那就——苟。"

---

## 二、苟道宣言

清晨，外门演武场。

数百弟子练拳呼喝，声震山谷。陈安缩在角落，用最标准的姿势打了一套基础拳法，不快，不重，毫无存在感。

"哟，陈安还练呢？"一个戏谑的声音响起。

赵魁，外门一霸，淬体六重，身后跟着几个跟班，像巡视领地的狼。

"赵师兄。"陈安低头抱拳，声音谦卑。

赵魁一脚踢翻他脚边的木桩："淬体三重的废物，练一百年也是废物。下个月外门小比，别占名额丢人。"

周围哄笑。

陈安面色平静，眼底却无任何波澜。他早就从记忆里知道，赵魁这等人，在外门不算顶尖，专挑软柿子捏罢了。

**惹不起，躲得起。**

他拱手道："师兄教训的是。"

赵魁觉得无趣，哼了一声走了。没人看见陈安垂下的眼帘深处，一闪而过的精光。

---

## 三、暗中突破

夜里，陈安没有睡觉。

他盘膝坐在床上，按照记忆里一门名为《龟息养元诀》的残篇心法调息。这是原主偶然所得，因为进境太慢，原主嫌弃，他却在穿越后第一眼就认定——

**这玩意儿，专为苟道而生。**

呼吸绵长，气血内敛，修炼痕迹极淡，外人难察。

三个时辰后，体内一声轻鸣。

**淬体四重。**

陈安睁开眼，没有狂喜，只默默收功，把气息压回三重巅峰的假象。

"突破太快也惹眼。"他喃喃自语，"先稳几天。"

窗外月色如霜。远处主峰之上，有剑光掠空，那是内门天才修炼的异象。

陈安望着那道剑光，目光平静。

{theme}。

他不知道自己能走多远，但他知道一件事——在这{setting}里，**活得久，才配谈成圣。**

---

## 四、危机初现

第二天，陈安去膳堂领灵米，听见弟子们议论：

"听说了吗？外门小比提前了，输三场就逐出宗门！"

"赵魁肯定要拿陈安开刀……"

陈安端着碗，手指微微一顿。

世道不给人苟的机会。

他回房关门，在草纸上写下四个大字——

**不得已，再出手。**

纸上的墨迹未干，门外传来脚步声。

赵魁的声音隔着门板，带着冷笑："陈安，明日在下后山'切磋'，你敢来吗？"

陈安沉默三息，平静回答：

"敢。"

他抬手，将那张纸揉成一团，扔进灶火。

火苗蹿起，映亮他年轻却深沉的眼。

**{keyword}**——这不是他主动选择的路，而是这世界逼他走出来的路。

而他还不知道的是，青云宗后山禁地深处，一尊沉睡的古碑，因他今夜突破时溢出的一缕气息，微微震了一下。

（第一章完）
"""
        else:
            title = f"第{chapter_number}章 后山切磋"
            content = f"# {title}\n\n（续篇待生成，请先阅读第1章）\n\n{premise}"

        return {
            "title": title,
            "meta_description": f"《{keyword}》{title}：{premise[:80]}",
            "content": content,
            "hook": "古碑微震，暗示主角体质不凡",
            "golden_lines": [
                "出头椽子先烂。",
                "我不是不强，只是不想惹麻烦。",
                "武道一途，活着才是硬道理。",
            ],
        }
