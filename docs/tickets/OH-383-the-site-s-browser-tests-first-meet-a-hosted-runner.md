---
id: OH-383
title: 'The site''s browser tests first meet a hosted runner while releasing: run
  the Pages build and tests every week'
status: open
priority: P2
created: '2026-12-24'
---

Filed from MOI-2551. The site's browser tests run in CI only in `.github/workflows/pages.yml`, which starts on a v* tag or by hand. `rules.yml` runs on every push but installs no Playwright and builds no site, so they skip there. So a site test that passes on the desktop it was written on first meets a hosted runner while a release is being made. Its first two finished runs, 51273453969 and 51378007260, both by hand on 2026-12-23, each found something that was already there: OH-378's refused download, then the two races in `tests/webui/test_compiler_page.py` (OH-380 and OH-382).

The change: give `pages.yml` a weekly `schedule:` beside its tag and hand triggers. The artifact upload and the release and deploy jobs already need `github.ref_type == 'tag'`, so a scheduled run builds and tests and publishes nothing. In the same change:

- `tests/webui/test_pages_workflow.py` asserts the schedule is there. Its existing tests already hold the upload, release and deploy to a tag.
- The header comment "When it runs" says so, and the comment on `timeout-minutes` gets the measured time: run 51378007260 took 61 minutes.
- Pick an hour nobody releases in: the `pages` concurrency group lets a newer waiting run replace an older one.

A weekly run samples a race and does not prove there is none. It usually moves the finding from release day to an ordinary week; a test added in the last week before a tag can still meet a hosted runner first in the release. OH-379 is not this: it asks daily whether the pinned downloads answer, and compiles and tests nothing. OH-381 reported a test file missing from the same step; 7457c57 added it, and it gains from this too.

OH-380 and OH-382, the two known races, have landed (0767147, 6ec8adb). It waits on OH-376, which claims `.github/workflows/pages.yml` and `tests/webui/test_pages_workflow.py`, so both are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers do not have.

Done when: the test fails without the schedule and passes with it, and a scheduled run on master has built the site, run its tests and published nothing.
