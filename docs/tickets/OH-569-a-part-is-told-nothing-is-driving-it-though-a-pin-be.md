---
id: OH-569
title: A part is told nothing is driving it, though a pin between its weakest and
  its strongest could light it
status: in-progress
priority: P2
owner: worker/oh-569
created: '2026-12-25'
---

Found in OH-550, and measured on its change. It is not in that change but in OH-527's, whose patch still waits to land: on master no other pin strength is tried at all.

`mayCarry` in OH-527's `webui/static/circuit.js` solves each pin at its strongest where that helps a part's current, at its weakest where that does, and one that both helps and harms at each of the two in turn. A pin that does both can light an LED at a strength between the two and at neither end: it raises the LED's anode first, and once it is past another LED's drop it raises the cathode faster.

Measured under node, one LED with its anode on p and its cathode on q, at 1.8 V and 10 ohm. A second LED at 2.2 V and 30 ohm runs from a pin that is high to q. Resistors: 47 ohm from the pin to p, 47 ohm from the pin to GND, 100 ohm from 5V to p, 150 ohm from p to GND, 1000 ohm from 5V to q, 330 ohm from q to GND. The first LED carries nothing with the pin at 40 ohm, 0.73 mA at 20 ohm, 1.37 mA at 14 ohm, 0.19 mA at 10 ohm and nothing at next to no resistance. The page says "off", "no current: nothing is driving it". A random search over that one layout found 29 such in 29,028 LEDs called off; the random benches of OH-527 and OH-550, which draw strengths in between as well, found none in more than 100,000.

What to change: OH-550 met the same thing with another LED's drop, and claims nothing there. Doing that for a pin, `if (helps && harms) return true;` in the pin loop, was tried: it takes the answer from 700 of 228,727 LEDs that were off on random benches, and it fails `test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off`, whose `aside` part must stay off. The currents of such a bench are straight lines between the strengths at which another diode turns on or off, so trying those strengths too would keep that answer; that is inferred, not tried.

Done when a test in tests/webui/test_circuit.py gives the bench above and fails on the code before; `aside` is still off; and random benches of that layout give no false "off". Take it after OH-527 and OH-550. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** OH-550's reviewer met this on random benches too, once in 70,075 parts told "off" or no current: a resistor told "no current: both its leads are at the same voltage" gets 0.645 mA with the pin at 12.3 ohm. It has two other points for this one. `if (helps && harms) return true;` would also take the right answer from `test_a_dark_led_of_a_matrix_is_still_off`, where every pin reaches both ends of the dark LED. That one is read from the code, not run. And the comment at the top of circuit.js, that a part is "off" where no strength its pins may have gives it a current, is not quite true until this is done.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. It needs webui/static/circuit.js, which OH-161 (in progress) claims, and tests/webui/test_circuit.py, which OH-536 (in progress) claims, both read with tickets owner today. It also says to go after OH-527 and OH-550, and both are still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is OH-161's and tests/webui/test_circuit.py is OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Milestones

- [ ] A test in tests/webui/test_circuit.py gives the bench above: the first LED is not told "off", and its reason says a pin between its weakest and its strongest may light it. It fails on the code before
- [ ] The dark parts that no strength lights stay "off": `aside`, and the dark LEDs of a matrix
- [ ] On random benches of the ticket's layout and on general ones, solved at strengths between the two ends, no part is told it is off or carries no current where one of those solves gives it one
- [ ] All of tests/webui passes with the change, or fails only where its base does, over the patches it stands on and over the others waiting for the same files
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it
