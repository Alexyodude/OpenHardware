---
id: OH-474
title: A part that reaches an unknown pin through a resistor is told no current flows
status: in-progress
priority: P2
owner: worker/oh-474
created: '2026-12-24'
---

Found in OH-460. webui/static/circuit.js marks a part as one it cannot answer for only when the part is wired straight to a pad whose state is unknown. One resistor further on it is given an answer instead. Measured with `analyse` under node: A0 unknown, R1 from A0 to R2, R2 to GND. R2 is told "no current: both its leads are at the same voltage", which nobody knows. Needs: a part whose voltage depends on an unknown pad says so, however many parts lie between, while a part whose own two nodes are held by rails keeps its answer. Done when a test in tests/webui/test_circuit.py gives that circuit and R2 gives the unknown pad as its reason, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

## Milestones

- [ ] `analyse` given A0 unknown, R1 from A0 to R2 and R2 to GND gives R2 the unknown pad as its reason and no current, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] A part whose own nodes are all held by rails keeps its answer and its current beside an unknown pad, in a test
- [ ] A part with one leg in mid-air still says so, and every test already in tests/webui/test_circuit.py passes
- [ ] The change applies and its tests pass on origin/master and over the patches waiting for the same file (OH-444, OH-459, OH-460, OH-471)
- [ ] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] A reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository.
