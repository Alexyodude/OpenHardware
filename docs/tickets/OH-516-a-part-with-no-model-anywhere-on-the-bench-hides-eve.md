---
id: OH-516
title: A part with no model anywhere on the bench hides every part's current, and
  that an LED is destroyed
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-486. One part with no model on the bench makes `analyse` in webui/static/circuit.js withhold the current of every part and the verdict "damaged", also where no value of that part can change either. Measured under node on the Uno supply the tests use (5 V), a bare 2.2 V LED (30 ohm) from 5V to GND and a buzzer with no model that has one leg wired, to a node nothing else is on. The LED is "lit", with no current given, and warned of "at least 93 mA through it, past the 20 mA this part is rated for". With any resistor in place of the buzzer the LED is "Destroyed: at least 93 mA through a part whose absolute maximum is 30 mA". So the page shows a lit LED where the part would be dead. It is so on master and after OH-486's patch, which decides per part whether the value can reach it, by `noMinimum` and `mayBeFed`. Needs: a part that the value cannot reach gives its current and its verdict as it does with no such part on the bench, and one it can reach still gives neither. Done when a test in tests/webui/test_circuit.py gives this bench and one the value reaches, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.
