---
id: OH-549
title: Pressing Load with nothing picked while the board runs loses the reason at
  the next tick
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-528 and seen in Chromium: run a loaded board, then press Load with no file picked. "Choose a compiled image first." shows beside the report and is gone at the next tick, a fraction of a second later, because the run's `onTick` in `webui/static/emulator.js` writes both lines on every tick: `boardSays(runLine(report), stopDetail(report.status, report.detail))`. The press then looks as if it did nothing. The artefact Load with nothing picked goes the same way. A load that gets as far as the server is not affected, since it stops the clock first.

It is so with OH-528's change and without it. The fix needs `webui/static/emulator.js`, which OH-161 claims, and goes in after OH-503, OH-511 and OH-528, whose patches change the same lines.

Done when a test presses Load with nothing picked while the board runs, lets a tick land, and still sees the reason; and when a load that works, or the board stopping, clears or replaces it.

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/emulator.js, which OH-536 (in progress) claims today, and it still goes in after OH-503, OH-511 and OH-528, which change the same lines. Nothing was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
