---
id: OH-531
title: The board is told a level or a voltage that rests on a destroyed part, and
  nothing says so
status: in-progress
priority: P2
owner: worker/oh-531
created: '2026-12-25'
---

Found in OH-522, whose patch makes a row, a verdict and a note say when they rest on a destroyed part. What the bench posts to the board does not. `analyse` in webui/static/circuit.js returns `inputs` and `volts` from the bench solved with the destroyed part intact, `applyCircuit` in webui/static/board3d.js posts them, and the sketch reads them. The note names an input only where its level is in doubt, so for a plain high or low nothing is said anywhere.

Measured under node on OH-522's patch, with an Uno supply (5 V, 40 ohm source) that states input levels of 3 V and 1.5 V: 231 ohm from 5V to input 12, and a destroyed LED (2.2 V, 30 ohm) from 12 to GND the wrong way round, cathode on 12. The board is told 12 is high at 5.00 V, and the note is empty. With the LED gone 12 is the same. With it failed short, as 1 ohm, 12 is low at 0.02 V. The resistor's own row does say what it assumes.

An I2C part's `device` is likely the same, since `readDevices` finds what holds its pins from the same solve, but that was not measured.

Choose first: post the intact bench's level and say in the note what it assumes, or post open where the mixes of failures disagree. OH-491 chose to post the intact bench's, and open is what the bench already posts for a voltage it cannot decide. `failures` in OH-522's patch already gives the answer of every mix, with its `inputs` and `volts`, so neither choice costs a solve.

Done when a test in tests/webui/test_circuit.py gives this bench, holds the choice, holds that an input in a circuit of its own is posted and described as before, and fails on the code before. Take it after OH-522. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, and OH-522 has not landed, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-522's patch and over the other patches waiting for the same files.

**The choice:** the board is posted the intact bench's level and voltage, as OH-491 chose, and the note says which of them assume that a destroyed part still behaves as an intact one. A level is not permanent, as a verdict is, and "open" would be a third guess: it tells the sketch that nothing drives a pad which every mix of failures may be driving.

## Milestones

- [ ] 1. On the ticket's bench the note says that 12 is posted high at 5.00 V and what that assumes; the test fails on the code before
- [ ] 2. An input in a circuit of its own is posted and described as before, also beside a circuit with more destroyed parts than are tried
- [ ] 3. An input told that nothing drives it is named too, where a destroyed part failed short would drive it
- [ ] 4. An I2C part's `device` that rests on a destroyed part is measured, and a test holds that it says so
- [ ] 5. The circuit suite passes on the patch over OH-522 and on each branch where it meets the other waiting patches
- [ ] 6. An opus reviewer approves the patch
