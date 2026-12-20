---
id: OH-350
title: 'nRF52840 joins the page bench: drive_gpio becomes drive_pins with a cited
  supply and pad voltages'
status: open
priority: P2
created: '2026-12-03'
---

OH-274 gave the nRF52840 an IN register that reads each pin's input buffer, and a board function that drives pins from outside. It is named drive_gpio and not drive_pins on purpose: webui/api.py's BoardSession.drive offers a board's drive_pins to the page, and once a board has one the catalogue tests in tests/webui/test_board_run.py (hold_volts, IO_MUX_PADS) and tests/webui/test_circuit.py (SUPPLY with input_high_volts and input_low_volts) require the bench attributes this board does not state. To join the bench: state SUPPLY with VIH and VIL cited to the nRF52840 PS v1.7 (section 6.9 electrical specification), hold_volts and the pad table the bench reads, then rename drive_gpio to drive_pins with the signature api.py calls, and move tests/webui/test_nrf52840_gpio_in.py to the new name. Done when the page can hold an nRF52840 input pin and a firmware read of IN sees it, through api.py, with those catalogue tests passing.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2). When filed, webui/boards/nrf52840.py was lent to OH-274 and goes back to OH-279 when OH-274 lands, and tests/webui/test_board_run.py and tests/webui/test_circuit.py are OH-161's. When taken, it claims: webui/boards/nrf52840.py; tests/webui/test_nrf52840_gpio_in.py; tests/webui/test_board_run.py; tests/webui/test_circuit.py -- each lent by its holder at the time.

**Note 2026-12-20:** OH-318 batch skipped it: needs webui/boards/nrf52840.py (OH-279, open), tests/webui/test_board_run.py and tests/webui/test_circuit.py (OH-161, in-progress). Take it once those are done.
