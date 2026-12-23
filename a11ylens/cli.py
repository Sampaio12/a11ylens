"""CLI: a11ylens scan|rules|check ...  Exit codes: 0 clean, 1 errors found, 2 usage/config error."""
from __future__ import annotations
import argparse, sys
from pathlib import Path
from .checker import check_file, check_html, iter_html_files
from .config import load_config
from .report import render_html, render_json, render_text
from .rules import RULES
from . import __version__

def _scan(args) -> int:
    try:
        cfg = load_config(args.config)
        files = []
        for target in args.paths:
            files.extend(iter_html_files(target))
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    if not files:
        print("error: no .html/.htm files found", file=sys.stderr); return 2
    reports = []; failed = 0
    for f in files:
        try:
            reports.append(check_file(f, disabled=cfg["disabled"], severity_override=cfg["severity"]))
        except Exception as exc:  # one bad file must not abort the whole scan
            print(f"error: {f}: {exc}", file=sys.stderr); failed += 1
    if not reports:
        return 2
    out = {"text": render_text, "json": render_json, "html": render_html}[args.format](reports)
    try:
        _emit(out, args.output)
    except OSError as exc:
        print(f"error: cannot write output: {exc}", file=sys.stderr); return 2
    if failed:
        return 2
    if args.min_score is not None and any(r.score < args.min_score for r in reports):
        print(f"error: file(s) below --min-score {args.min_score}", file=sys.stderr); return 1
    return 1 if any(r.errors for r in reports) else 0

def _emit(out: str, output: str | None):
    if output: Path(output).write_text(out, encoding="utf-8")
    else: print(out)

def _rules(_args) -> int:
    for r in RULES.values():
        print(f"{r.id:24} WCAG {r.wcag:6} [{r.severity}] {r.title}")
    print(f"{len(RULES)} rules")
    return 0

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="a11ylens", description="Static accessibility checker for HTML — zero dependencies.")
    ap.add_argument("--version", action="version", version=f"a11ylens {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="scan HTML files or directories")
    s.add_argument("paths", nargs="+")
    s.add_argument("--format", choices=["text","json","html"], default="text")
    s.add_argument("--output")
    s.add_argument("--config")
    s.add_argument("--min-score", type=int, default=None, help="fail if any file scores below this (0-100)")
    s.set_defaults(fn=_scan)
    r = sub.add_parser("rules", help="list all rules"); r.set_defaults(fn=_rules)
    args = ap.parse_args(argv)
    if getattr(args, "min_score", None) is not None and not (0 <= args.min_score <= 100):
        print("error: --min-score must be between 0 and 100", file=sys.stderr); return 2
    return args.fn(args)

if __name__ == "__main__":
    raise SystemExit(main())
