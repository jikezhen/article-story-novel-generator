"""章节架构师：StoryUniverse → ChapterBlueprint（副本+权谋+钩子承接+说话风格）"""

from __future__ import annotations

from content_tool.generator.environment_generator import EnvironmentGenerator
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.universe_models import ChapterBlueprint, SceneBlueprint, StoryUniverse

ROLE_DEFAULT_SPEECH = {
    "protagonist": "沉稳内敛，关键处一针见血",
    "antagonist": "语气凶狠，短句，爱用「哼」",
    "supporting": "关切中带试探",
    "hidden": "慢条斯理，常讲古训",
}

# 钩子事件 → 首场景匹配
HOOK_SCENE_MAP = {
    "孙执事": ("杂居区最后一排茅屋·门外", ["陈安", "孙执事", "赵魁", "钱不二"]),
    "登门": ("杂居区最后一排茅屋·门外", ["陈安", "孙执事", "赵魁"]),
    "后山": ("后山禁地入口", ["陈安", "赵魁", "林素衣"]),
    "切磋": ("剑坪石阶", ["陈安", "赵魁", "林素衣", "众弟子"]),
    "执法堂": ("执事堂后厨", ["陈安", "周衍", "孙执事"]),
    "密信": ("杂居区最后一排茅屋", ["陈安", "周衍", "钱不二"]),
    "古碑": ("后山禁地入口", ["陈安", "韩长老"]),
    "小比": ("剑坪石阶", ["陈安", "赵魁", "众弟子"]),
}


class BlueprintValidationError(Exception):
    pass


