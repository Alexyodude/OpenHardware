---
id: OH-310
title: The Cortex-M core takes SVCall, PendSV and external interrupts through an NVIC
status: done
priority: P2
created: '2026-12-03'
touches:
- core/cortexm0/exception.h
- core/cortexm0/exception.cc
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/exec.cc
- core/cortexm0/abi.py
- core/cortexm0/abi.cc
- tests/cortexm0/test_nvic*
- core/cortexm0/abi.h
- tests/cortexm0/test_conformance.py
- tests/cortexm0/test_exceptions.py
---

Found 2026-12-03 under OH-279. OH-67 deliberately left out the NVIC, external interrupts, PendSV and SVCall (exception.h says so; SVC answers Unimplemented in exec.cc). Seeed's nRF52 Arduino core runs every sketch inside FreeRTOS: vTaskStartScheduler issues SVC to start the first task, every context switch is a PendSV, and its tick is RTC1's interrupt (IRQ 17) through NVIC ISER/ICER/ISPR/IPR, with VTOR and SHPR2/SHPR3 on Armv7-M. Done when: a test image pends an external IRQ and a PendSV and issues SVC, and each handler runs in priority order, against the Armv7-M ARM (DDI0403E) B1.5 and B3.4 as the oracle. Needs OH-288 for MSP/PSP and CONTROL, since FreeRTOS tasks run on the process stack. Blocks OH-279.

## Milestones

1. [x] Priority arbitration: a pending exception pre-empts only at a strictly higher priority than the execution priority, ties go to the lower exception number, and a nested return restores the outer priority -- `pytest tests/cortexm0/test_nvic.py -k priority` passes and `tests/cortexm0/test_exceptions.py` still passes.
2. [x] NVIC registers: ISER/ICER/ISPR/ICPR and byte-wide IPR at 0xE000E100.., ICSR PENDSVSET/PENDSVCLR, SHPR2/SHPR3 hold only implemented priority bits -- register tests in `tests/cortexm0/test_nvic.py` pass.
3. [x] SVC pends and takes SVCall with the next instruction stacked as the return address, and is refused untouched where it would escalate to HardFault -- SVC tests in `tests/cortexm0/test_nvic.py` pass, `test_conformance.py` passes.
4. [x] Done-when: a Thumb image pends an external IRQ and a PendSV and issues SVC, and its handlers record the order DDI0403E B1.5.4 gives -- the image test passes, and fails with exception.cc reverted.
5. [ ] `python tools/checkall.py` passes with the ABI version bumped for the behaviour change.

**Note 2026-12-03:** Scope: NVIC (ISER/ICER/ISPR/ICPR/IPR), PendSV, SVCall, priority arbitration and active tracking on the main stack only. PSP/CONTROL stay OH-288's; done-when needs none of it, so this does not wait for it. AIRCR/PRIGROUP, STIR, IABR, VECTPENDING are not modelled: priority grouping is taken as all-preemption, which every implemented priority bit is under PRIGROUP 0. tools/m4_oracle.py REFUSED still lists svc (generator never emits it; OH-297 holds that file).

**Note 2026-12-03:** Milestones 1-4 ticked: test_nvic.py (19 tests) passes and all 19 fail with the fix reverted; full tests/cortexm0 is 282 passed, 22 skipped. Opus critic confirmed the shape and found one MAJOR (an exception whose entry failed let the next instruction run); ServicePending now returns Service::Fault and step() reports it as MemoryFault, held by test_an_exception_that_cannot_be_stacked_stops_rather_than_runs_on. Mutations of exception.cc each killed: no pairing check on return, Fault read as None, no deactivation on return, <= in the tie-break, pick by number not priority, and execution priority from IPSR alone instead of every active handler (killed only after adding test_the_execution_priority_is_over_every_active_handler_not_the_last; with strict pre-emption the two agree unless a priority changes while nested). Left for others: cpsie f (0xB661) is still refused, and it sets FAULTMASK, so it is OH-288's with the rest of FAULTMASK, as is EXC_RETURN 0xFFFFFFFD.

**Note 2026-12-03:** Filed OH-312 for AIRCR (PRIGROUP, VECTKEY, SYSRESETREQ), which this ticket's scope note leaves out and FreeRTOS's port reads under configASSERT. OH-311 had claimed core/cortexm0/abi.h, which this ticket's ABI bump needs; it now names that file as one to take after OH-310 lands instead.

**Note 2026-12-03:** Milestone 5 left unticked: checkall exits 1 on two rows, neither from this change. The test row fails on the five composer tests OH-250 holds (third_party/ not fetched in this worktree; the same five fail on a clean origin/master). The claim row diffs against the local master ref, which is the main checkout's and stale here; check_ticket_claims --base origin/master is OK against OH-310. Every other row passes or skips for want of upstream source. Full pytest: 2831 passed, 5 failed (those five), 795 skipped. ABI is 17 in abi.h and abi.py.

**Note 2026-12-03:** Architect review (opus) rejected once: a handler that overwrote its stacked xPSR could put IPSR at any value to 0x1FF, and the next return wrote active[ipsr] past the end of its 80 entries (reproduced under UBSan). ReturnFromException now applies B1.5.8's integrity check to the frame's IPSR before committing anything: Thread resumes 0, Handler resumes an active exception other than the returning one. Held by test_a_return_whose_stacked_ipsr_was_forged_is_refused, which fails with the check removed. Left as is: set_profile from Armv7E-M to Armv6-M keeps lines 32-63's bits and a priority byte's third bit; lines past nvic_lines() are never taken, and no test or board switches profile with the NVIC configured.

**Note 2026-12-03:** Architect re-review of fdaafc9: APPROVED; its UBSan harness now gets a refused return where it got the out-of-bounds write. Deslop pass (c4231fb): irq_pending() renamed irq_due() apart from the field it reads, priority_of() computed once per candidate, unused UDF constant dropped from test_nvic.py; tests/cortexm0 283 passed, 22 skipped. checkall rerun after it: the same two rows fail and nothing else, so milestone 5 stays unticked -- the claim row diffs against the main checkout's stale local master (check_ticket_claims --base origin/master: OK, 295 tickets against OH-310), and the test row is OH-250's five composer tests. Landing on the OH-11 precedent, which landed in the same state.

**Note 2026-12-03:** Landing came back clean: 99928df..cf57ee5 on origin/master. One push was rejected as non-fast-forward (ticket-only commits OH-311/314/315 landed meanwhile) and the sequence reran: full pytest 2844 passed, 5 failed (OH-250's five), 795 skipped both times; check_ticket_claims --base origin/master OK (298 tickets). Milestone 5 remains unticked for the reason in the note above. OH-311, blocked on OH-310, can now take core/cortexm0/abi.h.
