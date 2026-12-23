---
id: OH-377
title: A sketch in the static site can be sent to a real board on haas-lab, and ?board=
  opens the page on that board
status: open
priority: P1
created: '2026-12-23'
touches:
- webui/static/inpage/handoff.js
- tests/webui/test_handoff.py
- webui/static/inpage/inpage.css
- docs/integrations/haas-lab.md
---

The owner, 2026-12-23: 'I want openhardware used to funnel into haas-lab'. haas-lab's receiving page is live at https://haas-lab.com/ide/openhardware (HAAS-1515) and its contract is docs/integrations/openhardware-handoff.md in that repo. This side is not built: no button hands a sketch over, and nothing reads ?board=.

Done when: on a board haas-lab maps, 'Run on a real board' opens the v1 link with the board, the language and the code in the fragment; on a board it does not map the button is not offered; ?board=<id> opens the page on that board; a browser test holds each. The button is in the static site only.

## Milestones

- [ ] On each of the 13 boards haas-lab maps, 'Run on a real board' is shown; on every other board it is not (browser test).
- [ ] Pressing it opens the v1 link: `v`, `board`, `lang` and the sketch as base64url UTF-8 in `#code=`, nothing of the sketch in the query (browser test).
- [ ] `?board=<id>` opens the page on that board, and a name this copy lacks leaves the default and says so (browser test).
- [ ] The page the local server serves has no button (test).
- [ ] The built site loads `inpage/handoff.js`. This needs `tools/build_site.py`, which OH-376 holds.
