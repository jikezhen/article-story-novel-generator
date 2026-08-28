"""MilestonePlanner：里程碑路线图 + 3个具体可执行动作"""

from __future__ import annotations

from dataclasses import dataclass, field

from content_tool.generator.universe_models import StoryUniverse


@dataclass
class MilestoneNode:
    chapter: int
    title: str
    description: str
    actions: list[str] = field(default_factory=list)
    tolerance: int = 2


DEFAULT_ROUTE_100 = [
    MilestoneNode(
        10, "首次出手", "主角首次被迫展露实力，小胜一局",
        actions=[
            "陈安在演武场接赵魁一拳，故意慢了半拍，嘴角渗血——演给所有人看。",
            "陈安借倒地之势，看清赵魁靴底沾着的暗红色痕迹（非泥，是新血），暗示赵魁昨夜去过禁地方向。",
            "陈安爬起来，擦去血迹，平静说出「赵师兄，继续」，引起旁观者林素衣的注意。",
        ],
    ),
    MilestoneNode(
        25, "副本收束", "第一条大副本线收束，引出更大危机",
        actions=[
            "陈安在执事堂后厨撞见孙执事私藏灵米，被钱不二撞破，双方当场对峙。",
            "周衍出示执法堂令牌，逼孙执事交出账本，揭露灵米贪污与血煞盟外围的联系。",
            "孙执事撕破脸召唤暗桩，陈安被迫出手挡下一击，外门弟子第一次看见他「不像废物」的一面。",
        ],
    ),
    MilestoneNode(
        50, "最大转折", "身份/立场/局势发生最大转折",
        actions=[
            "古碑碑文浮现陈安名字，全宗可见，韩长老当众承认一直在观察他。",
            "林素衣递出内门剑峰玉佩，等于把陈安推入内门争夺漩涡中心。",
            "血煞盟使者夜访，开出「站队」条件，陈安必须在宗门与暗处之间做出第一次明确选择。",
        ],
    ),
    MilestoneNode(
        75, "主动布局", "主角从被动应对转为主动落子",
        actions=[
            "陈安故意放出假情报，引赵魁与钱不二互咬，自己坐收渔利。",
            "陈安主动约见周衍，用灵米案证据换取执法堂有限庇护，开始反向利用宗门规则。",
            "陈安在后山禁地入口设局，以古碑异动为饵，钓出孙执事背后的血煞盟联络人。",
        ],
    ),
    MilestoneNode(
        100, "终局", "主线终局收束",
        actions=[
            "陈安在青云峰顶面对古碑终问，以「苟道」作答，碑文彻底亮起。",
            "全宗围观灵气倒灌，陈安境界突破至圣人门槛，却第一时间敛息藏劲。",
            "陈安回望外门来路，对林素衣、周衍各说一句收束全书的判词，古碑归于沉寂。",
        ],
    ),
]


def _scale_route(total: int) -> list[MilestoneNode]:
    if total >= 100:
        return DEFAULT_ROUTE_100
    ratio = total / 100
    return [
        MilestoneNode(
            max(1, int(n.chapter * ratio)), n.title, n.description,
            actions=n.actions, tolerance=n.tolerance,
        )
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
                "actions": n.actions,
                "tolerance": n.tolerance,
                "completed": False,
            }
            for n in nodes
        ]
        universe.milestone_route = route
        return route

    def target_for_chapter(self, universe: StoryUniverse, chapter: int) -> dict | None:
        route = universe.milestone_route or []
        for node in route:
            if node.get("completed"):
                continue
            ch = node["chapter"]
            tol = node.get("tolerance", 2)
            if abs(chapter - ch) <= tol:
                return node
        return None

    def nearest_unfinished(self, universe: StoryUniverse, chapter: int) -> dict | None:
        """距离当前章最近的未完成里程碑"""
        route = sorted(
            [n for n in (universe.milestone_route or []) if not n.get("completed")],
            key=lambda n: abs(n["chapter"] - chapter),
        )
        if not route:
            return None
        node = route[0]
        if abs(node["chapter"] - chapter) <= node.get("tolerance", 2) + 5:
            return node
        return None

    def mark_completed(self, universe: StoryUniverse, chapter: int) -> None:
        route = universe.milestone_route or []
        for node in route:
            if node["chapter"] == chapter:
                node["completed"] = True
        universe.milestone_route = route

    def is_near_milestone(self, universe: StoryUniverse, chapter: int) -> bool:
        return self.target_for_chapter(universe, chapter) is not None

    @staticmethod
    def format_actions(node: dict) -> str:
        actions = node.get("actions", [])
        return "\n".join(f"{i + 1}. {a}" for i, a in enumerate(actions))
