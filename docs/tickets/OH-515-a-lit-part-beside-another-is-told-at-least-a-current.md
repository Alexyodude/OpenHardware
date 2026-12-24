---
id: OH-515
title: A lit part beside another is told at least a current that the other's real
  drop could lower
status: in-progress
priority: P2
owner: worker/oh-515
created: '2026-12-25'
---

Found while fixing OH-500, which does the same for a second driven pin, and measured on that change. The parts on a bench are solved at the end of their class values that leaves the least current: an LED at 2.2 V and 30 ohms, the top of the bands `LED_ELECTRICAL` in `tools/import_3d_model.py` cites. That is the least for the part itself. For a part beside it, sharing a pin or a resistor, it is the most: the neighbour could take more.

Two LEDs from pin 13 to GND on the Uno, both high end: each is told "at least 25 mA through it", with a warning past the 20 mA rating. With one of them at the low end of the same cited bands, 1.8 V and 10 ohms, the other carries 6.3 mA. Pin 13 itself carries more, 65 mA against 51, so its sentence holds.

The current of a part is a minimum only where every other lit part that can take from it is at its lowest drop and resistance. `leastAmps` in `webui/static/circuit.js`, added by OH-500, already solves the bench again with other pins at their strongest and finds which way each moves a node; the same question asked of the other diodes may be enough. The low end of each band has to reach `circuit.js` first, and `LED_ELECTRICAL` has it only in prose.

The files are `webui/static/circuit.js`, `tests/webui/test_circuit.py` and
`tools/import_3d_model.py`. OH-161 claims the first two, so this ticket claims
none. Wait for OH-161 and the circuit.js queue that OH-500 names.
