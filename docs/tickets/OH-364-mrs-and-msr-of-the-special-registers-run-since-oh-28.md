---
id: OH-364
title: MRS and MSR of the special registers run since OH-288 and no oracle holds them
status: done
priority: P3
created: '2026-12-20'
touches:
- tools/m4_oracle.py
- tests/cortexm0/test_thumb2_exec.py
---

Found 2026-12-20 under OH-288, which made MRS/MSR of MSP, PSP, BASEPRI, BASEPRI_MAX, FAULTMASK and CONTROL run under Armv7E-M and holds them only by hand, in tests/cortexm0/test_special_registers.py. tools/m4_oracle.py still lists all twelve 'mrs X' / 'msr X' keys in REFUSED, so tests/cortexm0/test_thumb2_exec.py carries them in NO_LONGER_REFUSED. Done when each form whose result both oracles can state (MSR/MRS of PSP and BASEPRI at least; MSP and CONTROL.SPSEL swap R13, which the vector format may need to say) is in the committed vectors, its key is gone from REFUSED and from NO_LONGER_REFUSED, and anything the oracles cannot run moves to UNVECTORED with the reason. Needs tools/m4_oracle.py, which OH-297 claims, and tests/cortexm0/test_thumb2_exec.py; both are named here rather than in touches, since a second open claim on a file fails rules/ticket-claims.md section 2. Overlaps OH-363's mrs/msr half: whichever lands second drops what the first made moot.

**Note 2026-12-20:** Landed 5d3c039: measured that Unicorn runs all twelve mrs/msr special-register forms and icicle faults on all twelve, and a case carries none of MSP/PSP/BASEPRI/FAULTMASK/CONTROL, so no case can be kept where both oracles agree. The twelve keys moved from REFUSED to UNVECTORED with that reason, NO_LONGER_REFUSED is gone, and test_thumb2_exec asserts each is unvectored, never drawn by _named, and run by the core. Nothing was added to the committed vectors: that would need an oracle that runs them (not icicle) and a case format that states the register. Landing came back: orchestrator landed it directly after the previous subagent's chained push was refused by the permission classifier.
