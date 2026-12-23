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
---

The owner, 2026-12-23: 'Openhardware should be published haas-lab domain no?', then 'Yes approved' to creating sim.haas-lab.com and publishing 0.1.0 there. The release path today is GitHub Pages at alexyodude.com/OpenHardware/ and has never run. Cloudflare Pages takes the same folder, with two differences: no file over 25 MiB (seven of the compiler source archives are over it, up to 98 MiB), and a missing path answers index.html with 200 unless the site has a 404.html.

Done when: the site build leaves compiler/source out and its NOTICE names the GitHub release that holds those sources; the site has a 404.html and no file over 25 MiB, held by tests; a v* tag builds, tests, puts the sources on the release and gives the site to Cloudflare Pages; sim.haas-lab.com serves 0.1.0 and the README, PROVENANCE and release docs say so.

**Note 2026-12-23:** Settled with an Opus critic: compiler/source stays on the site but for the archives over Cloudflare's 25 MiB a file, which the workflow puts on the GitHub release before the deploy. The AVR core's archive holds GPL-2/LGPL-2.1 files and stays beside the program.
