---
id: OH-518
title: An LED with next to no voltage across it is told it is reversed, 0.00 V above
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-486. `analyse` in webui/static/circuit.js tells an off diode that it is reversed for any voltage the wrong way, however small. Measured under node on the Uno supply the tests use (5 V): 1 Mohm from 5V to a node, 0.5 ohm from the node to GND, and an LED with its cathode on the node and its anode on GND. The LED is told "reversed: its cathode is 0.00 V above its anode, and a diode blocks that way". The voltage is 2.5 microvolts, and the sentence says it is reversed by nothing. It is so on master and after OH-486's patch, on whose random benches it is most of what is left: a leakage-size voltage reads as "reversed" at one value of a part and as "nothing is driving it" at another. Needs: a voltage that would be printed as 0.00 V is not called reversed. Done when a test in tests/webui/test_circuit.py gives this bench and one reversed by 0.01 V or more, which keeps its sentence, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
