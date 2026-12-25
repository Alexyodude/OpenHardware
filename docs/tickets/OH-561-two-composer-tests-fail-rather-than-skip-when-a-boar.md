---
id: OH-561
title: Two composer tests fail rather than skip when a board's model is here and its
  vendor file is not
status: in-progress
priority: P2
owner: worker/oh-561
created: '2026-12-25'
---

In tests/rules/test_compose_board_3d.py, `test_no_soldered_contact_hangs_off_the_board` and `test_no_copper_is_drawn_outside_the_board` take every board whose `webui/static/models/<slug>.glb` exists and look for its slab by the colour `_mask_of(slug)` gives. For a board whose colour is read from its vendor file, that colour is the text `FROM_PREVIEW` in tools/compose_board_3d.py ("the board file's own manufacturing preview, not yet read") until the file is fetched, so no slab is found.

Seen on 2026-12-25 (OH-246) with the released models in `webui/static/models` and no third_party/ fetched: SparkFun-Thing-Plus-ESP32-C6 fails the first test with "has no PCB group to measure against" and the second with "TypeError: 'NoneType' object is not iterable". Without the models both skip, which is why CI does not see it. The boards after it in the list were not reached.

Wanted: a board whose colour has not been read is left out and named in the skip, as OH-250 did for a checkout with nothing fetched, and the others are still measured. Verify: with a model present and its vendor file absent, both tests skip by name or measure the rest; with the file fetched they measure it as now.

The fix is in tests/rules/test_compose_board_3d.py, which OH-536 (in-progress) claims, so this ticket claims nothing until that is done.

**Note 2026-12-25:** Skipped by batch-oh-560: the fix is in tests/rules/test_compose_board_3d.py, which OH-536 (in-progress, @chat/oh-536) still claims. Nothing was changed. Take it once OH-536 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] 1. The reported failure is reproduced on master: with the released models present and no vendor file fetched, both tests fail at SparkFun-Thing-Plus-ESP32-C6
- [ ] 2. With the change, in that same checkout, both tests measure every board whose colour is known and skip naming each board left out and the command that fetches its file
- [ ] 3. A left-out board hides nothing: with a measured board's model broken, or its vendor file fetched, both tests still fail on a bad model
- [ ] 4. A test that needs no download holds the rule and fails without the change
- [ ] 5. The change is stored here as a patch that applies to origin/master, and a reviewer who did not write it approves it
- [ ] 6. The change is on origin/master, in tests/rules/test_compose_board_3d.py
