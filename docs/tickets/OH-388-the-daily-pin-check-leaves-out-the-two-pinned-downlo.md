---
id: OH-388
title: 'The daily pin check leaves out the two pinned downloads outside its three
  modules: the Uno''s archive and Blender'
status: in-progress
priority: P2
owner: oh-388-worker
created: '2026-12-24'
touches:
- tools/get_blender.py
- tests/rules/test_get_blender.py
---

tools/check_pinned_downloads.py (OH-379) asks every day for each pin of build_compiler.py, build_site.py and site_licences.py. Two pinned downloads a release needs are written elsewhere, so nothing asks for them between releases: the Uno's CAD archive, ARCHIVES in tools/site_models.py with its URL in tools/board_sources.py, and the Blender archive, whose URL and sha256 are in a run step of .github/workflows/pages.yml. If either stops answering or changes its bytes, that is found while releasing, which is what OH-379 is for.

The change: write Blender's pin in Python, where the workflow step and the checker both read it, and have the checker collect it and ARCHIVES by reading them, as it does the other pins. test_every_pin_written_in_the_builds_modules_is_asked_for then has to fail when either is left out. Blender's archive is large, so weigh asking for it daily against asking for its size and checksum only.

Do it after OH-379 and OH-385 are done: OH-379 claims the checker and its test, and OH-385 claims tools/board_sources.py and pins the vendors' git repositories, which are fetched by commit and may belong in the daily check as well. The edit to pages.yml needs a credential with GitHub's workflow scope, so a worker without it hands that push to the owner. Found by the review of OH-379.

## Milestones

- [ ] 1. Blender's URL, sha256 and size are written in `tools/get_blender.py` as the `build_site.Pinned` the daily check collects, and a test fails when `pages.yml` downloads any other Blender
- [ ] 2. With no network, the module fetches a pinned archive, unpacks it and prints the directory for `GITHUB_PATH`; wrong bytes stop it with nothing unpacked
- [ ] 3. A real run gets Blender 4.5.18 into an empty cache, and what it unpacked runs
- [ ] 4. `tools/check_pinned_downloads.py` asks for Blender's pin and each of `site_models.ARCHIVES`, and its test fails when either is left out (its files are OH-379's)
- [ ] 5. `pages.yml` runs `tools/get_blender.py` in place of its own URL and sha256 (OH-245's file, and a push with GitHub's `workflow` scope)

**Note 2026-12-24:** Skipped, nothing changed in the code. Set back to open at P2. The ticket says to do it after OH-379 and OH-385, and both are still in progress. tools/check_pinned_downloads.py and tests/rules/test_pinned_downloads.py, which this has to edit, are claimed by OH-379 and are not on origin/master yet. .github/workflows/pages.yml, where Blender's pin is now, is claimed by OH-245 (in progress), and pushing an edit to it needs the GitHub workflow scope, which workers do not have. tools/site_models.py (OH-245) and tools/board_sources.py (OH-385) are only read for the Uno's archive. No touches are set here, because two open claims on one file fail the claim check, so nothing holds this ticket back by itself: hand it out once OH-379, OH-385 and OH-245 are done.

**Note 2026-12-24:** Taken again for the part no other ticket holds: Blender's pin in Python, in a new tools/get_blender.py with a test of its own. Milestones 4 and 5 edit files OH-379 and OH-245 still claim, so they wait for those two.
