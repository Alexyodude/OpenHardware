---
id: OH-627
title: A resistor whose tolerance lights no part still has the part told that another
  value may
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-623's reviewer, and run again for this ticket. It is not a wrong "off" but the opposite: a part that is off is told only that a current may be possible.

The bench is the first of `test_a_part_is_off_where_no_strength_of_a_pin_that_does_both_lights_it`, on an Uno: pin 12 high, an LED from p to q and another from 12 to q, 47 ohm from 12 to p, 47 from 12 to GND, 47 from 5V to p, 47 from p to GND, 150 from 5V to q and 47 from q to GND. OH-623's code tells the LED from p to q "off". Give the 47 ohm from 12 to GND a tolerance of only 0.1% and it is told that "another value in that tolerance may light it". No value was found that does: with 5% on that resistor, none of 504 solves over its range and the pin's lit the LED, and with 5% on all six, none of 1,536 at the ends of their bands did.

The page's 220 ohm resistor has a tolerance (209 to 231), so on a real bench of this kind the "off" that OH-623 gives back is mostly not given. With 5% on every resistor, each of the three sizes in that test is told "may", with the LED alone and with a resistor in its row.

The cause is OH-568's rule in `mayCarry` in webui/static/circuit.js: where a resistance both helps and harms and another diode may conduct, a current is said to be possible at once. OH-623 settles the same question for a pin's strength, by halving its range and bounding the voltage over each piece. The voltages move one way with a resistance as well, so the same bound should hold; nobody has tried it.

What to change: ask about such a resistance as `mixed` asks about such a pin, within the same `MAX_TRIES`. A bench can have many resistances that do both, and each doubles the ends of a piece, so the tries run out sooner than for pins: measure how many answers that leaves. A trimmer's two halves do not vary by themselves, which is OH-625.

Done when the bench above, with 5% on every resistor, is told "off" in a test in tests/webui/test_circuit.py that fails on OH-623's code; a bench where a value between the band's ends lights the LED is still told that it may; random benches with a tolerance on every resistor, held to a second solver, give no false "off", with the needless answers counted before and after; and `analyse` is timed before and after. Take it after OH-623. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Skipped by a batch of small tickets, unchanged: the fix is in webui/static/circuit.js, which OH-161 (in-progress) claims, with its test in tests/webui/test_circuit.py, which OH-536 (in-progress) claims. It also follows OH-623, which is blocked and not on master (mayCarry has no MAX_TRIES there yet).

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
