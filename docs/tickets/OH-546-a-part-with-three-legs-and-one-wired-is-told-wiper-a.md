---
id: OH-546
title: A part with three legs and one wired is told wiper and b is in mid-air
status: in-progress
priority: P2
owner: worker/oh-546
created: '2026-12-25'
---

Found in OH-524. `analyse` in webui/static/circuit.js ends the reason of a part with one leg wired with "is in mid-air", however many legs it names. Run under node on master with a part whose terminals are a, wiper and b and only a wired: "only its a is wired, so no current can return — wiper and b is in mid-air". With two legs or more in mid-air it should say "are". Done when a test in tests/webui/test_circuit.py gives a part with three legs and one wired, reads "wiper and b are in mid-air", and fails on the code before, while a part with two legs still reads "is in mid-air". Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [ ] `analyse` told of a part with three legs and one wired says "wiper and lead B are in mid-air", in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] A part with two legs and one wired still reads "is in mid-air", and a test holds it
- [ ] On random benches solved by the code before and after, the only reports that differ are parts with two legs or more in mid-air, and only by "is" becoming "are"
- [ ] The change applies over each end of the circuit.js queue, and tests/webui/test_circuit.py fails nothing there that it does not already fail
- [ ] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where master does
- [ ] A reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 and OH-536 claim its files, the patch in this ticket applies to origin/master and its tests pass from it

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/circuit.js, which OH-161 (in progress) claims, and its test needs tests/webui/test_circuit.py, which OH-536 (in progress) claims. Nothing was changed. It waits for both to be done.

**Note 2026-12-25:** The fix changes an assertion that already exists: tests/webui/test_circuit.py:1684 expects "wiper and lead B is in mid-air".

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
