---
id: OH-518
title: An LED with next to no voltage across it is told it is reversed, 0.00 V above
status: in-progress
priority: P2
owner: worker/oh-518
created: '2026-12-25'
---

Found in OH-486. `analyse` in webui/static/circuit.js tells an off diode that it is reversed for any voltage the wrong way, however small. Measured under node on the Uno supply the tests use (5 V): 1 Mohm from 5V to a node, 0.5 ohm from the node to GND, and an LED with its cathode on the node and its anode on GND. The LED is told "reversed: its cathode is 0.00 V above its anode, and a diode blocks that way". The voltage is 2.5 microvolts, and the sentence says it is reversed by nothing. It is so on master and after OH-486's patch, on whose random benches it is most of what is left: a leakage-size voltage reads as "reversed" at one value of a part and as "nothing is driving it" at another. Needs: a voltage that would be printed as 0.00 V is not called reversed. Done when a test in tests/webui/test_circuit.py gives this bench and one reversed by 0.01 V or more, which keeps its sentence, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [ ] `analyse` given the bench below (1 Mohm from 5V to a node, 0.5 ohm from it to GND, an LED with its cathode on the node and its anode on GND) does not call the LED reversed, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] The same test holds that an LED reversed by a voltage that prints as 0.01 V, and one reversed by the whole 5 V, keep the sentence with their voltage in it
- [ ] On random benches solved by the code before and after, the only reports that differ are off diodes that were told "reversed ... 0.00 V above", and none is left that says it
- [ ] The change and its test apply over each end of the circuit.js queue (OH-517, OH-522, OH-523 and OH-510 branches), and tests/webui/test_circuit.py fails nothing there that it does not already fail
- [ ] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where master does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
