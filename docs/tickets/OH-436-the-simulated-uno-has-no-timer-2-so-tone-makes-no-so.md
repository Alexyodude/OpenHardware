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
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/exec.cc
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
- tests/avr/test_datasheet_edges.py
- tests/avr/test_usart.py
---

Split out of OH-435. core/avr maps one timer, timer 0, and only its overflow. Arduino's tone() uses timer 2 in clear-on-compare mode and toggles the pin in the TIMER2_COMPA interrupt (cores/arduino/Tone.cpp: OCR2A, TCCR2A, TCCR2B, and OCIE2A in TIMSK2), so on the simulated Uno the pin never moves and tone(pin, frequency, duration) never ends by itself. Needs: a second timer beside timer 0 in core/avr (cpu.h's Timer says a second interrupt source is where that struct is generalised), a compare match, the prescaler read from TCCR2B, and vectors taken in priority order. Done when a compiled sketch calling tone() toggles its pin at the requested frequency in this model's virtual time, and stops after its duration. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, timer 2 counts at the rate TCCR2B's prescaler asks for, stands still with no clock selected, and in clear-on-compare mode wraps at OCR2A: tests/avr/test_timer2.py passes, and fails on the core as it was.
- [x] A timer 2 compare match sets OCF2A, takes the TIMER2_COMPA vector when OCIE2A and I are set, and goes ahead of a timer 0 overflow pending at the same time, which is then taken next: tests in tests/avr/test_timer2.py pass.
- [x] A compiled Arduino sketch calling tone(pin, frequency, duration) toggles its pin at the requested frequency in this model's virtual time and stops after its duration: tests/avr/test_tone.py passes, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins. This ticket claims only its new test files until OH-435 is done; its core change is built in the meantime and rebased onto OH-435's, and does not land before it.

**Note 2026-12-24:** The change is written and committed on branch oh-436, and waits for its files. Timer 2 is a second counter in core/avr with its own prescaler list, OCR2A and OCR2B, and every interrupt source is now a row in one list sorted by vector, which decides who goes first and which flag a vector clears. The first three milestones are ticked from this commit: tests/avr passes on it, and none of test_timer2.py or test_tone.py passes on the core as it was. Agreed landing order, because all of these edit the same files: OH-445 (cpu.cc), OH-437 (the board file), OH-442 (the TWI, ABI 6), then this one at ABI 7, then OH-438 (timer 1, ABI 8). A trial merge of the four in a scratch clone passes all of tests/avr. This ticket claims the core and board files once those three are done.

**Note 2026-12-24:** Rebased onto OH-435, OH-445, OH-437 and OH-442, the binding at ABI 7. The whole suite and every row of tools/checkall.py pass on it, which is milestone 4, and a second review approved it. Known limits, each in core/avr/cpu.h or the board file: OC2A and OC2B are not driven, OCR2A and OCR2B are not double buffered, and ASSR, GTCCR and PRR do nothing to timer 2. Tone.cpp keeps twice the frequency in sixteen bits, so on the part as here a timed note above 32,767 Hz stops early. OH-438 (timer 1, ABI 8) is next in these files.
