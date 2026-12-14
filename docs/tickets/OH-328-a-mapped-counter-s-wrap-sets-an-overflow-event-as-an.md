---
id: OH-328
title: A mapped counter's wrap sets an overflow event, as an nRF52 RTC's OVRFLW does
status: done
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/cortexm0/test_board_counter.py
---

Found 2026-12-03 under OH-323. OH-323 makes a counter wrap at a board-stated width (an nRF52 RTC's COUNTER is 24 bits), and a map_compare matches again after the wrap; nothing yet marks the wrap itself. On the part the wrap from 0xFFFFFF to 0 sets EVENTS_OVRFLW and, with INTEN.OVRFLW (and EVTEN for PPI), raises the RTC's line (nRF52840 PS v1.7 §6.22, §6.22.10). TASKS_TRIGOVRFLW, which sets COUNTER to 0xFFFFF0 so the wrap is near, is the part's own test hook and would also let a test reach the wrap without stepping 2^24 instructions. Done when: a board can attach an overflow event (event word, enable word and mask, IRQ line) to a map_counter, a test watches it fire at the wrap and not before, and a TRIGOVRFLW-style preset either lands or is filed. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc, abi.py and tests/cortexm0/test_board_counter.py; no touches stated while OH-323 holds them (rules/ticket-claims.md §2): take them with tickets.py set --touch once OH-323 is done. Not needed by OH-279 unless its firmware waits on OVRFLW.

**Note 2026-12-14:** Landed in bb593d0. Cpu::map_overflow(counter, event, irq, enable, enable_mask) attaches an overflow as a Compare with a new bool overflow, matched against 0 rather than a word: the count is 0 at the map call and first becomes 0 at the wrap, the rule that already kept a CC of 0 from firing at the start. So it is matched by tick_compares, gated as a level by OH-325's pend_gated_compares, held to the plain-word rule by OH-326's compare_serves (less the compare word) and dropped by clear_registers. Refused as map_compare refuses, less the compare word. New cortexm0_map_overflow and Cpu.map_overflow, under ABI 22 (no second bump; abi.py's comment for 22 names it). Red then green: test_the_wrap_sets_the_overflow_event_and_pends_the_line (3-bit counter at 2 instructions a tick: nothing at count 7, event and pend on the 16th instruction, again a period later), test_the_overflow_event_is_its_own_and_the_gate_is_a_level and test_an_overflow_that_cannot_be_served_is_refused_and_attaches_nothing all failed against 4466be7 (no map_overflow) and pass. The TRIGOVRFLW preset is filed as OH-359 rather than landed: it is a task word that sets the count, the shape OH-324's held/running/origin Counter gives. OH-324's rebase meets one bool in Compare, a ternary for the CC in tick_compares and map_overflow beside map_compare; no Counter field changed, and map_overflow follows whatever count() OH-324 defines, as compares do.
