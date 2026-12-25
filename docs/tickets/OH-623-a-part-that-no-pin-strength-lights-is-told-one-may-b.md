---
id: OH-623
title: A part that no pin strength lights is told one may, because a diode elsewhere
  turns on
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-569's review. It is not a wrong "off" but the opposite: a part that is off, and is told only that a current may be possible.

OH-569 says that a part may be lit where some pin both helps and harms its current and some diode is on at one end of that pin's strengths and off at the other. That is safe but wider than it need be, because a diode elsewhere on the bench may change state without giving this part anything. Counted on random benches solved at strengths between the ends, OH-569 takes the right "off" from 95 of 356,416 parts on benches of pins, 311 of 218,388 on dense ones, and 2,125 of 169,670 on the layout in its ticket.

What to change: in `mayCarry`, in webui/static/circuit.js, where just one pin both helps and harms, halve the range of its strength until the diode states at the two ends of each piece agree, or a limit on the number of solves is reached. A piece whose ends agree is settled by its ends, by the argument in OH-569's comment. Where the limit is reached, or more than one pin does both, answer as OH-569 does.

OH-569's reviewer tried this in about 10 lines. On its own benches the right answers lost fell from 18 to 3 on pins, from 108 to 59 on dense ones and from 740 to 96 on the ticket's layout, and none of 19,173 parts told "off" was wrong. Its time was not measured.

Done when a test in tests/webui/test_circuit.py gives a bench where a diode elsewhere changes state between the ends of one pin, no strength lights the part, and it is told "off", which fails on OH-569's code; `test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does` passes; random benches give no false "off"; and the time `analyse` takes on dense benches is measured before and after. Take it after OH-569, and after OH-568, which changes the same function. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Skipped by the batch-oh-622 worker on 2026-12-25, nothing changed: on origin/master at aaae7296, OH-161 (in-progress) claims webui/static/circuit.js and OH-536 (in-progress) claims tests/webui/test_circuit.py, and the two tickets this is to be taken after are not done (OH-568 in-progress, OH-569 blocked). Hand it out once all four are out of the way.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