class Architect:
    def __init__(self):
        self.milestone_planner = MilestonePlanner()
        self.env_generator = EnvironmentGenerator()

    def build_chapter(self, universe: StoryUniverse, chapter_number: int = 1) -> ChapterBlueprint:
        if universe.setting_placeholder and not (universe.world_bible or {}).get("generated_environment"):
            self.env_generator.apply_to_universe(universe)

        pending_events = (universe.current_state or {}).get("pending_events", [])

        if chapter_number == 1:
            bp = self._chapter_one(universe)
        else:
            bp = self._chapter_n(universe, chapter_number)

        # 里程碑：写入 3 个具体动作
        ms_node = self.milestone_planner.target_for_chapter(universe, chapter_number)
        if not ms_node:
            ms_node = self.milestone_planner.nearest_unfinished(universe, chapter_number)
        if ms_node and ms_node.get("actions"):
            bp.milestone_target = MilestonePlanner.format_actions(ms_node)

        # 钩子承接：首场景强制安排
        if pending_events and chapter_number > 1:
            bp = self._inject_hook_scene(bp, pending_events[0], universe)

        # 环境片段
        wb = universe.world_bible or {}
        geo = wb.get("geography", [])
        if isinstance(geo, list) and geo:
            g = geo[(chapter_number - 1) % len(geo)]
            bp.environment_snippet = f"{g.get('name', '')}：{g.get('visual', '')}"
        elif wb.get("generated_environment"):
            bp.environment_snippet = wb["generated_environment"].get("snippet", "")

        # 说话风格注入 dialogue_notes
        bp.dialogue_notes = self._build_dialogue_notes(universe, bp)

        bp = self._ensure_subplots_and_intrigues(universe, bp)
        bp = self._validate(bp, pending_events)
        return bp

    def _inject_hook_scene(
        self, bp: ChapterBlueprint, event: str, universe: StoryUniverse
    ) -> ChapterBlueprint:
        location, chars = self._match_hook_scene(event)
        hook_scene = SceneBlueprint(
            number=1,
            location=location,
            characters_present=chars,
            purpose=f"承接上章钩子：{event}",
            conflict="上章悬念落地，各方试探升级",
            outcome="钩子事件在本章开篇直接展开，不可跳过",
            dialogue_notes=bp.dialogue_notes,
        )
        if bp.scenes:
            bp.scenes = [hook_scene] + bp.scenes
        else:
            bp.scenes = [hook_scene]
        return bp

    @staticmethod
    def _match_hook_scene(event: str) -> tuple[str, list[str]]:
        for key, (loc, chars) in HOOK_SCENE_MAP.items():
            if key in event:
                return loc, chars
        return "杂居区最后一排茅屋·门外", ["陈安", "赵魁", "钱不二"]

    def _build_dialogue_notes(self, universe: StoryUniverse, bp: ChapterBlueprint) -> str:
        names: set[str] = set()
        for scene in bp.scenes:
            names.update(scene.characters_present)
        if not names:
            names = {c.name for c in universe.characters[:5]}
        lines = []
        for c in universe.characters:
            if c.name in names:
                style = c.speech_style or ROLE_DEFAULT_SPEECH.get(c.role, "符合身份的自然口语")
                formatted = self._format_speech_rule(c.name, style)
                lines.append(formatted)
        return "\n".join(lines)

    @staticmethod
    def _format_speech_rule(name: str, style: str) -> str:
        extras = {
            "钱不二": "说话必带「师兄」自称，句尾加「啊/呀」，语气热络但虚伪",
            "赵魁": "每句话不超过7个字，爱用「哼」开头，语气短促凶狠",
            "周衍": "沉默寡言，开口只说关键信息，不超过10个字",
            "林素衣": "言简意赅，冷淡，偶尔一针见血",
            "孙执事": "官腔，笑里藏刀，爱用「本执事」",
        }
        if name in extras:
            return f"{name}：{extras[name]}"
        return f"{name}：{style}"

    def _ensure_subplots_and_intrigues(
        self, universe: StoryUniverse, bp: ChapterBlueprint
    ) -> ChapterBlueprint:
        ch = bp.chapter_number
        active_subs = [
            sp.id for sp in universe.sub_plots
            if sp.trigger_chapter <= ch <= sp.resolve_chapter
        ]
        if not active_subs:
            open_subs = [sp for sp in universe.sub_plots if ch <= sp.resolve_chapter] or list(universe.sub_plots)
            if open_subs:
                idx = (ch - 1) % len(open_subs)
                active_subs = [open_subs[idx].id]

        active_intr = [
            i.id for i in universe.intrigues
            if i.chapter_planted <= ch <= i.chapter_reveal
        ]
        if not active_intr:
            open_intr = [i for i in universe.intrigues if ch <= i.chapter_reveal] or list(universe.intrigues)
            if open_intr:
                active_intr = [open_intr[(ch - 1) % len(open_intr)].id]

        bp.active_sub_plots = active_subs[:3]
        bp.active_intrigues = active_intr[:3]
        return bp

    def _validate(self, bp: ChapterBlueprint, pending_events: list) -> ChapterBlueprint:
        errors: list[str] = []
        if not bp.active_sub_plots:
            errors.append("缺少 active_sub_plots：每章至少激活 1 条副本线")
        if not bp.active_intrigues:
            errors.append("缺少 active_intrigues：每章至少激活 1 条权谋线")
        if pending_events and bp.chapter_number > 1:
            if not bp.scenes or not bp.scenes[0].purpose.startswith("承接上章钩子"):
                errors.append("章节施工单无效：首场景未承接上章钩子事件，请重新规划。")
        bp.validation_errors = errors
        bp.is_valid = len(errors) == 0
        if not bp.is_valid:
            raise BlueprintValidationError("; ".join(errors))
        return bp

    def _chapter_n(self, universe: StoryUniverse, chapter_number: int) -> ChapterBlueprint:
        arc = "外门立足"
        for ms in universe.main_plotline.milestones:
            rng = ms.chapter_range.replace("章", "")
            if "-" in rng:
                a, b = rng.split("-")
                if int(a) <= chapter_number <= int(b):
                    arc = ms.title
                    break
        titles = {2: "后山风起", 3: "切磋之局", 4: "暗流涌动", 5: "小比开幕"}
        geo = self._pick_location(universe, chapter_number)

        return ChapterBlueprint(
            chapter_number=chapter_number,
            title=titles.get(chapter_number, f"{arc}·续"),
            main_plot_progress=f"「{arc}」第{chapter_number}章推进",
            active_sub_plots=[],
            active_intrigues=[],
            scenes=[
                SceneBlueprint(
                    number=1, location=geo,
                    characters_present=["陈安", "赵魁", "钱不二"],
                    purpose="主线推进+副本激活",
                    conflict="隐忍 vs 逼迫",
                    outcome="局势升级",
                ),
            ],
            chapter_hook=f"第{chapter_number + 1}章：{arc}局势升级",
        )

    def _pick_location(self, universe: StoryUniverse, chapter: int) -> str:
        geo = (universe.world_bible or {}).get("geography", [])
        if isinstance(geo, list) and geo:
            g = geo[(chapter - 1) % len(geo)]
            return g.get("name", "外门")
        return "外门"

    def _chapter_one(self, universe: StoryUniverse) -> ChapterBlueprint:
        geo_list = (universe.world_bible or {}).get("geography", [])
        loc_night = geo_list[3]["name"] if len(geo_list) > 3 else "杂居区最后一排茅屋"
        loc_arena = geo_list[0]["name"] if geo_list else "剑坪石阶"
        loc_canteen = geo_list[6]["name"] if len(geo_list) > 6 else "灵米仓背阴处"

        bp = ChapterBlueprint(
            chapter_number=1,
            title="青云初寒",
            main_plot_progress="穿越觉醒，确立苟道策略；暗中突破；被迫接受后山切磋",
            active_sub_plots=["sp_outer_tournament", "sp_rice_corruption", "sp_ancient_stele"],
            active_intrigues=["int_qian_frame", "int_sun_rice", "int_zhou_watch", "int_lin_test"],
            scenes=[
                SceneBlueprint(
                    number=1, location=f"{loc_night}·夜",
                    characters_present=["陈安"],
                    purpose="世界观落地+穿越觉醒+苟道决心",
                    conflict="穿越冲击 vs 残酷记忆",
                    outcome="确立「先苟」策略，发现《龟息养元诀》",
                ),
                SceneBlueprint(
                    number=2, location=loc_arena,
                    characters_present=["陈安", "赵魁", "钱不二", "林素衣", "众弟子"],
                    purpose="人物登场+权谋埋线",
                    conflict="赵魁当众羞辱 vs 陈安隐忍",
                    outcome="陈安表面认怂；林素衣起疑",
                ),
                SceneBlueprint(
                    number=3, location=loc_canteen,
                    characters_present=["陈安", "钱不二", "周衍", "众弟子"],
                    purpose="副本激活（灵米贪污）",
                    conflict="灵米减半引发怨气",
                    outcome="陈安拒绝钱不二带路",
                ),
            ],
            chapter_hook="后山切磋在即，古碑微震",
        )
        bp.dialogue_notes = self._build_dialogue_notes(universe, bp)
        return bp

    @staticmethod
    def _cname(universe: StoryUniverse, cid: str) -> str:
        for c in universe.characters:
            if c.id == cid:
                return c.name
        return cid
