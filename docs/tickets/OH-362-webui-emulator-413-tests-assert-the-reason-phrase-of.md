---
id: OH-362
title: webui emulator 413 tests assert the reason phrase of a newer Python than 3.12
status: done
priority: P3
created: '2026-12-20'
touches:
- tests/webui/test_emulator.py
---

Three tests in tests/webui/test_emulator.py fail on origin/master under Python 3.12.3: test_an_oversized_body_is_refused_from_its_header_and_the_connection_closes, test_a_413_reaches_a_client_that_has_already_sent_some_of_the_body and test_a_100_continue_is_not_offered_for_a_body_that_will_be_refused. They assert the status line 'HTTP/1.1 413 Content Too Large', and http.server on 3.12 sends 'Request Entity Too Large'; the phrase was renamed in a later Python. Found while landing OH-285; the failures are on a clean git archive of origin/master. Fix: compare the status code, not the reason phrase.

**Note 2026-12-20:** Landed: the three 413 tests compare the status code via _code(); 3 failed before and 60 passed after on Python 3.12.3
