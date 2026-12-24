---
id: OH-488
title: A pin and a lit part beside one with no published model are told at least a
  current that a real value could lower
status: in-progress
priority: P2
owner: worker/oh-488
created: '2026-12-24'
---

Found in OH-482. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, says on the bench note that no current is reported for any part, and still states two currents from that value: a pin's ("Pin 13 carries at least N mA", `pinSentence`) and a lit part's ("No current limiting: at least N mA through it"). Measured under node on an Uno supply (5 V, 40 ohm source): two bare 2.2 V LEDs (30 ohm) from 13 to GND, 13 high, and a buzzer with no model from 13 to 5V. Each LED's warning says "Pin 13 carries at least 50 mA ... past the 40 mA absolute maximum ... which is permanent". With 5 ohm in place of the buzzer the pin carries 16 mA. With the buzzer from 13 to GND each LED is told "at least 24 mA through it", and with 5 ohm there both LEDs are off. It is so on master and after the patches of OH-474, OH-483 and OH-482. Needs: neither sentence gives a number that the value of a part with no model could make false, and a pin and a part that value cannot reach keep theirs. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474, OH-483 and OH-482: OH-482 withholds a pin's current beside an unknown pad by asking `moves`, and the same question can be asked of a part with no model. OH-486 is the same fault in what a part that is off is told, so the two are best done together. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-24:** Likely fix for the pin's half, tried while reviewing OH-482: in the `pinAmps` loop of `analyse`, ask `isBlind(nodeOf(...))` of the pin's own node in place of the guard OH-482 adds, not beside it. `isBlind` (OH-483) already covers both an unknown pad and a part with no model. The tests in tests/webui/test_circuit.py all pass with it, and on the reviewer's random benches with such a part the pin sentences a real value could make false went from 1,679 of 20,378 to 0 of 9,709. It withholds more than OH-482 does, true sentences among them. It does not touch the lit part's own "at least", which still needs its own answer.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483 and OH-482. OH-486 is held by another session at the same time: this ticket keeps to the pin's current and what a lit part is warned of, and leaves what an off part is told to OH-486.

## Milestones

- [ ] `analyse` given two bare LEDs from 13 to GND, 13 high, and a buzzer with no model from 13 to 5V states no current for pin 13, in the note or in a part's warning, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] `analyse` given the same two LEDs and the buzzer from 13 to GND warns neither LED of a current through it, in a test that fails on the code before
- [ ] A pin and a lit part that no value of the part with no model can reach keep their sentences on the same bench, in a test, and every test already in tests/webui/test_circuit.py passes
- [ ] On random benches with a part with no model, no pin sentence and no lit part's sentence is left that some real value of it makes false, counted before and after
- [ ] The change applies over OH-474, OH-483 and OH-482 on origin/master, and over the patches waiting for the same files, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after OH-474's, OH-483's and OH-482's and its tests pass from it
