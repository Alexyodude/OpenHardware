---
id: OH-360
title: The panel probe's fixed waits let a stalled node event loop snapshot before
  a landed drive's refetch answers
status: open
priority: P3
created: '2026-12-14'
---

Found by OH-313 (its item 7): tests/webui/test_board3d.py test_the_state_is_asked_for_only_after_the_drive_has_landed failed once on the owner's Windows machine (2026-12-03, a browser assertion that the line is what the landed drive left). Not reproduced 2026-12-14 on Linux: 5 serial runs and 48 parallel runs on 4 cores all passed. A likely cause, read from PANEL_STUB and PANEL_PROBE: the drive lands on a 40 ms real timer, the refetch it starts answers on a fresh setTimeout(0), and the step snapshots on a 150 ms timer set before both. If the event loop stalls past 150 ms, the 40 ms and 150 ms timers are both due; node runs them in expiry order, so the 150 ms snapshot fires before the refetch's new 0 ms timer and the line still shows the old TA. Fix when it can be made red: a step that waits for the state fetches it started to answer rather than for a fixed time, or a fake clock in the probe. tests/webui/test_board3d.py was unclaimed when this was filed. Close it as unreproduced if it never recurs.
