---
id: OH-478
title: PINx on pins 9 and 10 does not follow a timer 1 toggle, or a match outside
  PWM
status: open
priority: P2
created: '2026-12-24'
touches:
- tests/avr/test_timer1_latch.py
---

Left out of OH-469, whose change gives pins 9 and 10 the level of timer 1's compare outputs in its PWM modes. What is left is what OH-470 did for timers 0 and 2 in core/avr/{cpu.h,cpu.cc}: OC1A and OC1B held in a bit each that a match, a turn of a PWM mode or an FOC1x strobe moves, so that a pad toggled, cleared or set on a match in normal mode or CTC (modes 0, 4 and 12) reads through PINx, and so that a toggle on OC1A works in the PWM modes the datasheet gives it. Done when, with timer 1 in CTC, COM1A at 1 and OCR1A at 99, PINB bit 1 is a square wave of 200 ticks; when COM1x at 2 and 3 in normal mode and CTC move the pad at the first match and at no other; when FOC1A and FOC1B in TCCR1C move the pad and raise no flag, and do nothing in a PWM mode; and when the PWM tests of OH-469 still pass. Take it after OH-470 and OH-469. Files it needs: core/avr/{cpu.h,cpu.cc} and webui/boards/atmega328p.py, not claimed here because tickets queued before it hold them.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It goes on top of OH-469 and OH-470, which are both blocked and not on master, and they go on top of OH-449, which is open and not on master. On origin/master today core/avr has no compare output for any timer (cpu.h still says no mode drives OC1A or OC1B), so there is nothing for this to latch, and the last condition, that OH-469's PWM tests still pass, has no tests to run. Nothing was changed. Take it once OH-449, OH-469 and OH-470 have landed.
