"""Critic：八维评分 + 事件密度门禁 + 里程碑对齐"""

from __future__ import annotations

from content_tool.config import settings
from content_tool.generator.event_density import EventDensityCalculator
from content_tool.generator.milestone_planner import MilestonePlanner
from content_tool.generator.universe_models import ChapterBlueprint, StoryUniverse
from content_tool.llm import LLMClient

DIMENSIONS = [
    "hook_strength",
    "emotion_resonance",
    "event_density",       # 替代 pacing
    "character_depth",
    "shareability",
    "seo_naturalness",
    "originality",
    "milestone_alignment",  # 新增第八维
]


class CriticAgent:
    MAX_REWRITES = 2

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm
        self.density_calc = EventDensityCalculator()
        self.milestone_planner = MilestonePlanner()

    def _client(self) -> LLMClient:
        if not self.llm:
            self.llm = LLMClient()
        return self.llm

    def evaluate_offline(
        self,
        title: str,
        body: str,
        keyword: str,
        blueprint: ChapterBlueprint | None = None,
        universe: StoryUniverse | None = None,
    ) -> dict:
        """离线模式：规则评分 + 事件密度 + 里程碑对齐"""
        density = self.density_calc.calculate(
            body,
            blueprint_events=self._blueprint_events(blueprint),
        )
        milestone_ok = self._check_milestone(body, blueprint, universe)

        scores = {
            "hook_strength": 7.5 if "## 章末·下文钩子" in body else 6.0,
            "emotion_resonance": 7.0,
            "event_density": min(10.0, 5.0 + density["density_per_1000"]),
            "character_depth": 7.0,
            "shareability": 7.0,
            "seo_naturalness": 7.0,
            "originality": 7.5,
            "milestone_alignment": 8.0 if milestone_ok else 5.0,
        }
        total = round(sum(scores.values()) / len(scores), 2)
        passed = (
            total >= settings.critic_pass_score
            and density["passed"]
            and milestone_ok
        )
        return {
            "scores": scores,
            "total": total,
            "passed": passed,
            "event_density": density,
            "milestone_aligned": milestone_ok,
            "feedback": self._feedback(density, milestone_ok),
            "rewrite_needed": not passed,
        }

    def evaluate(
        self, title: str, body: str, keyword: str,
        blueprint: ChapterBlueprint | None = None,
        universe: StoryUniverse | None = None,
    ) -> tuple[dict[str, float], float, int]:
        offline = self.evaluate_offline(title, body, keyword, blueprint, universe)
        return offline["scores"], offline["total"], 0

    def evaluate_full(
        self,
        title: str,
        body: str,
        keyword: str,
        blueprint: ChapterBlueprint | None = None,
        universe: StoryUniverse | None = None,
        offline: bool = True,
    ) -> dict:
        if offline:
            return self.evaluate_offline(title, body, keyword, blueprint, universe)
        user = f"""评审以下内容（关键词：{keyword}）：

标题：{title}
正文（前3000字）：{body[:3000]}

按八维打分（每项 0-10）：
hook_strength, emotion_resonance, event_density, character_depth,
shareability, seo_naturalness, originality, milestone_alignment

输出 JSON：{{"scores": {{...}}, "feedback": "改进建议", "pass": true/false}}"""
        system = "你是严苛的内容评审，标准对标头部网文平台。event_density 替代 pacing。"
        data, tokens, _ = self._client().chat_json(system, user, temperature=0.3)
        scores = data.get("scores", {})
        for dim in DIMENSIONS:
            if dim not in scores:
                scores[dim] = 7.0
        density = self.density_calc.calculate(body)
        if not density["passed"]:
            scores["event_density"] = min(scores.get("event_density", 7), 5.0)
        total = round(sum(scores.values()) / len(scores), 2)
        return {
            "scores": scores,
            "total": total,
            "passed": total >= settings.critic_pass_score and density["passed"],
            "event_density": density,
            "feedback": data.get("feedback", ""),
            "rewrite_needed": not (total >= settings.critic_pass_score and density["passed"]),
            "tokens": tokens,
        }

    def passes(self, total: float) -> bool:
        return total >= settings.critic_pass_score

    def _check_milestone(
        self,
        body: str,
        blueprint: ChapterBlueprint | None,
        universe: StoryUniverse | None,
    ) -> bool:
        if not blueprint or not universe:
            return True
        node = self.milestone_planner.target_for_chapter(universe, blueprint.chapter_number)
        if not node:
            return True
        title = node["title"]
        keywords = {
            "首次出手": ("出手", "展露", "切磋", "险胜", "一拳", "剑"),
            "副本收束": ("收束", "了结", "真相", "结案", "结束"),
            "最大转折": ("转折", "身份", "曝光", "逆转", "原来"),
            "主动布局": ("布局", "落子", "算计", "主动", "设局"),
            "终局": ("终局", "成圣", "完结", "巅峰", "落幕"),
        }
        for kw in keywords.get(title, (title[:2],)):
            if kw in body or (blueprint.milestone_target and kw in blueprint.milestone_target):
                return True
        return blueprint.chapter_number not in [n["chapter"] for n in (universe.milestone_route or [])]

    def _blueprint_events(self, blueprint: ChapterBlueprint | None) -> list[str]:
        if not blueprint:
            return []
        events = [blueprint.main_plot_progress]
        events.extend(blueprint.active_sub_plots)
        events.extend(blueprint.active_intrigues)
        if blueprint.milestone_target:
            events.append(blueprint.milestone_target)
        return events

    def _feedback(self, density: dict, milestone_ok: bool) -> str:
        parts = []
        if not density["passed"]:
            parts.append(
                f"事件密度不足：{density['total_points']}/{density['required_points']}，"
                f"需每1000字≥3个有效新信息点"
            )
        if not milestone_ok:
            parts.append("里程碑对齐不足：须在接近里程碑节点时向目标事件靠拢")
        return "；".join(parts) if parts else "通过"
