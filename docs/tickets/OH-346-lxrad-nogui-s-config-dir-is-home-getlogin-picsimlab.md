---
id: OH-346
title: lxrad_nogui's config dir is /home/<getlogin()>/.picsimlab, which aborts with
  no login session
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- patches/upstream/**
- patches/README.md
- tools/check_deltas.py
- tests/rules/test_check_deltas.py
- .github/workflows/x86-board-probe.yml
- rules/upstream-sync.md
---

lib/lxutils.cc builds PICSimLab's config path from getlogin(), not $HOME. A CI runner has no login session, so getlogin() is empty and PICSimLab aborts creating /home//.picsimlab (x86-board-probe run 46991338271). OH-9's workflow makes /home/.picsimlab as a workaround. The real fix is upstream: fall back to $HOME (or getpwuid) when getlogin() fails. Report it to lcgamboa/picsimlab (sending is the owner's); retire the workflow step when it lands.

**Note 2026-12-20:** OH-318 batch skipped it: the fix is upstream (lib/lxutils.cc, fall back to $HOME or getpwuid when getlogin() fails) and reporting to lcgamboa/picsimlab is the owner's to send. No PICSimLab source is checked out here. Retire the /home/.picsimlab step in the x86-board-probe workflow when it lands.

## Milestones

1. [ ] patches/upstream/lxrad_nogui-home-without-login.patch passes `git apply --check` against lcgamboa/lxrad_nogui f109786. A probe linked against that library prints /home//.picsimlab under `setsid` with no login session before the patch. After it, it prints $HOME/.picsimlab, and the passwd home when HOME is unset or empty.
2. [ ] tools/check_deltas.py holds patches/upstream/*.patch to the ledger. A test with an undocumented upstream/x.patch fails against origin/master's checker and passes with the change. python tools/check_deltas.py reports OK with the offer under its `### ` heading.
3. [ ] tools/apply_patches.sh, run on a fresh PICSimLab clone, still applies only 0001 and 0002 and exits 0. The offer is never applied to PICSimLab.
4. [ ] The /home/.picsimlab step in x86-board-probe.yml names the offer and when to retire the step. A follow-up ticket for the owner's send is filed and is not on origin/master under another id.
5. [ ] python tools/checkall.py and bare pytest pass in this worktree.
