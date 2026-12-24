---
id: OH-465
title: A power-down sleep that only a pin can end is refused on the simulated Uno
status: in-progress
priority: P2
owner: worker/oh-465
created: '2026-12-24'
touches:
- tests/avr/test_pin_wake.py
---

Found in OH-451, which lets the watchdog end a power-down sleep and still refuses one the watchdog will not end. The other common low-power sketch attaches an interrupt to a button, sleeps in SLEEP_MODE_PWR_DOWN until the button is pressed, and stops at its first sleep here. The part wakes from a power-down on a pin change interrupt, and on INT0 or INT1 set to low level. The datasheet's sleep mode table says only the level interrupt of INT0 and INT1 does, so an edge there does not; that was not checked against the part. OH-446 adds the pin interrupts, so this starts after OH-446 and OH-451 land. Once a pin can end a sleep it is the board outside the core that ends it, so decide what a run loop does while it waits, as for an idle sleep that only a pin can end. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN with a pin change interrupt enabled and no watchdog prints a line after the pin changes and not before, millis() has not counted the sleep, and a power-down that no enabled interrupt can end is still refused. Files it needs beyond its new test: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and the sleep paragraph of webui/boards/atmega328p.py, which other open tickets claim now.
