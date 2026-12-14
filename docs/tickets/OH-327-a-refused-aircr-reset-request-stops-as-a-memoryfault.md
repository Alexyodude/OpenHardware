---
id: OH-327
title: A refused AIRCR reset request stops as a MemoryFault rather than a reset stop
  of its own
status: in-progress
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/abi.py
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/exec.cc
- tests/cortexm0/test_aircr.py
- tests/cortexm0/test_multiword_store.py
---

Found 2026-12-03 under OH-312. A keyed AIRCR write setting SYSRESETREQ, VECTCLRACTIVE or VECTRESET (CMSIS NVIC_SystemReset) is refused untouched, and step() reports it as MemoryFault 'data access at 0xe000ed0c', the message an unmapped peripheral gets. A caller cannot tell 'the firmware asked for a reset' from 'the board is missing a register' without parsing the text. Done when the step result says a reset was requested (a StepResult value or a fault reason carried through cortexm0_step and abi.py), held by a test that tells the two apart; whether a board may opt in to acting on it stays out of scope until a board asks. Needs core/cortexm0/abi.py, abi.h and abi.cc, which OH-323 claims. No touches are stated because a second open claim fails check_ticket_claims (rules/ticket-claims.md §2). Take them with `tickets.py set --touch` once OH-323 is done.
