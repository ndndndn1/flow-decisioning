from __future__ import annotations

import uuid
from typing import Any

SCHEMA_VERSION = "1.0.0"


def op_score_rank(data):
    field = data.get("score_field", "score")
    ranked = sorted(data.get("items", []), key=lambda x: float(x.get(field, 0)), reverse=True)
    return {"items": [{**item, "rank": rank} for rank, item in enumerate(ranked, 1)]}
def op_match_recommend(data):
    target = set(data.get("target", []))
    rows = []
    for item in data.get("candidates", []):
        values = set(item.get("features", []))
        union = target | values
        rows.append({"id": item.get("id"), "similarity": len(target & values) / len(union) if union else 1.0})
    return {"matches": sorted(rows, key=lambda x: x["similarity"], reverse=True)}
def op_forecast_optimize(data):
    values, window = [float(x) for x in data.get("values", [])], max(1, int(data.get("window", 3)))
    forecast = sum(values[-window:]) / min(window, len(values)) if values else 0.0
    options = data.get("options", [])
    best = max(options, key=lambda x: float(x.get("objective", 0)), default=None)
    return {"forecast": forecast, "best_option": best}


OPERATIONS = {
    "score-rank": op_score_rank,
    "match-recommend": op_match_recommend,
    "forecast-optimize": op_forecast_optimize
}


def dispatch(envelope: dict[str, Any]) -> dict[str, Any]:
    module = envelope.get("module")
    if module not in OPERATIONS:
        raise ValueError(f"unknown module: {module}")
    run_id = str(envelope.get("run_id") or uuid.uuid4())
    output = OPERATIONS[module](envelope.get("input") or {})
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "module": module,
        "output": output,
        "lineage": {"run_id": run_id, "module": module},
    }
