---
id: OH-449
title: PINx on a pad under analogWrite reads its PORTx bit, not the compare output
status: in-progress
priority: P3
owner: worker/oh-449-batch
created: '2026-12-24'
touches:
- tests/avr/test_compare_output.py
---

Split out of OH-437, whose ticket asked for it. On the simulated Uno a pad that timer 0 drives (pins 5 and 6 with their COM bits set in TCCR0A and DDR set) reads its PORTx bit through PINx since OH-435, so digitalRead(6) after analogWrite(6, 128) answers 0 however often it is asked, unless PORTD bit 6 was set before; on the part it follows the waveform. It needs a compare unit in core/avr: timer 0 there counts one sawtooth at a fixed rate whatever WGM and CS say, so TCNT0 against OCR0x is not enough and phase-correct PWM cannot be had from it. OH-436 adds a compare match and a prescaler for timer 2, so take this after it. pin_duties in webui/boards/atmega328p.py already reads the mode, the clock and the COM bits, and says which pads have a waveform. Done when, on a board running fast PWM at OCR0A = 128, PIND bit 6 read across one period is high for 129 of 256 timer counts, phase-correct PWM gives 128 of 255, and a pad with COM 0 still reads its port. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-436 and OH-445 are working in, and webui/boards/atmega328p.py.
