---
id: OH-250
title: Five composer tests fail rather than skip in a checkout with no third_party
  fetched
status: done
priority: P2
created: '2026-11-05'
---

Found 2026-11-05 under OH-174, in a fresh worktree where third_party/ (git-ignored) was never fetched. tests/rules/test_compose_board_3d.py: 5 failed, 155 passed, 135 skipped. The file's convention is to skip by name what is not fetched (_fetched, 'SKIPPED: <file> is not fetched. Run: ...'), and these five do not:

- test_every_composed_board_draws_its_routing: AssertionError 'only 0 layouts are fetched, so this is thin' (line ~3933).
- test_the_usb_c_shell_is_an_obround_and_not_a_box: AssertionError '0 sockets are built, and there are three' (line ~4132).
- test_a_curved_wire_on_the_silkscreen_is_read_as_a_pin_one_marker, test_a_circle_on_the_silkscreen_is_read_as_a_pin_one_marker, test_a_curved_outline_is_not_a_pin_one_marker: tools.eagle.EagleError, FileNotFoundError on third_party/arduino-uno/UNO-TH_Rev3e.brd.

So python tools/checkall.py reports 'FAILED: the test suites pass' on any checkout that has not run the fetches, and a real failure in that row is indistinguishable from an unfetched tree. OH-216's closing note saw a neighbouring set (usb_b paddle, rounding the shell) fail the same way and put it down to a stale cache, unverified.

Done when: each of the five skips naming the file and the command that fetches it when that file is absent, and still fails when it is present and wrong (a thin-coverage assertion such as 'only 0 layouts' should fail only when some layout is fetched); a test shows the skip, red with the old behaviour.

**Note 2026-12-03:** Skipped by the batch-oh-230 run, no code changed. All five tests are in tests/rules/test_compose_board_3d.py, which OH-199 (in-progress) claims. Take it once OH-199 is done; OH-276 and OH-277 are the same kind of unfetched-checkout failure.

**Note 2026-12-03:** Handed out again by MOI on 2026-12-03 and not taken; no code changed. OH-199 went back in-progress at 03:32 (de1bb53), owner oh-199-worktree, and still claims tests/rules/test_compose_board_3d.py, where all five tests live. Claiming that file here would collide in check_ticket_claims, and the guard refuses the write. Take this once OH-199 is done, and fold in OH-277 (same file, same kind of fix). MOI hands this out because OH-250 has no touches, and adding touches would collide while OH-199 is open.

**Note 2026-12-14:** Done 2026-12-14 by OH-356's c83e828 (2026-12-03), closed on the owner's word: on master feebcd0 with no third_party layouts, Uno .brd or built sockets, all five tests skip by name (no vendor layout is fetched; no USB socket is built, run python tools/model_from_datasheet.py; UNO-TH_Rev3e.brd is not fetched, with the get_board_sources.py command), where they failed before. OH-277's test in the same file is not checked here.
