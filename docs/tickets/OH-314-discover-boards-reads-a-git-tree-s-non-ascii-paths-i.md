---
id: OH-314
title: discover_boards reads a git tree's non-ASCII paths in the locale's code page,
  not UTF-8
status: open
priority: P3
created: '2026-12-03'
touches:
- tools/discover_boards.py
- tests/rules/test_discover_boards.py
---

Found under OH-230 (2026-12-03), in a full pytest run on Windows: tests/rules/test_discover_boards.py::test_a_tree_s_paths_are_read_as_the_vendor_wrote_them fails, asserting ('Adafruit Ä Feather.brd',) == the name as written. read_tree runs git with subprocess.run(..., capture_output=True, text=True), which decodes git's stdout in the locale's code page (cp949 on this machine), not UTF-8, so a non-ASCII board file name comes back mangled. Decode git's output as UTF-8 (encoding='utf-8'), which is what git writes with core.quotepath off.
