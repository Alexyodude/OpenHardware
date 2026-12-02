---
id: OH-280
title: board_manifest's licence_evidence checks a notice 'read in full' by containment
status: open
priority: P3
created: '2026-12-03'
touches: []
---

Split from OH-202 item 1, because OH-248 holds tools/board_manifest.py and tests/rules/test_board_manifest.py in progress. It claims nothing until it is taken (two open tickets may not claim one file, rules/ticket-claims.md §2); whoever takes it claims those two files then.

tools/board_manifest.py licence_evidence checks a source's licence.quote and licence.notice the same way: whitespace-normalised, each must appear somewhere in the fetched file (`for words in (licence.quote, licence.notice): if ... not in text`). The sentence it then writes into the board file says the notice 'reads in full {notice!r}', and tools/board_sources.py documents Licence.notice as the text the file asks any redistribution to include, in full. If PCBCUPID add text above or below the notice in a Glyph README, the check still passes and the board file's sentence becomes false.

OH-202 fixed the same check in tests/rules/test_board_sources.py (test_a_licence_read_from_a_fetched_file_is_in_that_file): a set notice must equal the whole whitespace-normalised file, and a README with one line added above it fails. Do the same in licence_evidence: keep containment for quote, require equality for a non-empty notice, and add a test in tests/rules/test_board_manifest.py that fails when reverted (a fetched or synthetic README with text added above the notice must raise ManifestError).

Done when licence_evidence refuses a notice file with any text beyond the notice, with a test that fails when it is reverted.
