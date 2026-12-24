---
id: OH-476
title: A bus sensor whose data pin is also wired to ground is still reported as a
  device
status: in-progress
priority: P2
owner: worker/oh-476
created: '2026-12-24'
---

Found in OH-460. `readDevices` in webui/static/circuit.js finds the pads a sensor's SDA and SCL reach with `padsOn`, which skips the rails. So an MCP9808 whose SDA is on D4 and is also wired to GND is reported to the board as a working device, with no note, and the sketch reads a temperature. On the board that line is held low and nothing answers. Needs: a bus line on a net with a rail gives no device, and the part says why. Done when a test in tests/webui/test_circuit.py gives that bench and gets no device and a reason naming the rail, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

## Milestones

- [ ] A test in tests/webui/test_circuit.py wires an MCP9808's SDA to D4 and to GND and gets no device and a reason naming GND, and it fails on the code before
- [ ] The same holds for SCL, and for a line wired to a supply rail, each shown by a test that fails on the code before
- [ ] A sensor whose lines reach only their two pads is still stated: every test that was in tests/webui/test_circuit.py passes unchanged
- [ ] The patch in this ticket applies to origin/master with `git apply --3way`, and tests/webui and `tools/checkall.py` there fail nothing that origin/master does not
- [ ] An opus reviewer has read the patch against this ticket and approved it
