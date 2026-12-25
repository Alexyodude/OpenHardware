---
id: OH-666
title: The 8086's "not an address" stays after a Load has replaced the address
status: open
priority: P2
created: '2026-12-26'
---

Found by OH-664's reviewer and played with the probe of tests/webui/test_run_loops.py on 2026-12-26, with and without OH-664's patch.

On the 8086, type zz into the memory address box (`#at` in webui/static/emulator.js): the note beside it reads "not an address". Press Load. The Load writes its sample's address, 0200, into the box and draws that memory, and the note still says "not an address", now of a good address. Only typing an address clears it: nothing in `loadSelected` touches `#memnote`.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161). No claim is made here, because the claim check allows a file one open ticket. If it goes in after OH-664, the note is to be cleared where the Load writes the box.

Done when a test types a bad address, presses Load and finds the note empty, and fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Skipped, nothing written: the fix is in `loadSelected` of webui/static/emulator.js, which OH-536 still claims (in progress on 2026-12-26). Unclaimed files cannot do it rightly: a second listener on the Load button would also clear the note after a refused Load, whose box still holds the bad address. Once OH-536 is done: claim webui/static/emulator.js and tests/webui/test_run_loops.py, put the queued OH-664 patch in first (branch `oh-664-owner`, 196bc523), then clear `#memnote` where its `loadSelected` writes `#at`, inside `typed === before`.
