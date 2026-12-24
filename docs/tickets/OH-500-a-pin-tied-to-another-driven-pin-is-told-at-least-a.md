---
id: OH-500
title: A pin tied to another driven pin is told at least a current that a stronger
  second pin would lower
status: in-progress
priority: P2
owner: worker/oh-500
created: '2026-12-25'
---

Found in OH-488, by its reviewer. `analyse` in webui/static/circuit.js solves every driven pin at the worst corner of its datasheet and calls the result a minimum ("Pin 13 carries at least N mA", `pinSentence`). That holds for a pin on its own. It does not where a part joins two driven pins, because a second pin stronger than its worst corner takes over some of the load of the first. Measured under node on an Uno supply (5 V, 40 ohm source): 13 and 12 high, two bare 2.2 V LEDs (30 ohm) from 13 to GND, and 10 ohm from 13 to 12, each with a published model. The LEDs are told "Pin 13 carries at least 42 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum ... which is permanent". With pin 12 at 25 ohm in the same solve pin 13 carries 39 mA, and at 10 ohm 33 mA, so neither "at least 42" nor "permanent" holds. It is so on the code before OH-488 and after it. The current of a lit part in that bench only rises with a stronger pin, but one between two pins was not measured. Needs: a pin that another driven pin can move is given no minimum which that pin being stronger could make false, and a pin alone on its circuit keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before. Take it after OH-488, whose `noMinimum` is asked of the same pin. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` given two bare LEDs from 13 to GND, 10 ohm from 13 to 12 and both pins high says nothing "at least" of pin 13 that a stronger pin 12 makes false, and no "permanent", in the note or a part's warning, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A pin alone on its circuit, on the same bench as such a pair, keeps its sentence, in a test, and every test already in tests/webui/test_circuit.py passes, but for one figure this change corrects
- [x] What a lit part between or beside two driven pins is told holds for every stronger pin, measured on random benches, with a test for any case that needed a change
- [x] On random benches with every model published, no pin sentence is left that some stronger second pin makes false, counted before and after
- [x] The change applies over OH-474, OH-483, OH-482 and OH-488 on origin/master, and over the patches waiting for the same files, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after those four and its tests pass from it

**Note 2026-12-25:** Two milestones were reworded after measuring. The first said that pin 13 states no "at least" at all. A minimum does exist there: with pin 12 at next to no resistance pin 13 still carries 24.3 mA, so "at least 24 mA", past its 20 mA rating, is true of every stronger pin 12 and is worth saying. The second said that every test already there passes. One figure in OH-482's test was of the kind this ticket is about: "at least 38 mA" with A0 high as well, where a strong A0 leaves 37.2. It is 37 now.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483, OH-482 and OH-488.
