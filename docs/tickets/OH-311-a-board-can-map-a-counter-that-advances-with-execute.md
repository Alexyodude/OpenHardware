---
id: OH-311
title: A board can map a counter that advances with executed instructions and pends
  an IRQ at a compare value
status: done
priority: P2
owner: oh-311
created: '2026-12-03'
touches:
- tests/cortexm0/test_board_counter*
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
---

Found 2026-12-03 under OH-279. FreeRTOS on Seeed's nRF52 core takes its tick from RTC1: it writes PRESCALER, CC[0], EVTENSET/INTENSET and TASKS_START, then expects COUNTER to advance and EVENTS_COMPARE[0] to raise IRQ 17. The board primitives (map_register, map_alias, map_constant) are all static: nothing on the board side advances with time, so RTC1 cannot be modelled in webui/boards/nrf52840.py alone. SysTick (OH-67) advances with retired instructions inside the core, which is the deterministic time base rules/determinism.md allows. Done when: a board maps a counter whose value advances by a stated number of ticks per retired instruction, whose compare match sets an event register and pends a named external IRQ, and a test watches the IRQ handler run. Needs OH-310 for the external IRQ. Its fix also needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-310 claims; take them with tickets set --touch once OH-310 is done. Blocks OH-279.

**Note 2026-12-03:** core/cortexm0/abi.h moved from touches to the list above: OH-310 bumps the ABI version for SVC now executing and needs that file, and two open tickets cannot both claim it (rules/ticket-claims.md §2). Take it back with tickets set --touch once OH-310 is done.

**Note 2026-12-03:** Handed out by MOI on 2026-12-03 and taken; no code changed. Blocked on OH-310, as the body says. Checked at origin/master: the core has no NVIC and no external interrupts (core/cortexm0/exception.h:16, 'One exception source: SysTick'). The pending half of the fix (compare match sets an event register and pends a named external IRQ) has nothing to pend into until OH-310 lands, and the tick hook (Cpu::note_executed, cpu.h ~550) and the C ABI entry point live in cpu.h, cpu.cc, abi.h, abi.cc and abi.py, all OH-310's claims; claiming them here would collide in check_ticket_claims (rules/ticket-claims.md section 2). The free-running half already exists: Cpu::map_counter (cpu.h ~543, abi.h cortexm0_map_counter) answers executed / instructions_per_tick and rp2040.py uses it for TIMERAWL, so the fix should extend it with a compare, an event address and an IRQ number, not add a second counter. Take this once OH-310 is done.

**Note 2026-12-03:** Reopened by MOI's blocked sweep: what it waited on holds: OH-310 is done.

## Milestones

1. [x] Compare primitive: `Cpu::map_compare(counter, compare, event, irq, enable, enable_mask)` attaches a compare to an existing `map_counter` address; when the counter's value advances to equal the word at `compare`, `event`'s word becomes 1 and, while `enable & enable_mask` is non-zero, NVIC line `irq` pends -- `pytest tests/cortexm0/test_board_counter.py -k "not image"` passes and fails with the check in `note_executed` removed.
2. [x] Refusals: a compare on an address that is not a counter, a compare, event or enable word that is not a plain `map_register` word (unmapped, an alias, a counter), or an IRQ past the current profile's NVIC lines is refused with nothing attached, and `clear_registers` drops every compare -- the refusal and clear tests in `tests/cortexm0/test_board_counter.py` pass, and each fails with its check removed.
3. [x] Done-when: a Thumb image enables NVIC line 17, writes the compare and the interrupt enable, and spins; its IRQ handler runs through vector 16+17, clears the event and records it -- the image test passes, and fails with the pend removed.
4. [x] ABI: `cortexm0_map_compare` in abi.h/abi.cc/abi.py with CORTEXM0_ABI_VERSION bumped 17 -> 18 in both places; `pytest tests/cortexm0` passes with no new failure.
5. [x] `python tools/checkall.py` shows no failing row that also fails on a clean origin/master.

**Note 2026-12-03:** Scope: one core primitive, map_compare, attached to an existing map_counter address (an nRF52 RTC has four CC registers on one COUNTER, so attach rather than widen map_counter). Out of scope and to be filed: the counter's wrap width (RTC COUNTER is 24-bit) and TASKS_START/TASKS_CLEAR gating, and the level-sensitive re-pend when INTEN is set while the event is already 1; RTC1 itself in webui/boards/nrf52840.py stays OH-279's.

**Note 2026-12-03:** The opus critic's revisions, taken: compare/event/enable must be plain words (an alias stores into its target, so a compare aimed at one would read a word nothing writes); the counter is looked up by address on every tick so a re-mapped counter is followed; the irq bound is the profile's `nvic_lines()`, not 64; tests for two compares on one counter and for CC = 0. Milestones 1-4 checked: `.venv/bin/python -m pytest tests/cortexm0` 294 passed, 22 skipped; each of nine mutations of `tick_compares`/`map_compare` (no pend, no moved check, no event, no INTEN gate, no clear, a core-wide irq bound, no plain check, no counter check, a stale counter copy) fails at least one test in test_board_counter.py, and the image test alone fails with the pend removed. The `Cpu` Protocol in webui/boards/nrf52840.py will need `map_compare` when RTC1 is modelled; that is OH-279's file.

**Note 2026-12-03:** Milestone 5 checked: checkall fails two rows, neither this branch's. 'no two tickets claim one file' diffs against the stale local master; `tools/check_ticket_claims.py --base origin/master` says OK. 'the test suites pass': a full `.venv/bin/python -m pytest` has 5 failures, all in tests/rules/test_compose_board_3d.py, the five OH-250 lists. Deslop pass dropped an unused constant and a duplicated refusal loop from the test file; tests/cortexm0 still 294 passed, 22 skipped.

**Note 2026-12-03:** Follow-ups filed: OH-323 (counter wrap width), OH-324 (TASKS_START/STOP/CLEAR), OH-325 (INTEN set while the event is 1 pends), OH-326 (a compare's words re-mapped after attach). They name the core files in their bodies rather than claiming them, because those files are OH-311's until it lands and a second open claim fails check_ticket_claims (§2).

**Note 2026-12-03:** Landing came back twice. The first attempt stopped at the claim check, correctly: the four follow-up ticket files were in an OH-311 commit, and each new ticket file is claimed by its own ticket. The branch was split. The second landed OH-311's commits (9ef4276, cedb38e, b6b22c1, then ed610c0 done) under OH-311 with tests/cortexm0 294 passed and the full suite failing only OH-250's five, then each follow-up alone under its own OH_TICKET (OH-323 3467a9f, OH-324 1b8c023, OH-325 62a558c, OH-326 563f3dc). No `tickets sync` subcommand exists, so nothing was synced.
