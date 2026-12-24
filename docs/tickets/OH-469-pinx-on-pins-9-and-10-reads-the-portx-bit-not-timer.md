---
id: OH-469
title: PINx on pins 9 and 10 reads the PORTx bit, not timer 1's compare output
status: open
priority: P2
created: '2026-12-24'
---

Left out of OH-449, whose change makes PINx read the compare output on the pads of timers 0 and 2 (pins 6, 5, 11 and 3) in the PWM modes. Pins 9 and 10 are OC1A and OC1B, and after analogWrite(9, 128) PINB bit 1 still reads its PORTB bit. Timer 1 is Timer16 in core/avr/cpu.h, a different mechanism with sixteen modes, some with TOP at ICR1, so it needs its own pads and its own reading of WGM13:0; Cpu::with_compare_outputs in OH-449's core/avr/cpu.cc is where the level goes in. OH-450's notes hold the table of what COM1x 01 does in each mode. Done when, with timer 1 in the 8-bit phase-correct mode analogWrite uses and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, a fast PWM mode with TOP at ICR1 has a test of the same kind, and a pad with COM 0 or with DDR clear reads its port or its pull-up. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. Every file it needs, core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, is claimed by OH-440 (in-progress), and it goes on top of OH-449, which is blocked and not on master (its change is on the local branch oh-449-owner and in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.
