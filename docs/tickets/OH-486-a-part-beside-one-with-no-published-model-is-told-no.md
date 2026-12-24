---
id: OH-486
title: A part beside one with no published model is told nothing is driving it, though
  a real value could light it
status: in-progress
priority: P2
owner: worker/oh-486
created: '2026-12-24'
---

Found in OH-483, by its reviewer. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, and withholds the currents beside it. A part that is off is still told why it is off, from that stood-in value. Measured under node on an ESP32-C3 supply (3.3 V): a buzzer with no model from 3V3_OUT to a node, a 2.2 V LED (30 ohm) from the node to GND, 1 kohm from the node to GND. The LED is "off", "no current: nothing is driving it". With 5 ohm in place of the buzzer the LED takes 31 mA, past its 30 mA maximum. With the LED turned round it is told "its cathode is 1.65 V above its anode", and with 5 ohm that is 3.28 V, so the voltage is made up too. The bench note says only that no current is reported. It is so before and after the patches of OH-474 and OH-483. Needs: a part whose answer the value of a part with no model could change says it cannot be answered for, as one beside an unknown pad does after OH-474, and a part that value cannot reach keeps its answer. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474 and OH-483: `moves` says which nodes that value reaches. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master, and the 'moves' of OH-474, which is blocked and unlanded. Nothing was changed. Take it once OH-161 gives those files up and OH-474 and OH-483 have landed.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483 and OH-482.

## Milestones

- [ ] `analyse` given the ticket's first bench (a buzzer with no model from 3V3 to a node, an LED and 1 kohm from it to GND) gives the LED no "nothing is driving it", and the bench with the LED turned round no "reversed" and no voltage, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] A part the value cannot reach (between two rails, behind a rail, or beside a part with no model that has one leg wired) keeps its answer, in a test, and every test in tests/webui/test_circuit.py passes
- [ ] On random benches, no part's answer is left that some value tried for a part with no model makes false, counted before and after
- [ ] The change applies over OH-474, OH-483 and OH-482 on origin/master, and over the patches waiting for the same files (OH-471's stack, OH-476, OH-481), failing nothing there that they do not already fail
- [ ] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it
