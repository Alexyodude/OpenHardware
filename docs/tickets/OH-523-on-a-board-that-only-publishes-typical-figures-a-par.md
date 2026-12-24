---
id: OH-523
title: On a board that only publishes typical figures, a part is told at least a current
  that a weaker pin would undercut
status: in-progress
priority: P2
owner: worker/oh-523
created: '2026-12-25'
---

Found in OH-516 by its reviewer. It is so with OH-500's patch, with or without OH-516's. `analyse` in webui/static/circuit.js says "at least" of a part between a rail and a node that has no pin of its own, on a board whose `supply` is `typical`. A typical pin may be weaker than its figure as well as stronger, so that is not a minimum. Measured under node on the ESP32-C3 the tests use (3.3 V, 33 ohm source, 35.4 ohm sink, typical), D10 high, D9 low, D1 input: LED (2.2 V, 30 ohm) from 3V3_OUT to D1, 10 ohm from D1 to GND, a second LED from D9 to D1, 10 ohm from D10 to D9. The first LED solves as 26.96 mA with D10 as strong as OH-500 allows, and is told "at least 27 mA through it" (26 once OH-514 rounds it down). With D9's sink also at twice its resistance, D9 rises, the second LED lights and the first solves as 25.25 mA. OH-500 tries the pins stronger and never weaker. Needs: where a typical pin being weaker can lower a part's current, the figure is said as typical ("about") or not at all, and a part no typical pin can move still gets "at least". Done when a test in tests/webui/test_circuit.py gives this bench and one no pin can move, and fails on the code before. Take it after OH-516. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] A new test in tests/webui/test_circuit.py gives the bench above: on the typical board the first LED is told no "at least" figure that a weaker pin undercuts, and the test fails on the code before
- [ ] A test gives a part on a typical board that no pin can move, which still gets "at least", and the same bench on a board with worst-case figures keeps its words
- [ ] On random benches with a typical supply, no "at least" and no "destroyed" is left that some weaker or stronger pin makes false, counted before and after
- [ ] The change applies over the patches it stands on, OH-516's last, and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] All of tests/webui passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.
