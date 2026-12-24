---
id: OH-500
title: A pin tied to another driven pin is told at least a current that a stronger
  second pin would lower
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-488, by its reviewer. `analyse` in webui/static/circuit.js solves every driven pin at the worst corner of its datasheet and calls the result a minimum ("Pin 13 carries at least N mA", `pinSentence`). That holds for a pin on its own. It does not where a part joins two driven pins, because a second pin stronger than its worst corner takes over some of the load of the first. Measured under node on an Uno supply (5 V, 40 ohm source): 13 and 12 high, two bare 2.2 V LEDs (30 ohm) from 13 to GND, and 10 ohm from 13 to 12, each with a published model. The LEDs are told "Pin 13 carries at least 42 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum ... which is permanent". With pin 12 at 25 ohm in the same solve pin 13 carries 39 mA, and at 10 ohm 33 mA, so neither "at least 42" nor "permanent" holds. It is so on the code before OH-488 and after it. The current of a lit part in that bench only rises with a stronger pin, but one between two pins was not measured. Needs: a pin that another driven pin can move is given no minimum which that pin being stronger could make false, and a pin alone on its circuit keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before. Take it after OH-488, whose `noMinimum` is asked of the same pin. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.
