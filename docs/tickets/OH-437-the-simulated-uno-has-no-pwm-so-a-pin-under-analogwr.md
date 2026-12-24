---
id: OH-437
title: The simulated Uno has no PWM, so a pin under analogWrite says nothing about
  its duty
status: in-progress
priority: P2
owner: worker/oh-437
created: '2026-12-24'
touches:
- tests/avr/test_pwm.py
- tests/avr/arduino/pwm6.cpp
- webui/static/board3d-panel.js
- webui/static/emulator.css
- tests/webui/test_board3d.py
- webui/boards/atmega328p.py
---

Split out of OH-435. analogWrite(pin, value) for a value of 1 to 254 hands the pad to a timer's compare output (OC0A/B, OC1A/B, OC2A/B; TIMER_PINS in webui/boards/atmega328p.py names the six pins). core/avr models no compare output, so pin_states answers `unknown` for that pad, on purpose (OH-71), and a dimmed LED cannot be drawn. analogWrite of 0 and 255 already work, because Arduino turns those into digitalWrite. Decide first whether the page wants a duty cycle or the waveform: a duty read from OCRnx and the mode bits needs no compare unit at all, and may be the thinnest slice. Pins 5 and 6 are timer 0, which is modelled; 9 and 10 need timer 1 and 3 and 11 need timer 2, each its own ticket split out of OH-435. PINx on such a pad reads its PORTx bit since OH-435, and that must follow the compare output here. Done when analogWrite(6, 128) reports a duty of 129/256 for pin 6, which is fast PWM on timer 0, and the panel shows something better than `unknown`. Files it needs: webui/boards/atmega328p.py, core/avr, webui/api.py's pin view and the page's pin panel.

## Milestones

- [ ] On the simulated Uno, the registers analogWrite(6, 128) writes report a duty of 129/256 for pin 6, and the inverting mode, a stopped clock and the modes that are not PWM each give their own answer: tests/avr/test_pwm.py passes, and fails on the board as it was.
- [ ] A compiled Arduino sketch calling analogWrite(6, 128) reports 129/256 for pin 6: its test passes where a compiler is, and says SKIPPED where none is.
- [ ] The pin panel writes the duty in the row of a pad that has one, and keeps its present words for every other pad: a test in tests/webui/test_board3d.py runs the panel and passes, and fails on the panel as it was.
- [ ] The duty reaches the panel from a running board, through the state poll and the pin view: a test over webui/api.py passes, and fails without the change.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master.
