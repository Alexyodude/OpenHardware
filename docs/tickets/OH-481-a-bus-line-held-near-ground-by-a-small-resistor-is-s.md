---
id: OH-481
title: A bus line held near ground by a small resistor is still reported as a device
status: in-progress
priority: P2
owner: worker/oh-481
created: '2026-12-24'
---

Found in OH-476, with that fix applied. `readDevices` in webui/static/circuit.js decides a bus line by its wires alone, so a small resistor from the line to a rail is not looked at. Measured with `analyse` under node: the MCP9808 bench of tests/webui/test_circuit.py with the 220 ohm resistor (231 ohm in its model) from D4 to GND still gives the device, "SDA on D4", with no note. A board with a pull-up of kilohms on that line would have it held near ground, so it never reads high and nothing answers (reasoned, not measured). Needs: a line that its resistors hold below the logic-high level gives no device and a reason naming the line, with the level and the pull-up taken from a cited source, and a line pulled up to 3.3 V is still a device. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. OH-471 puts the own pull-ups of the pads on the bench, and OH-476 checks for a rail in the same loop, so take this after both.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-471 and OH-476, which the text above says to take it after, are both blocked. Take it once OH-161 has given those two files back and OH-471 and OH-476 have landed.

## Milestones

- [ ] A test in tests/webui/test_circuit.py puts the 220 ohm resistor from D4 to GND beside the MCP9808 and gets no device and a reason naming SDA, its voltage and the level it has to reach, and it fails on the code before
- [ ] The same holds for SCL, and the bench note says it, shown by a test that fails on the code before
- [ ] A line pulled up to 3.3 V through a resistor, a bare line, and a line with a resistor to ground too large to hold it below the level are each still a device, shown by tests
- [ ] The level and the pull-up are read from values that carry a cited source, and no new number is written into circuit.js
- [ ] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] A reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-471 and OH-476.
