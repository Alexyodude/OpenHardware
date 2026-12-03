---
id: OH-328
title: A mapped counter's wrap sets an overflow event, as an nRF52 RTC's OVRFLW does
status: open
priority: P3
created: '2026-12-03'
---

Found 2026-12-03 under OH-323. OH-323 makes a counter wrap at a board-stated width (an nRF52 RTC's COUNTER is 24 bits), and a map_compare matches again after the wrap; nothing yet marks the wrap itself. On the part the wrap from 0xFFFFFF to 0 sets EVENTS_OVRFLW and, with INTEN.OVRFLW (and EVTEN for PPI), raises the RTC's line (nRF52840 PS v1.7 §6.22, §6.22.10). TASKS_TRIGOVRFLW, which sets COUNTER to 0xFFFFF0 so the wrap is near, is the part's own test hook and would also let a test reach the wrap without stepping 2^24 instructions. Done when: a board can attach an overflow event (event word, enable word and mask, IRQ line) to a map_counter, a test watches it fire at the wrap and not before, and a TRIGOVRFLW-style preset either lands or is filed. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc, abi.py and tests/cortexm0/test_board_counter.py; no touches stated while OH-323 holds them (rules/ticket-claims.md §2): take them with tickets.py set --touch once OH-323 is done. Not needed by OH-279 unless its firmware waits on OVRFLW.
