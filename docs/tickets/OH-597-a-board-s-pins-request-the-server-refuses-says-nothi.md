---
id: OH-597
title: A board's pins request the server refuses says nothing is loaded and to pick
  a board already picked
status: done
priority: P3
owner: worker/batch-oh-596
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
- tests/webui/test_board3d.py
---

Found by the closing review of the OH-560 batch, read in the code and not run. In reload() in webui/static/board3d-panel.js, a /api/board/pins answer that is not OK for a picked board (a 500, say) clears the table and puts WAITING on the note line: 'Nothing is loaded yet, so there is no board to draw. Pick one above, ...'. A board is picked, and the sentence does not say the request was refused. OH-560 covers only a request with no answer at all. Done when a refused request says the pins could not be fetched, or what the server answered, with a test.

While in that function: the OH-560 comment says 'none still asked for', but its condition 'mine === sent' only says no newer request is out, so the sentence can show while an older request for the same board is still out. Say 'none newer'.

**Note 2026-12-25:** Reviewed before landing by a sonnet architect agent: APPROVE, with two stale comments that were fixed before the commit. Ralph's closeout did not record the approval, as it arrived as a hand-back.
