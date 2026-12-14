---
id: OH-280
title: board_manifest's licence_evidence checks a notice 'read in full' by containment
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/board_manifest.py
- tests/rules/test_board_manifest.py
---

Split from OH-202 item 1, because OH-248 holds tools/board_manifest.py and tests/rules/test_board_manifest.py in progress. It claims nothing until it is taken (two open tickets may not claim one file, rules/ticket-claims.md §2); whoever takes it claims those two files then.

tools/board_manifest.py licence_evidence checks a source's licence.quote and licence.notice the same way: whitespace-normalised, each must appear somewhere in the fetched file (`for words in (licence.quote, licence.notice): if ... not in text`). The sentence it then writes into the board file says the notice 'reads in full {notice!r}', and tools/board_sources.py documents Licence.notice as the text the file asks any redistribution to include, in full. If PCBCUPID add text above or below the notice in a Glyph README, the check still passes and the board file's sentence becomes false.

OH-202 fixed the same check in tests/rules/test_board_sources.py (test_a_licence_read_from_a_fetched_file_is_in_that_file): a set notice must equal the whole whitespace-normalised file, and a README with one line added above it fails. Do the same in licence_evidence: keep containment for quote, require equality for a non-empty notice, and add a test in tests/rules/test_board_manifest.py that fails when reverted (a fetched or synthetic README with text added above the notice must raise ManifestError).

Done when licence_evidence refuses a notice file with any text beyond the notice, with a test that fails when it is reverted.

**Note 2026-12-14:** licence_evidence keeps containment for licence.quote and now requires a non-empty licence.notice to equal the whole whitespace-normalised file, refusing otherwise with 'does not read <notice> and nothing else'. Evidence: tests/rules/test_board_manifest.py::test_a_licence_file_with_text_beyond_its_notice_is_refused, synthetic so it runs unfetched (the Glyph C3 registry notice as README.md under tmp_path, rewrapped with CRLF, passes; the same with a line added above raises ManifestError). Red against the old code (DID NOT RAISE), green after. The existing notice test's 'does not read ...' assertion still holds.
