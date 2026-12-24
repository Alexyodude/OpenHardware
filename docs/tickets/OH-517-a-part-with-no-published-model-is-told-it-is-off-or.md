---
id: OH-517
title: A part with no published model is told it is off or lit from the value stood
  in for it
status: in-progress
priority: P2
owner: worker/oh-517
created: '2026-12-25'
---

Found in OH-486, and not the same fault: OH-486 is what the parts beside it are told, this is what the part with no model is told itself. `analyse` in webui/static/circuit.js solves with `ASSUMED_OHMS` in place of a part with no model, and then calls that part "off" or "lit" by the current the stand-in carries. Measured under node on the Uno supply the tests use (5 V): 2 kohm from 5V to a node, 231 ohm and a buzzer with no model from the node to GND. The buzzer is "off", "no published electrical model for this part, so it is a conductor of unknown value and no current is claimed". With 5 ohm in its place it is "lit", 2.4 mA. It is so on master and after OH-486's patch, which withholds the two resistors' answers and leaves the buzzer's own. To settle first: the reason calls the part a conductor of unknown value, while OH-486 allows for one that does not conduct at all (it tries up to 1e12 ohm), and a comment in `analyse` says nobody claims that it conducts. Both should say the same. Needs: a part with no model is not told it is on or off where some value of its own would make that false, and keeps "off" where no value can give it a current (one leg wired, both legs on one node). Done when a test in tests/webui/test_circuit.py gives this bench and one that keeps its answer, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483, OH-482, OH-488 and OH-486.

## Milestones

- [ ] A new test in tests/webui/test_circuit.py gives the bench above, where the buzzer is told neither "off" nor "lit", and fails on the code before.
- [ ] A test gives benches that keep "off", one leg wired and both legs on one node, and passes.
- [ ] On random benches, no part with no model is told "off" or "lit" where some value of its own makes that false.
- [ ] The reason text and the comments in `analyse` say the same about whether such a part conducts, and no text calls it a conductor.
- [ ] All of tests/webui passes with the patch, and a reviewer who did not write it approves it.
- [ ] The patch is in this ticket and applies to master after the patches it waits for.
