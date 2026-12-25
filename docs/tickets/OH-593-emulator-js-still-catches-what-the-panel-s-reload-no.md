---
id: OH-593
title: emulator.js still catches what the panel's reload no longer throws
status: in-progress
priority: P2
owner: worker/oh-593
created: '2026-12-25'
---

Since OH-556, window.boardPins.reload logs what it throws and resolves. So the .catch(() => {}) on it in webui/static/emulator.js never runs: one after the start-up board lookup, one in the board picker's change listener. The comment over the picker listener still says the error is swallowed like the start-up call's, which is no longer true. Done when both catches and that comment say what now happens, with the node tests of tests/webui/test_bench_board_change.py and test_emulator.py passing.

**Note 2026-12-25:** The fix is in webui/static/emulator.js, which OH-536 (in progress) claims, so the claim check refuses it here and touches is empty. Claim it once OH-536 is done.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. The only file to change, webui/static/emulator.js, is still OH-536's (in progress), read with tickets owner today. The two .catch(() => {}) calls on window.boardPins.reload and the comment over the board picker's listener are still there.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] 1. A patch that takes both catches off `window.boardPins.reload` in `webui/static/emulator.js`, and corrects the comment over the picker's listener, is written and applies to origin/master
- [ ] 2. With the patch, tests/webui/test_bench_board_change.py, test_emulator.py and test_board3d.py pass, and a start-up lookup and a pick whose redraw fails each log once and leave no unhandled rejection
- [ ] 3. A reviewer who did not write the patch approves it
- [ ] 4. The change is on origin/master, in `webui/static/emulator.js`
