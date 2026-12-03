---
id: OH-323
title: A mapped counter wraps at a board-stated width, as an nRF52 RTC's 24-bit COUNTER
  does
status: open
priority: P2
created: '2026-12-03'
---

Found 2026-12-03 under OH-311. map_counter answers (executed - origin)/ipt as a full 32-bit word, and map_compare (OH-311) matches against that value. An nRF52 RTC's COUNTER is 24 bits and wraps to 0 after 0xFFFFFF (PS v1.7 §6.22, OVRFLW event); a sketch comparing against a CC near the top, or waiting on OVRFLW, sees a count that never wraps and a compare that matches only once. Done when: a counter can be given a width, a read masks to it, a compare matches again after the wrap, and a test steps one through 2^24 at a coarse ipt to show both. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.
