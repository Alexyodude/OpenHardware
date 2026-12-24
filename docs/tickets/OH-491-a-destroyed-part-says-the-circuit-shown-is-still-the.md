---
id: OH-491
title: A destroyed part says the circuit shown is still the intact one, but it is
  solved without that part
status: in-progress
priority: P2
owner: worker/oh-491
created: '2026-12-24'
---

Found in OH-482. `analyse` in webui/static/circuit.js leaves a part marked `destroyed` out of the solve (the `wired` set, and what is built from it), while the reason it gives for that part says "the circuit shown here is still the intact one". Measured under node on master, on an Uno supply (5 V, 40 ohm source). (1) 13 high and a bare 2.2 V LED (30 ohm) from 13 to GND: the note says "Pin 13 carries at least 40 mA, past the 20 mA ...". The same LED with `destroyed: true`: the note becomes "Drag from a pad to a terminal. A part needs a complete circuit ...", as if nothing were wired. (2) 13 high, 22 ohm from 13 to GND, and an LED from A0 to 13 with A0 high: the resistor is told pin 13 carries at least 76 mA with the LED intact, and at least 81 mA with it destroyed, the figure without the LED. So one of the two is wrong: the sentence, or the solve. A choice is needed first: solve with the destroyed part in place, as the sentence says, or say that the circuit shown is the one without it, which is not known to be what a burnt part does either. Needs: the reason a destroyed part gives and the circuit solved for the rest of the bench agree, and a bench whose only part is destroyed is not told that nothing is wired. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it. The patches of OH-474, OH-483 and OH-482 wait for the same files and do not change this.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, on origin/master and over the patches waiting for the same files.

## Milestones

- [ ] `analyse` given the ticket's first bench with the LED `destroyed` (13 high, one LED from 13 to GND) does not say that nothing is wired, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] `analyse` given the ticket's second bench (22 ohm from 13 to GND, an LED from A0 to 13) gives the resistor the circuit that the destroyed LED's own reason names, in a test that fails on the code before
- [ ] A destroyed part keeps its verdict, its reason and no current on every path (no supply, two rails joined, a circuit that does not settle), and every test already in tests/webui/test_circuit.py passes
- [ ] The change applies over the patches waiting for the same files, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it
