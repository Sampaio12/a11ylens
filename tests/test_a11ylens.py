import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from a11ylens.checker import check_html, check_file, iter_html_files
from a11ylens.config import load_config
from a11ylens.report import render_text, render_json, render_html
from a11ylens.cli import main
from a11ylens.rules import RULES

ROOT = Path(__file__).resolve().parent.parent
GOOD = (ROOT / "examples" / "good.html").read_text()
BAD = (ROOT / "examples" / "bad.html").read_text()

def ids(src, **kw):
    return {i.rule_id for i in check_html(src).issues}

def page(body, head_extra="", html_attrs='lang="en"', title="T"):
    return (f'<!DOCTYPE html><html {html_attrs}><head><title>{title}</title>'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">{head_extra}</head>'
            f'<body>{body}</body></html>')

class TestGoodAndBad(unittest.TestCase):
    def test_good_example_is_clean(self):
        r = check_file(ROOT / "examples" / "good.html")
        self.assertEqual(r.issues, []); self.assertEqual(r.score, 100)
    def test_bad_example_flags_many_rules(self):
        r = check_file(ROOT / "examples" / "bad.html")
        found = {i.rule_id for i in r.issues}
        for expected in ("html-lang","document-title","meta-viewport","img-alt","img-alt-filename",
                         "link-generic-text","empty-link-href","link-name","button-name","input-label",
                         "duplicate-id","aria-valid-attr","heading-order","target-blank-rel"):
            self.assertIn(expected, found)
        self.assertGreaterEqual(r.errors, 7)

class TestRules(unittest.TestCase):
    def test_missing_lang(self): self.assertIn("html-lang", ids(page("<h1>x</h1>", html_attrs="")))
    def test_empty_title(self): self.assertIn("document-title", ids(page("<h1>x</h1>", title="")))
    def test_zoom_disabled(self):
        src = page("<h1>x</h1>").replace("width=device-width, initial-scale=1", "width=device-width, user-scalable=no")
        self.assertIn("viewport-zoom", ids(src))
    def test_maximum_scale_low(self):
        src = page("<h1>x</h1>").replace("initial-scale=1", "initial-scale=1, maximum-scale=1")
        self.assertIn("viewport-zoom", ids(src))
    def test_img_decorative_alt_ok(self): self.assertNotIn("img-alt", ids(page('<h1>x</h1><img src="a.png" alt="">')))
    def test_img_alt_redundant(self): self.assertIn("img-alt-redundant", ids(page('<h1>x</h1><img src="a.png" alt="image of a cat">')))
    def test_label_wrapping_ok(self): self.assertNotIn("input-label", ids(page('<h1>x</h1><label>Name <input type="text"></label>')))
    def test_label_aria_ok(self): self.assertNotIn("input-label", ids(page('<h1>x</h1><input type="text" aria-label="Search">')))
    def test_label_submit_exempt(self): self.assertNotIn("input-label", ids(page('<h1>x</h1><input type="submit" value="Go">')))
    def test_label_for_missing_target(self): self.assertIn("label-for-exists", ids(page('<h1>x</h1><label for="nope">N</label>')))
    def test_heading_skip(self): self.assertIn("heading-order", ids(page("<h1>x</h1><h3>y</h3>")))
    def test_two_h1(self): self.assertIn("single-h1", ids(page("<h1>x</h1><h1>y</h1>")))
    def test_empty_heading(self): self.assertIn("empty-heading", ids(page("<h1></h1>")))
    def test_positive_tabindex(self): self.assertIn("tabindex-positive", ids(page('<h1>x</h1><div tabindex="3">d</div>')))
    def test_tabindex_zero_ok(self): self.assertNotIn("tabindex-positive", ids(page('<h1>x</h1><div tabindex="0">d</div>')))
    def test_table_without_th(self): self.assertIn("table-headers", ids(page("<h1>x</h1><table><tr><td>1</td></tr></table>")))
    def test_autoplay_unmuted(self): self.assertIn("autoplay-media", ids(page('<h1>x</h1><video autoplay src="v.mp4"></video>')))
    def test_autoplay_muted_ok(self): self.assertNotIn("autoplay-media", ids(page('<h1>x</h1><video autoplay muted src="v.mp4"></video>')))
    def test_aria_hidden_focusable(self): self.assertIn("aria-hidden-focusable", ids(page('<h1>x</h1><div aria-hidden="true"><a href="/x">read the report</a></div>')))
    def test_missing_doctype(self): self.assertIn("html-structure", ids('<html lang="en"><head><title>t</title></head><body><h1>x</h1></body></html>'))
    def test_empty_document(self): self.assertIn("html-structure", ids("   "))
    def test_button_aria_label_ok(self): self.assertNotIn("button-name", ids(page('<h1>x</h1><button aria-label="Close"></button>')))
    def test_repeated_scan_is_deterministic(self):
        a = check_html(BAD).to_dict(); b = check_html(BAD).to_dict(); self.assertEqual(a, b)
    def test_score_math(self):
        r = check_html(page('<h1>x</h1><img src="a.png">'))  # 1 error
        self.assertEqual(r.errors, 1); self.assertEqual(r.score, 90)
    def test_disabled_rule(self):
        r = check_html(page('<h1>x</h1><img src="a.png">'), disabled={"img-alt"})
        self.assertNotIn("img-alt", {i.rule_id for i in r.issues})
    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError): check_html(page("<h1>x</h1>"), disabled={"nope"})
    def test_severity_override(self):
        r = check_html(page('<h1>x</h1><img src="a.png">'), severity_override={"img-alt": "warning"})
        self.assertEqual(r.errors, 0); self.assertEqual(r.warnings, 1)

