---
id: OH-404
title: The hosted page says nothing you load leaves the tab, and Run on a real board
  sends the sketch to haas-lab.com
status: open
priority: P3
created: '2026-12-24'
touches:
- webui/static/inpage/worker.js
---

webui/static/inpage/worker.js:58 ends the page's start with "Ready: nothing you load leaves this tab." On the boards webui/static/inpage/handoff.js maps, Run on a real board opens haas-lab.com in a new tab with the sketch in the link. It happens only on a press, and the note beside the button says so, so the fault is the absolute wording. Say that nothing leaves the tab unless the button is pressed. Check whether a test in tests/webui/ matches the old text. Found reading 0.1.1's notes against the code (OH-400); the notes already say it right.
