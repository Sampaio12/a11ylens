# Contributing

1. Fork, create a branch, keep the zero-dependency rule (stdlib only).
2. New rule? Add it to `a11ylens/rules.py`, implement it in `checker.py`, and add
   tests for the pass case, the fail case and an edge case.
3. Run `python3 -m unittest discover -s tests` — all tests must pass.
4. Open a Pull Request describing the WCAG criterion the change serves.
