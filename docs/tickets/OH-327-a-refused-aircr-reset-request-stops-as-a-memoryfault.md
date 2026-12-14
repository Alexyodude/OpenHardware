---
id: OH-327
title: A refused AIRCR reset request stops as a MemoryFault rather than a reset stop
  of its own
status: done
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

**Note 2026-12-14:** Done in d1b3f24. mmio_accepts notes a keyed AIRCR reset request with Cpu::note_reset_request instead of note_fault; cortexm0::step forgets the reason first, runs the step, and returns StepResult::ResetRequested (4) for a MemoryFault the request caused, so a plain STR, a multi-word store (OH-292) and anything else that refuses it are covered. abi.py adds RESET_REQUESTED and ResetRequested(AbiError), a sibling of MemoryFault. CORTEXM0_ABI_VERSION and ABI_VERSION are 21 (behaviour, not shape) -- OH-324's branch, which says it will take the next unused number, now needs 22. A host write (Cpu.write_word from Python) of a reset request still raises MemoryFault: it is not a step. Evidence: tests/cortexm0/test_aircr.py test_a_reset_request_and_a_missing_register_are_told_apart (raw cortexm0_step returns 2 and 4 for an unmapped store and an AIRCR reset), test_a_reset_request_does_not_colour_the_next_stop, and the reworded test_a_keyed_reset_request_stops_rather_than_resets; red against 6e3e1c5 (ResetRequested did not exist, and the raw step returned 2 for the AIRCR store), green after; tests/cortexm0 347 passed, 22 skipped; the webui board, session-fault and runtime-contract suites 194 passed, 45 skipped.
