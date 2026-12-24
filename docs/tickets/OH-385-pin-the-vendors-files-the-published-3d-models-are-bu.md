---
id: OH-385
title: Pin the vendors' files the published 3D models are built from
status: in-progress
priority: P2
owner: oh-385-worker
created: '2026-12-24'
touches:
- tools/import_3d_model.py
- tools/get_board_sources.py
- tools/board_sources.py
- tests/rules/test_board_sources.py
- tests/rules/test_import_3d_model.py
---

tools/site_models.py (OH-245) builds the 10 board models and 7 bench parts sim.haas-lab.com publishes. Only the Uno's archive is pinned by sha256. The other nine boards are vendors' git repositories at HEAD, and most KiCad STEPs come from kicad-packages3D's master. So a vendor's push can break a release, or change what is published after its licence was read. Pin each to a commit, and check the licence file at that commit. Also: several fetches in tools/import_3d_model.py and tools/compose_board_3d.py pass no timeout; pages.yml caps the step at 15 minutes instead. Found by the review of OH-245.

## Milestones

- [x] Every git repository a published board model is drawn from names a 40-hex commit in `tools/board_sources.py`: a test derived from `tools/site_licences.py`'s shipped rows fails when one is missing.
- [x] `tools/get_board_sources.py` checks out exactly that commit, in a new clone and in an existing one at another commit, after the vendor has pushed: tests over local repositories fail without it.
- [x] A fetch is refused when the licence file at the fetched commit does not hold the words the row quotes, and all nine published git sources fetch and pass it for real.
- [x] Every KiCad STEP is fetched at one commit, and `tools/import_3d_model.py --parts` refuses a LICENSE.md that is not the one read at it: the composer's and the parts' URLs name the commit, and every one of them exists there.
- [x] Every download in `tools/import_3d_model.py` passes a timeout: a test fails on one that does not.
- [x] `tools/site_models.py` builds the boards and parts from the pins alone, except what needs Blender.

**Note 2026-12-24:** OH-378 claimed tests/webui/test_site_build.py first, so this ticket gave it up; nothing here needs it. tools/compose_board_3d.py is OH-199's and tools/site_licences.py is OH-245's, so neither is edited: the composer takes KiCad's commit from `KICAD_3D`, and its own three downloads without a timeout go to a follow-up ticket.

**Note 2026-12-24:** Fixed in one commit on branch oh-385. Checked for real on 2026-12-24: all 15 git sources fetch with the new code, the nine published ones at their pins; all 76 KiCad STEP URLs the composer and the parts name answer 200 at the commit; import_3d_model.py --parts builds the seven parts. Every mutation of the fix tried, eleven, fails a test. Left for follow-ups because other tickets hold the files: compose_board_3d.py's three downloads without a timeout and its cache not keyed by KiCad's commit (OH-199), and site_licences.py's library link (OH-245).

**Note 2026-12-24:** tools/site_models.py's main(), with the Uno left out because this machine has no Blender, fetched nine boards at their pins, composed them and built the seven parts; its last check then named only Arduino-Uno.glb as absent. Two of the nine first failed to compose and passed on a retry: one on a DNS failure, the other's error was not kept.

**Note 2026-12-24:** Left for other tickets, each waiting on a file another ticket holds: OH-390 (the composer's three downloads without a timeout, and its KiCad cache keyed by name), OH-391 (P1, before the next release tag: the published NOTICE's link to KiCad's library answers 404 since the pin, because tools/site_licences.py strips -/raw/master from KICAD_3D), OH-392 (tests that fail once the published boards' sources are fetched, before and after this change).
