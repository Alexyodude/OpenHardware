---
id: OH-325
title: Setting INTEN while a compare event is already 1 pends the interrupt
status: open
priority: P3
created: '2026-12-03'
---

Found 2026-12-03 under OH-311. map_compare pends its NVIC line only on the tick the count reaches CC, and only if the enable word is already set then. On an nRF52 the peripheral's interrupt is a level, EVENTS_x AND INTEN.x (PS v1.7 §6.22.9 and the peripheral-interface chapter on interrupts), so enabling the interrupt after the event fired pends it at once. Firmware that polls the event first and enables later misses that interrupt here. Done when: a write that makes (enable & enable_mask) non-zero while event reads 1 pends the line, and a test shows it. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.
