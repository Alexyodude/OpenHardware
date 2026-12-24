---
id: OH-390
title: The board composer downloads without a timeout, and keeps a KiCad model when
  its pinned commit moves
status: in-progress
priority: P2
owner: oh-390-worktree
created: '2026-12-24'
touches:
- tests/rules/test_import_3d_model.py
---

OH-385 pinned the published boards' sources and KiCad's component library to
commits. Two things in `tools/compose_board_3d.py` were left, because OH-199
holds that file.

1. Three downloads there pass no timeout: the `urllib.request.urlopen` calls in
   lines 2591, 4912 and 5548 as OH-385 landed. A server that stops answering holds the
   composer until `pages.yml`'s 15 minute step limit. `FETCH_TIMEOUT_S` is
   already what the call at 6459 passes.
2. `cached()` keys a manufacturer's file by its URL, and a KiCad model by its
   name alone. So when KiCad's pinned commit moves, a tree that holds the old
   STEP goes on composing from it and says nothing. A fresh checkout, which is
   what a release builds in, is not affected.

Done when a test fails for any `urlopen` in the file without a timeout, and
another shows that a changed `KICAD_3D` commit fetches a KiCad model afresh.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done.
The tests belong in `tests/rules/test_compose_board_3d.py`.

## Milestones

- [ ] 1. A test fails for any `urlopen` in `tools/compose_board_3d.py` without a timeout: it names the three calls on today's master and passes with the fix.
- [ ] 2. A test shows that a changed `KICAD_3D` commit fetches a KiCad model afresh through `component_mesh`, and that an unchanged one does not: it fails on today's master and passes with the fix.
- [ ] 3. The rest of `tests/rules` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on files other open tickets hold.
- [ ] 4. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py` and OH-392 of `tests/rules/test_compose_board_3d.py`, and both tests pass there.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims tools/compose_board_3d.py, and OH-392 (taken today) claims tests/rules/test_compose_board_3d.py, so neither is claimed or edited here. The fix is built and tested on a scratch clone. tools/tickets.py has no milestone command, so the milestones are the list above.
