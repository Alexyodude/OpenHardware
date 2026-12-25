---
id: OH-644
title: A runner with neither a compiler nor a hand download names only the compiler's
  boards in the committed-board-files skip
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-610, carried by OH-643. tests/rules/test_import_pindefs.py::test_the_committed_board_files_match_the_generator raises the compiler skip before the unfetched one, so on a runner with neither, the skip line names only the boards left out for the compiler and not the ones left out for want of a download. The skip should name both. OH-536 claimed the file when this was filed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by the batch-oh-644 worker, set open at P2. The fix is wholly in tests/rules/test_import_pindefs.py (test_the_committed_board_files_match_the_generator and its two _skip_the_* helpers), which OH-536 holds in progress, so it waits until OH-536 gives that file back. No branch and no code. The shape: build one message from unread and unfetched and call pytest.skip once, naming both, in that test and in test_the_real_tree_never_resolves_a_pad_from_nothing, which raises the two skips in the same order.
