---
id: OH-458
title: The simulated Uno's ADC does not see a pull-up or a pad the sketch drives
status: in-progress
priority: P2
owner: worker/oh-458
created: '2026-12-24'
touches:
- tests/avr/test_pad_level.py
---

Found in OH-440. On the ATmega328P the ADC and the port look at one pad, so analogRead(A0) after pinMode(A0, INPUT_PULLUP) reads near 1023 with nothing wired, and so does a pad the sketch itself drives high. Here webui/boards/atmega328p.py keeps drive_gpio (levels) and hold_volts (voltages) as separate statements, and the ADC converts what hold_volts said and 0 for a pad it left out, whatever PORTC and DDRC hold. Its docstring says so. A sketch that reads a button or a resistor ladder on an analog pin through the pull-up gets 0. The other way round too: a pad held at 5 V with hold_volts still reads low through digitalRead. Needs: one answer for a pad from both sides, and a stated rule for a voltage between the logic thresholds. Decide where it lives: the core knows the direction and output registers, and only the board knows volts. Done when a compiled sketch's analogRead(A0) with the pull-up on and nothing held reads 1023, and digitalRead(A0) with 5 V held reads high. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master. It also asks for a choice not yet made (where the one answer for a pad lives, and the rule between the logic thresholds).

## Milestones

- [ ] On the bare core, PINx and the ADC give one answer for a pad that is an output, pulled up, held at a level, held at a voltage, or open; the test fails without the change
- [ ] A voltage between the input levels has a written rule, and a test holds both sides to it
- [ ] The new core calls refuse what they cannot mean: an unmapped port, an address 0x10000 off, a ninth pin
- [ ] A compiled sketch's `analogRead(A0)` with the pull-up on and nothing held prints 1023, and its `digitalRead(A0)` with 5 V held prints 1
- [ ] `tests/avr`, the full suite and `tools/checkall.py` show nothing new, and a reviewer who did not write it approves
