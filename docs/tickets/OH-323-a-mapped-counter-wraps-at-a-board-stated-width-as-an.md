---
id: OH-323
title: A mapped counter wraps at a board-stated width, as an nRF52 RTC's 24-bit COUNTER
  does
status: in-progress
priority: P2
owner: oh-323
created: '2026-12-03'
touches:
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/cortexm0/test_board_counter*
---

Found 2026-12-03 under OH-311. map_counter answers (executed - origin)/ipt as a full 32-bit word, and map_compare (OH-311) matches against that value. An nRF52 RTC's COUNTER is 24 bits and wraps to 0 after 0xFFFFFF (PS v1.7 §6.22, OVRFLW event); a sketch comparing against a CC near the top, or waiting on OVRFLW, sees a count that never wraps and a compare that matches only once. Done when: a counter can be given a width, a read masks to it, a compare matches again after the wrap, and a test steps one through 2^24 at a coarse ipt to show both. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.

## Milestones

- [ ] M1 `Cpu.map_counter(address, ipt, width=N)` reads masked to N bits: a new test in tests/cortexm0/test_board_counter.py steps a narrow counter at a coarse rate past its top, reads the top then 0, and is red without the fix.
- [ ] M2 A 24-bit counter at ipt=1 stepped 2^24 + CC instructions reads 0xFFFFFF then 0 across the wrap and sets its compare event a second time after the wrap (test red without the fix).
- [ ] M3 A width outside 1..32 is refused by the binding with ValueError, and an omitted width is the full 32-bit word, so the RP2040's TIMERAWL is unchanged: tests/cortexm0 and the rp2040 board tests pass.
- [ ] M4 `CORTEXM0_ABI_VERSION` and `ABI_VERSION` are 19 with a note saying what changed, and the binding loads the rebuilt library.
- [ ] M5 `python tools/checkall.py` and bare `pytest` pass, and the change is on origin/master.

**Note 2026-12-03:** Released core/cortexm0/cpu.h and cpu.cc. OH-312 took both in 61de53b while this ticket held them, so each side's check_ticket_claims failed on the other's open claim ("claimed by both", and once one is done, "changed while holding"). OH-312's code (a838cae) is ready, so it lands first; this ticket takes the two files back with `tickets.py set --touch` once OH-312 is done, rebases onto it and lands. The code is committed locally and not yet on origin.
