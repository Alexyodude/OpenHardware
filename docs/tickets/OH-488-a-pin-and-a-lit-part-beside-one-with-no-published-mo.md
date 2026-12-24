---
id: OH-488
title: A pin and a lit part beside one with no published model are told at least a
  current that a real value could lower
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-482. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, says on the bench note that no current is reported for any part, and still states two currents from that value: a pin's ("Pin 13 carries at least N mA", `pinSentence`) and a lit part's ("No current limiting: at least N mA through it"). Measured under node on an Uno supply (5 V, 40 ohm source): two bare 2.2 V LEDs (30 ohm) from 13 to GND, 13 high, and a buzzer with no model from 13 to 5V. Each LED's warning says "Pin 13 carries at least 50 mA ... past the 40 mA absolute maximum ... which is permanent". With 5 ohm in place of the buzzer the pin carries 16 mA. With the buzzer from 13 to GND each LED is told "at least 24 mA through it", and with 5 ohm there both LEDs are off. It is so on master and after the patches of OH-474, OH-483 and OH-482. Needs: neither sentence gives a number that the value of a part with no model could make false, and a pin and a part that value cannot reach keep theirs. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474, OH-483 and OH-482: OH-482 withholds a pin's current beside an unknown pad by asking `moves`, and the same question can be asked of a part with no model. OH-486 is the same fault in what a part that is off is told, so the two are best done together. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.
