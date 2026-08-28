"""StoryUniverse 上游构建校验"""

from __future__ import annotations

from content_tool.generator.universe_models import StoryUniverse


class UniverseValidationError(Exception):
    pass


def validate_universe(universe: StoryUniverse) -> None:
    wb = universe.world_bible or {}
    geography = wb.get("geography", [])
    if isinstance(geography, dict):
        geography = [{"name": k, "visual": v} for k, v in geography.items()]

    if len(geography) < 5:
        raise UniverseValidationError(
            "UniverseExpander 产出不合格：地名不足 5 个，请重新扩展后再进入 Architect 阶段。"
        )

    world_rules = wb.get("world_rules", [])
    concrete = [r for r in world_rules if isinstance(r, str) and len(r) > 15]
    if len(concrete) < 3:
        raise UniverseValidationError(
            "UniverseExpander 产出不合格：具象化 world_rules 不足 3 条。"
        )
