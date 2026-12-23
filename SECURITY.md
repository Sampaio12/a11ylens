# Security

A11yLens only reads local HTML files you point it at. It makes no network calls,
executes no page content (parsing is done with the stdlib `html.parser`, scripts are
never run), and writes output only to stdout or to a path given with `--output`.
Report suspected vulnerabilities privately to the repository owner instead of
opening a public issue.
