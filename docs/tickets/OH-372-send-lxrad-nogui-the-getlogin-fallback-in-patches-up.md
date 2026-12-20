---
id: OH-372
title: Send lxrad_nogui the getlogin() fallback in patches/upstream/, and retire x86-board-probe's
  /home/.picsimlab step once it lands
status: open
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

**Note 2026-12-20:** Worker batch skipped this: upstream lcgamboa/lxrad_nogui lib/lxutils.cc still uses getlogin() alone (checked via gh api today) and no PR carries the patch, so there is nothing to retire. Sending the patch upstream is the owner's act (goes out in the owner's name), and the workflow edit needs a push with GitHub workflow scope the workers lack. Nothing here is a worker slice until upstream merges.
