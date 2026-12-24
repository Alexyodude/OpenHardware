---
id: OH-547
title: Run pressed during a sketch build keeps running into the newly built board
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-528, by its worker and its reviewer, and seen in Chromium. `buildSketch` in `webui/static/emulator.js` stops the clock and then waits for `/api/board/compile` with Run, Step and both Loads enabled, so three things go wrong around the answer:

- **Run pressed during the build runs on into the new board.** Load an image on a Feather ESP32-C6, press Build for an Arduino Uno and press Run while the button says "Building...": when the build lands the report reads "Arduino Uno: 3,600,000 instructions" beside 1,400,000 steps, because it counts the old board's too, and "Built from the sketch: ..." is gone at the next tick.
- **A build whose answer is lost keeps naming the old board**, though the server may hold the new one. The reviewer saw Step report the old board as stepped while the server held the other.
- **A build that lands while a Load is in flight switches Run and Step on under it.** Read in the code, not run.

OH-528's patch has the two pieces for this: `pressLoad` switches the four buttons off from the press until the load is done and gives Run and Step back when a board is loaded, and `replaceBoard` tells a refusal from no answer. A build that fails must also give the buttons back. One line of `buildSketch` is indented wrongly.

The fix needs `webui/static/emulator.js`, which OH-161 claims, and goes in after OH-503, OH-511 and OH-528, whose patches change the same lines.

Done when a test presses Run during a build and the new board is not running afterwards, with the report saying what was built; when a build whose answer is lost says "Nothing loaded yet."; and when a build the server refuses keeps the loaded board with Run and Step enabled.

**Note 2026-12-25:** OH-528's reviewer found one more way in, with the real emulator.js against a fake server. Press Stop, then Run, then Load, all while one tick is still out: the clock is then running on the new board. The queued Run, waiting for that tick in `runLoadedBoard`, wakes first and starts a new clock, and the load replaces the board under it. `pressLoad` cannot stop it, because Run was pressed before Load. It is so with and without OH-528. Test this order too.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
