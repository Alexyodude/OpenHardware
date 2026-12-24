---
id: OH-404
title: The hosted page says nothing you load leaves the tab, and Run on a real board
  sends the sketch to haas-lab.com
status: done
priority: P3
owner: site-models
created: '2026-12-24'
touches:
- webui/static/inpage/worker.js
- webui/static/emulator.html
---

webui/static/inpage/worker.js:58 ends the page's start with "Ready: nothing you load leaves this tab." On the boards webui/static/inpage/handoff.js maps, Run on a real board opens haas-lab.com in a new tab with the sketch in the link. It happens only on a press, and the note beside the button says so, so the fault is the absolute wording. Say that nothing leaves the tab unless the button is pressed. Check whether a test in tests/webui/ matches the old text. Found reading 0.1.1's notes against the code (OH-400); the notes already say it right.

**Note 2026-12-24:** Also takes the sketch panel's wording in webui/static/emulator.html: it said the server chooses the compiler and named POST /api/board/compile, and the hosted copy has no server. No test matched any of the old texts.

**Note 2026-12-24:** Landed as 8224249 on 2026-12-24. The page's tests passed on Linux with it. It reaches visitors with the release after 0.1.1.
