"""章节架构师：StoryUniverse → ChapterBlueprint（强制绑定副本+权谋）"""

from __future__ import annotations

from content_tool.generator.environment_generator import EnvironmentGenerator
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.universe_models import ChapterBlueprint, SceneBlueprint, StoryUniverse


class BlueprintValidationError(Exception):
    pass


class Architect:
    def __init__(self):
        self.milestone_planner = MilestonePlanner()
        self.env_generator = EnvironmentGenerator()

    def build_chapter(self, universe: StoryUniverse, chapter_number: int = 1) -> ChapterBlueprint:
        if universe.setting_placeholder and not (universe.world_bible or {}).get("generated_environment"):
            self.env_generator.apply_to_universe(universe)

        env_snippet = ""
        wb = universe.world_bible or {}
        if wb.get("generated_environment"):
            env_snippet = wb["generated_environment"].get("snippet", "")
        elif chapter_number > 1:
            env_snippet = self.env_generator.generate(universe, chapter_number).get("snippet", "")

        milestone_node = self.milestone_planner.target_for_chapter(universe, chapter_number)
        milestone_target = ""
        if milestone_node:
            milestone_target = f"{milestone_node['title']}：{milestone_node['description']}"

        if chapter_number == 1:
            bp = self._chapter_one(universe)
        else:
            bp = self._chapter_n(universe, chapter_number)

        bp.environment_snippet = env_snippet
        bp.milestone_target = milestone_target
        bp = self._ensure_subplots_and_intrigues(universe, bp)
        bp = self._validate(bp)
        return bp

    def _ensure_subplots_and_intrigues(
        self, universe: StoryUniverse, bp: ChapterBlueprint
    ) -> ChapterBlueprint:
        ch = bp.chapter_number
        active_subs = [
            sp.id for sp in universe.sub_plots
            if sp.trigger_chapter <= ch <= sp.resolve_chapter
        ]
        if not active_subs:
            open_subs = [sp for sp in universe.sub_plots if ch <= sp.resolve_chapter]
            if not open_subs:
                open_subs = list(universe.sub_plots)
            if open_subs:
                idx = (ch - 1) % len(open_subs)
                active_subs = [open_subs[idx].id]

        active_intr = [
            i.id for i in universe.intrigues
            if i.chapter_planted <= ch <= i.chapter_reveal
        ]
        if not active_intr:
            open_intr = [i for i in universe.intrigues if ch <= i.chapter_reveal]
            if not open_intr:
                open_intr = list(universe.intrigues)
            if open_intr:
                active_intr = [open_intr[(ch - 1) % len(open_intr)].id]

        bp.active_sub_plots = active_subs[:3]
        bp.active_intrigues = active_intr[:3]
        return bp

    def _validate(self, bp: ChapterBlueprint) -> ChapterBlueprint:
        errors: list[str] = []
        if not bp.active_sub_plots:
            errors.append("缺少 active_sub_plots：每章至少激活 1 条副本线")
        if not bp.active_intrigues:
            errors.append("缺少 active_intrigues：每章至少激活 1 条权谋线")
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
        return ChapterBlueprint(
            chapter_number=chapter_number,
            title=titles.get(chapter_number, f"{arc}·续"),
            main_plot_progress=f"「{arc}」阶段第{chapter_number}章推进",
            active_sub_plots=[],
            active_intrigues=[],
            chapter_hook=f"第{chapter_number + 1}章：{arc}局势升级",
        )

    def _chapter_one(self, universe: StoryUniverse) -> ChapterBlueprint:
        return ChapterBlueprint(
            chapter_number=1,
            title="青云初寒",
            main_plot_progress="穿越觉醒，确立苟道策略；暗中突破；被迫接受后山切磋",
            active_sub_plots=["sp_outer_tournament", "sp_rice_corruption", "sp_ancient_stele", "sp_stele_fragment"],
            active_intrigues=["int_qian_frame", "int_sun_rice", "int_zhou_watch", "int_lin_test"],
            emotion_beats=[
                "陈安：警觉→压抑→冷静→决然",
                "林素衣：冷淡→疑惑",
                "赵魁：狂妄→隐隐不安",
            ],
            scenes=[
                SceneBlueprint(
                    number=1, location="外门杂居房·夜",
                    characters_present=["陈安"],
                    purpose="世界观落地+穿越觉醒+苟道决心",
                    conflict="穿越冲击 vs 残酷记忆",
                    outcome="确立「先苟」策略，发现《龟息养元诀》",
                ),
                SceneBlueprint(
                    number=2, location="外门演武场·晨",
                    characters_present=["陈安", "赵魁", "钱不二", "林素衣", "众弟子"],
                    purpose="人物登场+权谋埋线",
                    conflict="赵魁当众羞辱 vs 陈安隐忍",
                    outcome="陈安表面认怂；林素衣起疑",
                ),
            ],
            chapter_hook="后山切磋在即，古碑微震",
        )
