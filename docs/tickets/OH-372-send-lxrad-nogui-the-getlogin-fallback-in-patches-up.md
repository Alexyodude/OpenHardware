---
id: OH-372
title: Send lxrad_nogui the getlogin() fallback in patches/upstream/, and retire x86-board-probe's
  /home/.picsimlab step once it lands
status: blocked
priority: P2
owner: owner
created: '2026-12-20'
touches:
- .github/workflows/x86-board-probe.yml
- patches/upstream/**
- patches/README.md
- tests/rules/test_check_deltas.py
---

OH-346 wrote and verified patches/upstream/lxrad_nogui-home-without-login.patch. lcgamboa/lxrad_nogui lib/lxutils.cc builds its home, documents and config paths from "/home/" + getlogin(). That is NULL with no login session, so a CI runner gets /home//.picsimlab. The patch keeps getlogin() first and falls back to $HOME, then getpwuid(getuid()). It was checked against f109786 under setsid.

Sending it to lcgamboa/lxrad_nogui is the owner's job, because it goes out in the owner's name.

Once upstream carries the fix (merged, or reached the lxrad_nogui revision PICSimLab's NOGUI build pins), delete four things:
- the 'Make the config directory PICSimLab will ask for' step in .github/workflows/x86-board-probe.yml;
- the patch;
- its ### section in patches/README.md;
- test_the_lxrad_nogui_offer_is_present_and_not_applied in tests/rules/test_check_deltas.py.

The workflow edit needs a push with GitHub `workflow` scope. The workers' push credential lacks it (OH-346's landing was refused for exactly that), so that commit is the owner's to push. Until then the step carries no comment pointing at the offer. patches/README.md and the test name it instead.

Proof it is done: x86-board-probe passes on a runner without that step.

## Milestones

- [x] The patch still applies to lxrad_nogui's HEAD, and a probe linked against the library built with and without it prints `$HOME/.picsimlab` and `/home//.picsimlab` with no login session.
- [x] A pull request to lcgamboa/lxrad_nogui carries that one patch and nothing else.
- [ ] Upstream has merged it, or the lxrad_nogui revision PICSimLab's NOGUI build uses has it.
- [ ] The patch, its section in patches/README.md and test_the_lxrad_nogui_offer_is_present_and_not_applied are deleted, and tools/check_deltas.py passes.
- [ ] x86-board-probe passes on a runner without the 'Make the config directory PICSimLab will ask for' step.

**Note 2026-12-20:** Worker batch skipped this: upstream lcgamboa/lxrad_nogui lib/lxutils.cc still uses getlogin() alone (checked via gh api today) and no PR carries the patch, so there is nothing to retire. Sending the patch upstream is the owner's act (goes out in the owner's name), and the workflow edit needs a push with GitHub workflow scope the workers lack. Nothing here is a worker slice until upstream merges.

**Note 2026-12-27:** Sent under the owner's answer of 2026-12-27 ("yes. give yesses and take recommends"): https://github.com/lcgamboa/lxrad_NOGUI/pull/1, one commit, lib/lxutils.cc only, the same diff as patches/upstream/lxrad_nogui-home-without-login.patch, on upstream's HEAD f109786. Sending it made a fork, Alexyodude/lxrad_NOGUI, with the branch getlogin-fallback; keep both until the pull request is closed. The commit carries GitHub's noreply address and a Claude co-author line, and the pull request text says Claude Code wrote it. Before sending, upstream's library was built with and without the patch in an Ubuntu 26.04 container and probed under setsid: /home//.picsimlab without it, $HOME/.picsimlab with it, /root/.picsimlab with HOME unset or empty. On the rebased tree every checkall row and the whole of pytest passed, except check_layering, check_board_contract and check_part_schemas, which exit 3 (SKIPPED) with no PICSimLab source here.

**Note 2026-12-27:** Waits for lcgamboa to merge pull request 1 above. To check: gh pr view 1 -R lcgamboa/lxrad_NOGUI --json state,mergedAt. While it is open there is nothing for a worker here. If the maintainer asks for a change, the owner decides the answer, since the yes was for this one patch. Once it is merged, a worker prepares the four deletions on a branch oh-372-owner, and the owner pushes it, because the workflow file needs a credential with workflow scope: git push origin oh-372-owner:master

**Note 2026-12-27:** Waiting on the owner, per MOI's blocked sweep: Run `gh pr view 1 -R lcgamboa/lxrad_NOGUI --json state,mergedAt` and check whether pull request 1 has merged. Its latest note says it needs a credential, which only the owner does. It is on the To do list as blocked-openhardware-64049d-OH-372; ticking it done there reopens this ticket.

**Note 2027-01-01:** From MOI-3621: this ticket claims patches/README.md, which names files upstream has renamed from .cc to .cpp (upstream ffcaf9f9). When OH-703 has landed, patches/README.md should say: src/boards/board_Breadboard.cpp; src/sim_backend/bsim_i8086.{h,cpp}; src/boards/board_x86.{h,cpp}; and the wildcards sim_backend/bsim*.cpp and boards/board*.cpp. lib/lxutils.cc keeps its name: it is lxrad_nogui's file.
