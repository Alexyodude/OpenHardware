---
id: OH-482
title: The bench note says a pin carries at least a current that an unknown pad could
  lower
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-474. `analyse` in webui/static/circuit.js solves with an unknown pad left out, and the bench note then gives a driven pin's current as a minimum although the pad could be feeding the same parts. Measured under node on an ATmega328P supply (5 V, 40 ohm pins): 13 high, a bare 2.2 V LED from 13 to GND, 231 ohm from 13 to A0, A0 unknown. The note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With A0 high the pin carries 37.6 mA (43.2 mA in the LED less 5.6 mA from A0), so neither "at least" nor "permanent" holds. It is so before and after OH-474's patch. After that patch the note also carries the sentence on benches where the part's own warning did before, such as 150 ohm from 13 to GND with the same A0 branch. Needs: a pin whose circuit an unknown pad can move is given no minimum that the pad could break, and a pin that no unknown pad reaches keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench, finds no such claim, and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-474, whose `moves` groups say which pins an unknown pad reaches.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-474, whose moves groups the text above builds on, is blocked. Take it once OH-161 has given those two files back and OH-474 has landed.
