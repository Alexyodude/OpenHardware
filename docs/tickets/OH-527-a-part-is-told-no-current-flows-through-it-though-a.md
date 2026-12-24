---
id: OH-527
title: A part is told no current flows through it, though a stronger pin than the
  worst case gives it one
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-517 by its reviewer, and not in its code: it is so on master for every kind of part.

`analyse` in `webui/static/circuit.js` solves with each driven pin at its datasheet's worst drive, and calls a part "off" where that solve gives it no current. OH-500 checks what a stronger pin does to a current that is stated. Nothing checks what it does to one that is said not to flow.

On the Uno: pins 12 and 13 both outputs driven low, 231 ohm from 5V to each, and 5 ohm between the two pins. Both pins sink through the 45 ohm worst case, so the 5 ohm is "off", "no current: both its leads are at the same voltage". Let pin 12 sink at 25 ohm, which its datasheet allows, and the same part is "lit". An LED or a buzzer with no model between the pins is told the same kind of thing. After OH-517 the buzzer is told "no current, whatever this part conducts", which is false here.

With OH-471 it also happens with one pull-up: an LED from pad 11, an input with its pull-up on, through 5 ohm to GND, and 20 kohm from pad 11 to GND. At a 50 kohm pull-up the 5 ohm is told "no current: both its leads are at the same voltage". At 20 kohm, which the datasheet allows, it carries 0.03 mA.

What to change: say a part is off, or carries nothing, only where no allowed pin drive or pull-up gives it a current. Elsewhere say that a stronger pin could. The test is the first bench, which must fail on the code before, and one that keeps its answer: a part with both legs on one pad. The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims. Take it after OH-500 and OH-517.

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The fix is in analyse in webui/static/circuit.js with its test in tests/webui/test_circuit.py, and in-progress OH-161 claims both. It also goes after OH-500 and OH-517, both blocked, so it is not on master to build on. Take it once OH-161, OH-500 and OH-517 are done; touches stays empty until then.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
