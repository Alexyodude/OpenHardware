---
id: OH-444
title: 'The Uno joins the page bench: a button drawn on the page reaches digitalRead'
status: in-progress
priority: P2
owner: worker/oh-444
created: '2026-12-24'
---

Split out of OH-435, which gave the simulated Uno input pins and a board function that drives them, webui/boards/atmega328p.py's drive_gpio. It is not named drive_pins on purpose, as OH-350 records for the nRF52840: once a board has a drive_pins, webui/api.py offers it to the page, and the catalogue tests require a hold_volts, IO_MUX_PADS and a SUPPLY that states input_high_volts and input_low_volts. So a button wired on the page to an Uno does not reach the sketch yet. To do it: state VIH and VIL cited to the ATmega328P datasheet's DC characteristics, add hold_volts (or let api.py accept a board that converts no voltages, which the ADC ticket split out of OH-435 would supply), and rename drive_gpio to drive_pins. drive_gpio is keyed by HEADER's value, (port, bit), which is what api.py's drive_table already resolves to on this board, but IO_MUX_PADS and test_every_gpio_a_drive_resolves_is_a_pad_its_description_accepts must accept that. Then tests/webui/test_circuit.py's `seen.get("webui.boards.atmega328p") is False` becomes True, and the comment at webui/static/parts.js:21 that PINB, PINC and PIND return the stored zero is to be corrected; it has been out of date since OH-435. Done when, through webui/api.py, a drive on pin 2 of the Uno is what a compiled sketch's digitalRead(2) returns. OH-161 holds tests/webui/test_circuit.py, tests/webui/test_board_run.py, webui/api.py and webui/static/parts.js while this is filed, so take it once OH-161 is done.

## Milestones

- [ ] The Uno's `SUPPLY` states `input_high_volts` and `input_low_volts`, each cited to the ATmega328P datasheet's DC characteristics, and `test_the_bench_uses_the_boards_own_published_supply` passes
- [ ] The description has `drive_pins`, `hold_volts` and `IO_MUX_PADS`, keyed by `(port, bit)`, and the catalogue tests in tests/webui/test_board_run.py pass with no exception made for the Uno by name
- [ ] Through webui/api.py, a drive on pin 2 of the Uno is what a compiled sketch's `digitalRead(2)` returns, high, low and let go, and that test fails without the change
- [ ] `seen.get("webui.boards.atmega328p") is True` in tests/webui/test_circuit.py, and a button on the page's bench solves to a level on the Uno's pin 2
- [ ] webui/static/parts.js says what PINB, PINC and PIND read since OH-435
- [ ] `python tools/checkall.py` passes, or fails only where origin/master does
