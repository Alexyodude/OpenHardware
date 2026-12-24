---
id: OH-396
title: The composer's font fetch ends in a traceback when the server closes the connection
  partway
status: in-progress
priority: P3
owner: batch-oh-396
created: '2026-12-24'
---

Found under OH-393. That ticket's patch makes `main()` in `tools/compose_board_3d.py` catch `OSError` around `fetch_newstroke()`, which covers a server that cannot be reached and one that goes silent. A server that states a length and closes the connection before sending that much raises `http.client.IncompleteRead`, an `HTTPException` and not an `OSError`, so it still ends the run in a traceback with no board composed.

Seen on 2026-12-24 with `NEWSTROKE` pointed at a local plain-http server that stated 210057 bytes, sent 3 and closed: `IncompleteRead(3 bytes read, 210054 more expected)`, with OH-393's patch and without it.

The fix is to catch `http.client.HTTPException` there as well. Done when `test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run` in `tests/rules/test_compose_board_3d.py` has a case whose `read()` raises `IncompleteRead`, which fails without the fix.

Waits for OH-393, which brings that test, and for OH-199, which claims `tools/compose_board_3d.py`; claim both files when those tickets are done.
