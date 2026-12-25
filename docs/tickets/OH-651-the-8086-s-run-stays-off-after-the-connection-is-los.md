---
id: OH-651
title: The 8086's Run stays off after the connection is lost during a run
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-647's reviewer and reproduced on 2026-12-25 over OH-647's patch.

`runContinuously` in webui/static/emulator.js ends with a `refresh` that puts its Run button back. When the connection is lost during a run, so that both the run's last state request and that `refresh` fail, nothing redraws the toolbar. Run stays disabled, though nothing is running any more, until a Step redraws it. The button behaved so before OH-647. Since OH-647's patch the keys F5 and r press that button, so they no longer start the run again either.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647. No claim is made here, because the claim check allows a file one open ticket.

Done when a test lets a run start, fails every state request from then on, and finds Run enabled and Stop disabled once the run has ended, with the error still on the detail line; and when it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by its batch worker, no code written. The wait is webui/static/emulator.js, which OH-536 claims (lent by OH-161). The fix also goes in after OH-647, itself blocked on that file: commit 63a84336 on the local branch oh-647-owner, where runContinuously is the same as on master. Untested suggestion for whoever takes it: the refresh() in the finally block is the only redraw after a run, so when it throws, renderStatus never runs. Set Run and Stop there whether or not that refresh succeeds, but only while the 8086 owns the panes, since showMachine disables all five over a loaded board.
