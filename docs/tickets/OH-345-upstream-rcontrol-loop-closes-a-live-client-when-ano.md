---
id: OH-345
title: Upstream rcontrol_loop closes a live client when another slot hangs up
status: in-progress
priority: P2
created: '2026-12-03'
---

src/lib/rcontrol.cc rcontrol_loop declares one int ret at function scope and shares it across all MAX_CLIENTS slots in a single pass; each slot then runs if (ret) rcontrol_stop(client_id). A lower slot whose recv returns 0 sets ret=1, so the next slot answers its command and is closed straight after. Seen in x86-board-probe run 46999487139: a --wait-port connect+close and the probe's connection were accepted in the same pass, and the probe's info got EOF after blist. OH-9 works round it by opening one connection only. The fix is a block-scoped ret per slot; report it to lcgamboa/picsimlab (sending is the owner's), or carry it as a patch if it blocks something here.

**Note 2026-12-20:** OH-318 batch skipped it: the fix is upstream (src/lib/rcontrol.cc) and reporting to lcgamboa/picsimlab is the owner's to send. No PICSimLab source is checked out here, and nothing in this repository is blocked by it (OH-9 works round it), so a patch under patches/ is not warranted yet. If it starts to block something, carry it as a patch with a patches/README.md section.

## Milestones

1. [ ] Upstream measured and recorded here: lcgamboa/picsimlab HEAD, the line declaring `int ret` at function scope in `rcontrol_loop` and the per-slot `if (ret) rcontrol_stop(client_id)`, each found by grep on a clone at that SHA, and gh api's search showing no upstream issue or open PR already reporting it.
2. [ ] The fix drafted as a diff against that HEAD: `git apply --check` passes on a clean clone at the SHA, and after applying it `ret` is declared inside the `for` body with no use of it left outside (grep).
3. [ ] An issue and PR drafted on this ticket for the owner to send or drop (title, body, diff), the Done-when amended in place to that send, and status set to blocked on the owner.
4. [ ] `python tools/check_ticket_claims.py` passes and `python tools/checkall.py --quiet` shows no new failures with this ticket's changes, and they are on origin/master.
