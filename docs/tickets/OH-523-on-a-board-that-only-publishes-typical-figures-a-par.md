---
id: OH-523
title: On a board that only publishes typical figures, a part is told at least a current
  that a weaker pin would undercut
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-516 by its reviewer. It is so with OH-500's patch, with or without OH-516's. `analyse` in webui/static/circuit.js says "at least" of a part between a rail and a node that has no pin of its own, on a board whose `supply` is `typical`. A typical pin may be weaker than its figure as well as stronger, so that is not a minimum. Measured under node on the ESP32-C3 the tests use (3.3 V, 33 ohm source, 35.4 ohm sink, typical), D10 high, D9 low, D1 input: LED (2.2 V, 30 ohm) from 3V3_OUT to D1, 10 ohm from D1 to GND, a second LED from D9 to D1, 10 ohm from D10 to D9. The first LED solves as 26.96 mA with D10 as strong as OH-500 allows, and is told "at least 27 mA through it" (26 once OH-514 rounds it down). With D9's sink also at twice its resistance, D9 rises, the second LED lights and the first solves as 25.25 mA. OH-500 tries the pins stronger and never weaker. Needs: where a typical pin being weaker can lower a part's current, the figure is said as typical ("about") or not at all, and a part no typical pin can move still gets "at least". Done when a test in tests/webui/test_circuit.py gives this bench and one no pin can move, and fails on the code before. Take it after OH-516. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
