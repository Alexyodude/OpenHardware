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
- rules/upstream-sync.md
---

lib/lxutils.cc builds PICSimLab's config path from getlogin(), not $HOME. A CI runner has no login session, so getlogin() is empty and PICSimLab aborts creating /home//.picsimlab (x86-board-probe run 46991338271). OH-9's workflow makes /home/.picsimlab as a workaround. The real fix is upstream: fall back to $HOME (or getpwuid) when getlogin() fails. Report it to lcgamboa/picsimlab (sending is the owner's); retire the workflow step when it lands.

**Note 2026-12-20:** OH-318 batch skipped it: the fix is upstream (lib/lxutils.cc, fall back to $HOME or getpwuid when getlogin() fails) and reporting to lcgamboa/picsimlab is the owner's to send. No PICSimLab source is checked out here. Retire the /home/.picsimlab step in the x86-board-probe workflow when it lands.

## Milestones

1. [x] patches/upstream/lxrad_nogui-home-without-login.patch passes `git apply --check` against lcgamboa/lxrad_nogui f109786. A probe linked against that library prints /home//.picsimlab under `setsid` with no login session before the patch. After it, it prints $HOME/.picsimlab, and the passwd home when HOME is unset or empty.
2. [x] tools/check_deltas.py holds patches/upstream/*.patch to the ledger. A test with an undocumented upstream/x.patch fails against origin/master's checker and passes with the change. python tools/check_deltas.py reports OK with the offer under its `### ` heading.
3. [x] tools/apply_patches.sh, run on a fresh PICSimLab clone, still applies only 0001 and 0002 and exits 0. The offer is never applied to PICSimLab.
4. [ ] patches/README.md and test_the_lxrad_nogui_offer_is_present_and_not_applied name the x86-board-probe.yml step the offer retires. A follow-up ticket for the owner's send, and for that step's retirement, is filed and is not on origin/master under another id. (Amended: the first wording put the pointer in the workflow file itself, which this ticket cannot land. The push credential has no `workflow` scope.)
5. [ ] python tools/checkall.py and bare pytest show no failure beyond the 3 in tests/webui/test_emulator.py that untouched origin/master already fails (amended: the first wording assumed a green master).

**Note 2026-12-20:** The fix is lxrad_nogui's (lcgamboa/lxrad_nogui lib/lxutils.cc), not picsimlab's, and it covers lxGetHomeDir and lxGetDocumentsDir as well as lxGetUserDataDir. Written and verified as patches/upstream/lxrad_nogui-home-without-login.patch against f109786. A probe run under setsid with no login session printed /home//.picsimlab unpatched; patched, it printed $HOME/.picsimlab, and the passwd home with HOME unset or empty. tools/check_deltas.py now holds patches/upstream/*.patch to the ledger. apply_patches.sh still applies only 0001 and 0002 (checked on PICSimLab 9343909). Sending it is the owner's; a follow-up ticket holds that and the step's retirement. The 3 failures in tests/webui/test_emulator.py (413 and 100-continue) were present on the untouched tree.

**Note 2026-12-20:** The 3 pre-existing tests/webui/test_emulator.py failures are OH-362's (413 tests assert the reason phrase); nothing filed.
