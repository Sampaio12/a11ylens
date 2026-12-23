# Test matrix — A11yLens 1.0.0

Runner: `python3 -m unittest discover -s tests` (Python 3, stdlib only).
Result on 2026-12-23: **78/78 PASSOU** apos a rodada de auditoria independente (ver secao Auditoria).

| ID | Case | Expected | Obtained | Status |
|----|------|----------|----------|--------|
| T01 | examples/good.html | 0 issues, score 100 | 0 issues, score 100 | PASSOU |
| T02 | examples/bad.html | ≥14 issues incl. html-lang, img-alt, duplicate-id | 14 issues (8 errors, 6 warnings), score 2 | PASSOU |
| T03 | missing lang | html-lang error | flagged | PASSOU |
| T04 | empty title | document-title error | flagged | PASSOU |
| T05 | user-scalable=no | viewport-zoom error | flagged | PASSOU |
| T06 | maximum-scale=1 | viewport-zoom error | flagged | PASSOU |
| T07 | decorative img alt="" | no img-alt | clean | PASSOU |
| T08 | alt "image of a cat" | img-alt-redundant | flagged | PASSOU |
| T09 | label wrapping control | no input-label | clean | PASSOU |
| T10 | aria-label on input | no input-label | clean | PASSOU |
| T11 | submit input | exempt from input-label | clean | PASSOU |
| T12 | label for missing id | label-for-exists | flagged | PASSOU |
| T13 | h1 → h3 skip | heading-order | flagged | PASSOU |
| T14 | two h1 | single-h1 | flagged | PASSOU |
| T15 | empty heading | empty-heading | flagged | PASSOU |
| T16 | tabindex=3 | tabindex-positive | flagged | PASSOU |
| T17 | tabindex=0 | no tabindex-positive | clean | PASSOU |
| T18 | table without th | table-headers | flagged | PASSOU |
| T19 | autoplay unmuted video | autoplay-media | flagged | PASSOU |
| T20 | autoplay muted video | no autoplay-media | clean | PASSOU |
| T21 | focusable inside aria-hidden | aria-hidden-focusable | flagged | PASSOU |
| T22 | missing doctype | html-structure | flagged | PASSOU |
| T23 | empty document | html-structure, no crash | flagged | PASSOU |
| T24 | button with aria-label | no button-name | clean | PASSOU |
| T25 | repeated scan determinism | identical dicts | identical | PASSOU |
| T26 | score math (1 error) | score 90 | 90 | PASSOU |
| T27 | disabled rule | issue suppressed | suppressed | PASSOU |
| T28 | unknown rule in API | ValueError | ValueError | PASSOU |
| T29 | severity override | error→warning recount | recounted | PASSOU |
| T30 | config roundtrip | disable+severity loaded | loaded | PASSOU |
| T31 | config unknown rule | ValueError | ValueError | PASSOU |
| T32 | config malformed JSON | ValueError | ValueError | PASSOU |
| T33 | config missing file | FileNotFoundError | raised | PASSOU |
| T34 | JSON report | valid JSON with files[] | valid | PASSOU |
| T35 | HTML report | doctype + escaped content | ok | PASSOU |
| T36 | text report | TOTAL line present | present | PASSOU |
| T37 | iter_html_files on examples/ | 2 files | 2 | PASSOU |
| T38 | iter_html_files missing path | FileNotFoundError | raised | PASSOU |
| T39 | rule registry | 24 rules | 24 | PASSOU |
| T40 | CLI scan good | exit 0 | 0 | PASSOU |
| T41 | CLI scan bad | exit 1 | 1 | PASSOU |
| T42 | CLI scan --format json | exit 1 + valid JSON stdout | ok | PASSOU |
| T43 | CLI scan missing path | exit 2 | 2 | PASSOU |
| T44 | CLI rules | exit 0, lists img-alt | ok | PASSOU |
| T45 | CLI --min-score gate | bad→1, good→0 | ok | PASSOU |
| T46 | CLI no args | SystemExit (argparse) | raised | PASSOU |

Edge/invalid-input coverage: empty document (T23), unknown rules (T28/T31), malformed
config JSON (T32), missing files (T33/T38/T43), repeated scans (T25).

## Auditoria independente (2026-12-23) — v1 FALHOU, corrigida e retestada

