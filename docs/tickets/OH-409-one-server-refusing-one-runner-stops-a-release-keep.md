---
id: OH-409
title: 'One server refusing one runner stops a release: keep the pinned downloads
  the daily check verified, and build Pages from them'
status: in-progress
priority: P2
owner: oh-409-worktree
created: '2026-12-24'
touches:
- tools/site_models.py
- tests/rules/test_site_models.py
- tools/check_pinned_downloads.py
- tests/rules/test_pinned_downloads.py
---

From MOI-2581, the class behind OH-408. The Pages build downloads every pinned file from its publisher's server while it runs, and keeps none for the next build. So one server refusing the one runner a release lands on stops the release, although the same bytes were checked that morning by the daily pin check (OH-379). OH-408's case: Blender's server refuses GitHub's runners in us-east-1, about one run in nine. A second case turned up while testing OH-408's change: one runner of four could not reach ftp.gnu.org (`Network is unreachable`, 8 pins, asked for twice, run 51532344716), while the other three got the same 8 files in the same minute. OH-408 does not help there, which is why this is P2. Today's way out is to run the job again, which usually lands in another region.

WHY IT GOT THROUGH. OH-388 moved Blender's download into tools/get_blender.py and ran it for real once, on a desktop. No step asks a new pin's server from the runners a release uses before the change lands, and one hosted run would have passed about eight times in nine, so a check at landing would not have stopped it reliably. The daily check did what it is for: it found this on its first run, before a release.

THE CHANGE. The daily check saves the files it has just verified in GitHub's Actions cache, and pages.yml restores them before it builds. The daily check itself still starts from nothing, so a server that refuses or withdraws a file still fails it: an early warning instead of a failed release. It would not have made the failed daily run pass; OH-408 does that for Blender.

What it has to get right, from an Opus critic's review of the idea:

1. The checker fetches into a temporary directory and deletes it. After every pin has passed, it has to leave the files in `third_party/site-cache` and `third_party/compiler-cache`, and the save and the restore have to list the same paths.
2. The key is a hash of what `check_pinned_downloads.pins()` returns, matched exactly, with no `restore-keys`: compiler files are cached by name alone, so an older entry with a changed pin would stop the build.
3. When nothing is restored, the build downloads as it does today. A tag pushed soon after a pin changed will miss; running the daily check on master first avoids that.
4. `site_models.main` asks for the Uno's archive with `urlopen`, past the cache. It should go through `build_site.fetch_pinned`.
5. The PlatformIO step of pages.yml runs whatever the cache holds. `compiler_pins.fetch` already does that work, so see whether the step can go.
6. GitHub drops an entry nobody has read for 7 days, and the weekly Pages run (OH-383) sits right at that limit. Have the daily job read the entry too.
7. Both fetches check the size and sha256 of a file they find in the cache, so a bad entry cannot ship, but it stops every build until somebody deletes it. Say how in pages.yml (`gh cache delete`).
8. `test_the_workflow_asks_every_day` allows one `run` step with an exact command, and comments in both workflows say the cache is empty or that nothing is cached.

The files come to about 1.4 GB, and GitHub allows a repository 10 GB. A tag's run can read the entries master made. GitHub's side of this is from its documentation; none of it has been run here.

It covers the pinned downloads only. The build also uses the network for KiCad's and the vendors' board files, emsdk, pip, npm, Chromium and Docker, and those stay as they are.

Turned down: `actions/cache` in pages.yml alone. It is simpler, but it saves once a week, sits at the same 7-day limit, and misses after every pin changed in between.

IT WAITS on OH-388 and OH-379, both in review, which claim files it changes (pages.yml, tools/check_pinned_downloads.py and its test); land OH-408 first. The two workflow files need a push with GitHub's `workflow` scope, so a worker without it leaves that part as a patch.

Done when a Pages run on a runner whose build asks none of the pinned servers builds the site from the restored files, a run with no saved entry still downloads them, and the daily check still fails when a pin's server refuses it.

## Milestones

- [ ] 1. tools/site_models.py gets the Uno's archive through `build_site.fetch_pinned`, and a test fails when it asks the network for a file the cache holds
- [ ] 2. After every pin has passed, the checker leaves each file where the build's own fetch looks for it, and still asks for each file the cache already held (tests with no network)
- [ ] 3. The checker prints one cache key from `pins()`, and a test fails when a changed pin leaves the key as it was
- [ ] 4. The daily workflow and pages.yml name the same key and the same paths, neither has `restore-keys`, and pages.yml has no PlatformIO step (tests read both files)
- [ ] 5. After a real run of the checker, every pinned file a Pages build asks for is found with the network taken away
- [ ] 6. On GitHub: a Pages run builds from the restored files, and one with no saved entry downloads them (needs OH-388 and OH-379 closed, and a push with the `workflow` scope)
