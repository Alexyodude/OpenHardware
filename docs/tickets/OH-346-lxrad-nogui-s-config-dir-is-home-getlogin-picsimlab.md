---
id: OH-346
title: lxrad_nogui's config dir is /home/<getlogin()>/.picsimlab, which aborts with
  no login session
status: open
priority: P2
created: '2026-12-03'
---

lib/lxutils.cc builds PICSimLab's config path from getlogin(), not $HOME. A CI runner has no login session, so getlogin() is empty and PICSimLab aborts creating /home//.picsimlab (x86-board-probe run 46991338271). OH-9's workflow makes /home/.picsimlab as a workaround. The real fix is upstream: fall back to $HOME (or getpwuid) when getlogin() fails. Report it to lcgamboa/picsimlab (sending is the owner's); retire the workflow step when it lands.

**Note 2026-12-20:** OH-318 batch skipped it: the fix is upstream (lib/lxutils.cc, fall back to $HOME or getpwuid when getlogin() fails) and reporting to lcgamboa/picsimlab is the owner's to send. No PICSimLab source is checked out here. Retire the /home/.picsimlab step in the x86-board-probe workflow when it lands.
