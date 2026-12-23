---
id: OH-377
title: A sketch in the static site can be sent to a real board on haas-lab, and ?board=
  opens the page on that board
status: done
priority: P1
created: '2026-12-23'
touches:
- webui/static/inpage/handoff.js
- tests/webui/test_handoff.py
- webui/static/inpage/inpage.css
- docs/integrations/haas-lab-handoff.md
---

The owner, 2026-12-23: 'I want openhardware used to funnel into haas-lab'. haas-lab's receiving page is live at https://haas-lab.com/ide/openhardware (HAAS-1515) and its contract is docs/integrations/openhardware-handoff.md in that repo. This side is not built: no button hands a sketch over, and nothing reads ?board=.

Done when: on a board haas-lab maps, 'Run on a real board' opens the v1 link with the board, the language and the code in the fragment; on a board it does not map the button is not offered; ?board=<id> opens the page on that board; a browser test holds each. The button is in the static site only.

## Milestones

- [x] On each of the 13 boards haas-lab maps, 'Run on a real board' is shown; on every other board it is not (browser test).
- [x] Pressing it opens the v1 link: `v`, `board`, `lang` and the sketch as base64url UTF-8 in `#code=`, nothing of the sketch in the query (browser test).
- [x] `?board=<id>` opens the page on that board, and a name this copy lacks leaves the default and says so (browser test).
- [x] The page the local server serves has no button (test).
- [x] The built site loads `inpage/handoff.js`: `tools/build_site.py` adds it, and `test_site_build.py` and `test_site_browser.py` hold it.

## Notes

- 2026-12-23: `tests/webui/test_handoff.py` holds milestones 1 to 4 in Chromium. With `handoff.js` emptied, its five behaviour tests fail. The page was also assembled with the real Pyodide worker and wasm cores (no compiler bundle) and served from a sub-path: the default board, `?board=XIAO-ESP32-S3-SMD`, a board it lacks and the button each did what the ticket asks.
- `return` is left out of the link on purpose. haas-lab refuses the whole link for an address outside https://alexyodude.com/OpenHardware/, which sim.haas-lab.com (OH-376) is.
- haas-lab does not build Arduino sketches yet. The link says `lang=arduino` and haas-lab's page gives the reason; the note beside the button does not, because it would be false the day haas-lab does (HAAS-1516).
- **haas-lab still has to change its side.** Its `web/lib/openhardware.ts` and contract name https://alexyodude.com/OpenHardware/ as this site's address, which answered 404 on 2026-12-23. The new one is https://sim.haas-lab.com/, with the page at its root, and it does not resolve until the owner has done OH-376's Cloudflare steps and the v0.1.0 tag; haas-lab changes then, not before. Until it does, its links back here, `?board=` included, go nowhere. No haas-lab ticket for this is known: the owner is told in OH-377's report.
- Milestone 5 waits on OH-376, which holds `tools/build_site.py` and whose code waits for the owner. The change is made and tested: the top commit of the local branch `oh-377-wiring`, on `oh-376-owner`. It adds `"inpage/handoff.js"` to `PAGE_FILES` and its tag to `ADAPTATIONS`, between the compile script and `EMULATOR_SCRIPT_HERE`; `test_site_build.py` holds both, and `test_site_browser.py`, which `pages.yml` runs on the built site, opens it on `?board=`. It also takes the stand-in out of `test_handoff.py`.
- To finish, once OH-376's code is on master and OH-376 is done: `python tools/tickets.py set OH-377 --touch tools/build_site.py tests/webui/test_site_build.py tests/webui/test_site_browser.py`, cherry-pick that commit, build the site, run those three test files, tick milestone 5 and land. If the owner picks the Worker on `sim-haas-lab` instead, that branch loads its own `handoff.js` from the same path: keep this one, for the `esp-idf-c` links, load it before `emulator.js`, and change that branch's `test_site_browser.py` (it looks for `#sketch-real`; the button here is `#handoff-open`) and `test_site_build.py` (it expects the tag after `emulator.js`).

**Note 2026-12-23:** The remote branch sim-haas-lab (tip a910cfe, pushed 2026-12-23 16:11, author session unknown) holds a second handoff.js, made separately from this one. Same boards, link format and ?board=; it sends lang=arduino for every sketch, where this one sends esp-idf-c for C that defines app_main(), the language haas-lab builds. It also holds a second OH-376, a Cloudflare Worker in place of Pages: which host lands is for the owner, and this ticket works with either.

**Note 2026-12-23:** Milestones 1 to 4 are on master with this note. Milestone 5 waits for the owner to land OH-376's code, so this ticket is blocked, with its finish written above. The branch `oh-377-wiring` was built into a whole site and its three test files passed there, none skipped. `test_handoff.py` runs in no CI job yet: OH-381.

**Note 2026-12-24:** Milestone 5 landed with OH-376's files (tools/build_site.py and its two test files). A whole site was built with it and the five site test files passed on it: 105 passed, none skipped.
