"""要素融合器 FM-01"""

from __future__ import annotations

from typing import Any


def _merge_field(existing: dict | None, incoming: dict, prefer_higher_conf: bool = True) -> dict:
    if not existing or not existing.get("value"):
        return incoming
    if not incoming or not incoming.get("value"):
        return existing
    if prefer_higher_conf:
        if incoming.get("confidence", 0) >= existing.get("confidence", 0):
            sources = list(set((existing.get("sources") or []) + (incoming.get("sources") or [])))
            return {**incoming, "sources": sources}
    return existing


class FactorMerger:
    def merge(self, *layers: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for layer in layers:
            if not layer:
                continue
            for key, val in layer.items():
                if key not in result:
                    result[key] = val
                elif isinstance(val, dict) and isinstance(result[key], dict):
                    if "value" in val or "confidence" in val:
                        result[key] = _merge_field(result[key], val)
                    else:
                        result[key] = self._merge_nested(result[key], val)
                elif isinstance(val, list) and isinstance(result[key], list):
                    result[key] = self._merge_lists(result[key], val)
                else:
                    result[key] = val
        return result

    def _merge_nested(self, base: dict, incoming: dict) -> dict:
        out = dict(base)
        for k, v in incoming.items():
            if k not in out:
                out[k] = v
            elif isinstance(v, dict) and isinstance(out[k], dict) and "value" in v:
                out[k] = _merge_field(out[k], v)
            elif isinstance(v, list):
                out[k] = self._merge_lists(out.get(k, []), v)
            else:
                out[k] = v
        return out

    def _merge_lists(self, base: list, incoming: list) -> list:
        seen = set()
        merged = []
        for item in base + incoming:
            key = str(item)
            if key not in seen:
                seen.add(key)
                merged.append(item)
        return merged

    def confidence_score(self, profile_data: dict[str, Any]) -> float:
        scores = []

        def walk(obj):
            if isinstance(obj, dict):
                if "confidence" in obj and "value" in obj:
                    if obj.get("value"):
                        scores.append(float(obj.get("confidence", 0)))
                else:
                    for v in obj.values():
                        walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(profile_data)
        return round(sum(scores) / len(scores), 2) if scores else 0.3
