# Changelog

## 1.0.0 — 2026-12-23
- Initial release: 24 WCAG-based rules, text/JSON/HTML reports, per-file score (0–100),
  `a11ylens.json` config (disable rules, override severities), `--min-score` CI gate,
  exit codes 0 (clean) / 1 (errors or below min score) / 2 (usage or config error).
- Zero runtime dependencies — Python 3.10+ standard library only.
