---
id: OH-383
title: 'The site''s browser tests first meet a hosted runner while releasing: run
  the Pages build and tests every week'
status: in-progress
priority: P2
owner: oh-383-worker
created: '2026-12-24'
touches:
- tests/webui/test_pages_workflow.py
---

Filed from MOI-2551. The site's browser tests run in CI only in `.github/workflows/pages.yml`, which starts on a v* tag or by hand. `rules.yml` runs on every push but installs no Playwright and builds no site, so they skip there. So a site test that passes on the desktop it was written on first meets a hosted runner while a release is being made. Its first two finished runs, 51273453969 and 51378007260, both by hand on 2026-12-23, each found something that was already there: OH-378's refused download, then the two races in `tests/webui/test_compiler_page.py` (OH-380 and OH-382).

The change: give `pages.yml` a weekly `schedule:` beside its tag and hand triggers. The artifact upload and the release and deploy jobs already need `github.ref_type == 'tag'`, so a scheduled run builds and tests and publishes nothing. In the same change:

- `tests/webui/test_pages_workflow.py` asserts the schedule is there. Its existing tests already hold the upload, release and deploy to a tag.
- The header comment "When it runs" says so, and the comment on `timeout-minutes` gets the measured time: run 51378007260 took 61 minutes.
- Pick an hour nobody releases in: the `pages` concurrency group lets a newer waiting run replace an older one.

A weekly run samples a race and does not prove there is none. It usually moves the finding from release day to an ordinary week; a test added in the last week before a tag can still meet a hosted runner first in the release. OH-379 is not this: it asks daily whether the pinned downloads answer, and compiles and tests nothing. OH-381 reported a test file missing from the same step; 7457c57 added it, and it gains from this too.

OH-380 and OH-382, the two known races, have landed (0767147, 6ec8adb). It waits on OH-376, which claims `.github/workflows/pages.yml` and `tests/webui/test_pages_workflow.py`, so both are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers do not have.

Done when: the test fails without the schedule and passes with it, and a scheduled run on master has built the site, run its tests and published nothing.

## Milestones

- [ ] 1. A new test in tests/webui/test_pages_workflow.py fails on master's pages.yml, which has no schedule, and on a daily or monthly cron, and passes on the edited file.
- [ ] 2. pages.yml has a weekly `schedule:` beside its tag and hand triggers, actionlint accepts it, and no job's or step's `if` has changed.
- [ ] 3. The header's "When it runs" names the weekly run and why its hour was picked, and the comment on `timeout-minutes` gives the time finished runs took.
- [ ] 4. `python tools/checkall.py` passes in the worktree with the change.
- [ ] 5. The change is on origin/master (a push with `workflow` scope).
- [ ] 6. A scheduled run on master has built the site and run its tests, with the release and deploy jobs skipped and no artifact.

**Note 2026-12-24:** Taken. OH-376 is done, but .github/workflows/pages.yml is now claimed by OH-245, in progress, so this ticket claims only tests/webui/test_pages_workflow.py until OH-245 gives it back. tools/tickets.py has no milestone command, so the milestones are the list above.
