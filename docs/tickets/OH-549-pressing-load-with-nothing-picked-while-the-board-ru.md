---
id: OH-549
title: Pressing Load with nothing picked while the board runs loses the reason at
  the next tick
status: in-progress
priority: P2
owner: worker/oh-549
created: '2026-12-25'
---

Found in OH-528 and seen in Chromium: run a loaded board, then press Load with no file picked. "Choose a compiled image first." shows beside the report and is gone at the next tick, a fraction of a second later, because the run's `onTick` in `webui/static/emulator.js` writes both lines on every tick: `boardSays(runLine(report), stopDetail(report.status, report.detail))`. The press then looks as if it did nothing. The artefact Load with nothing picked goes the same way. A load that gets as far as the server is not affected, since it stops the clock first.

It is so with OH-528's change and without it. The fix needs `webui/static/emulator.js`, which OH-161 claims, and goes in after OH-503, OH-511 and OH-528, whose patches change the same lines.

Done when a test presses Load with nothing picked while the board runs, lets a tick land, and still sees the reason; and when a load that works, or the board stopping, clears or replaces it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/emulator.js, which OH-536 (in progress) claims today, and it still goes in after OH-503, OH-511 and OH-528, which change the same lines. Nothing was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, over OH-503's, OH-511's, OH-528's and OH-547's changes, which wait for the same file.

## Milestones

- [ ] A test presses Load with nothing picked while the board runs, lets a tick land, and still sees the reason beside the report; the same for a listed artefact's Load with nothing to load.
- [ ] A test shows the reason going when a Load works, and when the board stops, by Stop and by the board itself.
- [ ] The new tests fail on the code before, and on each version with one part of the fix taken out.
- [ ] tests/webui passes with the change, on the current master with the four earlier patches applied.
- [ ] An opus reviewer who did not write the change approves it.
- [ ] The reviewed patch applies over OH-503, OH-511, OH-528 and OH-547 on the current master, and this ticket says how to land it.
