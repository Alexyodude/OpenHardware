---
id: OH-471
title: The page's bench leaves out a pad's pull-up, so a resistor to ground reads
  0 V
status: in-progress
priority: P2
owner: worker/oh-471
created: '2026-12-24'
---

A person who puts a resistor from a pad to ground, under a sketch that has set
that pad to `INPUT_PULLUP`, gets the wrong voltage from the page. The part's
pull-up and the resistor are a divider. The page's bench leaves the pull-up out,
solves the resistor alone, and answers 0 V.

`webui/static/circuit.js` says so itself, in `analyse`: an `input` pad "stamps
nothing", and "Its pull-up is not modelled and this is the one place that would
change if it were."

## What was measured

`analyse` under node, through `tests/webui/test_circuit.py`'s own `run`, with
pad D1 `input` and one 10 kohm resistor from D1 to GND, on the C3's supply:

```
{"ok": true, "inputs": {"D1": "low"}, "volts": {"D1": 0}, "note": null}
```

The state the page is given for a pad is the one word `input`
(`webui/api.py`, the pads list), whether or not the pull-up is on. So the bench
cannot tell the two cases apart, and its answer is right for only one of them.

With a pull-up R to a supply V, the pad sits at V * 10k / (10k + R). The page
posts what it solves to the ADC, so `analogRead` reads the wrong code too.

## Why it is worth a ticket

OH-458 gives the simulated Uno's pad one rule: a voltage held on it wins over the
pull-up, because the voltage is taken to be the solved one, with the pull-up
already in it. That holds for a stiff source, a supply or a potentiometer well
under the pull-up's resistance. It does not hold for a resistor ladder of
buttons on a pulled-up pin, which is a common circuit.

## Acceptance

- The page is told that a pad's pull-up is on, for a board that knows it, and a
  board that does not know says nothing rather than "off".
- `analyse` stamps the pull-up as a resistor to the supply, at the resistance
  that part's datasheet gives, cited where it is written.
- A test holds the divider above, and one holds that a pad with no pull-up still
  gives what it gives now.
- An open pulled-up pad still reads high through the board's own rule, not as a
  voltage somebody is holding.

## Files it needs

`webui/static/circuit.js`, `webui/api.py`, `tests/webui/test_circuit.py`, and
the board that says its pull-up is on. OH-161 claims the first three, so nothing
is claimed here until it is through.

Found in OH-458.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. webui/static/circuit.js, webui/api.py and tests/webui/test_circuit.py are claimed by OH-161 (P1, in-progress), and the board file that would say its pull-up is on, webui/boards/atmega328p.py, by OH-440 (in-progress). It is also more than a P3: it changes what a board tells the page, the API and the solver. Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check.

## Milestones

- [ ] Through webui/api.py a pad whose pull-up is on says so, a pad whose pull-up is off says so, and a board that does not know sends nothing about it, in tests that fail without the change
- [ ] `analyse` given pad D1 `input` with its pull-up on and 10 kohm to GND answers V * 10k / (10k + R), with R from the board's `SUPPLY` and its datasheet cited beside it, in a test that fails without the change
- [ ] The same circuit with no pull-up stated, or with it off, still answers 0 V, and every test already in tests/webui/test_circuit.py passes
- [ ] A pulled-up pad that nothing else reaches stays `open` with no volts posted, and the board's own rule reads it high
- [ ] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] A reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js, webui/api.py, webui/static/board3d.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches it has to follow.
