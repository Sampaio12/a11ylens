# A11yLens

**Static accessibility checker for HTML — 24 WCAG-based rules, zero dependencies, CI-ready.**

A11yLens scans `.html` files (single files or whole directory trees) and reports
accessibility problems that affect real users: images without alt text, form controls
without labels, links with no discernible text, skipped heading levels, duplicate ids,
invalid ARIA attributes, zoom-blocking viewports and more. Every issue cites the WCAG
criterion it maps to, gets a severity, and feeds a per-file score (0–100) you can gate
CI on. It parses with the Python standard library only — nothing to install beyond
Python itself, and page scripts are never executed.

![A11yLens scanning the bundled examples](assets/demo.png)

## Who is it for?

- **Frontend developers** who want a fast local/CI check before a full manual audit.
- **Agencies and freelancers** delivering static sites, landing pages and templates.
- **Teams** that need an accessibility gate in CI without adding a Node toolchain.

> A11yLens is a static checker: it catches structural problems automatically, but it
> does not replace testing with a screen reader or checking colour contrast in a
> rendered page.

## Install

```bash
pip install .        # from a clone of this repository
# or simply run it without installing:
python3 -m a11ylens scan path/to/site
```

Requires Python 3.10+. No runtime dependencies.

## Usage

```bash
a11ylens scan page.html              # one file
a11ylens scan ./site                 # whole tree (recursive, .html/.htm)
a11ylens scan ./site --format json --output report.json
a11ylens scan ./site --format html --output report.html
a11ylens scan ./site --min-score 80  # CI gate: fail below a score of 80
a11ylens rules                       # list all 24 rules with WCAG references
```

### Real output (bundled examples)

```text
examples/bad.html — score 2/100 (8 errors, 6 warnings)
  L2    [ERROR  ] html-lang (WCAG 3.1.1) <html> has no lang attribute
  L7    [ERROR  ] img-alt (WCAG 1.1.1) <img> has no alt attribute
  L9    [WARNING] link-generic-text (WCAG 2.4.4) Link text 'click here' does not describe the destination
  L12   [ERROR  ] input-label (WCAG 1.3.1) <input> has no associated label
  ...
examples/good.html — score 100/100 (0 errors, 0 warnings)
  No issues found.
```

Full captured output: [`docs/demo-output.txt`](docs/demo-output.txt).

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | No errors (and every file at/above `--min-score`, when set) |
| 1 | At least one error found, or a file below `--min-score` |
| 2 | Usage, missing-path or configuration error |

### Configuration — `a11ylens.json`

Place an `a11ylens.json` in the working directory (or pass `--config PATH`) to disable
rules or change severities. Unknown rule ids and invalid severities are rejected with
exit code 2 — a typo never silently disables a check.

```json
{"disable": ["meta-viewport"], "severity": {"single-h1": "info", "img-alt": "error"}}
```

See [`a11ylens.example.json`](a11ylens.example.json).

## Rules (24)

| Rule | WCAG | Default | Checks |
|------|------|---------|--------|
| html-lang | 3.1.1 | error | `<html lang>` present |
| document-title | 2.4.2 | error | non-empty `<title>` |
| meta-viewport | 1.4.4 | warning | viewport meta present |
| viewport-zoom | 1.4.4 | error | zoom not disabled/restricted |
| img-alt | 1.1.1 | error | every `<img>` has `alt` |
| img-alt-filename | 1.1.1 | warning | alt is not a file name |
| img-alt-redundant | 1.1.1 | warning | alt doesn't start with "image of" |
| input-label | 1.3.1 | error | form controls have a label |
| label-for-exists | 1.3.1 | error | `label for` target exists |
| button-name | 4.1.2 | error | buttons have an accessible name |
| link-name | 2.4.4 | error | links have discernible text |
| link-generic-text | 2.4.4 | warning | no "click here" link text |
| heading-order | 1.3.1 | warning | heading levels don't skip |
| single-h1 | 1.3.1 | warning | exactly one `<h1>` |
| empty-heading | 2.4.6 | warning | headings are not empty |
| duplicate-id | 4.1.1 | error | ids are unique |
| aria-valid-attr | 4.1.2 | error | `aria-*` attributes are real |
| aria-hidden-focusable | 4.1.2 | error | no focusables inside `aria-hidden` |
| tabindex-positive | 2.4.3 | warning | no positive `tabindex` |
| table-headers | 1.3.1 | warning | data tables use `<th>` |
| empty-link-href | 2.4.4 | warning | links have a non-empty `href` |
| target-blank-rel | 3.2.5 | warning | `target=_blank` uses `rel=noopener` |
| autoplay-media | 1.4.2 | warning | no unmuted autoplay media |
| html-structure | 4.1.1 | error | doctype + `<head>` + `<body>` present |

## Architecture

```text
a11ylens/
  rules.py    rule registry (id, WCAG, severity, help) + ARIA vocabulary
  checker.py  html.parser-based parser + all checks -> Report/Issue, score math
  config.py   a11ylens.json loading with strict validation
  report.py   text / JSON / self-contained HTML renderers (escaped)
  cli.py      scan + rules commands, exit codes 0/1/2
tests/        78 unittest cases (pass/fail/edge per rule, config, CLI end-to-end)
examples/     good.html (score 100) and bad.html (14 issues on purpose)
```

Scoring: `100 − 10×errors − 3×warnings − 1×infos`, floored at 0. Scans are
deterministic: the same input always yields the same report, sorted by line.

## Tests

```bash
python3 -m unittest discover -s tests   # 78 tests
```

Full test matrix: [`TESTES.md`](TESTES.md).

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). New rules need a WCAG reference and tests
for the pass case, the fail case and an edge case.

## License

MIT — © Marcelo Sampaio. See [`LICENSE`](LICENSE).
