---
id: OH-670
title: get_8088_tests.sh --opcodes keeps a file an interrupted run left half downloaded
status: open
priority: P3
created: '2026-12-26'
touches:
- tools/get_8088_tests.sh
- tests/rules/test_get_8088_tests.py
---

Found by the Opus critic of OH-668. curl writes straight to the file's final name. Interrupt the script in a download (Ctrl+C) and the part that arrived stays there: 16,384 bytes of 00.json.gz in the critic's run. The next run skips any file that is not empty, so it counts the partial one as fetched and exits 0.

It is local only: the rules job checks out fresh and keeps no corpus between runs. What a test then does with a cut-off .json.gz was not tried.

A likely fix: download to a name of its own beside the file and mv it into place when curl succeeds and the file is not empty. A test can start the script against a local server that stops part way, interrupt it, and check that the second run asks for the file again.

Beside it, a body with no Content-Length that is cut short passes on curl 8.5.0 and 8.18.0 alike. raw.githubusercontent.com sends a length, so nothing is known to hit it. gzip -t on the finished file would catch both.
