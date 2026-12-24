---
id: OH-513
title: 'A finger and a mouse on the bench''s board together: a right press makes the
  next finger move throw, and a second finger stops the mouse turning'
status: done
priority: P3
owner: worker/batch-oh-512
created: '2026-12-25'
touches:
- webui/static/vendor/OrbitControls.js
- tests/webui/test_orbit_pointers.py
- PROVENANCE.md
---

Found in the review of OH-502, in webui/static/vendor/OrbitControls.js. Both were there before OH-502 and are there after it; both reproduce under node with test_orbit_pointers.py's harness.

1. A finger is down on the bench's board (panning off), the right button is pressed, the finger moves. pointermove throws 'Cannot read properties of undefined (reading x)': onMouseDown returns early with the finger's state still set, and the touch move then takes the mouse for a second finger, which has no place recorded.
2. A finger, then a mouse button, then a second finger: the state becomes none and the mouse turns nothing. OH-490's filter in onPointerDown looks only at the first pointer's place.

Needs: nothing thrown in 1, and the mouse still turns the board in 2. Done when a test does each and fails on the code before.

**Note 2026-12-25:** Fixed in webui/static/vendor/OrbitControls.js: a mouse press ends a finger's drag before it starts its own, and a finger is left out while any held pointer is a mouse, not only the first. The two new tests in tests/webui/test_orbit_pointers.py fail on the file before. Checked under node with that harness, not in a browser.

**Note 2026-12-25:** Landed as 308a27d8. On that commit tests/webui gave "1065 passed, 351 skipped, 4 xfailed, 1 subtests passed", with all 9 tests of tests/webui/test_orbit_pointers.py run and none skipped, and check_licenses, check_deltas, check_banned_symbols, check_board_claims and the claim check passed.
