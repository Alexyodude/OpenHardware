---
id: OH-376
title: The release publishes the static site to sim.haas-lab.com on Cloudflare Pages,
  compiler sources on the GitHub release
status: done
priority: P1
owner: owner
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

- [x] The built site has no compiler/source, and its compiler/NOTICE.txt gives the release archive's address and sha256 (tests/webui/test_site_build.py, and test_site_browser.py on a real build).
- [x] The archive holds every file of build/compiler/source/ and is the same bytes when built twice (unit test; `diff -r` on the real one).
- [x] The site has a 404.html, which Cloudflare Pages' own local server gives a missing path with status 404, and a file over 25 MiB stops the build and leaves the last good site.
- [x] A v* tag builds, tests, puts the source on the release, checks it can be downloaded, and only then deploys; a branch run publishes nothing (tests on pages.yml, actionlint).
- [x] README, PROVENANCE, 0.1.0.md and publishing.md say where the site and its source are, and checkall passes.
- [x] sim.haas-lab.com serves 0.1.0.

**Note 2026-12-23:** The remote branch `sim-haas-lab` (tip a910cfe, pushed 2026-12-23, not on master) is a second implementation of this ticket and of OH-377 by a session nobody here could name; nothing from it is used here, and it is left as it is. It differs in three ways. It serves the site from a Cloudflare Worker with static files, where this ticket says Pages; it keeps no Cloudflare token in the repository, so a person deploys by one command; and it leaves the source archives under 25 MiB on the site. Pages or Worker is the owner's to settle; this one follows the ticket.

**Note 2026-12-23:** All of source/ is on the release, the LGPL-2.1 and GPL-2.0 parts included. The FSF's GPL-2.0 FAQ accepts another site that the distributor has arranged and linked beside the binaries (PROVENANCE.md, "How each licence's conditions are met").

**Note 2026-12-23:** Duel criteria: (1) the site has no compiler/source and its NOTICE gives the release archive's address and sha256; (2) the archive is complete and the same bytes when built twice; (3) a missing path answers 404 with 404.html under wrangler pages dev; (4) a file over 25 MiB stops the build and leaves the last good site; (5) the workflow publishes the source before the site, and only from a tag; (6) the four documents say so; (7) checkall and the workflow's five test files pass; (8) the owner's: sim.haas-lab.com serves 0.1.0.

**Note 2026-12-23:** Duel verdict: Codex, round 3 of 3: criteria 1 to 6 PASS, 8 the owner's, 7 FAIL. checkall passed on the final code and had failed three times on the same code before, each time only on the test OH-380 names, which this ticket does not touch. Codex also asked that an interrupted swap in build_site.build() keep the last good site.

**Note 2026-12-23:** Duel ruling: an opus critic decided the open points. Criterion 7 is met with a known intermittent failure, filed as OH-380. The swap stays as it is, as master's did the same. The site build (tools/build_site.py) and pages.yml reach master in one push or not at all: master's older pages.yml with the new build_site.py would publish the compiler without its source.

**Note 2026-12-23:** Landing came back: GitHub refused the push, 'refusing to allow an OAuth App to create or update workflow .github/workflows/pages.yml without workflow scope'. This machine's gh token has gist, read:org and repo. Only this ticket file is on master so far; milestones 1 to 5 were checked in the worker's tree. The change is the last two commits, 'feat(release): ...' and 'feat(ci): ...', of the local branch oh-376-owner in the OpenHardware clone's shared object store. They land in one push, by a credential with the workflow scope: master's older pages.yml with the new build_site.py would publish the compiler without its source. Until then, push no v* tag and start no Pages run on master. The first v* tag also waits for OH-380.

**Note 2026-12-23:** For the owner, in order. (1) Say whether the site is a Cloudflare Pages project, as built here, or the Worker on the branch sim-haas-lab; if the Worker, stop here. (2) gh auth refresh -h github.com -s workflow. (3) In /home/ubuntuyodude/src/OpenHardware-wt/oh-376: git switch oh-376-owner, git fetch origin, git rebase origin/master, python -m pytest tests/webui/test_site_build.py tests/webui/test_pages_workflow.py, OH_TICKET=OH-376 python tools/check_ticket_claims.py --base origin/master, then git push origin HEAD:master. (4) The Cloudflare project, its domain, and the cloudflare-pages environment with its two secrets: docs/releases/publishing.md on that branch has the steps. (5) Once OH-380 is fixed, the v0.1.0 tag.

**Note 2026-12-24:** The site build and pages.yml are on master with this note, in one push from the operator's Windows PC, whose gh login has the workflow scope. The owner was asked Pages or the Worker and answered 'Go'; MOI read that as Pages, the version built here. Checked on Linux on the same tree, 82cabe87: this ticket's two test files 54 passed; the whole suite passed, run in four parts, with skips where a tool or bundle is missing; one core-library age test failed on a copied build and passed once the cores were rebuilt; checkall's other checks and the claim check pass. The branch sim-haas-lab is left as it is. Still to do: the Cloudflare project, its domain, and the cloudflare-pages environment with its two secrets (docs/releases/publishing.md); then OH-378 and OH-380; then the v0.1.0 tag. Nothing is published yet.

**Note 2026-12-24:** Steps 1 and 3 of publishing.md are done. The empty Pages project `openhardware` (production branch master, address openhardware-amr.pages.dev) is in the Cloudflare account that runs haas-lab.com's Worker, and the GitHub environment `cloudflare-pages` accepts only `v*` tags. `wrangler pages project create` needed `--force`: without it, wrangler run by an agent makes a Worker instead; the workflow's deploy to the existing project is not redirected. The Worker's route is haas-lab.com/* only, so it does not cover sim. Left for the owner: step 2, the domain, and step 4, the two secrets.

**Note 2026-12-24:** The v0.1.0 tag also waits for OH-382: Pages run 51378007260 on master (2026-12-23) built the site and then failed on that test and on OH-380's. (From MOI-2551.)

**Note 2026-12-24:** 0.1.0 is live: Pages run 51412199538 on tag v0.1.0 (2e4d01f). The first deploy's check of the domain failed on eight 522 answers seconds after the first upload; the failed job's re-run passed, and all 2315 files checked match the tested build. In Chromium on the live site: ?board= picks the board, a sketch builds, and the button opens haas-lab with the sketch intact.
