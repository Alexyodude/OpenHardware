---
id: OH-468
title: 'Two EEPROM behaviours no test holds: EE_READY before the TWI, and a refused
  sleep during a write'
status: open
priority: P2
created: '2026-12-24'
touches:
- tests/avr/test_eeprom.py
---

Found in the review of OH-441 after it landed; the behaviour is right in each case, and a probe on the landed core showed it. (1) tests/avr/test_eeprom.py does not hold that EE_READY (vector 0x2C) is taken before the TWI's when both wait: removing the sort in list_interrupts is caught only by other files' tests. (2) Nothing holds that an idle sleep during a write is refused when EERIE or I is off. (3) The comments on pending_interrupt and can_be_raised in core/avr/cpu.h, and can_be_raised in core/avr/cpu.cc, describe sources with a flag or a clock; EEPROM ready has neither and falls through to true, because a write under way always ends. The two tests need no claim but this one. The comments are in files OH-448 holds, so they wait for it, or go in with a change to those files. Also for the record: the message of 6f7d058e says it removed Cpu::timer(); OH-436's 8ef71296 already had. Done when both tests are in, each failing with the behaviour it holds broken, and the comments name EEPROM ready.

**Note 2026-12-24:** Both tests are in (a74bae28), in tests/avr/test_eeprom.py: each failed, alone, on a core broken for it (the sort in list_interrupts removed; interrupt_possible true during a write whatever EERIE says, and whatever I says). Still open: the comments. core/avr/cpu.h and cpu.cc are claimed by OH-440 (in-progress; OH-448, which held them before, is done), so they are not in this ticket's touches (two open claims on one file fail the claim check). What they need to say: at can_be_raised (cpu.h and cpu.cc), EEPROM ready has neither a flag nor a clock and still falls through to true, because a write under way always ends; at pending_interrupt, it has no flag, its enable stands in for one. Claim the two files once no open ticket holds them.
