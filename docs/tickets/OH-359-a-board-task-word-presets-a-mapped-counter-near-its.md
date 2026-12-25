---
id: OH-359
title: A board task word presets a mapped counter near its wrap, as an nRF52 RTC's
  TASKS_TRIGOVRFLW does
status: open
priority: P2
created: '2026-12-14'
---

Filed 2026-12-14 under OH-328, which attached an overflow event to map_counter (map_overflow) and left this half out. On the part, writing 1 to TASKS_TRIGOVRFLW sets COUNTER to 0xFFFFF0 so the wrap is 16 ticks away (nRF52840 PS v1.7 §6.22.10); it is the part's own test hook, and with it a test reaches the 24-bit wrap without stepping 2^24 instructions (test_a_24_bit_counter_wraps_and_its_compare_matches_again does that today). Not landed under OH-328 because it is a task word that sets the count, which is the shape OH-324's map_counter_tasks gives a Counter (held/running/origin, applied at end_step): a preset written before that lands would be rewritten by its rebase. Done when: a counter can be bound to a preset word whose write of 1 sets the count to a board-stated value (the board states 0xFFFFF0, never derived here), compares and map_overflow follow it, a write of 0 changes nothing, and a test in tests/cortexm0/test_board_counter.py drives it to the wrap. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc, abi.py and tests/cortexm0/test_board_counter.py; no touches stated while OH-324 wants them (rules/ticket-claims.md §2): take them with tickets.py set --touch once OH-324 is done.

**Note 2026-12-20:** Skipped by the OH-359 batch 2026-12-20: it needs OH-324's map_counter_tasks (OH-324 is still open) and core/cortexm0/cpu.h, which OH-365 holds in progress; a preset built before OH-324 lands would be rewritten by its rebase. Back to P2 for a session that can take it once OH-324 and OH-365 are done.

**Note 2026-12-20:** Blocked on OH-324 (re-checked 2026-12-20 by session oh-359). OH-365 is done and none of the six paths is claimed now, but OH-324 is still open and owned by oh-324. Its code, map_counter_tasks with held/running/origin applied at end_step, is not on master: it is one commit, c4e39cb 'WIP OH-324', on branch oh-324, 460 lines across these same six files, and nothing has changed there since 2026-12-03. A preset has to set Counter's held value and origin, which is the struct that commit rewrites. Building it here would either redo OH-324's work under this ticket or give OH-324's rebase a second design to rewrite, so nothing was built. OH-324 has had its owner field set but no activity for 17 days, and that may be why it has not been handed out; whether to release it is the owner's or MOI's call. Resume once OH-324 is done: run tickets.py set OH-359 --status in-progress --touch on the six paths, add the preset on top of held/origin, and use the next unused CORTEXM0_ABI_VERSION.

**Note 2026-12-26:** Reopened by MOI's blocked sweep: what it waited on holds: OH-324 is done.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
