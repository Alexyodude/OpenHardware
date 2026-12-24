---
id: OH-482
title: The bench note says a pin carries at least a current that an unknown pad could
  lower
status: in-progress
priority: P2
owner: worker/oh-482
created: '2026-12-24'
---

Found in OH-474. `analyse` in webui/static/circuit.js solves with an unknown pad left out, and the bench note then gives a driven pin's current as a minimum although the pad could be feeding the same parts. Measured under node on an ATmega328P supply (5 V, 40 ohm pins): 13 high, a bare 2.2 V LED from 13 to GND, 231 ohm from 13 to A0, A0 unknown. The note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With A0 high the pin carries 37.6 mA (43.2 mA in the LED less 5.6 mA from A0), so neither "at least" nor "permanent" holds. It is so before and after OH-474's patch. After that patch the note also carries the sentence on benches where the part's own warning did before, such as 150 ohm from 13 to GND with the same A0 branch. Needs: a pin whose circuit an unknown pad can move is given no minimum that the pad could break, and a pin that no unknown pad reaches keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench, finds no such claim, and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-474, whose `moves` groups say which pins an unknown pad reaches.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-474, whose moves groups the text above builds on, is blocked. Take it once OH-161 has given those two files back and OH-474 has landed.

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474 and OH-483.

## Milestones

- [ ] `analyse` given the ticket's bench (13 high, a bare LED from 13 to GND, 231 ohm from 13 to A0, A0 unknown) gives no current for pin 13 in its note, and the same for 150 ohm in place of the LED, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] A pin that no unknown pad reaches, or that a rail holds, keeps its sentence beside an unknown pad, in a test, and every test already in tests/webui/test_circuit.py passes
- [ ] On random benches, no pin sentence is left that some level of an unknown pad makes false, counted before and after
- [ ] The change applies over OH-474 and OH-483 on origin/master, and over the patches waiting for the same files (OH-444, OH-459, OH-460, OH-471, OH-476), failing nothing there that they do not already fail
- [ ] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after OH-474's and OH-483's and its tests pass from it
