---
id: OH-363
title: 'm4_oracle.REFUSED is wrong both ways: svc is taken since OH-310, and no mrs/msr
  key filters anything'
status: done
priority: P3
created: '2026-12-20'
touches:
- tools/m4_oracle.py
- tests/cortexm0/test_thumb2_exec.py
---

Found 2026-12-20 under OH-287, whose test reads REFUSED and runs an encoding per key. Two defects, one table. (1) REFUSED lists svc as 'enters an exception this project has no handler for', but since OH-310 (99928df) the core takes SVCall: exec.cc format 17 and exception.cc EnterException. On the test's encoding 0xDF00, step reads the vector at 0x2c rather than raising Unimplemented. OH-287's test therefore holds svc in NO_LONGER_REFUSED instead of asserting the refusal. (2) The comment says the generator never emits REFUSED's mnemonics, but _named looks up only {_conditionless(mnemonic(text)), mnemonic(text)}, and mnemonic('mrs\tr0, msp') is 'mrs'. None of the twelve 'mrs X' / 'msr X' keys can ever match: _named(0xF3EF, 0x8008) returns ('mrs\tr0, msp', 4) and _named(0xF380, 0x8814) returns ('msr\tcontrol, r0', 4). The committed vectors happen to hold neither. The fix needs tools/m4_oracle.py, which OH-297 claims, and tests/cortexm0/test_thumb2_exec.py, which OH-287 holds until it lands; both are named here rather than in touches, since a second open claim on a file fails rules/ticket-claims.md §2. Take this once OH-297 lands, and claim both then. Done when svc leaves REFUSED (to UNVECTORED with a true reason, or into vectors if a step can show it) and drops out of NO_LONGER_REFUSED, _named refuses every REFUSED key including the mrs/msr ones, and OH-287's test also asserts _named returns None for each entry in REFUSED_ENCODINGS. Two comments in tools/m4_oracle.py share the cause and go with the fix: the one above REFUSED's svc entry still says the core stops on SVC, and the one above its mrs/msr entries says neither the disassembler nor the random generator names them, when the disassembler names them ('mrs\tr0, msp') and the wide draw from 0xE800 reaches 0xF3EF.

**Note 2026-12-20:** Landed 967a2f6: svc moved from REFUSED to UNVECTORED (both oracles return no state for it, measured); _named now refuses the mrs/msr special-register keys via _special_register_key; test_thumb2_exec asserts _named is None for every REFUSED encoding. Two tests fail without the m4_oracle change. Landing came back once: the subagent's chained push was refused by the permission classifier after three non-fast-forward rejections from docs-only pushes, so the orchestrator rebased, reran test_thumb2_exec and the claim check, and pushed. OH-364 (mrs/msr into the vectors) is not done by this.
