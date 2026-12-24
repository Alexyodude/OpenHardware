---
id: OH-521
title: A pin at exactly its absolute maximum is told it is past it, by the solver's
  leakage
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-514. `analyse` in webui/static/circuit.js tells a pin that carries exactly its limit that it is past it. Measured under node on the Uno supply the tests use (5 V, 40 ohm source, 40 mA absolute maximum): one bare 2.2 V LED (30 ohm) from pin 13 to GND is 2.8 / 70 = 40 mA exactly, and the bench note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With 30.001 ohm the second half goes away. The LED solves as 0.039999999998 A and the pin as about 2e-12 A over 0.040, which is what the parts and nodes that are off leak in the solve (`GMIN`, `OFF_OHMS`), so a damage claim rests on an artefact. Each LED the wrong way round on that pin adds about 1.5 nA more. It is so on master and after the patch of OH-514, which rounds the figure and leaves the comparison alone. The comparisons are `amps > limit` in `pinSentence`, `warn` and `destroys`, and `typicallyPast` has its own. Needs: a current past a limit by no more than the solve can leak is not called past it, in all of them, and one a microamp or more past still is. Done when a test in tests/webui/test_circuit.py gives this bench, with and without a reversed LED beside, and fails on the code before. Take it after OH-514, whose `atLeast` already allows 1e-4 mA for the same leakage: use one number for both. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims, and it follows OH-514, which is blocked and whose atLeast is not on master. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
