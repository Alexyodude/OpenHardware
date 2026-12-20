---
id: OH-297
title: PC-relative VLDR is held by one hand test, not by both oracles
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/m4_oracle.py
- tests/cortexm0/m4/fp_vectors.json.gz
- tests/cortexm0/m4/groups.json.gz
- tests/cortexm0/test_vfp.py
---

Found 2026-12-03 under OH-272. tools/m4_oracle.py's FP notes say icicle faults on every PC-relative VLDR 'because IcicleM4 maps the code page execute-only; the literal form is held by test_vldr_literal_reads_from_the_aligned_pc' (tests/cortexm0/test_vfp.py). That one test checks a single encoding (VLDR s0, [pc, #8]) at a single word-aligned PC against a value written by hand. OH-272 then gave the groups fixture a readable code page: UnicornM4.run and IcicleM4.run take page=, filled by code_page with code_byte around the instruction and the start drawn off the page's first byte. That is what lets the integer literal loads be vectored. The same page= should let VLDR (literal), single and double, U up and down, at a halfword-aligned PC, run in lockstep against both oracles, so Align(PC,4) is held by the oracles and no longer by one hand-written case. Done when the literal VLDR forms are drawn into a fixture with page= and replayed by the test that replays it, or are refused with the reason the oracles disagree. Check each disagreement against ARM DDI0403E before trusting either oracle. icicle already mis-executes three integer literal forms, and the module notes record each one.

**Note 2026-12-20:** Landed: generate_fp_literal in tools/m4_oracle.py draws VLDR (literal) at halfword-aligned starts with the readable code page; 160 cases kept by both Unicorn and icicle (40 per form: single/double, U up/down) appended to fp_vectors.json.gz, the 1920 earlier cases unchanged; the replay in tests/cortexm0/test_vfp.py writes the code page when a case has 'at'. The old replay fails against the new fixture. Stale comment about icicle faulting on PC-relative VLDR corrected.
