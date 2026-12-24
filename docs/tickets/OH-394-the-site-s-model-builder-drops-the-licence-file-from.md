---
id: OH-394
title: The site's model builder drops the licence file from the Uno's archive
status: in-progress
priority: P2
owner: oh-394-worker
created: '2026-12-24'
---

`unpack()` in `tools/site_models.py` keeps the `.brd` and `.sch` of the Uno's
pinned archive and drops the rest, `License.txt` with them. The `arduino-uno`
row of `tools/board_sources.py` reads its licence from that file, so in a tree
that script has run in,
`test_a_licence_read_from_a_fetched_file_is_in_that_file` in
`tests/rules/test_board_sources.py` fails: the source is fetched and does not
hold the file its licence is read from. CI does not see it, because there the
test skips. This was item 4 of OH-392.

Done when `unpack()` also writes the file the row's licence names, a test in
`tests/rules/test_site_models.py` fails without that, and the test above passes
in a tree `tools/site_models.py` has filled.

Waits for OH-245, which claims `tools/site_models.py` and
`tests/rules/test_site_models.py`; claim them when that ticket is done.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the fix is in unpack() of tools/site_models.py and its test in tests/rules/test_site_models.py, both claimed by OH-245 (in progress), so neither can be edited now. Nothing was edited.

## Milestones

- [ ] 1. A test in `tests/rules/test_site_models.py` fails on today's `unpack()` because the file the row's licence names is not written, and passes with the fix.
- [ ] 2. In a tree whose `arduino-uno` source `unpack()` filled from the real pinned archive, `test_a_licence_read_from_a_fetched_file_is_in_that_file` fails on today's master and does not fail with the fix.
- [ ] 3. The rest of `tests/rules` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on files OH-245 holds.
- [ ] 4. The change is on origin/master, once OH-245 lets go of `tools/site_models.py` and `tests/rules/test_site_models.py`.

**Note 2026-12-24:** Taken. OH-245 (in progress) still claims both files, so neither is claimed or edited here; the fix is built and tested on a scratch clone. tools/tickets.py has no milestone command, so the milestones are the list above.
