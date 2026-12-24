---
id: OH-504
title: A live part's figure can depend on a destroyed one, and nothing on its row
  says so
status: in-progress
priority: P2
owner: worker/oh-504
created: '2026-12-25'
---

Found in OH-491, whose patch solves the bench with a destroyed part still in it, as that part's own reason says. Two things stay unsaid, both measured under node on an Uno supply (5 V, 40 ohm source) with that patch. (1) 13 high, two 2.2 V LEDs in series from 13 to GND, the first with `destroyed: true`. The second is told "at least 6.0 mA through it" and drawn lit, and nothing on its row says that this holds only if the destroyed LED still conducts. An LED that burned out open would leave it dark. (Before that patch it was told "no current: nothing is driving it", which a shorted LED would break.) (2) A destroyed LED with no wire on it is still told "the circuit shown here is still the intact one", although no circuit is shown. The same reason goes out when the board publishes no supply, when two rails are joined and when the solve does not settle. Needs: a figure given to a live part whose current depends on a destroyed one says so, a live part that does not depend on it keeps its plain sentence, and the destroyed part's reason speaks of the circuit shown only where one is. Done when tests in tests/webui/test_circuit.py give the series bench, a bench beside a destroyed part that does not depend on it, and the unwired one, and fail on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-491, whose patch it builds on.

**Note 2026-12-25:** Skipped by the OH-501/502/504 batch and raised to P2, nothing changed: OH-161 (in progress) still claims webui/static/circuit.js and tests/webui/test_circuit.py, and this builds on OH-491's patch, which is not on master. Take it once OH-491 has landed.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-491's patch and over the other patches waiting for the same files.

## Milestones

- [ ] On the ticket's series bench (13 high, a destroyed LED and a live one in series to GND) the live LED's reason says that it assumes the destroyed part still behaves as an intact one, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] On a bench whose live part does not depend on the destroyed one, the live part's row is the same as with no destroyed part there, in a test
- [ ] A destroyed part's reason speaks of the circuit shown only where one was solved for it: not when it is unwired, has one leg wired, the board publishes no supply, two rails are joined, or the solve does not settle, in a test that fails on the code before
- [ ] Every test in tests/webui/test_circuit.py passes, on OH-491's patch and over the patches waiting for the same files
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-491's and its tests pass from it
