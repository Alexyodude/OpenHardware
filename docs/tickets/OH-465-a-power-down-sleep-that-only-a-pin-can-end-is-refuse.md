---
id: OH-465
title: A power-down sleep that only a pin can end is refused on the simulated Uno
status: in-progress
priority: P2
owner: worker/oh-465
created: '2026-12-24'
touches:
- tests/avr/test_pin_wake.py
- tests/avr/arduino/pin_wake.cpp
---

Found in OH-451, which lets the watchdog end a power-down sleep and still refuses one the watchdog will not end. The other common low-power sketch attaches an interrupt to a button, sleeps in SLEEP_MODE_PWR_DOWN until the button is pressed, and stops at its first sleep here. The part wakes from a power-down on a pin change interrupt, and on INT0 or INT1 set to low level. The datasheet's sleep mode table says only the level interrupt of INT0 and INT1 does, so an edge there does not; that was not checked against the part. OH-446 adds the pin interrupts, so this starts after OH-446 and OH-451 land. Once a pin can end a sleep it is the board outside the core that ends it, so decide what a run loop does while it waits, as for an idle sleep that only a pin can end. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN with a pin change interrupt enabled and no watchdog prints a line after the pin changes and not before, millis() has not counted the sleep, and a power-down that no enabled interrupt can end is still refused. Files it needs beyond its new test: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and the sleep paragraph of webui/boards/atmega328p.py, which other open tickets claim now.

## Milestones

- [ ] In core/avr, a power-down with only a pin change interrupt enabled halts, takes that port's vector when a pin its mask picks changes and not before, and timer 0's count is what it was when the part went to sleep: tests/avr/test_pin_wake.py passes, and fails on the core with OH-446 and OH-451 alone.
- [ ] A power-down with INT0 or INT1 enabled at low level ends when its pin goes low, and an edge on either neither ends one nor leaves its flag set behind it: tests in tests/avr/test_pin_wake.py pass.
- [ ] A power-down that no enabled interrupt can end is still refused: INT0 or INT1 on an edge alone, a pin change interrupt with nothing in its mask, any of them with I clear: tests in tests/avr/test_pin_wake.py pass.
- [ ] A compiled Arduino sketch that sleeps in SLEEP_MODE_PWR_DOWN on a pin change interrupt with no watchdog prints a line after the pin changes and not before, and its millis() has not counted the sleep: a test in tests/avr/test_pin_wake.py passes with avr-g++ present, and fails on the core with OH-446 and OH-451 alone.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-446's and OH-451's changes in it.

**Note 2026-12-24:** Taken. OH-446's pin interrupts and OH-451's power-down are written and not landed, and the three core files and the board file are claimed by the tickets of the landing order OH-443 records. This ticket claims only its new test files until then; its core change is built on a local branch that stacks OH-439, OH-451 and OH-446, and does not land before them.
