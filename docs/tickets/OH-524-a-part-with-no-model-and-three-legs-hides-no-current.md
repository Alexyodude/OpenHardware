---
id: OH-524
title: A part with no model and three legs hides no current through its third leg
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-516 by its reviewer, and it comes with that patch: before it, a part with no model hid every current on the bench, whichever legs were wired. No part the page offers can reach it today: the only one with no model is the 12 mm buzzer, which has two legs. `analyse` in webui/static/circuit.js stands a part with no model in as 1000 ohm across its first two terminals only, so a path through a third leg is not seen. Measured under node on the Uno supply the tests use: 1000 ohm from pin 13 to a node, an LED from that node to GND, and beside the LED a part with `model: null` and three terminals. Wired by legs 1 and 2, the LED gives no current, because the value could change it. Wired by legs 1 and 3, it is told "at least 2.6 mA through it", which any low resistance there makes false. The same goes for a part whose model states neither a drop nor a resistance. Needs: every wired leg of a part with no model counts as joined to its others, for what its value can reach. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-516 and OH-517. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-524 and set P2, nothing changed. The fix is in webui/static/circuit.js and its test in tests/webui/test_circuit.py, both claimed by OH-161 (in-progress); no unclaimed file can hold either. It also stands on OH-516's and OH-517's patches, which are not on master.
