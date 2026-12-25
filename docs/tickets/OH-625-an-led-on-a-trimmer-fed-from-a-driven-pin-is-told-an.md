---
id: OH-625
title: An LED on a trimmer fed from a driven pin is told another trimmer value may
  light it, when none can
status: in-progress
priority: P2
owner: worker/oh-625
created: '2026-12-25'
---

Found while fixing OH-568, by a search of 696,242 small random benches held to a second solver. It is not a wrong "off" but the opposite: a part that is off, and is told only that a current may be possible.

An ESP32-C3 bench: a 5 kohm trimmer (4500 to 5500 ohm) at mid travel, one outer end on D2, which is high, the other on GND, and an LED (1.8 to 2.2 V) from the wiper to GND. The wiper sits at 1.65 V at most, whatever the trimmer's value, so the LED cannot light. With the outer end on 3V3 instead it is "off". On D2 it is told "no current with every LED at its highest drop and with every resistance at the top of its tolerance, but a lower drop and another value in that tolerance together may drive one through it". OH-569's code says "off", because it asks nothing about resistances.

The cause: OH-568 asks about a trimmer as one resistance behind the voltage its wiper holds only where both its outer ends are on rails. With an end on a driven pin or on a node, its two halves are asked about as two resistances that may differ in opposite directions, which a trimmer's cannot: they are parts of one track. In that search 2,217 of the 2,268 needless answers were on benches with a trimmer, nearly all of this kind. The same halves make a trimmer's "at least" figure lower than it need be.

What to change: `mayCarry` in webui/static/circuit.js, so that both halves move by the same share of the band. Two halves that scale together do not move a part's current one way over the band when something is in series with them, so the two ends of the band are not enough by themselves. A driven pin is a voltage behind its own resistance, so one way is to add the pin's to the half beside it and to show which end is the worst; another is to bound the voltage the wiper holds over the whole band.

Done when the bench above is told "off" in a test in tests/webui/test_circuit.py, which fails on OH-568's code; a bench where a value between the band's ends lights the LED is still told that it may; random benches with trimmers on driven pins, held to a second solver, give no false "off", with the needless answers counted before and after; and `analyse` is timed before and after. Take it after OH-568, and with an eye on OH-623, which changes the same function. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Handed back unstarted by a batch run: the fix needs webui/static/circuit.js, which OH-161 (in-progress) claims, and tests/webui/test_circuit.py, which OH-536 (in-progress) claims. No code or test was changed. Set to P2 as a skipped ticket; hand it out again once OH-161 and OH-536 are done, and look at OH-623, whose patch changes the same function.

**Note 2026-12-25:** Taken. OH-161 still claims webui/static/circuit.js and OH-536 tests/webui/test_circuit.py, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files (branch `oh-623-owner` at a946743d, which holds OH-568, OH-569 and OH-623). `tools/tickets/tickets.mjs` is not in this repository, so `tools/tickets.py` is used and the milestones are kept by hand.

## Milestones

- [ ] A test in tests/webui/test_circuit.py has the 5 kohm trimmer on a high D2 and GND with an LED from its wiper to GND told "off". It fails on OH-623's code
- [ ] A test has a bench where a value of the trimmer between the ends of its band lights the LED and neither end does, and the LED is still told that it may be lit
- [ ] Random benches with trimmers on driven pins and on nodes, held to a second solver, give no false "off", with the needless answers counted before and after
- [ ] The time `analyse` takes is measured before and after
- [ ] All of tests/webui passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it
