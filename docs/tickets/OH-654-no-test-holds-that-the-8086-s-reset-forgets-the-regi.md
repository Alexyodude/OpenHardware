---
id: OH-654
title: No test holds that the 8086's Reset forgets the registers before it
status: done
priority: P3
owner: worker/batch-oh-652
created: '2026-12-25'
touches:
- tests/webui/test_register_marks.py
---

Found by OH-646's reviewer on 2026-12-25, and then run over the whole of tests/webui on OH-646's patch: with `previous = null` deleted from the 8086's Reset handler in webui/static/emulator.js, all 1144 tests that run still pass.

`previous` is what `renderRegisters` compares with to mark the registers that moved. Without that line, a Reset marks every register it put back to its start as moved, as if an instruction had done it (by reading). The same line in the 8086's Load was not tried.

The tests can go in tests/webui/test_refused_state_load.py, which no ticket claims today, but several waiting patches change it (OH-503 to OH-647); a file of their own avoids that.

Done when a test steps the 8086, presses Reset, finds no register marked as moved, and fails without that line; and the same for Load.

**Note 2026-12-25:** Done in tests/webui/test_register_marks.py. Each test fails with its own `previous = null` line deleted from emulator.js. The ticket's text names tests/webui/test_refused_state_load.py, which is not on master (it is on waiting patch branches); the new file does not depend on it. Sonnet architect review approved; full checkall passed.
