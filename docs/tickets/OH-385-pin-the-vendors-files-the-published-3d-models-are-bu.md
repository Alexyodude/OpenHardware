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
- tests/webui/test_site_build.py
---

tools/site_models.py (OH-245) builds the 10 board models and 7 bench parts sim.haas-lab.com publishes. Only the Uno's archive is pinned by sha256. The other nine boards are vendors' git repositories at HEAD, and most KiCad STEPs come from kicad-packages3D's master. So a vendor's push can break a release, or change what is published after its licence was read. Pin each to a commit, and check the licence file at that commit. Also: several fetches in tools/import_3d_model.py and tools/compose_board_3d.py pass no timeout; pages.yml caps the step at 15 minutes instead. Found by the review of OH-245.
