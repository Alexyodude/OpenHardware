---
id: OH-673
title: get_8088_tests.sh cannot fetch a whole set once --opcodes has fetched a file
status: open
priority: P3
created: '2026-12-26'
touches:
- tools/get_8088_tests.sh
- tests/rules/test_get_8088_tests.py
---

Found on OH-671, and there before it. After any `--opcodes` run, `bash tools/get_8088_tests.sh` stops at once:

    fatal: destination path 'third_party/sst8088' already exists and is not an empty directory.

`--opcodes` makes third_party/sst8088/v2 with files in it and no .git, and the whole-set half of the script clones into third_party/sst8088 when there is no .git there. Git clones into an empty directory only. The way round is to delete third_party/sst8088 first, which the message does not say.

Seen by running the script from an empty directory with `--opcodes 00` and then with no argument (exit 128).

Done when a whole set can be fetched after an `--opcodes` run, with a test in tests/rules/test_get_8088_tests.py that fails today. The stand-in repository there already works for it. The files `--opcodes` left are the corpus's own, so replacing them loses nothing.
