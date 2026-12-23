"""HTML parsing and accessibility checks (stdlib html.parser only)."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from .rules import RULES, VALID_ARIA, GENERIC_LINK_TEXT, FILENAME_EXTS

@dataclass
class Issue:
    rule_id: str
    severity: str
    wcag: str
    message: str
    line: int
    element: str = ""
    def to_dict(self):
        return {"rule": self.rule_id, "severity": self.severity, "wcag": self.wcag,
                "message": self.message, "line": self.line, "element": self.element}

@dataclass
class Report:
    path: str
    issues: list[Issue] = field(default_factory=list)
    @property
    def errors(self): return sum(1 for i in self.issues if i.severity == "error")
    @property
    def warnings(self): return sum(1 for i in self.issues if i.severity == "warning")
    @property
    def infos(self): return sum(1 for i in self.issues if i.severity == "info")
    @property
    def score(self) -> int:
        return max(0, 100 - 10 * self.errors - 3 * self.warnings - 1 * self.infos)
    def to_dict(self):
        return {"path": self.path, "score": self.score, "errors": self.errors,
                "warnings": self.warnings, "infos": self.infos,
                "issues": [i.to_dict() for i in self.issues]}

VOID = {"img","input","br","hr","meta","link","source","area","base","col","embed","track","wbr"}
FOCUSABLE = {"a","button","input","select","textarea"}
LABEL_EXEMPT_TYPES = {"hidden","submit","button","reset","image"}

def _is_focusable(tag, attrs) -> bool:
    if tag == "input" and (attrs.get("type") or "text").lower() == "hidden":
        return False
    if tag in FOCUSABLE and (tag != "a" or "href" in attrs):
        return True
    if "tabindex" in attrs:
        try: return int(attrs["tabindex"]) >= 0
        except (TypeError, ValueError): return False
    if (attrs.get("contenteditable") or "").lower() in ("", "true") and "contenteditable" in attrs:
        return True
    return False

class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.ids: dict[str, list[int]] = {}
        self._hidden_flags: list[bool] = []
        self.labels_for: list[tuple[str, int]] = []
        self.controls: list[dict] = []
        self.headings: list[tuple[int, int, str]] = []  # level, line, text-buffer-key
        self._heading_stack: list[list] = []
        self._text_targets: list[list] = []  # [kind, line, attrs, text parts]
        self.imgs: list[tuple[dict, int]] = []
        self.links: list[dict] = []
        self.buttons: list[dict] = []
        self.tables: list[dict] = []
        self._table_stack: list[dict] = []
        self.html_attrs: dict | None = None
        self.html_line = 1
        self.has_title = False
        self._in_title = False
        self.title_text = ""
        self.has_head = False
        self.has_body = False
        self.viewport: tuple[str, int] | None = None
        self.aria_issues: list[tuple[str, int, str]] = []
        self.tabindex_issues: list[int] = []
        self.media_issues: list[int] = []
        self.aria_hidden_focusable: list[int] = []
        self.in_label = 0

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        line = self.getpos()[0]
        if tag == "html":
            self.html_attrs = attrs; self.html_line = line
        if tag == "head": self.has_head = True
        if tag == "body": self.has_body = True
        if tag == "title": self._in_title = True; self.has_title = True
        if tag == "meta" and (attrs.get("name") or "").lower() == "viewport":
            self.viewport = (attrs.get("content") or "", line)
        el_id = attrs.get("id")
        if el_id: self.ids.setdefault(el_id, []).append(line)
        for name in attrs:
            if name.startswith("aria-") and name not in VALID_ARIA:
                self.aria_issues.append((name, line, tag))
        if "tabindex" in attrs:
            try:
                if int(attrs["tabindex"]) > 0: self.tabindex_issues.append(line)
            except (TypeError, ValueError):
                pass  # browsers ignore non-integer tabindex; not flagged (re-audit F-15)
        is_hidden = (attrs.get("aria-hidden") or "").strip().lower() == "true"
        focusable = _is_focusable(tag, attrs)
        if focusable and (is_hidden or any(self._hidden_flags)):
            self.aria_hidden_focusable.append(line)
        if tag == "label":
            self.in_label += 1
            if attrs.get("for"): self.labels_for.append((attrs["for"], line))
        if tag == "img":
            self.imgs.append((attrs, line))
            alt = (attrs.get("alt") or "").strip()
            if alt:
                for _kind, _rec, parts in self._text_targets:
                    parts.append(" " + alt)
        if tag in ("input","select","textarea"):
            self.controls.append({"tag": tag, "attrs": attrs, "line": line, "wrapped": self.in_label > 0})
        if tag == "a":
            rec = {"attrs": attrs, "line": line, "text": "", "img_alt": ""}
            self.links.append(rec); self._text_targets.append(["a", rec, []])
        if tag == "button":
            rec = {"attrs": attrs, "line": line, "text": ""}
            self.buttons.append(rec); self._text_targets.append(["button", rec, []])
        if tag in ("h1","h2","h3","h4","h5","h6"):
            rec = {"level": int(tag[1]), "line": line, "text": "", "attrs": attrs}
            self.headings.append((rec["level"], rec["line"], rec))
            self._text_targets.append(["heading", rec, []])
        if tag == "table":
            rec = {"line": line, "has_th": False}
            self.tables.append(rec); self._table_stack.append(rec)
        if tag == "th" and self._table_stack: self._table_stack[-1]["has_th"] = True
        if tag in ("audio","video") and "autoplay" in attrs and "muted" not in attrs:
            self.media_issues.append(line)
        if tag not in VOID:
            self.stack.append(tag)
            self._hidden_flags.append((attrs.get("aria-hidden") or "").strip().lower() == "true")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID: self.handle_endtag(tag)

    def flush_open_text_targets(self):
        for _kind, rec, parts in self._text_targets:
            rec["text"] = " ".join("".join(parts).split())
        self._text_targets.clear()

    def handle_endtag(self, tag):
        if tag == "title": self._in_title = False
        if tag == "label" and self.in_label > 0: self.in_label -= 1
        # close text targets
        for i in range(len(self._text_targets) - 1, -1, -1):
            kind, rec, parts = self._text_targets[i]
            if (kind == "a" and tag == "a") or (kind == "button" and tag == "button") or (kind == "heading" and tag == f"h{rec['level']}"):
                rec["text"] = " ".join("".join(parts).split())
                del self._text_targets[i]; break
        if tag == "table" and self._table_stack: self._table_stack.pop()
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.stack.pop(); self._hidden_flags.pop()
            if self.stack:
                self.stack.pop(); self._hidden_flags.pop()

    def handle_data(self, data):
        if self._in_title: self.title_text += data
        for _, _, parts in self._text_targets: parts.append(data)
        # image alt inside a link contributes to the link name
        # (handled in check via imgs order approximation is unnecessary: alt captured below)

def check_html(source: str, path: str = "<string>", disabled: set[str] | None = None,
               severity_override: dict[str, str] | None = None) -> Report:
    disabled = disabled or set()
    severity_override = severity_override or {}
    unknown = (disabled | set(severity_override)) - set(RULES)
    if unknown:
        raise ValueError(f"unknown rule id(s): {', '.join(sorted(unknown))}")
    bad_sev = {k: v for k, v in severity_override.items() if v not in ("error", "warning", "info")}
    if bad_sev:
        raise ValueError(f"invalid severity value(s): {bad_sev} (use error|warning|info)")
    report = Report(path=path)
    def add(rule_id, message, line, element=""):
        if rule_id in disabled: return
        rule = RULES[rule_id]
        report.issues.append(Issue(rule_id, severity_override.get(rule_id, rule.severity),
                                   rule.wcag, message, line, element))
    if not source.strip():
        add("html-structure", "Document is empty", 1); return report
    p = _Parser()
    p.feed(source); p.close(); p.flush_open_text_targets()
    # link accessible name from nested img alt
    # (simple pass: an <a> with no text but document has img alt on same line range is approximated by parser order)
    _head = source
    while True:
        _stripped = re.sub(r"^\s*(<!--.*?-->\s*)?", "", _head, count=1, flags=re.S)
        if _stripped == _head: break
        _head = _stripped
    _has_doctype = bool(re.match(r"<!doctype\s+html", _head, re.I))
    if not _has_doctype or not p.has_head or not p.has_body:
        missing = []
        if not _has_doctype: missing.append("<!DOCTYPE html>")
        if not p.has_head: missing.append("<head>")
        if not p.has_body: missing.append("<body>")
        add("html-structure", f"Document is missing: {', '.join(missing)}", 1)
    if p.html_attrs is None:
        add("html-lang", "No <html> element found", 1)
    elif not (p.html_attrs.get("lang") or "").strip():
        add("html-lang", "<html> has no lang attribute", p.html_line, "<html>")
    if not p.has_title or not p.title_text.strip():
        add("document-title", "Missing or empty <title>", 1, "<title>")
    if p.viewport is None:
        add("meta-viewport", "No viewport meta tag found", 1, "<meta name=viewport>")
    else:
        content, line = p.viewport
        low = content.lower().replace(" ", "")
        if "user-scalable=no" in low or "user-scalable=0" in low:
            add("viewport-zoom", "Viewport disables zoom (user-scalable=no)", line, "<meta name=viewport>")
        m = re.search(r"maximum-scale=([^,\s]+)", low)
        if m:
            try:
                if float(m.group(1)) < 2:
                    add("viewport-zoom", f"Viewport maximum-scale={m.group(1)} restricts zoom below 2", line, "<meta name=viewport>")
            except ValueError:
                add("viewport-zoom", f"Viewport maximum-scale value '{m.group(1)}' is malformed", line, "<meta name=viewport>")
    for el_id, lines in p.ids.items():
        if len(lines) > 1: add("duplicate-id", f"id '{el_id}' is used {len(lines)} times", lines[1], f"#{el_id}")
    label_targets = {f for f, _ in p.labels_for}
    all_ids = set(p.ids)
    for target, line in p.labels_for:
        if target not in all_ids:
            add("label-for-exists", f"<label for=\"{target}\"> references a missing id", line, "<label>")
    for c in p.controls:
        attrs = c["attrs"]
        if c["tag"] == "input" and (attrs.get("type") or "text").lower() in LABEL_EXEMPT_TYPES: continue
        labelled = (attrs.get("id") and attrs["id"] in label_targets) or c["wrapped"] \
            or (attrs.get("aria-label") or "").strip() \
            or any(tok in all_ids for tok in (attrs.get("aria-labelledby") or "").split()) \
            or (attrs.get("title") or "").strip()
        if not labelled:
            add("input-label", f"<{c['tag']}> has no associated label", c["line"], f"<{c['tag']}>")
    for attrs, line in p.imgs:
        if "alt" not in attrs:
            add("img-alt", "<img> has no alt attribute", line, "<img>")
        else:
            alt = (attrs.get("alt") or "").strip()
            low = alt.lower()
            if low.endswith(FILENAME_EXTS):
                add("img-alt-filename", f"Alt text looks like a file name: '{alt}'", line, "<img>")
            if low.startswith(("image of", "picture of", "photo of", "imagem de", "foto de")):
                add("img-alt-redundant", f"Alt text starts redundantly: '{alt}'", line, "<img>")
    for link in p.links:
        attrs, line, text = link["attrs"], link["line"], link["text"]
        name = text or (attrs.get("aria-label") or "").strip() or (attrs.get("title") or "").strip() \
            or ("labelled" if any(tok in all_ids for tok in (attrs.get("aria-labelledby") or "").split()) else "")
        if not name:
            add("link-name", "Link has no discernible text", line, "<a>")
        elif name.lower().strip(" .!?,;:") in GENERIC_LINK_TEXT:
            add("link-generic-text", f"Link text '{name}' does not describe the destination", line, "<a>")
        if not (attrs.get("href") or "").strip():
            add("empty-link-href", "Link has an empty or missing href", line, "<a>")
        if (attrs.get("target") or "").lower() == "_blank" and "noopener" not in (attrs.get("rel") or "").lower().split():
            add("target-blank-rel", "target=\"_blank\" link without rel=\"noopener\"", line, "<a>")
    for b in p.buttons:
        name = b["text"] or (b["attrs"].get("aria-label") or "").strip() or (b["attrs"].get("title") or "").strip() \
            or ("labelled" if any(tok in all_ids for tok in (b["attrs"].get("aria-labelledby") or "").split()) else "")
        if not name: add("button-name", "Button has no accessible name", b["line"], "<button>")
    prev_level = 0; h1_count = 0
    for level, line, rec in p.headings:
        if level == 1: h1_count += 1
        if prev_level and level > prev_level + 1:
            add("heading-order", f"Heading jumps from h{prev_level} to h{level}", line, f"<h{level}>")
        if not rec["text"] and not (rec.get("attrs", {}).get("aria-label") or "").strip():
            add("empty-heading", f"<h{level}> is empty", line, f"<h{level}>")
        prev_level = level
    if p.headings and h1_count != 1:
        add("single-h1", f"Page has {h1_count} <h1> elements (expected 1)", p.headings[0][1], "<h1>")
    for name, line, tag in p.aria_issues:
        add("aria-valid-attr", f"Unknown ARIA attribute '{name}' on <{tag}>", line, f"<{tag}>")
    for line in p.aria_hidden_focusable:
        add("aria-hidden-focusable", "Focusable element inside an aria-hidden container", line)
    for line in p.tabindex_issues:
        add("tabindex-positive", "Positive tabindex disrupts the natural tab order", line)
    for t in p.tables:
        if not t["has_th"]: add("table-headers", "Table has no <th> header cells", t["line"], "<table>")
    for line in p.media_issues:
        add("autoplay-media", "Media autoplays without muted", line)
    report.issues.sort(key=lambda i: (i.line, i.rule_id))
    return report

def check_file(path: str | Path, **kwargs) -> Report:
    p = Path(path)
    return check_html(p.read_text(encoding="utf-8", errors="replace"), str(p), **kwargs)

def iter_html_files(target: str | Path) -> list[Path]:
    p = Path(target)
    if p.is_file():
        if p.suffix.lower() not in (".html", ".htm"):
            raise ValueError(f"not an HTML file (.html/.htm): {target}")
        return [p]
    if not p.exists(): raise FileNotFoundError(f"path not found: {target}")
    return sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in (".html", ".htm"))
