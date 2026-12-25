---
id: OH-329
title: A task word re-mapped after map_counter_tasks still triggers its task
status: open
priority: P3
created: '2026-12-03'
touches:
- tests/cortexm0/test_board_task_remap*
---

Found 2026-12-03 by OH-324's architect review. map_counter_tasks (core/cortexm0/cpu.cc) keeps its task words in a side table, tasks_, that mmio_write consults before a word's own mapping. A board that later maps one of those words again (map_register, map_counter, map_mirror, ...) keeps the old task: a write with bit 0 set still starts, stops or clears the counter, and the new mapping never sees the write. Likewise map_counter over a counter that has tasks restarts it running while its task words stay live. This is the same class as OH-326 (compares) and only a board's own misuse reaches it, so nothing is wrong today. Done when re-mapping a task word either drops the task or is refused, and a test shows which. Needs core/cortexm0/cpu.h and cpu.cc (and abi.* only if the refusal is surfaced); OH-312 lands into those first and OH-323 takes them back after it (de74a35), and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2).

**Note 2026-12-03:** Blocked on OH-324. map_counter_tasks and tasks_ exist only on OH-324's unlanded branch oh-324, so there is nothing to fix on master until OH-324 lands. Then take the files with tickets.py set --touch once nothing open claims them (tickets.py owner).

**Note 2026-12-25:** Still waiting, per MOI's blocked sweep: it waits on OH-324 to be done, and nothing new has been written on the ticket since 2026-12-03. The sweep rechecks it on 2027-01-01; if that is not what blocks it, add a note saying what does.

**Note 2026-12-26:** Reopened by MOI's blocked sweep: what it waited on holds: OH-324 is done.
