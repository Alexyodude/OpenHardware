---
id: OH-294
title: PROVENANCE §2g says the Olimex C3 Lipo's pins were traced in revisions B, C
  and D; only D is fetched or read
status: done
priority: P3
created: '2026-12-03'
touches:
- PROVENANCE.md
- tools/board_sources.py
- tests/rules/test_board_sources.py
---

Held out of OH-202 (its item 2), because OH-244 claims PROVENANCE.md and OH-248 claims tools/board_sources.py; whoever takes this claims the files it edits then.

PROVENANCE.md §2g says the Olimex ESP32-C3-DevKit-Lipo's pins hold for revisions B, C and D alike, every EXT1 and EXT2 pad 'traced 2026-09-30 in all three files, though only D's is fetched'. Nothing in this repository can re-run that trace for B or C:

- tools/board_sources.py's Olimex row lists HARDWARE/ESP32-C3-DevKit-Lipo_Rev_B as 'KiCad 5' and Rev_C as a KiCad board, each noting 'revision D is the one read'; neither is fetched.
- kicad.read_board refused KiCad 5 boards before OH-198, so revision B's file could not have been read by this repo's reader on that date.

So the sentence states a check that no test or tool here performed or can repeat. Fix one of two ways:

1. Narrow it to revision D, the one read, and say B and C are expected to match from Hardware-revision-changes.txt (which is quoted, and names what changed), not traced; or
2. Fetch B and C's boards, read them with tools/kicad.py, and add a test that their EXT1/EXT2 pads reach the same module pads as D's, so the sentence is held.

Also check the row comment in tools/board_sources.py that GPIO1/GPIO5 sense the other way round on revision C against the same evidence.

Done when §2g claims only what a named test or fetched file in this repo shows, and a test fails if the sentence names a revision that nothing reads.

**Note 2026-12-14:** Option 1 taken. PROVENANCE.md 2g now says the Olimex C3 Lipo's pins are revision D's, the one fetched and read, and that B and C are expected to reach the same module pads from Hardware-revision-changes.txt (opened 2026-09-30, not fetched), not traced. tools/board_sources.py's row comment on GPIO1/GPIO5 attributed the swap to that file ('says') and claimed no trace of C; it now says so outright (C's way round is the file's word, C's board not fetched or read). Nothing was fetched. Evidence: tests/rules/test_board_sources.py::test_provenance_names_only_the_olimex_c3_revisions_it_fetches, red against the old 2g (named B and C, which no wanted path fetches) and green after; ::test_the_check_below_catches_a_trace_of_revisions_nothing_fetches is its negative control, on the old sentence. The check exempts a sentence saying 'not traced', so it holds the wording, not the trace itself.