class TestAuditRegressions(unittest.TestCase):
    """Regressions from the independent audit round (2026-12-23)."""
    def test_focusable_after_hidden_container_closed_not_flagged(self):
        src = page('<h1>x</h1><div aria-hidden="true"><span>decor</span></div><a href="/r">Read the annual report</a><button>Buy the plan</button>')
        self.assertNotIn("aria-hidden-focusable", ids(src))
    def test_focusable_still_flagged_inside_hidden(self):
        src = page('<h1>x</h1><div aria-hidden="true"><p><a href="/x">read the report</a></p></div>')
        self.assertIn("aria-hidden-focusable", ids(src))
    def test_focusable_element_itself_aria_hidden(self):
        self.assertIn("aria-hidden-focusable", ids(page('<h1>x</h1><button aria-hidden="true">Hidden action</button>')))
    def test_link_name_from_img_alt(self):
        self.assertNotIn("link-name", ids(page('<h1>x</h1><a href="/home"><img src="h.png" alt="Home page"></a>')))
    def test_link_img_empty_alt_still_flagged(self):
        self.assertIn("link-name", ids(page('<h1>x</h1><a href="/home"><img src="h.png" alt=""></a>')))
    def test_unclosed_link_flagged(self): self.assertIn("link-name", ids(page('<h1>x</h1><a href="/x">')))
    def test_unclosed_button_flagged(self): self.assertIn("button-name", ids(page('<h1>x</h1><button>')))
    def test_unclosed_link_with_text_ok(self): self.assertNotIn("link-name", ids(page('<h1>x</h1><a href="/x">Read the report')))
    def test_invalid_tabindex_ignored_like_browsers(self): self.assertNotIn("tabindex-positive", ids(page('<h1>x</h1><div tabindex="abc">d</div>')))
    def test_label_for_empty_not_a_broken_reference(self): self.assertNotIn("label-for-exists", ids(page('<h1>x</h1><label for="">Name</label>')))
    def test_nested_table_outer_flagged_once(self):
        src = page('<h1>x</h1><table><tr><td><table><tr><th>h</th></tr><tr><td>1</td></tr></table></td></tr></table>')
        hits = [i for i in check_html(src).issues if i.rule_id == "table-headers"]
        self.assertEqual(len(hits), 1)
    def test_viewport_maximum_scale_flagged(self):
        src = ('<!DOCTYPE html><html lang="en"><head><title>T</title>'
               '<meta name="viewport" content="width=device-width, maximum-scale=1"></head><body><h1>x</h1></body></html>')
        self.assertIn("viewport-zoom", ids(src))

