---
id: OH-324
title: A mapped counter can be started, stopped and cleared by a board's TASKS words
status: in-progress
priority: P2
owner: oh-324
created: '2026-12-03'
touches:
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/cortexm0/test_board_counter.py
- tests/webui/test_wide_board_descriptions.py
---

Found 2026-12-03 under OH-311. A map_counter counter runs from the moment it is mapped. An nRF52 RTC's COUNTER does not run until TASKS_START is written and stops at TASKS_STOP, and TASKS_CLEAR sets it to 0 (PS v1.7 §6.22.10); firmware that clears the RTC before arming a compare relies on that. With OH-311's map_compare, a compare set relative to a cleared counter fires at the wrong time. Done when: a counter can be bound to start, stop and clear trigger words, its value holds while stopped and restarts from 0 on clear, compares follow it, and a test drives each. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.

## Milestones

- [x] M1 A new test in tests/cortexm0/test_board_counter.py is red against the pre-change core and green with the fix: a counter bound to start, stop and clear words reads 0 and holds there until its start word is written, then counts.
- [x] M2 A test shows a write of 1 to the stop word holds the value across steps and a start resumes from it; the clear word sets it to 0 running or stopped; a write of 0 to any task word changes nothing.
- [x] M3 A test shows a compare follows the bound counter: no match while it is stopped, and a CC written after a clear fires on the instruction counted from the clear.
- [x] M4 A test shows the binding is refused with AbiError, binding nothing, for an address that does not count and for task words that repeat or are the counter; clear_registers drops the binding; CORTEXM0_ABI_VERSION and abi.py's ABI_VERSION are both 24.
- [x] M5 A start, stop or clear stored by the firmware's own STR takes effect on the same instruction boundary as the same write from the host: a firmware clear with a stale CC of 1 does not match on the clearing instruction. Its tests are red when the core applies the task inside the store.
- [ ] M6 `python tools/checkall.py` and `pytest` pass in this worktree, and the change is on origin/master.

**Note 2026-12-03:** Design: map_counter_tasks(counter, start, stop, clear) binds three write-only task words and stops the counter at 0, the part's reset state; Counter carries held/running/origin, and count() is held plus, while running, ticks since origin. The architect review rejected the first cut: a firmware STR to a task applied it before note_executed counted the store, so a firmware CLEAR with a stale CC of 1 fired on the clearing instruction and firmware timing was one instruction off host timing. Fixed by bracketing each step with begin_step/end_step: a task stored inside a step waits until the instruction has retired and compares have been matched, the same boundary a host write lands on; three firmware-path tests are red without it. ABI 19. Re-mapping a task word afterwards still triggers the old task: filed as OH-329, not fixed here. The brief's findings.mjs, simplify cli.js and tickets sync do not exist in this repo.

**Note 2026-12-03:** Blocked on OH-323. This note supersedes the body's "once OH-311 is done": OH-311 is done, and the files are now held by another ticket. OH-323 (in-progress, claimed 2026-12-03 13:17:18 in 5810446) claims core/cortexm0/abi.h, abi.cc, abi.py and tests/cortexm0/test_board_counter*. It released cpu.h and cpu.cc in de74a35 so OH-312 lands into them first, and takes them back after. This ticket's claim commit lost the push race to both and never reached master, and a second open claim on a file fails check_ticket_claims (rules/ticket-claims.md §2), so it claims nothing here. The code is finished but not on master: branch oh-324 in worktree OpenHardware-wt/oh-324, in the one commit 'WIP OH-324'. There tests/cortexm0 passes, the three firmware-path tests, the stopped-compare test (with tick_compares' running guard removed) and the write-of-zero test (with the bit-0 check removed) each fail without the fix, and the second architect review found the core change correct. Bare pytest there fails only the five composer tests OH-250 and OH-277 already track, and test_tickets on an OH-312/OH-323 collision that ba63030 has since resolved. M4 is unticked because its ABI number, 19, is also what OH-323 targets. To resume: run tickets.py owner on each of the six paths and wait until nothing open claims them (OH-312, OH-323, OH-326, OH-328 and OH-329 want cpu.h and cpu.cc too); then tickets.py start OH-324 if its lock was released, and tickets.py set OH-324 --status in-progress --touch on the six paths. Rebase branch oh-324 onto origin/master, expecting conflicts in Counter, count() and the map_counter read path, where OH-323 adds a width (held plus ticks must then be masked to it). Take the next unused CORTEXM0_ABI_VERSION, re-tick M4, then rerun tests/cortexm0 and checkall.

**Note 2026-12-03:** Landing came back with nothing pushed, for two reasons. The ticket it filed as OH-327 collided with 949b40a, which took that id first; it is renumbered OH-329. And three pushes of this note lost the race to other workers' ticket commits that landed during the run of tests/rules/test_tickets.py (about 3.5 minutes). The re-landing runs only test_this_repositorys_tickets_parse_and_do_not_collide, which is the one test a ticket file can change.

**Note 2026-12-03:** Reopened by MOI's blocked sweep: what it waited on holds: OH-323 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Resumed. OH-323, OH-311 and OH-312 are done and nothing open claims the six paths. The 'WIP OH-324' commit is no longer in the repository (git fsck finds nothing of it), so the code is written again from the design note above. The core is at ABI 23, so this takes 24. M1 to M3 are unticked: they were ticked for code that never landed.

**Note 2026-12-25:** Written again as map_counter_tasks at ABI 24. The 12 new tests in tests/cortexm0/test_board_counter.py fail against the core of d9c3d03e and pass here, and each guard broken on its own is caught by one of them: the task applied inside the store, tick_compares ignoring a stopped counter, a write of 0 triggering, a stale prescaler origin, tasks surviving clear_registers. An architect review approved it; from its findings, binding a task word now replaces a stream or a counter mapped there. Not changed, from the same review: a task word given an address in the System Control Space is accepted and never triggers, which no board does.

**Note 2026-12-25:** tests/webui/test_wide_board_descriptions.py is claimed too: OH-565's list of describing calls fails until map_counter_tasks is in it. The AVR core that MSVC builds from master hangs at timer 0's first tick, which this change does not touch; that is OH-641.

**Note 2026-12-25:** The verify on 0af9b758 was clean, and what it ran with: build/lib/avr.dll was a local /O2 /Ob1 build, since the standard MSVC 19.44 build of core/avr hangs (OH-641); tests/webui/test_bench_board_change.py ran with PYTHONUTF8=1 (OH-570); files that overran their compile budget while the machine was at 99% CPU were repeated and passed on the same commit. check_layering, check_board_contract and check_part_schemas skipped, with no PICSimLab source checkout here.
