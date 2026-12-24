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

- [ ] Every git repository a published board model is drawn from names a 40-hex commit in `tools/board_sources.py`: a test derived from `tools/site_licences.py`'s shipped rows fails when one is missing.
- [ ] `tools/get_board_sources.py` checks out exactly that commit, in a new clone and in an existing one at another commit, after the vendor has pushed: tests over local repositories fail without it.
- [ ] A fetch is refused when the licence file at the fetched commit does not hold the words the row quotes, and all nine published git sources fetch and pass it for real.
- [ ] Every KiCad STEP is fetched at one commit, and `tools/import_3d_model.py --parts` refuses a LICENSE.md that is not the one read at it: the composer's and the parts' URLs name the commit, and every one of them exists there.
- [ ] Every download in `tools/import_3d_model.py` passes a timeout: a test fails on one that does not.
- [ ] `tools/site_models.py` builds the boards and parts from the pins alone, except what needs Blender.

**Note 2026-12-24:** OH-378 claimed tests/webui/test_site_build.py first, so this ticket gave it up; nothing here needs it. tools/compose_board_3d.py is OH-199's and tools/site_licences.py is OH-245's, so neither is edited: the composer takes KiCad's commit from `KICAD_3D`, and its own three downloads without a timeout go to a follow-up ticket.
