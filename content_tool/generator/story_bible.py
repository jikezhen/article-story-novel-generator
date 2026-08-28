"""Story Bible / StoryUniverse 持久化"""

from __future__ import annotations

from content_tool.db import db
from content_tool.generator.agents.architect import Architect
from content_tool.generator.environment_generator import EnvironmentGenerator
from content_tool.generator.hooks.hook_planner import HookPlanner
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.universe_expander import UniverseExpander
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.models import ContentProfile
from content_tool.research.scope_resolver import GenerationScope
from content_tool.generator.work_planner import plan_from_profile


class StoryBibleService:
    def __init__(self):
        self.expander = UniverseExpander()
        self.architect = Architect()
        self.hook_planner = HookPlanner()
        self.milestone_planner = MilestonePlanner()
        self.env_generator = EnvironmentGenerator()

    def build_universe(self, profile: ContentProfile, force_refresh: bool = False) -> StoryUniverse:
        existing = db.get_universe(profile.id)
        if existing and existing.hook_chain and existing.milestone_route and not force_refresh:
            return existing

        if existing and not force_refresh:
            universe = existing
        elif existing:
            universe = existing
        else:
            universe = self.expander.expand(profile)

        setting_val = profile.world.get("setting", {})
        val = setting_val.get("value", "") if isinstance(setting_val, dict) else str(setting_val)
        if (
            profile.semantics.get("setting_placeholder")
            or "原创环境" in str(val)
            or str(val).startswith("[需")
        ):
            universe.setting_placeholder = True
            self.env_generator.apply_to_universe(universe)

        if profile.generation_plan:
            universe.generation_plan = profile.generation_plan
            universe.target_chapters = int(profile.generation_plan.get("total_chapters", 100))

        # MilestonePlanner 自动生成里程碑路线图
        self.milestone_planner.plan(universe)

        plan = plan_from_profile(profile)
        total = plan.total_chapters if plan.scope.value == "full_work" else 1
        if plan.scope.value == "single_chapter":
            total = max(total, plan.target_chapter or 1)

        hooks = self.hook_planner.plan_chain(universe, max(total, universe.target_chapters))
        universe.hook_chain = [h.model_dump() for h in hooks]
        universe.chapter_blueprints = []

        from content_tool.generator.state_updater import init_state
        if not universe.current_state:
            universe.current_state = init_state(universe).model_dump()

        db.save_universe(universe)
        return universe

    def get_chapter_blueprint(
        self, universe: StoryUniverse, chapter: int
    ) -> ChapterBlueprint:
        for bp in universe.chapter_blueprints:
            if bp.chapter_number == chapter:
                return bp
        bp = self.architect.build_chapter(universe, chapter)
        hook = self._get_hook(universe, chapter)
        prev_hook = self._get_hook(universe, chapter - 1) if chapter > 1 else None
        if hook:
            bp.chapter_hook = hook.ending_hook[:120] + "…" if len(hook.ending_hook) > 120 else hook.ending_hook
            bp.hook_type = hook.hook_type
            bp.cliff_question = hook.cliff_question
        if prev_hook:
            bp.opening_from_prev_hook = prev_hook.next_opening
        universe.chapter_blueprints.append(bp)
        db.save_universe(universe)
        return bp

    def _get_hook(self, universe: StoryUniverse, chapter: int):
        from content_tool.generator.hooks.models import ChapterHook
        for h in universe.hook_chain:
            if h.get("chapter_number") == chapter:
                return ChapterHook(**h)
        return None