Regression tests T47–T58 (`TestAuditRegressions`) cover each item below.

| # | Finding (severity) | Disposition |
|---|--------------------|-------------|
| A1 | `aria-hidden` depth counter never decremented → every focusable after the first `aria-hidden` container was falsely flagged (Média) | FIXED — hidden elements tracked on a stack, closed on their end tag |
| A2 | Link whose only content is an `<img alt>` was falsely flagged `link-name` (Média) | FIXED — nested img alt contributes to the link's accessible name |
| A3 | Unclosed `<a>`/`<button>`/heading at EOF silently passed name checks (Média) | FIXED — open text targets are flushed at end of parse |
| A4 | Non-numeric `tabindex` silently ignored (Média) | FIXED — invalid tabindex flagged under `tabindex-positive` |
| A5 | Focusable element itself carrying `aria-hidden="true"` not flagged (Média) | FIXED |
| A6 | `<label for="">` ignored (Baixa) | FIXED — empty `for` flagged by `label-for-exists` |
| A7 | Nested-table `<th>` propagation claim (Média) | NOT REPRODUCED — outer table without its own `<th>` is flagged exactly once; regression test T57 locks the behaviour |
| A8 | `user-scalable=yes` + `maximum-scale=1` viewport claim (Baixa) | `maximum-scale<2` IS flagged (regression T58); `user-scalable=yes` does not disable zoom and is correctly not flagged |
| A9 | Headings inside `<template>`/`<head>` not counted (Baixa) | Accepted limitation — template content is not rendered, so not counting it is the safer behaviour; documented here |

Re-audit reproductions of A1–A6 were re-executed after the fixes and confirmed resolved;
suite after round 1: 58/58 PASSOU.

## Auditoria independente — rodada 2 (2026-12-23) — REPROVADO de novo, corrigido

Regression tests T59–T78 (`TestAuditRound2`) cover this round. Final suite: **78/78 PASSOU**.

| # | Finding (severity) | Disposition |
|---|--------------------|-------------|
| B1 | Crash on malformed `maximum-scale=1.2.3` aborted the whole scan (Alta) | FIXED — malformed value flagged as `viewport-zoom`; per-file failures no longer abort the scan |
| B2 | Same-tag child closed the `aria-hidden` container early → FN (Alta) | FIXED — hidden state tracked per element on the parser stack, not by tag name |
| B3 | `aria-hidden` on void elements (`<img>`, `<br>`…) leaked to the rest of the page → FP (Alta) | FIXED — void elements are never pushed on the hidden stack |
| B4 | img `alt` name only applied to links, not buttons/headings (Média) | FIXED — alt contributes to every open text target |
| B5 | `aria-labelledby` ignored on link/button; accepted blindly on input (Média) | FIXED — validated against document ids on all three |
| B6 | ARIA 1.3 attributes (`aria-braillelabel` etc.) falsely flagged (Média) | FIXED — vocabulary extended |
| B7 | Focusable detection missed `tabindex>=0` / `contenteditable` inside `aria-hidden` (Média) | FIXED |
| B8 | CLI tracebacks for config-as-directory and unwritable `--output` (Média) | FIXED — clean error, exit 2 (verified live) |
| B9 | API `severity_override` accepted invalid values, corrupting the score (Média) | FIXED — ValueError, same validation as the config file |
| B10 | `target-blank-rel` case-sensitive + substring match (Baixa) | FIXED — case-insensitive, token-based |
| B11 | `aria-hidden="TRUE"` missed; `<input type=hidden>` counted focusable (Baixa) | FIXED |
| B12 | `duplicate-id` always reported line 1 (Baixa) | FIXED — reports the line of the 2nd occurrence |
| B13 | Comment before DOCTYPE falsely flagged (Baixa) | FIXED |
| B14 | Round-1 fix for empty `label for=""` reverted (Baixa) | REVERTED — empty `for` is not a broken reference (re-audit position) |
| B15 | Invalid `tabindex` reported under the wrong rule (Baixa) | REVERTED — browsers ignore it; not flagged |
| B16 | Direct non-HTML file scanned without warning (Baixa) | FIXED — rejected with exit 2 |
| B17 | Generic link text with trailing punctuation missed (Baixa) | FIXED — punctuation trimmed before comparison |
| B18 | Heading with `aria-label` falsely flagged empty (Baixa) | FIXED |
