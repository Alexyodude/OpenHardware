---
id: OH-512
title: A load whose pins request fails once never tells the new session what the bench
  drives
status: done
priority: P3
owner: worker/batch-oh-512
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
---

Found by OH-503's reviewer and confirmed in a copy of its test: reload the running board and let the one /api/board/pins request of reload() (webui/static/board3d-panel.js) fail. reload() throws before it draws, so view.posted stays as it was and nothing is posted to /api/board/drive for the new session. The poll does not mend it either: levels() calls reload() again only while layout.read_levels is false, and the last session's layout still has it true; five polls later there was still no post. The three loads in webui/static/emulator.js also call that reload() with no catch, so the failure is an unhandled rejection in the console. Not OH-503, whose fix makes sure reload() is called and does not change what a failed one does. Done when a test fails that one request on a reload of the running board and sees the bench posted once to the new session at a later poll.

**Note 2026-12-25:** Nothing is claimed yet, because the patches of OH-499 and OH-503 change webui/static/board3d-panel.js too and a claim here would hold them up. The panel is unclaimed today: take it with `tickets.py set OH-512 --touch` on starting. The harness to start from is tests/webui/test_refused_state_load.py, in OH-503's patch until that lands.

**Note 2026-12-25:** Fixed in reload() (webui/static/board3d-panel.js): a lost pins request no longer escapes it, and a lost or refused one is asked for again by the next state poll, so showBoard re-arms the post to the new session. Tests are in tests/webui/test_bench_board_change.py, which has the harness; both new ones fail on the panel before. The patches on branches oh-499-owner, oh-503-owner and oh-506-owner still apply over this (git apply --check; their tests were not rerun).

**Note 2026-12-25:** Landed as 93c63ecf. On that commit tests/webui gave "1063 passed, 351 skipped, 4 xfailed, 1 subtests passed", with all 11 tests of tests/webui/test_bench_board_change.py run and none skipped, and check_licenses, check_deltas, check_banned_symbols, check_board_claims and the claim check passed.
