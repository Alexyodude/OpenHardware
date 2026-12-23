---
id: OH-376
title: The release publishes the static site to sim.haas-lab.com on Cloudflare Pages,
  compiler sources on the GitHub release
status: in-progress
priority: P1
created: '2026-12-23'
touches:
- docs/releases/publishing.md
- docs/releases/0.1.0.md
- README.md
- PROVENANCE.md
- .github/workflows/pages.yml
- tools/build_site.py
- tests/webui/test_site_build.py
- tests/webui/test_site_browser.py
- tests/webui/test_pages_workflow.py
---

The owner, 2026-12-23: 'Openhardware should be published haas-lab domain no?', then 'Yes approved' to creating sim.haas-lab.com and publishing 0.1.0 there. The release path today is GitHub Pages at alexyodude.com/OpenHardware/ and has never run. Cloudflare Pages takes the same folder, with two differences: no file over 25 MiB (seven of the compiler source archives are over it, up to 98 MiB), and a missing path answers index.html with 200 unless the site has a 404.html.

Done when: the site build leaves compiler/source out and its NOTICE names the GitHub release that holds those sources; the site has a 404.html and no file over 25 MiB, held by tests; a v* tag builds, tests, puts the sources on the release and gives the site to Cloudflare Pages; sim.haas-lab.com serves 0.1.0 and the README, PROVENANCE and release docs say so.

## Milestones

- [ ] The built site has no compiler/source, and its compiler/NOTICE.txt gives the release archive's address and sha256 (tests/webui/test_site_build.py, and test_site_browser.py on a real build).
- [ ] The archive holds every file of build/compiler/source/ and is the same bytes when built twice (unit test; `diff -r` on the real one).
- [ ] The site has a 404.html, which Cloudflare Pages' own local server gives a missing path with status 404, and a file over 25 MiB stops the build and leaves the last good site.
- [ ] A v* tag builds, tests, puts the source on the release, checks it can be downloaded, and only then deploys; a branch run publishes nothing (tests on pages.yml, actionlint).
- [ ] README, PROVENANCE, 0.1.0.md and publishing.md say where the site and its source are, and checkall passes.
- [ ] sim.haas-lab.com serves 0.1.0 (the owner's: Cloudflare token, project and domain, the workflow push and the tag).

**Note 2026-12-23:** The remote branch `sim-haas-lab` (tip a910cfe, pushed 2026-12-23, not on master) is a second implementation of this ticket and of OH-377 by a session nobody here could name; nothing from it is used here, and it is left as it is. It differs in three ways. It serves the site from a Cloudflare Worker with static files, where this ticket says Pages; it keeps no Cloudflare token in the repository, so a person deploys by one command; and it leaves the source archives under 25 MiB on the site. Pages or Worker is the owner's to settle; this one follows the ticket.

**Note 2026-12-23:** All of source/ is on the release, the LGPL-2.1 and GPL-2.0 parts included. The FSF's GPL-2.0 FAQ accepts another site that the distributor has arranged and linked beside the binaries (PROVENANCE.md, "How each licence's conditions are met").
