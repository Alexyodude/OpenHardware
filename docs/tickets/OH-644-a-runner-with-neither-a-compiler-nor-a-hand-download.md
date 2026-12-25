---
id: OH-644
title: A runner with neither a compiler nor a hand download names only the compiler's
  boards in the committed-board-files skip
status: in-progress
priority: P2
owner: session/oh-644
created: '2026-12-25'
---

Found by OH-610, carried by OH-643. tests/rules/test_import_pindefs.py::test_the_committed_board_files_match_the_generator raises the compiler skip before the unfetched one, so on a runner with neither, the skip line names only the boards left out for the compiler and not the ones left out for want of a download. The skip should name both. OH-536 claimed the file when this was filed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by the batch-oh-644 worker, set open at P2. The fix is wholly in tests/rules/test_import_pindefs.py (test_the_committed_board_files_match_the_generator and its two _skip_the_* helpers), which OH-536 holds in progress, so it waits until OH-536 gives that file back. No branch and no code. The shape: build one message from unread and unfetched and call pytest.skip once, naming both, in that test and in test_the_real_tree_never_resolves_a_pad_from_nothing, which raises the two skips in the same order.

## Milestones

- [ ] 1. A test that leaves boards out for both reasons at once finds both sets of boards, and both commands that would read them, in the one skip of `test_the_committed_board_files_match_the_generator` and of `test_the_real_tree_never_resolves_a_pad_from_nothing`. It needs no fetch and no compiler, and fails without the fix.
- [ ] 2. With the fetched packages on disk, no hand download and no arm-none-eabi-g++, `pytest -rs` prints both sets of boards for those two tests.
- [ ] 3. tests/rules/test_import_pindefs.py and test_import_pindefs_captions.py give the same results with the fix as without it, but for the new test and the skips' words.
- [ ] 4. A reviewer who did not write it approves the change.
- [ ] 5. The fix is on origin/master, or is in this ticket as a patch that applies to it, with the ticket it waits for named.
