---
id: OH-590
title: The simulator page opens on the board and the sketch, not on an 8086's registers
status: in-progress
priority: P1
owner: chat/oh-590
created: '2026-12-25'
touches:
- webui/static/emulator.html
- webui/static/emulator.css
- webui/static/inpage/inpage.css
- webui/static/inpage/handoff.js
- tools/build_site.py
- tests/webui/test_site_build.py
- tests/webui/test_emulator_session.py
- tests/webui/test_site_browser.py
avoid:
- webui/static/emulator.js
- webui/static/board3d.js
- webui/static/inpage/compile.js
---

The owner, 2026-12-25: "design https://sim.haas-lab.com/ in better format". The hosted page opens on a four-line notice and an 8086 disassembly, with the board and the sketch below the fold, two separate sets of load, run and step buttons, developer text such as POST /api/board/load shown to visitors, and a phone toolbar six rows tall. The layout, look and wording change here. Every id emulator.js reads stays, and emulator.js itself is not edited. Held by the owner's chat session: please do not hand it out.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
