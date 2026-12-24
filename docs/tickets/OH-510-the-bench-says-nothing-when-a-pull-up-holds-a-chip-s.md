---
id: OH-510
title: The bench says nothing when a pull-up holds a chip's pad above its own supply
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-493. When something outside holds an input or bus pad above the chip's supply, the page's bench says nothing about it. The ESP32-C3's pads take at most VDD + 0.3 V, 3.6 V on these boards (datasheet v2.5, Table 5-4, p.56, `High-level input voltage` max), so a pull-up to the 5V pad is past what the chip is published to take. The bench reads the pad as high and its note stays empty.

Reproduced on 2026-12-24 on OH-493's branch `oh-493-over-481`, with the test's ESP32-C3 board:

- 4.7k from D4 to 5V, D4 an input: D4 reads "high" at 5 V, note null.
- 4.7k from D4 and from D5 to 5V beside an MCP9808, on its bus: the sensor is a device at 5 V and at 3.3 V, note null.

It was not run on plain master, where the solver does not yet have the patches that branch stands on.

What it takes: a figure for each chip that publishes one, beside `input_high_volts` in its `SUPPLY` and cited the same way (`webui/boards/esp32c3.py`, `esp32c5.py`, `esp32c6.py`, `samd21.py`, `atmega328p.py`, each from its own datasheet), and a sentence from `analyse` in `webui/static/circuit.js` where a pad is held past it. A chip that publishes none gets no sentence. The board modules cite v2.4 of the C3's datasheet; read the figure in the edition you cite.

OH-161 claims `webui/static/circuit.js`, `tests/webui/test_circuit.py` and ESP32 board modules today, so this ticket names no touches. Take it after OH-161 gives them back and the waiting patches on circuit.js land.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: waits for OH-161, which is in progress and claims webui/static/circuit.js, tests/webui/test_circuit.py and the ESP32 board modules, and for the patches waiting on circuit.js. It is also more than one slice: a cited figure in five board modules and a new sentence from analyse. Nothing was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
