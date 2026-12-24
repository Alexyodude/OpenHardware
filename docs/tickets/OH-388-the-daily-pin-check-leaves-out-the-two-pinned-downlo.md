---
id: OH-388
title: 'The daily pin check leaves out the two pinned downloads outside its three
  modules: the Uno''s archive and Blender'
status: in-progress
priority: P3
owner: oh-388-worker
created: '2026-12-24'
---

tools/check_pinned_downloads.py (OH-379) asks every day for each pin of build_compiler.py, build_site.py and site_licences.py. Two pinned downloads a release needs are written elsewhere, so nothing asks for them between releases: the Uno's CAD archive, ARCHIVES in tools/site_models.py with its URL in tools/board_sources.py, and the Blender archive, whose URL and sha256 are in a run step of .github/workflows/pages.yml. If either stops answering or changes its bytes, that is found while releasing, which is what OH-379 is for.

The change: write Blender's pin in Python, where the workflow step and the checker both read it, and have the checker collect it and ARCHIVES by reading them, as it does the other pins. test_every_pin_written_in_the_builds_modules_is_asked_for then has to fail when either is left out. Blender's archive is large, so weigh asking for it daily against asking for its size and checksum only.

Do it after OH-379 and OH-385 are done: OH-379 claims the checker and its test, and OH-385 claims tools/board_sources.py and pins the vendors' git repositories, which are fetched by commit and may belong in the daily check as well. The edit to pages.yml needs a credential with GitHub's workflow scope, so a worker without it hands that push to the owner. Found by the review of OH-379.
