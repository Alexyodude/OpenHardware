---
id: OH-397
title: A composer test downloads the newstroke font from its author's wiki
status: in-progress
priority: P3
owner: batch-oh-397
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
---

`test_a_board_not_fetched_is_skipped_and_the_rest_still_compose` in `tests/rules/test_compose_board_3d.py` calls `compose.main` with only `compose.compose` stood in for. In a tree where the font is not fetched, `main` then downloads it for real, from https://vovanium.ru, into the checkout's `third_party/newstroke`. So the first run of that file in a fresh checkout depends on the network, waits up to `FETCH_TIMEOUT_S` for a silent server, and skips a different number of tests from the second.

Seen on 2026-12-24 at 7f494db6, in a fresh clone with `urlopen` logged by test: that test made the one request, and nothing else in the file did.

Done when running `tests/rules/test_compose_board_3d.py` in a fresh clone asks for no address and leaves no `third_party/newstroke`, and a test or fixture fails when one does. Standing in for `newstroke_font`, as `test_a_run_of_the_tool_fetches_the_font_before_it_composes` does, is enough for this one.
