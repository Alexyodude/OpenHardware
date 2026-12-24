---
id: OH-514
title: An at-least figure is rounded to nearest, so it can say more than the minimum
status: open
priority: P2
created: '2026-12-25'
touches: []
---

Found while fixing OH-500, and measured on that change. `milliamps` in `webui/static/circuit.js` rounds to the nearest figure, and the sentences that say "at least" print what it returns. So the figure can be more than the minimum it stands for.

One LED on pin 13 with 89 ohms to GND, on the Uno: the solve gives 17.610 mA and the LED is told "at least 18 mA through it". OH-482 had the same: "at least 38 mA" of 37.6.

A figure said as a minimum should be rounded down, in the part reason, the warnings, the destroyed sentence and the pin sentence. A typical figure ("about") is right as it is. Rounding down can also make a figure read as its limit: 20.4 mA is past 20 and would be told "at least 20 mA, past the 20 mA", so one more digit may be needed there.

The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`. OH-161
claims both, so this ticket does not. Wait for OH-161 and the circuit.js queue that OH-500 names.
