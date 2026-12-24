---
id: OH-430
title: Uno sketches stop on bst, bld, the fractional multiplies, wdr, break and sleep,
  which the ATmega328P has
status: done
priority: P1
created: '2026-12-24'
touches:
- core/avr/exec.cc
- core/avr/cpu.h
- core/avr/cpu.cc
- tools/gen_avr_corpus.mjs
- tests/avr/corpus/isa.json
- tests/avr/test_conformance.py
- tests/avr/test_datasheet_edges.py
- tests/avr/test_arduino_sketch.py
- tests/avr/arduino/maths.cpp
- webui/boards/atmega328p.py
---

Signed / and %, float printing, sqrt(), map(), random() and snprintf("%d") all stop the simulated Uno with 'no implementation for 0xfa..', which is bst. core/avr/exec.cc refused it, bld, fmul, fmuls, fmulsu, wdr, break and sleep on purpose; the part has all eight.

**Note 2026-12-24:** All eight execute, held to avr8js where it can answer and to the manual (DS40002198B) and datasheet (7810D) where it cannot: avr8js 0.21.0 inverts Z after fmulsu, and runs sleep and break as words that only move the PC. sleep works in idle mode with the timer 0 interrupt on; any sleep nothing modelled could end still refuses. A compiled Arduino sketch now prints signed / and %, map, random, a float, sqrt, bitRead and snprintf. Left for other tickets: tone() needs timer 2, and a watchdog reset, digitalRead and PWM are still unmodelled.

**Note 2026-12-24:** An independent Opus review compared all 65,536 first words with avr-objdump and all 196,608 fmul operand pairs with a separate formula, and found no defect. Its corrections to two comments and the ticket number (this was OH-418 on its branch) are in.
