---
id: OH-516
title: A part with no model anywhere on the bench hides every part's current, and
  that an LED is destroyed
status: in-progress
priority: P2
owner: worker/oh-516
created: '2026-12-25'
---

Found in OH-486. One part with no model on the bench makes `analyse` in webui/static/circuit.js withhold the current of every part and the verdict "damaged", also where no value of that part can change either. Measured under node on the Uno supply the tests use (5 V), a bare 2.2 V LED (30 ohm) from 5V to GND and a buzzer with no model that has one leg wired, to a node nothing else is on. The LED is "lit", with no current given, and warned of "at least 93 mA through it, past the 20 mA this part is rated for". With any resistor in place of the buzzer the LED is "Destroyed: at least 93 mA through a part whose absolute maximum is 30 mA". So the page shows a lit LED where the part would be dead. It is so on master and after OH-486's patch, which decides per part whether the value can reach it, by `noMinimum` and `mayBeFed`. Needs: a part that the value cannot reach gives its current and its verdict as it does with no such part on the bench, and one it can reach still gives neither. Done when a test in tests/webui/test_circuit.py gives this bench and one the value reaches, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [ ] `analyse` given the ticket's bench (5 V Uno supply, a bare 2.2 V LED from 5V to GND, a buzzer with no model with one leg wired) gives the LED "damaged" and "Destroyed: at least 93 mA", as with a resistor in place of the buzzer, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] On a bench where the buzzer's value reaches one LED and not another, the one it cannot reach gives its current and the other gives no current and no verdict, in a test, and the bench note claims neither more nor less than that
- [ ] On random benches with a part with no model, no current and no "destroyed" is given that some value tried for that part makes false, and the parts that gained a current are counted
- [ ] The change applies over the patches it stands on (OH-474, OH-483, OH-482, OH-488, OH-486), and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.
