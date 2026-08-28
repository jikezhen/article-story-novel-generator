"""MilestonePlanner：自动生成长篇里程碑路线图"""

from __future__ import annotations

from dataclasses import dataclass

from content_tool.generator.universe_models import StoryUniverse


@dataclass
class MilestoneNode:
    chapter: int
    title: str
    description: str
    tolerance: int = 2


DEFAULT_ROUTE_100 = [
    MilestoneNode(10, "首次出手", "主角首次被迫展露实力，小胜一局"),
    MilestoneNode(25, "副本收束", "第一条大副本线收束，引出更大危机"),
    MilestoneNode(50, "最大转折", "身份/立场/局势发生最大转折"),
    MilestoneNode(75, "主动布局", "主角从被动应对转为主动落子"),
    MilestoneNode(100, "终局", "主线终局收束"),
]


def _scale_route(total: int) -> list[MilestoneNode]:
    if total >= 100:
        return DEFAULT_ROUTE_100
    ratio = total / 100
    return [
        MilestoneNode(max(1, int(n.chapter * ratio)), n.title, n.description, n.tolerance)
        for n in DEFAULT_ROUTE_100
        if int(n.chapter * ratio) <= total
    ]


class MilestonePlanner:
    def plan(self, universe: StoryUniverse) -> list[dict]:
        total = universe.target_chapters or 100
        nodes = _scale_route(total)
        route = [
            {
                "chapter": n.chapter,
                "title": n.title,
                "description": n.description,
                "tolerance": n.tolerance,
            }
            for n in nodes
        ]
        universe.milestone_route = route
        return route

    def target_for_chapter(self, universe: StoryUniverse, chapter: int) -> dict | None:
        route = universe.milestone_route or []
        for node in route:
            ch = node["chapter"]
            tol = node.get("tolerance", 2)
            if abs(chapter - ch) <= tol:
                return node
        return None

    def is_near_milestone(self, universe: StoryUniverse, chapter: int) -> bool:
        return self.target_for_chapter(universe, chapter) is not None
