---
id: OH-454
title: A panel test snapshots after a fixed 30 ms, so a stalled event loop fails it
  before the refetch answers
status: in-progress
priority: P3
owner: worker/oh-449-batch
created: '2026-12-24'
touches:
- tests/webui/test_board3d.py
---

Found while landing OH-445: tests/webui/test_board3d.py test_an_accepted_temperature_refreshes_what_the_board_reports_once failed once in a full run at load 40 on 12 cores. The line still read TA 0xC190 with the one refetch started. It is what OH-360 fixed in the test beside it: the step snapshots after a fixed `wait` of 30 ms, and a stalled event loop runs that timer before the refetch's. Shown on origin/master (afd3950c) with OH-360's own `stall` key: with `"wait": 30, "stall": 200` in every step of the file that waits 30 ms, this test fails and every other passes (1 failed, 117 passed, 5 skipped); with `"settle": True, "stall": 200` in the same places, all pass (118 passed, 5 skipped). 24 runs without the stall, eight at a time, all passed. Fix: `settle` instead of `wait` in this test's two steps, with `stall` on a copy or on the test itself to hold it. OH-437 claims the file until it is done. Files it needs: tests/webui/test_board3d.py.
