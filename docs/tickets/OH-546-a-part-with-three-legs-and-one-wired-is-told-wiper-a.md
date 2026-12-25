---
id: OH-546
title: A part with three legs and one wired is told wiper and b is in mid-air
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-524. `analyse` in webui/static/circuit.js ends the reason of a part with one leg wired with "is in mid-air", however many legs it names. Run under node on master with a part whose terminals are a, wiper and b and only a wired: "only its a is wired, so no current can return — wiper and b is in mid-air". With two legs or more in mid-air it should say "are". Done when a test in tests/webui/test_circuit.py gives a part with three legs and one wired, reads "wiper and b are in mid-air", and fails on the code before, while a part with two legs still reads "is in mid-air". Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/circuit.js, which OH-161 (in progress) claims, and its test needs tests/webui/test_circuit.py, which OH-536 (in progress) claims. Nothing was changed. It waits for both to be done.

**Note 2026-12-25:** The fix changes an assertion that already exists: tests/webui/test_circuit.py:1684 expects "wiper and lead B is in mid-air".

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
