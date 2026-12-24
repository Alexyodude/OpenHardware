---
id: OH-419
title: get_blender.py names its URL twice when the download fails, and catches an
  exception that can no longer reach it
status: open
priority: P2
created: '2026-12-24'
---

Found while doing OH-416. When Blender's download fails for good, tools/get_blender.py prints its URL twice: once in its own `get_blender: URL:` prefix, and once in the SiteError, which since OH-416 always starts with the URL. The `http.client.HTTPException` in the same `except` can no longer be reached either, because build_site turns it into a SiteError; one test in tests/rules/test_get_blender.py still raises it from a stand-in. Nothing fails because of this: the message is only longer than it should be.

The change: drop the URL from the prefix and `HTTPException` from the `except`, and have the test fail the request itself instead of fetch_pinned. An OSError from the disk must still name the program.

Do it after OH-408, whose stored patch edits both files and would stop applying. This ticket claims neither file, so that OH-408 can.

Done when: a test shows the URL once in the message of a download that fails for good, and fails on the code before the change.

**Note 2026-12-24:** Not taken in the OH-417 batch: it waits on OH-408, as the ticket says. OH-408 is blocked behind OH-388 (in review), and its stored patch, which edits tools/get_blender.py and tests/rules/test_get_blender.py, is not on master yet (the pin is still download.blender.org). Doing this now would stop that patch applying. P2 so it is handed out on its own.
