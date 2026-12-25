---
id: OH-458
title: The simulated Uno's ADC does not see a pull-up or a pad the sketch drives
status: in-progress
priority: P2
owner: worker/oh-458
created: '2026-12-24'
touches:
- tests/avr/test_pad_level.py
- tests/avr/arduino/pad.cpp
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/test_ports.py
- tests/avr/test_watchdog.py
- tests/avr/test_power_down.py
- webui/boards/atmega328p.py
---

Found in OH-440. On the ATmega328P the ADC and the port look at one pad, so analogRead(A0) after pinMode(A0, INPUT_PULLUP) reads near 1023 with nothing wired, and so does a pad the sketch itself drives high. Here webui/boards/atmega328p.py keeps drive_gpio (levels) and hold_volts (voltages) as separate statements, and the ADC converts what hold_volts said and 0 for a pad it left out, whatever PORTC and DDRC hold. Its docstring says so. A sketch that reads a button or a resistor ladder on an analog pin through the pull-up gets 0. The other way round too: a pad held at 5 V with hold_volts still reads low through digitalRead. Needs: one answer for a pad from both sides, and a stated rule for a voltage between the logic thresholds. Decide where it lives: the core knows the direction and output registers, and only the board knows volts. Done when a compiled sketch's analogRead(A0) with the pull-up on and nothing held reads 1023, and digitalRead(A0) with 5 V held reads high. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master. It also asks for a choice not yet made (where the one answer for a pad lives, and the rule between the logic thresholds).

## Milestones

- [x] On the bare core, PINx and the ADC give one answer for a pad that is an output, pulled up, held at a level, held at a voltage, or open; the test fails without the change
- [x] A voltage between the input levels has a written rule, and a test holds both sides to it
- [x] The new core calls refuse what they cannot mean: an unmapped port, an address 0x10000 off, a ninth pin
- [x] A compiled sketch's `analogRead(A0)` with the pull-up on and nothing held prints 1023, and its `digitalRead(A0)` with 5 V held prints 1
- [x] `tests/avr`, the full suite and `tools/checkall.py` show nothing new, and a reviewer who did not write it approves

**Note 2026-12-24:** Decided, and confirmed by an opus critic. The core resolves
the pad, because only it has DDRx and PORTx, and the board turns volts into codes
and levels, because only it has the volts. `Cpu::pin_levels` answers for PINx and
for the ADC. The first of these that applies decides:

1. DDRx set: the PORTx bit, or the level of a timer that drives the pad.
2. A voltage held with `hold_volts`: high from 3.0 V, low up to 1.5 V. Those are
   0.6 and 0.3 of VCC, from DS40002061B, Table 30-1, page 322. The ADC converts
   the voltage itself.
3. A level held with `drive_gpio`.
4. The pull-up.
5. Nothing: low, and 0.

**A voltage between the two input levels** converts to its own code, and reads
through PINx as an open pad does: its pull-up, or low. The datasheet promises
neither. This is what the page's bench already gives, since `readInputs` in
webui/static/circuit.js calls such a pad open.

**Note 2026-12-24:** What was run on the patch: the full suite and every checker
of `tools/checkall.py` that can run without a PICSimLab source checkout, with no
failure. A compiled sketch prints 1023 for `analogRead(A0)` with the pull-up on,
and 1 for `digitalRead(A0)` with 5 V held. Without the change every test of
tests/avr/test_pad_level.py fails but one,
`test_the_page_s_two_statements_agree_in_either_order`, which guards an order
that already worked.

**Note 2026-12-24:** An opus architect agent approved the change twice, first on
OH-440's older commit and then as carried onto the one with the EEPROM. Its small
wording points are in the patch.

**Note 2026-12-24:** For the tickets behind this one. OH-446's pin interrupts
have to look for an edge in `hold_port` as well as in `drive_port`, since a held
voltage now moves PINx. A resistor ladder that leans on the pull-up is still
wrong on the page: the bench solves the circuit without the pull-up in it, so it
posts the voltage the resistors alone give. That is OH-471.

**Note 2026-12-24:** Landing came back once. The claim check refused OH-471's
new file while OH-458 was the ticket named, because a ticket's own file belongs
to that ticket. OH-471 now lands first, in a push of its own, checked under its
own id.

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done, OH-440 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-452 holds core/avr and the board file and is about to land; the patch is carried onto its commit meanwhile, and OH-456 has been asked to come after.

**Note 2026-12-25:** Carried onto OH-452 and OH-464, with ABI 18. Two things are
new since the patch that stood here. A pin interrupt sees the edge a held voltage
makes, so OH-446's half of the note above is done and
`test_a_held_voltage_that_changes_the_level_is_an_edge` holds it. And the
watchdog test that held codes with `hold_adc` after `board.install` now holds the
voltage first, because a channel with a pad uses its code only while a voltage is
held there.

**Note 2026-12-25:** What was run: the full suite on this change over OH-464,
with no failure, and the checkers that need no PICSimLab source. check_layering,
check_board_contract and check_part_schemas skip here for want of one. With the
old input rule 10 tests fail, with the ADC's look at the pad taken out 11 do, and
with the edge check taken out of `hold_port` one does. An opus architect agent
approved the change, after three comments it found out of date were put right.
