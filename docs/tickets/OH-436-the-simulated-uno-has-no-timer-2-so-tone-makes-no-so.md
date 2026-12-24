---
id: OH-436
title: The simulated Uno has no timer 2, so tone() makes no sound
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. core/avr maps one timer, timer 0, and only its overflow. Arduino's tone() uses timer 2 in clear-on-compare mode and toggles the pin in the TIMER2_COMPA interrupt (cores/arduino/Tone.cpp: OCR2A, TCCR2A, TCCR2B, and OCIE2A in TIMSK2), so on the simulated Uno the pin never moves and tone(pin, frequency, duration) never ends by itself. Needs: a second timer beside timer 0 in core/avr (cpu.h's Timer says a second interrupt source is where that struct is generalised), a compare match, the prescaler read from TCCR2B, and vectors taken in priority order. Done when a compiled sketch calling tone() toggles its pin at the requested frequency in this model's virtual time, and stops after its duration. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
