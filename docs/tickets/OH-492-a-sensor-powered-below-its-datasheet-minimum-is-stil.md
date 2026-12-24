---
id: OH-492
title: A sensor powered below its datasheet minimum is still a device on the bench
status: in-progress
priority: P2
owner: worker/oh-492
created: '2026-12-24'
---

Found while fixing OH-481, and older than that change.

The bench (`readDevices` in `webui/static/circuit.js`) states a sensor as a device on the bus whatever its supply is. An MCP9808 with VDD on D1, and D1 driven low, is reported as "MCP9808 on the board's bus: SDA on D4, SCL on D5, 0 V supply", with no note. With VDD on the middle of a 100k/100k divider it is a device at 1.65 V, and the only note is about D1's digital input. The part's datasheet, Microchip DS25095A, gives an operating range of 2.7 V to 5.5 V (the edition and pages are cited in `tools/import_3d_model.py`, beside `input_high_ratio`).

Reproduced on 2026-12-24 on OH-481's branch `oh-481-owner` (05fc1728), with the `idles` helper of `tests/webui/test_circuit.py`.

What would be right: the part's catalogue entry carries its supply range with its citation, and the bench refuses a supply outside it with a sentence that names both voltages.

It will need `webui/static/circuit.js`, `webui/static/parts.js`, `tools/import_3d_model.py` and `tests/webui/test_circuit.py`. OH-161 claims all of them but `tools/import_3d_model.py` today, and OH-471, OH-476 and OH-481 have waiting patches on them, so this ticket names no touches. Take it after those land.

**Note 2026-12-25:** Skipped by the OH-490 batch, no code changed. The range belongs in the catalogue entry (webui/static/parts.js, fed by tools/import_3d_model.py) and the refusal in readDevices (webui/static/circuit.js, with tests in tests/webui/test_circuit.py). OH-161, in progress, claims all but tools/import_3d_model.py, and no unclaimed file can carry the fix. Still to take after OH-161 gives them back and the waiting patches of OH-471, OH-476 and OH-481 land.

**Note 2026-12-25:** The server's model already refuses part of this: webui/devices/mcp9808.py raises DeviceRefusal for VDD from VPOR up to the 2.7 V minimum and above 5.5 V (below VPOR it takes the part as unpowered). The open fault is the bench's own report in circuit.js; match the server's wording and bounds.

**Note 2026-12-25:** Taken. webui/static/circuit.js, webui/static/parts.js, tests/webui/test_circuit.py and tests/webui/test_bench_drive.py are still OH-161's, and tools/import_3d_model.py cannot land alone, because tests/webui/test_circuit.py holds the part's published numbers to an exact set. So nothing is claimed. The change is built and tested in a copy outside the repository, on origin/master and over the patches waiting for the same files.

## Milestones

- [ ] The MCP9808's catalogue entry carries 2.7 V and 5.5 V with a DS25095A page beside each, and both reach the bench through `electricalOf`, in tests that fail on the code before
- [ ] An MCP9808 with VDD on D1 driven low, and one on a 100k/100k divider at 1.65 V, are no device, and the reason and the note give the voltage and the range, in a test that fails on the code before
- [ ] A supply above 5.5 V is refused the same way, exactly 2.7 V and exactly 5.5 V are accepted, and the bench's bounds equal those of webui/devices/mcp9808.py, in tests
- [ ] The change applies over the patches waiting for the same files, or a branch holds the conflict resolved, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it
