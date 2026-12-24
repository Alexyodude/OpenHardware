---
id: OH-463
title: test_get_blender asserts an execute bit Windows does not have, so tests/rules
  is red there
status: done
priority: P3
owner: worker/batch-oh-463
created: '2026-12-24'
touches:
- tests/rules/test_get_blender.py
---

Found in OH-448, on master at 6426079, by running tests/rules on Windows. tests/rules/test_get_blender.py::test_it_prints_only_the_directory_blender_is_in ends with 'assert (where / "blender").stat().st_mode & 0o100' and fails with 33206 & 64: Windows takes the execute bit from the file's extension, so an unpacked file named blender never has it. The four other tests in the file pass. tools/get_blender.py is for CI's Linux runners, so the assertion is right there and says nothing here. Done when tests/rules passes on Windows and the assertion still runs on Linux.

**Note 2026-12-24:** Landed as c47c6d31. Not run on Windows: shown on Linux with a stat that reports no execute bit and the test module's sys.platform set to win32, where the old test fails and the new one passes. On real Linux the assertion still fails for a file without the bit.
