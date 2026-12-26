---
id: OH-318
title: checkall --quiet shows only the first 30 lines of a failing row, so pytest's
  failure names are never printed
status: blocked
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

1. [x] tests/rules/test_checkall.py runs checkall --quiet on a failing row of 40 progress lines ending in a pytest-style FAILED summary and asserts the summary is printed; against origin/master's tools/checkall.py it fails (held as a strict xfail while OH-149 claims that file), and against a copy with the tail fix it passes.
2. [ ] tools/checkall.py prints the last lines of a failing row, the xfail marker is removed, and the test passes -- needs tools/checkall.py, claimed by OH-149 (in-review).
3. [ ] python tools/checkall.py and bare pytest pass in this worktree with the fix in.

**Note 2026-12-20:** tests/rules/test_checkall.py holds the done-when as a strict xfail: on origin/master's checkall.py it fails with the row cut at '... 13 more line(s)' and no FAILED line; on a copy with the fix below it passes (--runxfail, 1 passed). Strict, so the fix landing turns it XPASS-red until the marker comes off. The fix, for whoever holds tools/checkall.py: replace the head loop with `if len(lines) > 30: print(f'    ... {len(lines) - 30} earlier line(s)')` followed by `for line in lines[-30:]: print('    ' + line)`. tools/checkall.py is still claimed by OH-149 (in-review since 2026-08-31); auto mode refuses a loan, so milestones 2 and 3 wait for the owner to close OH-149 or lend the file.

**Note 2026-12-27:** Still waiting, per MOI's blocked sweep: it waits on OH-149 to stop claiming tools/checkall.py, and nothing new has been written on the ticket since 2026-12-20. The sweep rechecks it on 2027-01-03; if that is not what blocks it, add a note saying what does.
