---
id: OH-690
title: The older-state-answer test in test_board3d.py fails when node stalls
status: open
priority: P3
created: '2026-12-26'
touches:
- tests/webui/test_board3d.py
---

tests/webui/test_board3d.py::test_an_older_state_answer_does_not_overwrite_a_newer_one fails now and then on a slow machine. Seen on Windows on 2026-12-26 while running the suite for OH-641: it failed in a full run and once more alone, then passed 3 of 3; OH-290's note of 2026-12-25 records the same failure.

The test waits 10 ms after the first temperature and 200 ms after the second, and reads the page when the 200 ms are over. When node's event loop stalls, the snapshot is taken before the newest answer has landed. Measured by running its scenario 5 times each way: as it is, wrong 0 of 5; with a 300 ms stall in the last step, wrong 5 of 5; with the same stall and that step's `settle`, wrong 0 of 5. OH-360 added `settle` for the same fault in another test of this file.

Left to do: give the last step `settle` in place of its fixed wait, and show with a `stall` that the test then passes, and that it still fails on a page that lets the older answer overwrite the newer one.
