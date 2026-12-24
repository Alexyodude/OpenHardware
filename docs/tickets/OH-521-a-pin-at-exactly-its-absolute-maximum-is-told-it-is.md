---
id: OH-521
title: A pin at exactly its absolute maximum is told it is past it, by the solver's
  leakage
status: in-progress
priority: P2
owner: worker/oh-521
created: '2026-12-25'
---

Found in OH-514. `analyse` in webui/static/circuit.js tells a pin that carries exactly its limit that it is past it. Measured under node on the Uno supply the tests use (5 V, 40 ohm source, 40 mA absolute maximum): one bare 2.2 V LED (30 ohm) from pin 13 to GND is 2.8 / 70 = 40 mA exactly, and the bench note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With 30.001 ohm the second half goes away. The LED solves as 0.039999999998 A and the pin as about 2e-12 A over 0.040, which is what the parts and nodes that are off leak in the solve (`GMIN`, `OFF_OHMS`), so a damage claim rests on an artefact. Each LED the wrong way round on that pin adds about 1.5 nA more. It is so on master and after the patch of OH-514, which rounds the figure and leaves the comparison alone. The comparisons are `amps > limit` in `pinSentence`, `warn` and `destroys`, and `typicallyPast` has its own. Needs: a current past a limit by no more than the solve can leak is not called past it, in all of them, and one a microamp or more past still is. Done when a test in tests/webui/test_circuit.py gives this bench, with and without a reversed LED beside, and fails on the code before. Take it after OH-514, whose `atLeast` already allows 1e-4 mA for the same leakage: use one number for both. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims, and it follows OH-514, which is blocked and whose atLeast is not on master. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] A test in tests/webui/test_circuit.py gives the bench above, alone and with a reversed LED beside: the pin is told it is past the 20 mA rating and not past the 40 mA absolute maximum. It fails on the code before
- [ ] In the same way a part exactly at its rating, and at its absolute maximum, is neither warned of it, destroyed nor told "typically past" it, in a test that fails on the code before for each of the four comparisons
- [ ] A current a microamp past each of those limits is still called past it, in a test that fails with a wider allowance
- [ ] `atLeast` and the four comparisons share one number for the leakage, and random benches change no sentence but where a current is within that number of a limit
- [ ] The change applies over OH-514's patch and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.
