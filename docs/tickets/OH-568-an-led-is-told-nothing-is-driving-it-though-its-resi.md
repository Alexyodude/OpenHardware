---
id: OH-568
title: An LED is told nothing is driving it, though its resistors' tolerance could
  light it
status: in-progress
priority: P2
owner: worker/oh-568
created: '2026-12-25'
---

Found in OH-550, which does the same for the drop of an LED, and measured on its change. `analyse` in webui/static/circuit.js solves each resistor and each half of a trimmer at the top of its tolerance band (`RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` in tools/import_3d_model.py: 220 ohm +-5% as 231, 5 kohm +-10% as 5500), and `mayCarry` there varies the pins and the LEDs only. Across a divider the most voltage is with one resistor at its bottom and the other at its top, so an LED can be told "off" that those resistors can light.

Measured under node on the Uno supply the tests use: an LED (1.8 to 2.2 V) from a node to GND, 330 ohm +-5% from 5V to the node and 180 ohm +-5% from the node to GND. As the page solves it, 346.5 and 189 ohm, the node is at 1.76 V and the LED is told "no current: nothing is driving it". With the upper one at 313.5 ohm the node is at 1.88 V, over the 1.8 V the LED may need, and OH-550's own answer there is "a lower drop may light it". The page has only 220 ohm resistors and 5 kohm trimmers, so it is inferred that it takes several in series or side by side to get near the edge.

OH-529 is the same tolerance for the "at least" figures. Its patch brings the bottom of each band to circuit.js (`leastOhms`) and solves a resistance as a diode of no drop, which may serve here too.

Done when a test in tests/webui/test_circuit.py gives the 330 and 180 ohm bench and fails on the code before; one gives an LED that no value in the bands can light, which stays "off"; and random benches over the bands give no false "off". Take it after OH-529 and OH-550. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. It needs webui/static/circuit.js, which OH-161 (in progress) claims, and tests/webui/test_circuit.py, which OH-536 (in progress) claims, both read with tickets owner today. It also says to go after OH-529 and OH-550, and both are still blocked.

**Note 2026-12-25:** Taken. webui/static/circuit.js is still OH-161's and tests/webui/test_circuit.py OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files (OH-529 and OH-550 last).

## Milestones

- [ ] A test in tests/webui/test_circuit.py gives the 330 and 180 ohm bench: the LED is not told "off", and its reason says a resistor at another value in its tolerance may light it. It fails on the code before
- [ ] A test gives an LED that no value in the bands can light, which stays "off", and dark LEDs of a matrix with real resistors stay "off" too
- [ ] On random benches solved at the ends of every resistor's, trimmer half's and LED's band and at points between, no part is told it is off, or that no current flows, where one of those solves gives it one, with the count from before the change beside it
- [ ] All of tests/webui passes with the change, or fails only where its base does, and tests/webui/test_circuit.py passes over the other branches waiting for the same files
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it
