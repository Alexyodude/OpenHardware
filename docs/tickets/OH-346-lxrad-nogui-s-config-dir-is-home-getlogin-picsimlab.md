---
id: OH-346
title: lxrad_nogui's config dir is /home/<getlogin()>/.picsimlab, which aborts with
  no login session
status: done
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
4. [x] patches/README.md and test_the_lxrad_nogui_offer_is_present_and_not_applied name the x86-board-probe.yml step the offer retires. A follow-up ticket for the owner's send, and for that step's retirement, is filed as OH-372 and is not on origin/master under another id. (Amended: the first wording put the pointer in the workflow file itself, which this ticket cannot land. The push credential has no `workflow` scope.)
5. [x] python tools/checkall.py and bare pytest show no failure beyond the 3 in tests/webui/test_emulator.py that untouched origin/master already fails (amended: the first wording assumed a green master).

**Note 2026-12-20:** The fix is lxrad_nogui's (lcgamboa/lxrad_nogui lib/lxutils.cc), not picsimlab's, and it covers lxGetHomeDir and lxGetDocumentsDir as well as lxGetUserDataDir. Written and verified as patches/upstream/lxrad_nogui-home-without-login.patch against f109786. A probe run under setsid with no login session printed /home//.picsimlab unpatched; patched, it printed $HOME/.picsimlab, and the passwd home with HOME unset or empty. tools/check_deltas.py now holds patches/upstream/*.patch to the ledger. apply_patches.sh still applies only 0001 and 0002 (checked on PICSimLab 9343909). Sending it is the owner's; a follow-up ticket holds that and the step's retirement. The 3 failures in tests/webui/test_emulator.py (413 and 100-continue) were present on the untouched tree.

**Note 2026-12-20:** The 3 pre-existing tests/webui/test_emulator.py failures are OH-362's (413 tests assert the reason phrase); nothing filed.

**Note 2026-12-20:** Verified on 1bac14e (rebased): the gate's checkall exits 0 after tools/build_core.py; bare pytest 3054 passed, 0 failed once the stale libcortexm0.so from OH-365 was rebuilt. OH-362 had already fixed the 3 test_emulator.py failures. Milestone 4's follow-up is filed in its own commit after this one, because rules/ticket-claims.md §2 forbids it from claiming these files while OH-346 is open.

**Note 2026-12-20:** Landing came back: five pushes lost the race to origin/master. Each attempt rebased cleanly, and checkall exited 0, check_deltas and the claim check were OK, but checkall runs about 2 minutes and origin moved before every push. Retried with the targeted tests (test_check_deltas.py, check_deltas, check_licenses, check_ticket_claims) per attempt, the full checkall having passed on five consecutive origin tips.

**Note 2026-12-20:** Landing came back a second time: GitHub refused the push. The credential has no `workflow` scope, so no commit may touch .github/workflows/. The 3-line pointer comment in x86-board-probe.yml was dropped from the fix commit, and milestone 4 was amended to match. The pointer stays in patches/README.md and in the pinning test, and the follow-up ticket carries the workflow edit, which needs a workflow-scoped push from the owner.
