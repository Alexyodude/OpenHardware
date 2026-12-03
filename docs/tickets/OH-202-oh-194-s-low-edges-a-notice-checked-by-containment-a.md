---
id: OH-202
title: 'OH-194''s low edges: a notice checked by containment, a PROVENANCE trace no
  tool repeats, a dispute side with no source'
status: done
priority: P2
owner: oh-202
created: '2026-10-08'
touches:
- tools/import_pindefs.py
- tests/rules/test_import_pindefs.py
- tests/rules/test_board_sources.py
---

Three low-severity edges the confirm review of OH-194 found (2026-10-08). None changes a board file or a run today.

1. "Reads in full" is checked by containment. `tools/board_manifest.py` (the PCBCUPID notice check) and `test_board_sources.py` (the notice against the fetched README) both ask whether the notice appears somewhere in the README, whitespace-normalised. The board files say the notice is the README in full. If PCBCUPID add text above it, both checks still pass and that sentence becomes false. Assert the whitespace-normalised README equals the notice.

2. PROVENANCE §2g says the Olimex ESP32-C3-DevKit-Lipo's pins were "traced 2026-09-30 in all three files" (revisions B, C and D). Revision B is KiCad 5, which `kicad.read_board` refuses (OH-198), and B and C are not fetched, so no committed tool can repeat those traces. Say how B and C were read, or narrow the claim to D. The source row's comment also says GPIO1 and GPIO5 sense the other way round on revision C from D's net labels; PROVENANCE says only that the labels are D's.

3. The dispute record that `tools/import_pindefs.py` writes when a variant names a pad the vendor's copper does not reach gives its "no pin" side `"sources": []`, while `disputed_by` names the board file for it. `pad_report` lists who claimed each side, so `python tools/import_pindefs.py <board>` prints a "no pin" side nobody stated. Board files are unaffected (the writer copies only `disputed_by`). Fill that side's sources from the row's board-file source.

Done when each of the three is fixed with a test that fails when it is reverted, or, for 2, the sentence says only what a committed tool can repeat.

**Note 2026-12-03:** Skipped by the batch-oh-9 small-ticket run and raised to P2: it cannot be finished while two of its files are held. Item 1's check is in tools/board_manifest.py (licence_evidence, the containment test over licence.quote and licence.notice), which OH-248 claims in progress, and item 2 is a sentence in PROVENANCE.md, which OH-244 claims in progress. Item 3 is in tools/import_pindefs.py (pad_report's caller, the {'chip_pin': None, 'sources': []} record), unclaimed when read; it was not done alone. Nothing was edited. Take this once OH-248 and OH-244 are done.

**Note 2026-12-03:** MILESTONES. M1: board_report's 'no pin' side of a variant-vs-copper dispute names the traced board file's citation, proved by a new test in tests/rules/test_import_pindefs.py that fails with the fix reverted. M2: test_board_sources.py asserts a fetched README equals the licence notice in full (whitespace-normalised), not merely contains it; a README with text added above the notice fails it. M3: the two parts held by other tickets are filed as new tickets naming their files with --touches: the board_manifest.py licence_evidence containment check (OH-248 holds it) and the PROVENANCE §2g Olimex sentence (OH-244 holds it). M4: pytest and python tools/checkall.py pass. M5: landed on origin/master with the claim check passing.

**Note 2026-12-03:** M1 done: test_the_no_pin_side_of_a_variant_and_copper_dispute_names_the_traced_file passes, and fails with the import_pindefs.py change reverted (the unnamed side comes back as sources []). M2 done: test_a_licence_read_from_a_fetched_file_is_in_that_file now compares the whitespace-normalised README to the notice whole. Both fetched PCBCUPID READMEs pass. A c3 README with one line prepended failed the new assertion and passed the old containment check; it was restored afterwards. M3 done: item 1's board_manifest.py half is OH-280 and item 2 is OH-294 (first filed as OH-285 and then OH-292, both ids taken on origin by the time of the push; the duplicate OH-292 was pushed and renumbered in f40e3ff). Both were filed with touches [] and their files named in the body, not --touches. rules/ticket-claims.md §2 refuses two open tickets claiming one file, and OH-248 and OH-244 hold those files. OH-280's commit was refused by the claim check until its touches were emptied. Whoever takes either ticket claims its files then.

**Note 2026-12-03:** M4 met: the targeted tests pass (tests/rules/test_import_pindefs.py, tests/rules/test_board_sources.py), and each new test fails with its fix reverted. checkall: every row passes except two. The claim row compared against an origin/master that had moved; a rebase fixed it, and check_ticket_claims standalone says OK. The other is pytest. The full pytest, run after python tools/build_core.py (a stale cortexm0.dll had failed about 40 board_run tests), has 19 failures, and none of them imports import_pindefs. OH-250, OH-277 and OH-245 (the OCP 8.0.1 vs 7.9.3 mismatch) cover some; the rest are filed as OH-313. The simplify CLI made no changes. M5 (landing) is next.

**Note 2026-12-03:** Landing came back from the coder/sonnet subagent without a push. Rebase, targeted tests and full suite were all fine (19 failed / 2960 passed, every failure on the known list in OH-245/250/277/313). It stopped because check_ticket_claims failed. The default base is the local 'master' ref, which was at d34804e and stale, so every file that had landed on origin showed up as OH-202's (the OH-300 bug). That ref belongs to the main checkout, so it was left alone. I rebased onto origin/master 94c437f. Its new non-ticket files are cortexm0, riscv32, import_3d_model and webui boards, none of which OH-202's files touch. The targeted tests passed again (133 passed). check_ticket_claims --base origin/master: OK. I landed it myself.

**Note 2026-12-03:** M5 met: OH-202 landed on origin/master as 848a553. M1-M5 are all met.
