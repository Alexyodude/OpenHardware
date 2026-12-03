---
id: OH-356
title: 'CI is red: four tests fail on a runner that has no vendor files, a sliced
  corpus and a newer ESP32 package'
status: done
priority: P1
created: '2026-12-03'
touches:
- tests/rules/test_import_pindefs.py
- tests/rules/test_compose_board_3d.py
- tests/i8086/test_timing.py
---

The rules workflow has failed on every master push since 2026-08-23 (293 of the last 313 runs). Run 47073689512 (2026-12-03) fails 10 tests, from four causes, none in product code: (1) five tests in tests/rules/test_compose_board_3d.py read the Arduino Uno's .brd, the fetched KiCad layouts or the modelled USB sockets, which CI never has, and fail where their siblings skip by name; (2) three tests in tests/rules/test_import_pindefs.py read board sources that live outside third_party/bsp (third_party/adafruit-feather-esp32-c6, third_party/seeed-pcb), which --fetch does not clone, and raise PindefError; (3) test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag pins five esp32s3 variants stating MTMS=42, and upstream arduino-esp32 at 6793dff states it in four (kodedot no longer does), against an unpinned package; (4) tests/i8086/test_timing.py samples one corpus file in 13, which over CI's 44-opcode slice reads lengths 2-5 only. Done when the rules workflow passes on master.

**Note 2026-12-03:** Milestones. M1: the five tests in tests/rules/test_compose_board_3d.py that read the Uno's .brd, fetched KiCad layouts or modelled USB sockets skip by name, not fail, on the CI runner (the rules run on the fix commit shows them skipped). M2: the three whole-tree tests in tests/rules/test_import_pindefs.py check every fetched board and skip naming the unfetched ones, never raising PindefError, on the CI runner. M3: test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag passes against arduino-esp32 6793dff on the CI runner. M4: tests/i8086/test_timing.py reads CI's opcode slice whole and passes there. M5: the rules workflow concludes success on master at or after c83e828. The fix landed as c83e828 before the ticket was marked taken.

**Note 2026-12-03:** M1-M5 ticked on rules run 47076177293 at c83e828: conclusion success; the whole-suite step reports 3038 passed, 712 skipped, 0 failed, so the five compose tests, the three pindefs whole-tree tests, the S3 variant test and test_timing.py no longer fail on the runner. The new skips name what is missing (the .brd, 'no vendor layout is fetched', 'no USB socket is built', and the unfetched boards by name with how to fetch each). pytest is not installed in this worktree's environment, so the runner is the evidence. A sonnet architect pass approved the fix. It noted two minor gaps that predate the fix and need no ticket: a partial fetch (one layout, or one or two sockets) still fails the count asserts rather than skipping, and _unfetched tests is_dir() only, so a half-cloned source raises. The simplify CLI, scripts/check-ticket-claims.mjs and tickets sync do not exist here; the claim check is python tools/check_ticket_claims.py.

**Note 2026-12-03:** Landing came back from the subagent without a push: python tools/check_ticket_claims.py diffs against the local master ref, which in this worktree is stale (d4bfc28), so it listed about 100 other tickets' files (OH-300's bug). Run with --base origin/master, it passed (OK, 318 tickets), and 132718a landed. The diff against origin/master was the OH-356 ticket file alone.
