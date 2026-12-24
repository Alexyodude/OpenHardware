---
id: OH-416
title: A run of Pages that publishes nothing can cancel a waiting release, and build_site.fetch_pinned
  asks only once
status: in-progress
priority: P2
owner: oh-416-worktree
created: '2026-12-24'
touches:
- tools/build_site.py
- tests/webui/test_site_build.py
- tools/check_pinned_downloads.py
---

Follow-ups of the review of OH-375, OH-379, OH-383, OH-386 and OH-388, which landed together on 2026-12-24. Four small changes:

1. In `.github/workflows/pages.yml`, a run that publishes nothing shares the `pages` concurrency group with a release. GitHub keeps one waiting run per group and cancels an older waiting one, so a run by hand or the weekly one can cancel a waiting release. A tag's run keeps `pages`; every other run gets a group of its own.
2. The Blender download lost its retry when it moved from curl to `build_site.fetch_pinned`, which asks once. `fetch_pinned` gets a small bounded retry for a dropped connection, a timeout and a 5xx, never for wrong bytes, nor for a 404 or any other refusal. The last failure names the URL. This does not help with the 403 that Blender's server gives a hosted runner, which is OH-408's.
3. `.github/workflows/rules.yml` states no `permissions` and leaves its token in `.git/config`. It gets `contents: read` and `persist-credentials: false`, as the other two workflows have.
4. `tools/check_pinned_downloads.py` and `.github/workflows/pinned-downloads.yml` say the daily check downloads about 1 GB. With Blender it is 43 pins and 1.4 GB.

The push needs a credential with GitHub's `workflow` scope.

## Milestones

- [ ] 1. Only a tag's run is in the `pages` group, and a test fails on the one group master has.
- [ ] 2. Against a local server that fails once, `build_site.fetch_pinned` gets the file after a 503, a cut-off reply and a timeout, and the test fails without the retry. Wrong bytes and a 404 are asked for once, and a failure that lasts names the URL.
- [ ] 3. No step of `rules.yml` needs the token, its permissions are `contents: read`, and its checkout keeps no credentials.
- [ ] 4. Both comments say 1.4 GB.
- [ ] 5. The change is on origin/master and the rules run on it passes.

**Note 2026-12-24:** Taken. This machine's GitHub token still has no workflow scope (gist, read:org, repo), so the work is in two parts: the retry and the comment in tools/check_pinned_downloads.py land from here; the three workflow files and their tests become a patch for the owner to push.
