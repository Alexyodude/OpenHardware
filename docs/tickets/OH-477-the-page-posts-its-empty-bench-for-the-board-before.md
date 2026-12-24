---
id: OH-477
title: The page posts its empty bench for the board before when a sketch is built
  for another
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-460, in Chromium. With the board models imported, choosing the Uno and building a sketch sometimes ends with /api/board/drive answering 400: "the bench was solved for 'Adafruit Feather ESP32-C6' and the session runs 'Arduino Uno'; nothing was driven", and the page prints it as a warning. It was seen on 5 of 20 first loads without OH-460's patch, and with it too. The refused bench was empty each time, so nothing a person wired was lost. Read and not proved: `buildSketch` in webui/static/emulator.js calls `renderBoardState` before `boardPins.reload()` has fetched the new board's pins. Done when a test shows no post goes out for a board the page has just left, and it fails on the code before. Files it needs: webui/static/emulator.js or webui/static/board3d.js, and tests/webui/test_bench_drive.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/emulator.js or webui/static/board3d.js, and tests/webui/test_bench_drive.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.
