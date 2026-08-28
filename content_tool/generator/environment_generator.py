"""EnvironmentGenerator：模板兜底时根据分类原创环境描写"""

from __future__ import annotations

import hashlib

from content_tool.generator.universe_models import StoryUniverse

# 按品类+关键词哈希轮换的环境要素池（非固定模板句）
ENV_POOLS: dict[str, dict[str, list[str]]] = {
    "xuanhuan": {
        "time": ["寅时三刻", "未时过半", "子夜将尽", "卯前一线天"],
        "place": ["执事堂侧廊", "灵米仓背阴处", "剑坪石阶下", "杂役井台边"],
        "sense": ["铁锈与药渣混杂", "灵石粉末的细尘", "湿冷石壁渗出的苔气"],
        "sky": ["云层压顶", "月华被峰影切割", "闷雷滚过禁地方向"],
    },
    "wuxia": {
        "time": ["五更鼓后", "日影偏西", "暮色四合"],
        "place": ["镖局马厩旁", "客栈二楼回廊", "城门外官道"],
        "sense": ["马粪与酒气", "刀油与皮革", "雨后的泥土腥"],
        "sky": ["北风骤紧", "鸦群掠过城垛"],
    },
    "default": {
        "time": ["清晨", "午后", "入夜"],
        "place": ["回廊", "侧室", "街口"],
        "sense": ["人声嘈杂", "光线变化"],
        "sky": ["天色转阴"],
    },
}


class EnvironmentGenerator:
    """根据当前分类与关键词从零生成环境，严禁复用模板原句。"""

    def generate(self, universe: StoryUniverse, chapter: int = 1) -> dict[str, str]:
        genre = universe.genre_id or "default"
        pool = ENV_POOLS.get(genre, ENV_POOLS["default"])
        seed = int(hashlib.md5(
            f"{universe.source_keyword}:{genre}:{chapter}".encode()
        ).hexdigest()[:8], 16)

        def pick(key: str) -> str:
            items = pool.get(key, ENV_POOLS["default"].get(key, ["未知"]))
            return items[seed % len(items)]

        seed //= len(pool.get("time", ["x"]))

        snippet = (
            f"{pick('time')}，{pick('place')}。"
            f"空气里是{pick('sense')}，天际{pick('sky')}。"
            f"这与{universe.story_center or '当下局势'}有关——环境在变，局也在变。"
        )
        return {
            "time_anchor": pick("time"),
            "location": pick("place"),
            "sensory": pick("sense"),
            "atmosphere": pick("sky"),
            "snippet": snippet,
            "source": "environment_generator",
        }

    def apply_to_universe(self, universe: StoryUniverse) -> None:
        env = self.generate(universe, chapter=1)
        wb = dict(universe.world_bible or {})
        wb["generated_environment"] = env
        wb["setting"] = env["snippet"]
        universe.world_bible = wb
