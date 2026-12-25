---
id: OH-644
title: A runner with neither a compiler nor a hand download names only the compiler's
  boards in the committed-board-files skip
status: open
priority: P3
created: '2026-12-25'
---

Found by OH-610, carried by OH-643. tests/rules/test_import_pindefs.py::test_the_committed_board_files_match_the_generator raises the compiler skip before the unfetched one, so on a runner with neither, the skip line names only the boards left out for the compiler and not the ones left out for want of a download. The skip should name both. OH-536 claimed the file when this was filed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
