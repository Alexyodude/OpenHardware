---
id: OH-492
title: A sensor powered below its datasheet minimum is still a device on the bench
status: open
priority: P2
created: '2026-12-24'
---

Found while fixing OH-481, and older than that change.

The bench (`readDevices` in `webui/static/circuit.js`) states a sensor as a device on the bus whatever its supply is. An MCP9808 with VDD on D1, and D1 driven low, is reported as "MCP9808 on the board's bus: SDA on D4, SCL on D5, 0 V supply", with no note. With VDD on the middle of a 100k/100k divider it is a device at 1.65 V, and the only note is about D1's digital input. The part's datasheet, Microchip DS25095A, gives an operating range of 2.7 V to 5.5 V (the edition and pages are cited in `tools/import_3d_model.py`, beside `input_high_ratio`).

Reproduced on 2026-12-24 on OH-481's branch `oh-481-owner` (05fc1728), with the `idles` helper of `tests/webui/test_circuit.py`.

What would be right: the part's catalogue entry carries its supply range with its citation, and the bench refuses a supply outside it with a sentence that names both voltages.

It will need `webui/static/circuit.js`, `webui/static/parts.js`, `tools/import_3d_model.py` and `tests/webui/test_circuit.py`. OH-161 claims all of them but `tools/import_3d_model.py` today, and OH-471, OH-476 and OH-481 have waiting patches on them, so this ticket names no touches. Take it after those land.

**Note 2026-12-25:** Skipped by the OH-490 batch, no code changed. The range belongs in the catalogue entry (webui/static/parts.js, fed by tools/import_3d_model.py) and the refusal in readDevices (webui/static/circuit.js, with tests in tests/webui/test_circuit.py). OH-161, in progress, claims all but tools/import_3d_model.py, and no unclaimed file can carry the fix. Still to take after OH-161 gives them back and the waiting patches of OH-471, OH-476 and OH-481 land.

**Note 2026-12-25:** The server's model already refuses part of this: webui/devices/mcp9808.py raises DeviceRefusal for VDD from VPOR up to the 2.7 V minimum and above 5.5 V (below VPOR it takes the part as unpowered). The open fault is the bench's own report in circuit.js; match the server's wording and bounds.
