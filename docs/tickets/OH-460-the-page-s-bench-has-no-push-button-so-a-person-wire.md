---
id: OH-460
title: The page's bench has no push button, so a person wires an input by hand
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-444. Once that has landed, a level wired to pin 2 of the Uno on the page's bench reaches digitalRead(2), but the bench has no button: a person has to wire the pin to 5V or GND by hand. The comment above the bench parts in tools/import_3d_model.py says why the tactile switch was left out: driving a pin needed the PIN registers, which were then unmodelled. The Uno's are modelled now, so that comment is out of date too. Needs: a push-button part, from the tactile switch in KiCad's library, that a click on the page holds down and lets go; in circuit.js it is an open circuit when up, so the bench states nothing for the pin and the core's own pull-up decides, and a join of its two terminals when down; and the comment put right. Done when a test in tests/webui/test_circuit.py shows a button from pin 2 to GND leaving the pin unstated when up and low when down, and a compiled sketch with INPUT_PULLUP on pin 2 reads high and then low through webui/api.py. Files it needs: tools/import_3d_model.py, webui/static/parts.js, webui/static/circuit.js, webui/static/board3d.js and tests/webui/test_circuit.py; OH-161 claims all but the first, so this waits for OH-161 and for OH-444.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. webui/static/circuit.js, parts.js, board3d.js and tests/webui/test_circuit.py are claimed by OH-161 (in-progress), and it waits for OH-444 (blocked, none of it on origin/master). Only tools/import_3d_model.py is free, and a switch model with no bench behaviour behind it is not a slice either of its Done-when tests could check.
