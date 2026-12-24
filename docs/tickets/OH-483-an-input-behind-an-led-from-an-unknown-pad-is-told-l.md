---
id: OH-483
title: An input behind an LED from an unknown pad is told low when the pad could drive
  it
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-474. `readInputs` in webui/static/circuit.js withholds a reading where the input shares a `group` with an unknown pad, and a group stops at a diode the solve left off. The diode may be off only because the solve gave the pad no drive. Measured with `analyse` under node on an ESP32-C3 supply: A0 unknown, an LED (2.2 V, 30 ohm) from A0 to 11, 231 ohm from 11 to GND, 11 an input. The answer is "low" at 0 V, with no note. With A0 high the same bench gives 0.86 V, which that chip reads as neither low nor high, so the board is told a level nobody knows. `readDevices` asks the same groups for a sensor's supply and may have the same fault (read, not measured). It is so before and after OH-474's patch, which changes only what parts say. Needs: an input that an unknown pad can reach through a diode that is off gets the answer that an input beside an unknown pad gets now, and an input no unknown pad reaches keeps its reading. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before, with the supply case of `readDevices` measured too. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-474, whose `moves` groups join through such diodes.
