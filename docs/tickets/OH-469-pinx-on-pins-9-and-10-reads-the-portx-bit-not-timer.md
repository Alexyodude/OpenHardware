---
id: OH-469
title: PINx on pins 9 and 10 reads the PORTx bit, not timer 1's compare output
status: in-progress
priority: P2
owner: worker/oh-469
created: '2026-12-24'
touches:
- tests/avr/test_timer1_output.py
---

Left out of OH-449, whose change makes PINx read the compare output on the pads of timers 0 and 2 (pins 6, 5, 11 and 3) in the PWM modes. Pins 9 and 10 are OC1A and OC1B, and after analogWrite(9, 128) PINB bit 1 still reads its PORTB bit. Timer 1 is Timer16 in core/avr/cpu.h, a different mechanism with sixteen modes, some with TOP at ICR1, so it needs its own pads and its own reading of WGM13:0; Cpu::with_compare_outputs in OH-449's core/avr/cpu.cc is where the level goes in. OH-450's notes hold the table of what COM1x 01 does in each mode. Done when, with timer 1 in the 8-bit phase-correct mode analogWrite uses and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, a fast PWM mode with TOP at ICR1 has a test of the same kind, and a pad with COM 0 or with DDR clear reads its port or its pull-up. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. Every file it needs, core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, is claimed by OH-440 (in-progress), and it goes on top of OH-449, which is blocked and not on master (its change is on the local branch oh-449-owner and in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [ ] With timer 1 in mode 1, COM1A at 2 and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, and pin 10 follows OCR1B the same way: tests in tests/avr/test_timer1_output.py pass, and fail on the core as OH-449 leaves it.
- [ ] In fast PWM with TOP at ICR1 (mode 14), PINB bit 1 is high for OCR1A + 1 of the ICR1 + 1 ticks, and for the rest with COM1A at 3: a test in the same file passes, and fails without the change.
- [ ] Every other PWM mode of timer 1 is high for the ticks its own TOP gives, and a pad with COM 0, or with DDR clear, or in a mode that is not PWM reads its port or its pull-up: tests in the same file pass.
- [ ] The whole test suite and every checker of tools/checkall.py that runs here pass on the change on top of OH-449's.

**Note 2026-12-24:** Taken. OH-449 is not on master, and OH-443, OH-446 and OH-453 are ahead of both for the core files, so this ticket claims only its new test file. The change is written on OH-449's commit in a copy and does not land before it.
