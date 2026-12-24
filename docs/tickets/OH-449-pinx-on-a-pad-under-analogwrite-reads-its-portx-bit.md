---
id: OH-449
title: PINx on a pad under analogWrite reads its PORTx bit, not the compare output
status: in-progress
priority: P2
owner: worker/oh-449
created: '2026-12-24'
touches:
- tests/avr/test_compare_output.py
---

Split out of OH-437, whose ticket asked for it. On the simulated Uno a pad that timer 0 drives (pins 5 and 6 with their COM bits set in TCCR0A and DDR set) reads its PORTx bit through PINx since OH-435, so digitalRead(6) after analogWrite(6, 128) answers 0 however often it is asked, unless PORTD bit 6 was set before; on the part it follows the waveform. It needs a compare unit in core/avr: timer 0 there counts one sawtooth at a fixed rate whatever WGM and CS say, so TCNT0 against OCR0x is not enough and phase-correct PWM cannot be had from it. OH-436 adds a compare match and a prescaler for timer 2, so take this after it. pin_duties in webui/boards/atmega328p.py already reads the mode, the clock and the COM bits, and says which pads have a waveform. Done when, on a board running fast PWM at OCR0A = 128, PIND bit 6 read across one period is high for 129 of 256 timer counts, phase-correct PWM gives 128 of 255, and a pad with COM 0 still reads its port. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-436 and OH-445 are working in, and webui/boards/atmega328p.py.

**Note 2026-12-24:** Skipped by the OH-449 batch run. Two reasons. The files it needs, core/avr/{cpu.h,cpu.cc,exec.cc} and webui/boards/atmega328p.py, are claimed by OH-438 (in-progress), and OH-441, OH-440, OH-439, OH-443 and OH-446 claim them after it in the order their notes record. And it is more than a P3: timer 0 in core/avr still never reads TCCR0A or TCCR0B (see the note above struct Timer in cpu.h), so before there is a compare output to read, timer 0 has to take its mode and prescaler from those registers, which also changes what millis() rests on.

## Milestones

- [ ] Timer 0 follows TCCR0A and TCCR0B: with the clock select at 0 TCNT0 holds, and it counts one per 8 instructions at /8.
- [ ] In fast PWM at OCR0A = 128, PIND bit 6 is high for 129 of the 256 counts, and low for 129 with COM0A = 3.
- [ ] In phase-correct PWM at OCR0A = 128, PIND bit 6 is high for 128 of 255, and the two ends, 0 and 255, are constant.
- [ ] With COM 0, or with the DDR bit clear, the pad still reads its port or its pull-up.
- [ ] `millis()`, `delay()` and the compiled sketches of tests/avr still pass at the rates they pass at now.
