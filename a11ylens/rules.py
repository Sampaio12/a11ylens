"""Rule registry: every rule has an id, WCAG reference, default severity and help text."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    id: str
    wcag: str
    severity: str  # error | warning | info
    title: str
    help: str

RULES: dict[str, Rule] = {r.id: r for r in [
    Rule("html-lang", "3.1.1", "error", "<html> must declare a lang attribute",
         "Add lang=\"en\" (or the page language) to the <html> element so screen readers use the right pronunciation."),
    Rule("document-title", "2.4.2", "error", "Page must have a non-empty <title>",
         "Give every page a unique, descriptive <title>."),
    Rule("meta-viewport", "1.4.4", "warning", "Page should declare a responsive viewport meta tag",
         "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">."),
    Rule("viewport-zoom", "1.4.4", "error", "Viewport must not disable user zoom",
         "Remove user-scalable=no and maximum-scale values below 2 from the viewport meta tag."),
    Rule("img-alt", "1.1.1", "error", "Every <img> must have an alt attribute",
         "Describe the image in alt, or use alt=\"\" for purely decorative images."),
    Rule("img-alt-filename", "1.1.1", "warning", "Alt text should not be a file name",
         "Alt text like 'photo123.jpg' does not describe the image; write what it shows."),
    Rule("img-alt-redundant", "1.1.1", "warning", "Alt text should not start with 'image of' / 'picture of'",
         "Screen readers already announce the element as an image; start with the description itself."),
    Rule("input-label", "1.3.1", "error", "Every form control must have an associated label",
         "Use <label for=\"id\">, wrap the control in a <label>, or add aria-label / aria-labelledby."),
    Rule("label-for-exists", "1.3.1", "error", "<label for> must reference an existing element id",
         "Fix the for attribute so it matches the id of the control it labels."),
    Rule("button-name", "4.1.2", "error", "Every <button> must have an accessible name",
         "Put visible text inside the button or add aria-label."),
    Rule("link-name", "2.4.4", "error", "Every link must have discernible text",
         "Give the link text, an aria-label, or an image with alt text inside it."),
    Rule("link-generic-text", "2.4.4", "warning", "Link text should describe its destination",
         "Avoid 'click here', 'here', 'read more' or 'more' as the only link text."),
    Rule("heading-order", "1.3.1", "warning", "Heading levels must not skip",
         "Do not jump from <h1> to <h3>; keep a sequential heading outline."),
    Rule("single-h1", "1.3.1", "warning", "Page should contain exactly one <h1>",
         "Use one <h1> for the page title and lower levels for sections."),
    Rule("duplicate-id", "4.1.1", "error", "Element ids must be unique",
         "Duplicate ids break label and ARIA references; rename one of them."),
    Rule("aria-valid-attr", "4.1.2", "error", "ARIA attributes must be real ARIA attributes",
         "Check the spelling of aria-* attributes against the ARIA specification."),
    Rule("aria-hidden-focusable", "4.1.2", "error", "aria-hidden elements must not contain focusable elements",
         "Remove aria-hidden=\"true\" from containers with links, buttons or form controls."),
    Rule("tabindex-positive", "2.4.3", "warning", "Avoid positive tabindex values",
         "Use tabindex=\"0\" or \"-1\" and let the DOM order define the tab order."),
    Rule("table-headers", "1.3.1", "warning", "Data tables should use <th> header cells",
         "Mark header cells with <th scope=\"col\"> / <th scope=\"row\">."),
    Rule("empty-heading", "2.4.6", "warning", "Headings must not be empty",
         "Remove empty headings or give them text."),
    Rule("empty-link-href", "2.4.4", "warning", "Links should have a non-empty href",
         "An <a> without href is not keyboard-focusable; add href or use a <button>."),
    Rule("target-blank-rel", "3.2.5", "warning", "target=\"_blank\" links should use rel=\"noopener\"",
         "Add rel=\"noopener\" so the new page cannot access window.opener."),
    Rule("autoplay-media", "1.4.2", "warning", "Media should not autoplay with sound",
         "Remove autoplay from <audio>/<video>, or keep autoplay only together with muted."),
    Rule("html-structure", "4.1.1", "error", "Document must start with <!DOCTYPE html> and contain <head> and <body>",
         "Use a complete, valid HTML document skeleton."),
]}

VALID_ARIA = {
    "aria-label","aria-labelledby","aria-describedby","aria-hidden","aria-expanded",
    "aria-controls","aria-current","aria-live","aria-pressed","aria-selected",
    "aria-checked","aria-disabled","aria-required","aria-invalid","aria-haspopup",
    "aria-modal","aria-roledescription","aria-valuemin","aria-valuemax","aria-valuenow",
    "aria-valuetext","aria-busy","aria-atomic","aria-relevant","aria-grabbed",
    "aria-dropeffect","aria-flowto","aria-owns","aria-activedescendant","aria-colcount",
    "aria-colindex","aria-colspan","aria-rowcount","aria-rowindex","aria-rowspan",
    "aria-sort","aria-level","aria-braillelabel","aria-brailleroledescription","aria-colindextext","aria-rowindextext","aria-multiline","aria-multiselectable","aria-orientation",
    "aria-placeholder","aria-readonly","aria-autocomplete","aria-keyshortcuts","aria-details",
    "aria-errormessage","aria-description",
}
GENERIC_LINK_TEXT = {"click here","here","read more","more","link","this","learn more","go","click"}
FILENAME_EXTS = (".jpg",".jpeg",".png",".gif",".svg",".webp",".bmp")
