"""Render reports as text, JSON or a self-contained HTML page."""
from __future__ import annotations
import html as html_mod
import json
from .checker import Report

def render_text(reports: list[Report]) -> str:
    lines = []
    for r in reports:
        lines.append(f"{r.path} — score {r.score}/100 ({r.errors} errors, {r.warnings} warnings)")
        for i in r.issues:
            lines.append(f"  L{i.line:<4} [{i.severity.upper():7}] {i.rule_id} (WCAG {i.wcag}) {i.message}")
        if not r.issues:
            lines.append("  No issues found.")
    total_e = sum(r.errors for r in reports)
    lines.append(f"TOTAL: {len(reports)} file(s), {total_e} error(s), "
                 f"{sum(r.warnings for r in reports)} warning(s)")
    return "\n".join(lines)

def render_json(reports: list[Report]) -> str:
    return json.dumps({"files": [r.to_dict() for r in reports],
                       "total_errors": sum(r.errors for r in reports),
                       "total_warnings": sum(r.warnings for r in reports)}, indent=2)

def render_html(reports: list[Report]) -> str:
    rows = []
    for r in reports:
        rows.append(f"<h2>{html_mod.escape(r.path)} — score {r.score}/100</h2>")
        if not r.issues:
            rows.append("<p>No issues found.</p>"); continue
        rows.append("<table><tr><th>Line</th><th>Severity</th><th>Rule</th><th>WCAG</th><th>Message</th></tr>")
        for i in r.issues:
            rows.append("<tr>" + "".join(f"<td>{html_mod.escape(str(v))}</td>" for v in
                        (i.line, i.severity, i.rule_id, i.wcag, i.message)) + "</tr>")
        rows.append("</table>")
    body = "\n".join(rows)
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>A11yLens report</title><style>body{font-family:system-ui;margin:2rem}"
            "table{border-collapse:collapse}td,th{border:1px solid #999;padding:.3rem .6rem}</style>"
            f"</head><body><h1>A11yLens report</h1>{body}</body></html>\n")
