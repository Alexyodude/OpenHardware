---
id: OH-396
title: The composer's font fetch ends in a traceback when the server closes the connection
  partway
status: in-progress
priority: P2
owner: oh-396-worktree
created: '2026-12-24'
---

Found under OH-393. That ticket's patch makes `main()` in `tools/compose_board_3d.py` catch `OSError` around `fetch_newstroke()`, which covers a server that cannot be reached and one that goes silent. A server that states a length and closes the connection before sending that much raises `http.client.IncompleteRead`, an `HTTPException` and not an `OSError`, so it still ends the run in a traceback with no board composed.

Seen on 2026-12-24 with `NEWSTROKE` pointed at a local plain-http server that stated 210057 bytes, sent 3 and closed: `IncompleteRead(3 bytes read, 210054 more expected)`, with OH-393's patch and without it.

The fix is to catch `http.client.HTTPException` there as well. Done when `test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run` in `tests/rules/test_compose_board_3d.py` has a case whose `read()` raises `IncompleteRead`, which fails without the fix.

Waits for OH-393, which brings that test, and for OH-199, which claims `tools/compose_board_3d.py`; claim both files when those tickets are done.

## Milestones

- [ ] 1. The font test has a case whose `read()` raises `IncompleteRead`: it fails with a traceback on master with OH-393's patch, and passes with the fix.
- [ ] 2. A real local server that states a length and closes partway ends in the "not fetched" line with the fix, and in a traceback without it.
- [ ] 3. `tests/rules/test_compose_board_3d.py` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on the file OH-199 holds.
- [ ] 4. The patch in this ticket applies with `git apply -3` to origin/master after OH-393's, with OH-390's in either order.
- [ ] 5. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py` and OH-393 has landed, and the test passes there.

**Note 2026-12-24:** Skipped by the batch-oh-396 small-ticket run and raised to P2: the fix is in main() of tools/compose_board_3d.py, which OH-199 (in progress) claims, and the test this ticket extends is not on master yet, since OH-393 (blocked on the same file) brings it. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims tools/compose_board_3d.py and OH-393 (blocked) has not landed, so neither file is claimed or edited here. The fix is built and tested on a scratch clone, on top of OH-393's patch.
