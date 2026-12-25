---
id: OH-550
title: An LED is told nothing is driving it, though one with a lower drop would light
status: in-progress
priority: P2
owner: worker/oh-550
created: '2026-12-25'
---

Found in OH-527, and not in its code: it is so on master, and with every waiting patch up to OH-527 in. It is not OH-486, which is about a part with no published model.

`analyse` in webui/static/circuit.js solves each LED at the top of its band, 2.2 V, and calls it "off" where that solve gives it no current. OH-515 gives circuit.js the bottom of the band, 1.8 V and 10 ohm, but uses it only for the least current of a part that is lit. OH-527 asks what a stronger pin does to a part that is off, and not what a lower drop does.

Measured under node on the Uno supply the tests use: 330 ohm from 5V to a node, 240 ohm from the node to GND, and an LED from the node to GND. Without the LED the node is at 2.1 V. The LED is "off", "no current: nothing is driving it". Solved with a 1.8 V, 10 ohm LED in the same place, it is "lit" with 2.0 mA. No pin is on this bench, so OH-527 changes nothing here. The parts the page offers can make such a bench: seven 231 ohm resistors in a row from 5V to GND, with the LED across the last three, do the same.

What to change: say an LED is off only where the bottom of its band gives it no current too. Elsewhere say that one with a lower drop could light. The other LEDs on the bench have a band as well, and one of those can take the current away. `mayCarry`, which OH-527 adds, already solves again with other pins, so the drop can be one more thing it varies.

Done when a test in tests/webui/test_circuit.py gives the bench above and fails on the code before, one gives an LED across a node that never reaches 1.8 V and stays off, and random benches solved at both ends of the band give no false "off". Take it after OH-515 and OH-527. The files are webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is OH-161's and tests/webui/test_circuit.py is OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Milestones

- [ ] A test in tests/webui/test_circuit.py gives the bench above and the one of seven 231 ohm resistors: the LED is not told "off", and its reason says one with a lower drop could light. It fails on the code before
- [ ] A test gives an LED across a node that never reaches 1.8 V, one wired backwards and one with both legs on one node: each stays "off"
- [ ] A test gives a bench where another LED's drop decides whether this one gets a current, and the answer holds at every mix of the two ends of the bands
- [ ] On random benches solved at the ends of every LED's band and at points between, no LED is told it is off, or that no current flows, where one of those solves gives it one
- [ ] All of tests/webui passes with the change, or fails only where its base does, over the patches it stands on and over the others waiting for the same files
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it
