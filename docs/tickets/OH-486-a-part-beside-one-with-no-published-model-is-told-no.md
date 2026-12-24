---
id: OH-486
title: A part beside one with no published model is told nothing is driving it, though
  a real value could light it
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-483, by its reviewer. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, and withholds the currents beside it. A part that is off is still told why it is off, from that stood-in value. Measured under node on an ESP32-C3 supply (3.3 V): a buzzer with no model from 3V3_OUT to a node, a 2.2 V LED (30 ohm) from the node to GND, 1 kohm from the node to GND. The LED is "off", "no current: nothing is driving it". With 5 ohm in place of the buzzer the LED takes 31 mA, past its 30 mA maximum. With the LED turned round it is told "its cathode is 1.65 V above its anode", and with 5 ohm that is 3.28 V, so the voltage is made up too. The bench note says only that no current is reported. It is so before and after the patches of OH-474 and OH-483. Needs: a part whose answer the value of a part with no model could change says it cannot be answered for, as one beside an unknown pad does after OH-474, and a part that value cannot reach keeps its answer. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474 and OH-483: `moves` says which nodes that value reaches. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master, and the 'moves' of OH-474, which is blocked and unlanded. Nothing was changed. Take it once OH-161 gives those files up and OH-474 and OH-483 have landed.
