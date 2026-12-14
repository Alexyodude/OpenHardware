---
id: OH-276
title: test_import_pindefs fails rather than skips in a checkout that fetched the
  BSPs but not every board source
status: done
priority: P2
owner: oh-276-worktree
created: '2026-11-05'
touches:
- tools/import_pindefs.py
---

Found 2026-11-05 under OH-64, in a worktree whose third_party/ held only bsp/ (arduino-esp32, arduino-pico, seeed-nrf52, seeed-samd, silabs-arduino, zephyr). _needs_the_fetched_packages skips only when the BSPs are absent, so with them present and the rest absent:

- test_the_committed_modules_match_the_generator and test_the_committed_board_files_match_the_generator raise PindefError for third_party/seeed-pcb and third_party/adafruit-feather-esp32-c6 (the C5's and C6's blocks, and the Feather's file);
- test_the_real_tree_never_resolves_a_pad_from_nothing fails on ('MTMS', 4) and test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag fails too. These two may be the S3's arduino-esp32 variant moving at today's HEAD rather than the partial fetch: unverified.

The same class as OH-250 (composer tests), in another file. Done when: each test that needs a source skips by name with the fetch command when that source is absent, and still fails when it is present and wrong; the two S3 failures are reproduced on a full fetch and either fixed or filed.

**Note 2026-12-03:** Skipped by the OH-263 batch (2026-12-03): the skips belong in tests/rules/test_import_pindefs.py, which OH-218 (in-progress) claims. No touches stated here, a second claim being a collision the claim check fails.

## Milestones

- [ ] M1 A new test in tests/rules/test_import_pindefs.py is red against the old `_needs_the_fetched_packages` (a board source outside `third_party/bsp` absent, no skip) and green with the fix.
- [ ] M2 With `third_party/` holding only `bsp/`, the three generator tests (`test_the_real_tree_never_resolves_a_pad_from_nothing`, `test_the_committed_modules_match_the_generator`, `test_the_committed_board_files_match_the_generator`) are SKIPPED, each reason naming the absent directory and its `python tools/get_board_sources.py <name>` command.
- [ ] M3 With every source fetched, the same three tests run and pass rather than skip.
- [ ] M4 The two S3 failures are run against arduino-esp32 at today's HEAD in a separate clone, the outcome is recorded here with the revision, and each reproduced failure is fixed or filed.
- [ ] M5 `python tools/checkall.py` and pytest pass, and the change is on origin/master.

**Note 2026-12-03:** Reproduced at arduino-esp32 HEAD e059110 (2026-12-02) in a separate clone, other packages as fetched: test_the_real_tree_never_resolves_a_pad_from_nothing, test_the_committed_modules_match_the_generator and test_the_committed_board_files_match_the_generator PASS (3 passed in 9 min), so the ('MTMS', 4) the ticket saw in the first is not reproduced at today's HEAD. test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag FAILS with ('MTMS', 4): upstream 6729985 'feat(board): Move Kode Dot to ESP32-P4 (#12953)' took kodedot out of the esp32s3 variants, leaving MTMS/MTDI/MTDO/MTCK in XIAO_ESP32S3_Plus, esp32s3usbotg, fobe_quill_esp32s3_mesh and uPesy_esp32s3_basic, all still agreeing on 42/41/40/39; USB_DN/USB_DP stay in 5 and agree. At the pinned 2787dab all five tests pass on a full fetch. The generator depends on agreement, not on the count, so the fix is to the test's count assertion.

**Note 2026-12-14:** Done 2026-12-14 by OH-356's c83e828 (2026-12-03), closed on the owner's word: on master feebcd0 with third_party holding the --fetch packages and no hand-fetched board sources, the whole-tree generator tests check every other board and skip naming the rest and how to fetch each (M1-M2); the S3 USB/JTAG test asserts agreement rather than a count and passes (M4). M3, a run with every source fetched, was not done here: those sources are downloaded by hand. python tools/checkall.py passes on feebcd0 (M5).
