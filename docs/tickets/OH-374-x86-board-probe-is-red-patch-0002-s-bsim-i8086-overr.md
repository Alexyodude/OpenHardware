---
id: OH-374
title: 'x86-board-probe is red: patch 0002''s bsim_i8086 overrides board.h''s pin
  methods with int, which PICSimLab 9343909 made unsigned int'
status: in-progress
priority: P1
created: '2026-12-20'
touches:
- patches/0002-bsim-i8086-board-x86.patch
---

x86-board-probe failed on master at 1c362d8 (run 50584662575, 2026-12-20, filed from MOI-2405). Build PICSimLab NOGUI stopped at sim_backend/bsim_i8086.h:61, 'conflicting return type specified for virtual int bsim_i8086::MGetPinCount()', and seven 'marked override, but does not override' errors: MGetPinName, MSetPin, MSetPinDOV, MSetPinOAV, MSetAPin, MGetPin, MGetPinOAVPtr. The cause is upstream: lcgamboa/picsimlab 9343909 (2026-12-13, 'chg: Code refactor') changed src/lib/board.h so MGetPinCount returns unsigned int and the other seven take unsigned int pin. The workflow clones upstream HEAD (no pin, rules/upstream-sync.md section 4), so the patch, cut before 9343909, no longer compiles. Both patches still apply; tools/apply_patches.sh only checks that.

The fix, all inside patches/0002-bsim-i8086-board-x86.patch (17 changed lines): in bsim_i8086.h and bsim_i8086.cc, MGetPinCount returns unsigned int, the seven methods take unsigned int pin, and MGetPinName's loop counter is unsigned int (for (unsigned int p = 0; p < MGetPinCount(); p++)), which keeps -Wsign-compare quiet. Nothing else changes: the (pin > 0) && (pin <= MGetPinCount()) guards mean the same for unsigned. board_x86.cc then warns -Wsign-compare at lines 124 and 155 (int i against inputc/outputc, which 9343909 also made unsigned); upstream's own boards changed the same loops to unsigned int in 9343909, so do the same there. patches/README.md's 0002 section names no signature, so it needs no edit (it is OH-372's file).

Checked from MOI-2405 against a clone of 9343909, with picsim's headers (lcgamboa/picsim 3ee7918) in $PICSIM_INCLUDE: tests/rules/test_patch_0002.py on origin/master fails test_patched_sources_compile_and_board_is_concrete with the same eight errors; with the change above, all 10 tests pass. Without $PICSIM_INCLUDE that test skips, which is why the rules job stayed green (the class fix is its own ticket).

Proof it is done: PICSIM_INCLUDE=<picsim include dir> PICSIMLAB_ROOT=<a clone of upstream HEAD> pytest tests/rules/test_patch_0002.py passes, and x86-board-probe on the landing commit (it runs on any push under patches/) concludes success.

## Milestones

- [ ] M1: the red is reproduced here: with `PICSIM_INCLUDE` set and `PICSIMLAB_ROOT` at a clone of upstream HEAD, `tests/rules/test_patch_0002.py::test_patched_sources_compile_and_board_is_concrete` fails on origin/master's patch with the conflicting-return-type / does-not-override errors.
- [ ] M2: with the patch changed, the same `pytest tests/rules/test_patch_0002.py` passes every test, and compiling the patched `bsim_i8086.cc` and `board_x86.cc` with `-Wall -Wextra` reports no `-Wsign-compare` warning.
- [ ] M3: `tools/apply_patches.sh` applies both patches to a fresh upstream HEAD clone, and `python tools/checkall.py` passes in this worktree.
- [ ] M4: the change is on origin/master and x86-board-probe on the landing commit concludes success (`gh run list --workflow x86-board-probe.yml`).
