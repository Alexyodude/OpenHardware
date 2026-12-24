---
id: OH-245
title: The hosted static build ships KiCad's bench parts, and its empty bench stops
  telling a visitor to run a tool
status: done
priority: P2
owner: oh-245-worker
created: '2026-10-16'
touches:
- .github/workflows/pages.yml
- webui/static/board3d-panel.js
- tests/webui/test_site_browser.py
- PROVENANCE.md
- webui/static/board3d.js
- tests/webui/test_board3d.py
---

Found while closing OH-242. The 3D models are gitignored and built per machine, so the build GitHub Pages serves has none: every board draws as its footprint, and the bench's part tree says 'No part models here. Run tools/import_3d_model.py --parts to fetch them.' (webui/static/board3d-panel.js renderTree), which a visitor to a hosted page cannot do. KiCad's parts may ship (CC BY-SA 4.0, tools/site_licences.py), so the workflow could build them: cadquery-ocp 8.0.1.1.0 publishes a cp314 manylinux wheel, and tools/import_3d_model.py --parts fetches from KiCad's GitLab. Not done in OH-242 because nothing here could run it: no local Python has OCP, and whether the bench's parts work in the static build at all (circuit.js through the in-page /api) has not been checked. Verify: a CI-equivalent build (fresh venv, the workflow's packages plus cadquery-ocp) ships models/parts/*.glb, test_site_browser places a part on the bench, and with no parts the static page's hint does not name a tool. The hint's wording is board3d-panel.js's or a build_site adaptation, claimed when taken.

**Note 2026-10-16:** Claims nothing until taken: .github/workflows/pages.yml is OH-243's while it fixes what the release review found; this ticket claims it, and whatever carries the bench hint, when it starts.

**Note 2026-12-03:** Taken. Every file the fix needs is held by an in-progress ticket, and two open tickets may not claim one file (rules/ticket-claims.md §2): .github/workflows/pages.yml, tools/build_site.py and tests/webui/test_site_browser.py are OH-244's; webui/static/board3d-panel.js, which carries the hint, is OH-172's. So this ticket claims nothing yet. First the part that edits nothing: whether a CI-equivalent venv with cadquery-ocp builds models/parts/*.glb that build_site.models() ships, and whether the bench's parts work through the in-page /api.

**Note 2026-12-03:** Milestones (tools/tickets.py has no milestone command, so they are kept here, ticked in later notes):
1. A fresh Python 3.14 venv with the workflow's packages plus cadquery-ocp runs tools/import_3d_model.py --parts and leaves models/parts/*.glb with a non-empty parts.libraries in models/index.json.
2. build_site.models() given that directory copies models/parts/*.glb into the site and names them in its index.json.
3. The bench places a part through the in-page /api: test_site_browser does it on a built site.
4. pages.yml installs cadquery-ocp and builds the parts before tools/build_site.py, and the site check fails if no parts/*.glb shipped.
5. With no parts, the static page's bench hint names no tool (a test reads it).

**Note 2026-12-03:** Milestone 1 passed. A fresh Python 3.14.10 venv (pytest 9.0.2, playwright 1.64.0, as pages.yml installs, plus cadquery-ocp) ran python tools/import_3d_model.py --parts and left 7 models/parts/*.glb in 5 libraries (LED_THT 3, Buzzer_Beeper 1, Resistor_THT 1, Potentiometer_THT 1, Package_SO 1). The ticket's premise was wrong on one point: cadquery-ocp 8.0.1.1.0 installs but import_3d_model exits 3 with 'cannot import name TDF_LabelSequence from OCP.TDF'. The repo is written against 7.9.3.1.1 (OCCT 7.9.3, OH-214), which publishes cp310-cp314 wheels, and that is the version the workflow must pin.

**Note 2026-12-03:** Milestone 2 passed after a fix to tools/site_licences.py, which this ticket now claims. import_3d_model's index.json names every model it has not built with file: null, so a --parts-only build leaves all 38 boards null, and build_site.models() raised UnlistedModel: index.json names 'None'. select() now leaves out a null board or part, and an emptied library. model_notice() also claimed every model was composed by compose_board_3d.py from a board file, and named no part's source: a part is KiCad's STEP tessellated, which CC BY-SA asks be said. It now says so, lists each part with its STEP URL, and has a board paragraph only when a board ships. Evidence: build_site.models() on the real output copies 7 parts/*.glb, index.json has 0 boards and the 5 libraries; two new tests in tests/rules/test_site_licences.py fail without the fix.

**Note 2026-12-03:** Checked: the bench in the static build reaches the server only through /api/board/pins, /api/board/state and /api/boards (board3d-panel.js), which webui/inpage.py routes to emulator_server.handle_api; circuit.js solves in the page. So nothing on the server side stands between a shipped part and the bench, but milestone 3 is unproven until test_site_browser places one.

**Note 2026-12-03:** Milestones 3-5 are blocked on files other open tickets hold. 3 (test_site_browser places a part) and 4 (pages.yml pip-installs cadquery-ocp==7.9.3.1.1 and runs python tools/import_3d_model.py --parts before tools/build_site.py; the site check fails if no parts/*.glb shipped) need tests/webui/test_site_browser.py, .github/workflows/pages.yml and tools/build_site.py, which are OH-244's. 5 (the empty bench's hint names no tool) needs webui/static/board3d-panel.js, which is OH-172's, or a build_site adaptation (OH-244's). This ticket stays in progress for them.

**Note 2026-12-03:** Landing came back without pushing: three attempts each lost a non-fast-forward race, because origin/master moved (other sessions' docs/tickets commits only) during the ~2 minute test run between rebase and push. Every attempt rebased cleanly, failed only the six test_compose_board_3d tests an unfetched third_party/ fails (OH-250, OH-277), and passed the claim check. Handed to a new landing agent that re-fetches just before pushing and, when what arrived touches only docs/tickets/, rebases and pushes without rerunning the suite.

**Note 2026-12-03:** Blocked, not done: the tools/site_licences.py half landed (a parts-only build ships KiCad's parts with a true notice). Milestones 3-5 wait on OH-244 (.github/workflows/pages.yml, tools/build_site.py, tests/webui/test_site_browser.py) and OH-172 (webui/static/board3d-panel.js); the workflow step must pin cadquery-ocp==7.9.3.1.1, not 8.x.

**Note 2026-12-03:** lends tools/site_licences.py to OH-248, for two BOARD_MODELS rows (Adafruit-HUZZAH32-ESP32-Feather.glb, Olimex-ESP32-POE.glb), the models its two new manifest rows compose. No session held OH-245 when OH-248 needed it, so OH-248's session made this lend on OH-245's behalf while OH-245 waits on OH-244 and OH-172; the file comes back when OH-248 lands.

**Note 2026-12-03:** tools/site_licences.py back from OH-248, which landed in 731dd5e.

**Note 2026-12-24:** OH-244 and OH-172 no longer hold the files, so milestones 3-5 are done. tools/site_models.py builds the 10 boards and 7 bench parts tools/site_licences.py lets the site publish, and pages.yml runs it before the build. It pins cadquery-ocp==8.0.1.1.0, NOT the 7.9.3.1.1 the notes above ask for: OH-315 moved import_3d_model.py to 8, and 7.9.3.1.1 now fails on 'from OCP import collections'. Checked by an Opus review, which also ran the step in a clean ubuntu:24.04 container. Seeed, Olimex and Glyph models stay withheld.

**Note 2026-12-24:** Reopened by what the trial build found (run 51490078279, 1 of 115 failed): with the board models in the site, the page drew the whole scene every frame and, where WebGL is software, left the simulation too little time. board3d.js, lent by OH-161, now draws only when something in the scene changed. The Uno on four cores without a GPU: 114,175 instructions a second with its model before, 843,554 after. OH-391 needs this ticket's tools/site_licences.py and tests/rules/test_site_licences.py before the next tag; they go to it as soon as this lands.

**Note 2026-12-24:** The redraw fix is on master (72f4a98). Let go of tools/site_licences.py and tests/rules/test_site_licences.py for OH-391, and of tools/site_models.py and tests/rules/test_site_models.py for OH-394. The rest stays claimed until a trial build passes; then .github/workflows/pages.yml is free for OH-386 and OH-388, and webui/static/board3d.js goes back to OH-161.

**Note 2026-12-24:** Done: the trial build on master passed (run 51511979136 at ba61b78, 116 site tests, none skipped), with the 10 board models and 7 bench parts in the site. .github/workflows/pages.yml is free for OH-386 and OH-388; webui/static/board3d.js goes back to OH-161.
