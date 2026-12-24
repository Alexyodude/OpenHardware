---
id: OH-438
title: The simulated Uno has no timer 1, so nothing built on its interrupts or its
  count runs
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. Timer 1's registers (TCCR1A/B, TCNT1, OCR1A/B, ICR1, TIMSK1, TIFR1) are plain bytes in core/avr: TCNT1 never advances and no TIMER1 interrupt is raised, so the Servo library, a sketch with ISR(TIMER1_COMPA_vect), and one timing with TCNT1 all do nothing and report no error. It is 16 bits wide, and reading or writing it goes through the TEMP byte in high-then-low or low-then-high order, which the 8-bit timers do not have. Better after the timer 2 ticket split out of OH-435, which makes room for a second timer. Done when a compiled sketch with a TIMER1_COMPA handler toggles a pin at the rate its OCR1A and prescaler ask for, and a read of TCNT1 in two bytes is consistent. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
