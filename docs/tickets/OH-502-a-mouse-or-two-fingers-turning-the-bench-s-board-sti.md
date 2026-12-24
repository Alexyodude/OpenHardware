---
id: OH-502
title: A mouse, or two fingers, turning the bench's board still jump after a wire
  is drawn, and a moving finger stops a mouse pressed after it
status: in-progress
priority: P3
owner: worker/batch-oh-501
created: '2026-12-25'
touches:
- webui/static/vendor/OrbitControls.js
- tests/webui/test_orbit_pointers.py
- PROVENANCE.md
---

Found in the review of OH-490, in webui/static/vendor/OrbitControls.js. All three were there before its change and are there after it.

1. A mouse button holds the board, a finger draws a wire, the mouse moves, the finger lifts. The mouse's next 1px move takes the camera about 80 units where a step is 0.84 (reproduced in Chromium with stand-in handlers for board3d.js, and under node). Cause: while the controls are disabled only a touch's position is kept, so the mouse's start point is stale.
2. Two fingers turn the board, a third draws a wire, both turning fingers move, the third lifts. The next move jumps (33 to 42 units against a step of 0.5 under node). Cause: with two pointers left, onPointerUp starts no gesture again.
3. A finger is down, a mouse button is pressed, the finger moves and lifts. The mouse then turns nothing (node). Cause: the finger's move takes the default case of onTouchMove, which sets state to NONE.

Needs: the board stays where it is in 1 and 2, and the mouse still turns it in 3. Done when a test does each and fails on the code before. The reviewer tried, under /tmp, restarting the gesture inside the disabled branch of onPointerMove (only when every tracked pointer has a position): it closed 1 and 2 with the OH-490 tests passing. It does not cover 3, or a middle-button zoom drag.

**Note 2026-12-25:** Fixed in vendor/OrbitControls.js, marked OpenHardware (OH-502): a mouse's start point follows it while the controls are off; a lift that leaves two fingers starts their gesture again; a finger's move no longer sets the state to none, and a mouse that lifts leaving only fingers takes its drag with it (the review found that the previous change alone would leave that behind). On this bench two fingers only zoom (enablePan is false), so case 2's jump was a zoom. Each new test in test_orbit_pointers.py fails without its change. Checked under node only, not in a browser or on a touch device.
