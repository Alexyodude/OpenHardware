---
id: OH-312
title: AIRCR is not mapped, so priority grouping, VECTKEY writes and SYSRESETREQ are
  missing
status: done
priority: P2
created: '2026-12-03'
touches:
- tests/cortexm0/test_aircr*
- core/cortexm0/exception.cc
- core/cortexm0/exception.h
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
---

Found 2026-12-03 under OH-310. The core maps no AIRCR (0xE000ED0C), so an access to it is a fault, and OH-310 took priority grouping as all-preemption (PRIGROUP 0) rather than model it. FreeRTOS's Cortex-M4 port reads AIRCR in xPortStartScheduler under configASSERT to check PRIGROUP, and CMSIS's NVIC_SetPriorityGrouping and NVIC_SystemReset write it with VECTKEY 0x05FA. Done when AIRCR reads VECTKEYSTAT 0xFA05, ENDIANNESS 0 and PRIGROUP, ignores a write without VECTKEY, and PRIGROUP splits each priority into group and subpriority so only the group pre-empts (DDI0403E B1.5.4, B3.2.6), held by a hand test; SYSRESETREQ is reported, not acted on, unless a board asks for it. Its fix also needs core/cortexm0/cpu.h, cpu.cc and exception.cc, which OH-310 claims; take them with tickets set --touch once OH-310 is done.

**Note 2026-12-03:** Blocked on OH-310. OH-310 (in-progress, taken 2026-12-03 07:42 in 7223956, no code on origin/master yet) claims core/cortexm0/cpu.h, cpu.cc and exception.cc. AIRCR has to be mapped where ICSR, VTOR and SHPR2/3 are (cpu.h kScb* and the system-space access in cpu.cc). PRIGROUP's group/subpriority split goes in the preemption check that OH-310 is writing in exception.cc. Claiming those files here would break rules/ticket-claims.md section 2, and a test of the split cannot pass before OH-310's NVIC exists. So nothing was edited. Resume with tickets set OH-312 --touch on those three files once OH-310 is done.

**Note 2026-12-03:** Reopened by MOI's blocked sweep: what it waited on holds: OH-310 is done.

## Milestones

- [x] M1 tests/cortexm0/test_aircr.py: AIRCR reads 0xFA050000 at reset under both profiles, a VECTKEY word write sets PRIGROUP under Armv7E-M, a keyless or narrow write changes nothing, and Armv6-M reads PRIGROUP as zero -- red against origin/master's core, green with the fix.
- [x] M2 With PRIGROUP 5 on Armv7E-M, a pending interrupt in the running handler's group with a lower subpriority value does not pre-empt and is tail-chained on return, one in a higher group does, and under PRIGROUP 7 nothing pre-empts -- red without the exception.cc change.
- [x] M3 A keyed store setting SYSRESETREQ stops the step as a MemoryFault at 0xE000ED0C with PC and PRIGROUP unchanged; the same store without VECTKEY is ignored and the program runs on.
- [x] M4 `python -m pytest tests/cortexm0` and `python tools/checkall.py` pass, and the change is on origin/master.

**Note 2026-12-03:** Plan: AIRCR in cpu.h/cpu.cc beside ICSR and SHPR; PRIGROUP stored only under Armv7E-M (Armv6-M has none, DDI0419 B3.2.6); execution_priority rounds each active priority down to its group, which is the whole of B1.5.4's change, since a pending exception's group is below a group-aligned execution priority exactly when its full value is. A keyed write with SYSRESETREQ, VECTCLRACTIVE or VECTRESET is refused as a fault rather than ignored or acted on: abi.* is claimed by OH-323, so a distinct stop reason is filed as its own ticket.

**Note 2026-12-03:** Filed OH-327 for a stop reason of its own when an AIRCR reset request is refused: it reports now as a MemoryFault at 0xe000ed0c, and telling it apart from an unmapped register needs core/cortexm0/abi.*, which OH-323 claims. Also claimed core/cortexm0/exception.h, whose header said PRIGROUP and AIRCR were not modelled.

**Note 2026-12-03:** Blocked on OH-323, and cpu.h and cpu.cc released to it. Both tickets claimed core/cortexm0/cpu.h and cpu.cc on origin/master: OH-323 at 13:17:18 (5810446), this one 26 seconds later (61de53b). That broke rules/ticket-claims.md §2 for every session, OH-323's landing included. The later claim is this one, so it goes. The fix is done and reviewed: M1-M3 are green, tests/cortexm0 304 passed and 22 skipped, the architect approved, and the deslop pass ran. It is committed on local branch oh-312 in worktree OpenHardware-wt/oh-312 at a838cae and is not pushed. It edits cpu.h and cpu.cc, so it cannot land while OH-323 is open. Resume when OH-323 is done: tickets set OH-312 --touch both files and set it in-progress, rebase a838cae onto origin/master, rerun the M2 red check against OH-323's cpu.* changes, then land.

**Note 2026-12-03:** Resumed. OH-323 released core/cortexm0/cpu.h and cpu.cc in de74a35, by agreement with its session so that this lands first, and kept abi.* and test_board_counter*. Re-claimed both files here and set in-progress. a838cae rebased cleanly onto de74a35 as 067927c. No commit since 61de53b touches core/cortexm0 or tests/cortexm0, so the M2 red check from before the release still stands. OH-323 takes cpu.* back once this is done.

**Note 2026-12-03:** Done. Landed on origin/master as 01563d0, the AIRCR fix, and fde816a, the re-claim. The first push was rejected because origin had moved by two ticket docs, and it went through on the second attempt. On the rebased tree, tests/cortexm0 gave 304 passed and 22 skipped. The full pytest gave 2897 passed, 798 skipped and 5 failed. The 5 are exactly OH-250's composer tests in tests/rules/test_compose_board_3d.py: third_party is not fetched, so UNO-TH_Rev3e.brd is missing. check_ticket_claims --base origin/master is OK. checkall's claims row fails only because it diffs against local master, which is stale (OH-300). Its test row fails only on the same 5 tests. core/cortexm0/cpu.h and cpu.cc go back to OH-323 by agreement with its session. OH-327 carries the distinct stop reason for a refused reset request.

**Note 2026-12-03:** Landing came back on the done commit, not pushed. All three pushes were rejected as non-fast-forward: other sessions moved origin/master with ticket-only commits during each ~6-9 minute full-suite run. Every rebase was clean. Every run gave tests/cortexm0 plus test_tickets 340 passed and 22 skipped, the full suite only OH-250's five known failures, and the claim check OK. Since this commit is ticket-only, the next landing reruns tests/cortexm0 and test_tickets, about 10 s, between rebase and push, so the push fits in the window.
