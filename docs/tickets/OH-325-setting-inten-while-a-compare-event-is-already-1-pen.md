---
id: OH-325
title: Setting INTEN while a compare event is already 1 pends the interrupt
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

Found 2026-12-03 under OH-311. map_compare pends its NVIC line only on the tick the count reaches CC, and only if the enable word is already set then. On an nRF52 the peripheral's interrupt is a level, EVENTS_x AND INTEN.x (PS v1.7 §6.22.9 and the peripheral-interface chapter on interrupts), so enabling the interrupt after the event fired pends it at once. Firmware that polls the event first and enables later misses that interrupt here. Done when: a write that makes (enable & enable_mask) non-zero while event reads 1 pends the line, and a test shows it. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.

**Note 2026-12-14:** Landed in bc4db89. Cpu::pend_gated_compares, called by mmio_write after a store or alias lands, pends the line of every map_compare gated by that word whose event reads 1 and whose gate bit is now set (PS v1.7 §6.22.9: EVENTS_x AND INTEN.x is a level). Only the gate's write looks; a write of 1 to the event word does not, and a map_field whose bit 0 is a gate bit does not. Red then green: test_enabling_the_interrupt_after_the_event_pends_the_line_at_once failed against 8d2364d (not pending after INTENSET) and passes; test_a_gate_write_pends_only_while_the_event_and_its_own_bit_are_set is the negative control. CORTEXM0_ABI_VERSION and abi.py ABI_VERSION 21 -> 22 (behaviour change, like 13/17/21). OH-324's rebase meets a new private method next to tick_compares and one call at the end of mmio_write; no Counter field changed.
