---
id: OH-419
title: get_blender.py names its URL twice when the download fails, and catches an
  exception that can no longer reach it
status: in-progress
priority: P2
owner: oh-419-worktree
created: '2026-12-24'
touches:
- tools/get_blender.py
- tests/rules/test_get_blender.py
---

Found while doing OH-416. When Blender's download fails for good, tools/get_blender.py prints its URL twice: once in its own `get_blender: URL:` prefix, and once in the SiteError, which since OH-416 always starts with the URL. The `http.client.HTTPException` in the same `except` can no longer be reached either, because build_site turns it into a SiteError; one test in tests/rules/test_get_blender.py still raises it from a stand-in. Nothing fails because of this: the message is only longer than it should be.

The change: drop the URL from the prefix and `HTTPException` from the `except`, and have the test fail the request itself instead of fetch_pinned. An OSError from the disk must still name the program.

Do it after OH-408, whose stored patch edits both files and would stop applying. This ticket claims neither file, so that OH-408 can.

Done when: a test shows the URL once in the message of a download that fails for good, and fails on the code before the change.

**Note 2026-12-24:** Not taken in the OH-417 batch: it waits on OH-408, as the ticket says. OH-408 is blocked behind OH-388 (in review), and its stored patch, which edits tools/get_blender.py and tests/rules/test_get_blender.py, is not on master yet (the pin is still download.blender.org). Doing this now would stop that patch applying. P2 so it is handed out on its own.

## Milestones

- [x] 1. A download whose request fails for good names its URL once in what `tools/get_blender.py` says, and the test for it fails on the code before the change
- [x] 2. A failure of the disk still stops it with a message that starts `get_blender:`, shown by a test
- [x] 3. OH-408's stored patch still applies to the changed files, and the tests of both files pass with it on top, so this need not wait for it
- [ ] 4. `python tools/checkall.py` gives the same result as on master before the change

**Note 2026-12-24:** Taken before OH-408 after all. OH-388 gave up its claims on both files, so nobody claims them, and OH-408's patch touches none of the lines this changes; milestone 3 is the check of that.

**Note 2026-12-24:** Milestones 1 to 3 checked. The new test finds the URL twice on the old code and once now. The disk test fails when OSError leaves the except. OH-408's patch, applied over this change with git apply, goes on cleanly and the two test files give 16 passed. Its claim blocker is gone too: OH-388 no longer claims either file, so OH-408 can land now.
