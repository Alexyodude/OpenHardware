---
id: OH-436
title: The simulated Uno has no timer 2, so tone() makes no sound
status: in-progress
priority: P2
owner: worker/oh-436
created: '2026-12-24'
touches:
- tests/avr/test_timer2.py
- tests/avr/test_tone.py
- tests/avr/arduino/tone.cpp
---

Split out of OH-435. core/avr maps one timer, timer 0, and only its overflow. Arduino's tone() uses timer 2 in clear-on-compare mode and toggles the pin in the TIMER2_COMPA interrupt (cores/arduino/Tone.cpp: OCR2A, TCCR2A, TCCR2B, and OCIE2A in TIMSK2), so on the simulated Uno the pin never moves and tone(pin, frequency, duration) never ends by itself. Needs: a second timer beside timer 0 in core/avr (cpu.h's Timer says a second interrupt source is where that struct is generalised), a compare match, the prescaler read from TCCR2B, and vectors taken in priority order. Done when a compiled sketch calling tone() toggles its pin at the requested frequency in this model's virtual time, and stops after its duration. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [ ] In core/avr, timer 2 counts at the rate TCCR2B's prescaler asks for, stands still with no clock selected, and in clear-on-compare mode wraps at OCR2A: tests/avr/test_timer2.py passes, and fails on the core as it was.
- [ ] A timer 2 compare match sets OCF2A, takes the TIMER2_COMPA vector when OCIE2A and I are set, and goes ahead of a timer 0 overflow pending at the same time, which is then taken next: tests in tests/avr/test_timer2.py pass.
- [ ] A compiled Arduino sketch calling tone(pin, frequency, duration) toggles its pin at the requested frequency in this model's virtual time and stops after its duration: tests/avr/test_tone.py passes, and fails on the core as it was.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins. This ticket claims only its new test files until OH-435 is done; its core change is built in the meantime and rebased onto OH-435's, and does not land before it.
