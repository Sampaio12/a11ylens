"""Load an optional a11ylens.json config: disabled rules and severity overrides."""
from __future__ import annotations
import json
from pathlib import Path
from .rules import RULES

SEVERITIES = {"error", "warning", "info"}

def load_config(path: str | Path | None) -> dict:
    if path is None:
        candidate = Path("a11ylens.json")
        if not candidate.exists():
            return {"disabled": set(), "severity": {}}
        path = candidate
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"config file not found: {path}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in config {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    disabled = data.get("disable", [])
    severity = data.get("severity", {})
    if not isinstance(disabled, list) or not all(isinstance(x, str) for x in disabled):
        raise ValueError("'disable' must be a list of rule ids")
    if not isinstance(severity, dict):
        raise ValueError("'severity' must be an object mapping rule id -> severity")
    unknown = (set(disabled) | set(severity)) - set(RULES)
    if unknown:
        raise ValueError(f"unknown rule id(s) in config: {', '.join(sorted(unknown))}")
    bad = {k: v for k, v in severity.items() if v not in SEVERITIES}
    if bad:
        raise ValueError(f"invalid severity value(s): {bad} (use error|warning|info)")
    return {"disabled": set(disabled), "severity": dict(severity)}
