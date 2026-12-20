---
id: OH-345
title: Upstream rcontrol_loop closes a live client when another slot hangs up
status: open
priority: P2
created: '2026-12-03'
---

src/lib/rcontrol.cc rcontrol_loop declares one int ret at function scope and shares it across all MAX_CLIENTS slots in a single pass; each slot then runs if (ret) rcontrol_stop(client_id). A lower slot whose recv returns 0 sets ret=1, so the next slot answers its command and is closed straight after. Seen in x86-board-probe run 46999487139: a --wait-port connect+close and the probe's connection were accepted in the same pass, and the probe's info got EOF after blist. OH-9 works round it by opening one connection only. The fix is a block-scoped ret per slot; report it to lcgamboa/picsimlab (sending is the owner's), or carry it as a patch if it blocks something here.

**Note 2026-12-20:** OH-318 batch skipped it: the fix is upstream (src/lib/rcontrol.cc) and reporting to lcgamboa/picsimlab is the owner's to send. No PICSimLab source is checked out here, and nothing in this repository is blocked by it (OH-9 works round it), so a patch under patches/ is not warranted yet. If it starts to block something, carry it as a patch with a patches/README.md section.
