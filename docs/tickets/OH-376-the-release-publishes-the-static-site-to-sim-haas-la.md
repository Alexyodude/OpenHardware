---
id: OH-376
title: The static site is served at sim.haas-lab.com by Cloudflare, compiler sources
  on the GitHub release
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
- tools/site.wrangler.jsonc
- .gitignore
- tests/webui/test_site_build.py
- tests/webui/test_site_browser.py
---

The owner, 2026-12-23: 'Openhardware should be published haas-lab domain no?', then 'Yes approved' to creating sim.haas-lab.com and publishing 0.1.0 there. The release path today is GitHub Pages at alexyodude.com/OpenHardware/ and has never run. Cloudflare Pages takes the same folder, with two differences: no file over 25 MiB (seven of the compiler source archives are over it, up to 98 MiB), and a missing path answers index.html with 200 unless the site has a 404.html.

Done when: the site build leaves compiler/source out and its NOTICE names the GitHub release that holds those sources; the site has a 404.html and no file over 25 MiB, held by tests; a v* tag builds, tests, puts the sources on the release and keeps the site as an artifact that one documented command deploys; sim.haas-lab.com serves 0.1.0 and the README, PROVENANCE and release docs say so.

**Note 2026-12-23:** Settled with an Opus critic: compiler/source stays on the site but for the archives over Cloudflare's 25 MiB a file, which the workflow puts on the GitHub release before the deploy. The AVR core's archive holds GPL-2/LGPL-2.1 files and stays beside the program.

**Note 2026-12-23:** The host is a Cloudflare Worker with static files only, not Pages: its config declares sim.haas-lab.com as a custom domain, so the first deploy makes the DNS record with no dashboard step. Same 25 MiB a file. The workflow no longer deploys: a token that may deploy Workers may replace haas-lab's, so none is kept here, and docs/releases/publishing.md has the one command.

**Note 2026-12-23:** An Opus reviewer approved the Worker with changes, all made: the first deploy checks the name is free, since wrangler without a terminal replaces a record unasked; undoing a first deploy is a delete, there being no version to roll back to; the site sends _headers; the account is named at the deploy. For later: a script-src policy, which needs testing with Pyodide.
