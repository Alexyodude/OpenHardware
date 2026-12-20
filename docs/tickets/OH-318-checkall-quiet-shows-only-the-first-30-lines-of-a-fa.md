---
id: OH-318
title: checkall --quiet shows only the first 30 lines of a failing row, so pytest's
  failure names are never printed
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/rules/test_checkall.py
---

tools/checkall.py prints lines[:30] of a failing row and then '... N more line(s)'. For the pytest row the first 30 lines are progress dots, so the FAILED summary at the end is never shown, and a caller that fingerprints the output (omc ralph verify, run on checkall --quiet) sees different signatures whenever the line count moves. Seen while fixing OH-263 and OH-264: both gate runs exited 1 and neither named a failing test.

The fix is in tools/checkall.py. That file is claimed by OH-149 (in-review), so this ticket states no touches yet: claiming it now would be a collision that fails tools/check_ticket_claims.py. Claim it when OH-149 is done.

Done when: a failing row's output ends with its last lines (for pytest, the short summary naming each failure), and a test shows it, red with the old behaviour.

**Note 2026-12-20:** OH-318 batch skipped it: tools/checkall.py is still claimed by OH-149 (in-review); a second claim fails check_ticket_claims. Take it once OH-149 is done.

## Milestones

1. [ ] tests/rules/test_checkall.py runs checkall --quiet on a failing row of 40 progress lines ending in a pytest-style FAILED summary and asserts the summary is printed; against origin/master's tools/checkall.py it fails (held as a strict xfail while OH-149 claims that file), and against a copy with the tail fix it passes.
2. [ ] tools/checkall.py prints the last lines of a failing row, the xfail marker is removed, and the test passes -- needs tools/checkall.py, claimed by OH-149 (in-review).
3. [ ] python tools/checkall.py and bare pytest pass in this worktree with the fix in.
