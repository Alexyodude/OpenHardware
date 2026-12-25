---
id: OH-557
title: A Step still out when Load or Build is pressed writes over the new board's
  report
status: in-progress
priority: P2
owner: worker/oh-557
created: '2026-12-25'
---

Found by OH-547's reviewer, and seen by its worker in a probe that runs the page's own `webui/static/emulator.js` against a fake server. Load and Build wait for the clock's last tick before they ask for the new board, but not for a Step. So three things can go wrong when Load or Build is pressed while a Step is still out:

- **The report is lost.** When the Step's answer comes after the new board's, the report reads "<new board>: stepped. pc ..." and the line that said what was loaded or built is gone. This was seen, and it is the same before and after OH-547.
- **The step can run on the new board**, if its request reaches the server after the load. The reviewer saw this too.
- **The Step can throw**, if the answer to that load is lost: `stepLoadedBoard` then reads `boardImage.board` with `boardImage` null. This was read in the code and not run.

The reviewer saw one more, with a Run instead of a Load: a Step that lands after a new clock has started calls `showBoardRunning(false)`, so the button says "Run" over a running board.

Likely one fix: Load, Build and Run wait for a Step that is out as they wait for the clock. The 8086's own Load, `loadSelected`, does not go through `whileReplacing` either; check whether it needs the same.

The fix needs `webui/static/emulator.js`, which OH-536 claims (lent by OH-161), and goes in after OH-547, whose patch adds `whileReplacing`. tests/webui/test_refused_state_load.py, in that patch, already holds requests back and presses the buttons.

Done when a test presses Step and then Load, and Step and then Build, with the step answered last, and the report still says what was loaded or built and the new board has taken no step.

**Note 2026-12-25:** Skipped in the OH-554..559 batch (2026-12-25): the fix needs webui/static/emulator.js, which OH-536 (in progress) claims. Nothing was changed. Set open at P2 to be taken once OH-536 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, over OH-503's, OH-511's, OH-528's, OH-547's and OH-549's changes, which wait for the same file.

## Milestones

- [ ] A test presses Step and then each Load and Build with the step answered last, and the report still says what was loaded or built.
- [ ] The same test shows that the new board has taken no step, with the step's request held back until after the press.
- [ ] A test presses Step and then a Load whose answer is lost, and the Step throws nothing of its own.
- [ ] A test presses Step and then Run, and the button says Stop over the running board.
- [ ] The 8086's own Load is checked against a Step that is out, and is either held by a test or written down here as not affected.
- [ ] The new tests fail on the code before, and tests/webui passes with the change over the five earlier patches on the current master.
- [ ] A reviewer who did not write the change approves it, and this ticket says how to land it.
