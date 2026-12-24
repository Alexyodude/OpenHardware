---
id: OH-529
title: A part beside a resistor or a trimmer is told at least a current that their
  tolerance could lower
status: in-progress
priority: P2
owner: worker/oh-529
created: '2026-12-25'
---

Found in OH-515, which does the same for a diode, and measured on its change. `analyse` in webui/static/circuit.js solves a resistor and a trimmer at the top of their tolerance bands (`RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` in tools/import_3d_model.py: 220 ohm +-5% as 231, 5 kohm +-10% as 5500). That is the least current for the part itself. For a part beside it, sharing a pin, it can be the most: at the bottom of its band the resistor takes more from the pin and leaves the other less.

Measured under node on the Uno supply the tests use, with an LED (2.2 V, 30 ohm) from pin 13 to GND: beside a 231 ohm resistor from 13 to GND it is told 32.17 mA, and with that resistor at 209 ohm it carries 31.41. Beside half a trimmer, 2750 ohm against 2250, it is 39.30 and 39.14. So the error is under 3% here, but near the 30 mA absolute maximum it can decide a "destroyed".

`leastAmps` already solves the bench again with the other pins and diodes at the end that leaves less, so the same can be asked of the other resistors. One that could leave less at either end gets no figure. A resistor has no direction of its own, so which end leaves less depends on the voltages and not only on the wiring. The bottom of each band has to reach circuit.js too, as `leastOhms` does for an LED (tools/import_3d_model.py, then `electricalOf` in webui/static/parts.js).

Done when a test in tests/webui/test_circuit.py gives an LED beside a resistor and one beside a trimmer, claims no more than the low end leaves, and fails on the code before; and a fuzz over the tolerance bands finds no false "at least", with the count before the change beside it. Take it after OH-515. Files it needs: webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py, which OH-161 claims now, and tools/import_3d_model.py with tests/rules/test_import_3d_model.py. So touches is empty and this waits for OH-161.

## Milestones

- [ ] `analyse` gives an LED beside a 220 ohm resistor, and one beside half a trimmer, no more than it carries with the other at the bottom of its band (31.41 and 39.14 mA on the ticket's bench, against 32.17 and 39.30), in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] The low ends of both bands are cited in `RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` and reach `circuit.js` through `parts.js`, held by the tests that already hold the other numbers
- [ ] On random benches, checked by a separate solver over the resistors' and trimmers' bands, no "at least" is above the least found, with the count from before the change beside it
- [ ] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The reason above still holds: in-progress OH-161 claims webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py, and OH-515, which this goes after, is still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py are still OH-161's, and OH-515 waits for them too, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.