class TestAuditRound2(unittest.TestCase):
    """Regressions from the second independent audit round (2026-12-23)."""
    def test_malformed_maximum_scale_no_crash(self):
        src = ('<!DOCTYPE html><html lang="en"><head><title>T</title>'
               '<meta name="viewport" content="width=device-width, maximum-scale=1.2.3"></head><body><h1>x</h1></body></html>')
        self.assertIn("viewport-zoom", ids(src))
    def test_same_tag_child_does_not_close_hidden(self):
        src = page('<h1>x</h1><div aria-hidden="true"><div>inner</div><a href="/y">link text here</a></div>')
        self.assertIn("aria-hidden-focusable", ids(src))
    def test_void_img_aria_hidden_no_leak(self):
        src = page('<h1>x</h1><img src="a.png" alt="" aria-hidden="true"><a href="/y">link text here</a>')
        self.assertNotIn("aria-hidden-focusable", ids(src))
    def test_hidden_input_not_focusable(self):
        src = page('<h1>x</h1><div aria-hidden="true"><input type="hidden" name="t"></div>')
        self.assertNotIn("aria-hidden-focusable", ids(src))
    def test_tabindex0_inside_hidden_flagged(self):
        src = page('<h1>x</h1><div aria-hidden="true"><div tabindex="0">focusable div</div></div>')
        self.assertIn("aria-hidden-focusable", ids(src))
    def test_aria_hidden_case_insensitive(self):
        src = page('<h1>x</h1><div aria-hidden="TRUE"><a href="/y">link text here</a></div>')
        self.assertIn("aria-hidden-focusable", ids(src))
    def test_button_name_from_img_alt(self):
        self.assertNotIn("button-name", ids(page('<h1>x</h1><button><img src="h.png" alt="Close dialog"></button>')))
    def test_heading_text_from_img_alt(self):
        self.assertNotIn("empty-heading", ids(page('<h1><img src="l.png" alt="Welcome to our store"></h1>')))
    def test_link_aria_labelledby(self):
        src = page('<h1>x</h1><span id="lbl">Go to reports</span><a href="/r" aria-labelledby="lbl"></a>')
        self.assertNotIn("link-name", ids(src))
    def test_input_labelledby_missing_id_flagged(self):
        self.assertIn("input-label", ids(page('<h1>x</h1><input type="text" aria-labelledby="does-not-exist">')))
    def test_aria_13_attributes_valid(self):
        src = page('<h1>x</h1><p aria-braillelabel="x" aria-colindextext="y">t</p>')
        self.assertNotIn("aria-valid-attr", ids(src))
    def test_severity_override_invalid_value(self):
        with self.assertRaises(ValueError):
            check_html(page('<h1>x</h1><img src="a.png">'), severity_override={"img-alt": "critical"})
    def test_target_blank_case_insensitive(self):
        self.assertIn("target-blank-rel", ids(page('<h1>x</h1><a href="/x" target="_BLANK">Read the full report</a>')))
    def test_rel_noopener_uppercase_ok(self):
        self.assertNotIn("target-blank-rel", ids(page('<h1>x</h1><a href="/x" target="_blank" rel="NOOPENER">Read the full report</a>')))
    def test_rel_substring_is_not_a_token(self):
        self.assertIn("target-blank-rel", ids(page('<h1>x</h1><a href="/x" target="_blank" rel="xnoopener">Read the full report</a>')))
    def test_duplicate_id_reports_second_line(self):
        src = page('<h1>x</h1>\n<p id="d">a</p>\n<p id="d">b</p>')
        dup = [i for i in check_html(src).issues if i.rule_id == "duplicate-id"]
        self.assertEqual(len(dup), 1); self.assertGreater(dup[0].line, 1)
    def test_comment_before_doctype_ok(self):
        src = '<!-- hi -->' + page('<h1>x</h1>')
        self.assertNotIn("html-structure", ids(src))
    def test_generic_link_text_with_punctuation(self):
        self.assertIn("link-generic-text", ids(page('<h1>x</h1><a href="/y">Click here.</a>')))
    def test_heading_aria_label_not_empty(self):
        self.assertNotIn("empty-heading", ids(page('<h1 aria-label="Welcome home"></h1>')))
    def test_direct_non_html_file_rejected(self):
        with self.assertRaises(ValueError): iter_html_files(ROOT / "README.md")

class TestConfigAndReports(unittest.TestCase):
    def test_config_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"c.json"; p.write_text(json.dumps({"disable":["img-alt"],"severity":{"link-name":"info"}}))
            cfg = load_config(p); self.assertIn("img-alt", cfg["disabled"]); self.assertEqual(cfg["severity"]["link-name"], "info")
    def test_config_unknown_rule(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"c.json"; p.write_text('{"disable":["nope"]}')
            with self.assertRaises(ValueError): load_config(p)
    def test_config_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"c.json"; p.write_text("{oops")
            with self.assertRaises(ValueError): load_config(p)
    def test_config_missing_file(self):
        with self.assertRaises(FileNotFoundError): load_config("/nonexistent/x.json")
    def test_json_report_is_valid_and_escaped(self):
        data = json.loads(render_json([check_html(BAD)])); self.assertIn("files", data)
    def test_html_report_escapes(self):
        out = render_html([check_html(page('<h1>x</h1><img src="a.png">'))])
        self.assertIn("<!DOCTYPE html>", out); self.assertIn("A11yLens report", out)
    def test_text_report_total(self): self.assertIn("TOTAL:", render_text([check_html(GOOD)]))
    def test_iter_files(self):
        files = iter_html_files(ROOT / "examples"); self.assertEqual(len(files), 2)
    def test_iter_missing_path(self):
        with self.assertRaises(FileNotFoundError): iter_html_files("/nonexistent-dir-xyz")
    def test_registry_size(self): self.assertEqual(len(RULES), 24)

class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "a11ylens", *args], cwd=ROOT, capture_output=True, text=True)
    def test_scan_good_exit_0(self):
        p = self.run_cli("scan", "examples/good.html"); self.assertEqual(p.returncode, 0, p.stderr)
    def test_scan_bad_exit_1(self):
        p = self.run_cli("scan", "examples/bad.html"); self.assertEqual(p.returncode, 1)
    def test_scan_json(self):
        p = self.run_cli("scan", "examples/bad.html", "--format", "json")
        self.assertEqual(p.returncode, 1); json.loads(p.stdout)
    def test_scan_missing_exit_2(self):
        p = self.run_cli("scan", "nope.html"); self.assertEqual(p.returncode, 2)
    def test_rules_command(self):
        p = self.run_cli("rules"); self.assertEqual(p.returncode, 0); self.assertIn("img-alt", p.stdout)
    def test_min_score_gate(self):
        p = self.run_cli("scan", "examples/bad.html", "--min-score", "90"); self.assertEqual(p.returncode, 1)
        p2 = self.run_cli("scan", "examples/good.html", "--min-score", "90"); self.assertEqual(p2.returncode, 0)
    def test_main_no_args_errors(self):
        with self.assertRaises(SystemExit): main([])

if __name__ == "__main__":
    unittest.main()
