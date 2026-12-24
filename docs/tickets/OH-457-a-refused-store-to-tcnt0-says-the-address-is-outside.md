---
id: OH-457
title: A refused store to TCNT0 says the address is outside the data memory
status: in-progress
priority: P2
owner: worker/oh-457
created: '2026-12-24'
touches:
- tests/avr/test_timer.py
- tests/avr/test_twi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/abi.py
---

Found in OH-440. core/avr refuses a store to timer 0's counter, on purpose. Measured 2026-12-24 on the Uno: the message is '0x0046 is outside the 2304 bytes of data memory', which is false, and sends whoever reads it looking for a bad pointer. The cause is that core/avr/abi.py's _fault_message knows one reason for a refused access. OH-440 adds a second: Cpu::refusal and avr_fault_reason carry a peripheral's own words, and refuse_adc in core/avr/cpu.cc is the pattern. Needs: the timer's refusal to give its reason the same way, and the same for any other peripheral on the core that refuses an address inside the space. Done when a store to TCNT0 raises MemoryFault with a message that names the timer's counter and does not say 'outside', with a test in tests/avr/test_timer.py that fails without it. Files it needs: core/avr/cpu.cc and tests/avr/test_timer.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.cc is claimed by OH-438 (in-progress) and tests/avr/test_timer.py by OH-448 (in-progress). The way it asks the reason to be given, Cpu::refusal and avr_fault_reason, comes with OH-440 and is not on origin/master either.

## Milestones

- [x] A store to TCNT0 raises MemoryFault with a message that names timer 0's counter and does not say 'outside': a test in tests/avr/test_timer.py passes, and fails on the core as it was.
- [x] Every other place in core/avr that refuses a data address inside the space says why in its own words, and a test per place fails if the words are taken out.
- [x] tests/avr and tools/checkall.py pass on the change.
- [ ] The change is on origin/master.

**Note 2026-12-24:** The fix is written, tested and reviewed, and waits for OH-440 to land. It is built on OH-440's commit (a18240ae, on top of OH-441) because the way it gives a reason, `Cpu::refusal` and `avr_fault_reason`, comes with that commit. For the same reason the last milestone no longer says the patch applies to origin/master: it cannot until then.

Master has moved since the measurement above: OH-442 taught `_fault_message` about addresses inside the space, so the message no longer says 'outside'. It says "the peripheral at 0x0046 refused that write" and points at `write_data`, and still does not name the counter.

Four places in core/avr refuse an address inside the space. The ADC's two (ADATE, and a channel with no answer) say why with OH-440. The patch does the same for the other two: timer 0's counter, and the TWI asked for a byte after its read address went unanswered. `note_fault` takes the reason as an optional last argument, so the plain message in abi.py stays for a peripheral that gives none. OH-439's watchdog, on its branch, is one such: its `note_fault(watchdog_.control, false)` needs a reason too.

Checked on OH-440's commit with the patch: the whole suite, and every checker that runs here (three need a PICSimLab source checkout and skip). Both changed tests fail on the core as it was, and cutting any one of the four reasons fails a test. An architect review approved it.

To land it once OH-440 is done: claim the five files in the patch, take the patch out of this file and `git apply --3way` it, rebuild the cores, and run the tests. OH-448 is done, so this ticket holds the two test files now. OH-440 is done too. OH-467 claimed core/avr/cpu.cc, cpu.h and abi.py seconds before this ticket did, for one short turn; this ticket asks for the turn after it, ahead of the next long one. The patch applies to master at 071d9db7. The ABI version does not move.

**Note 2026-12-24:** The core files came free when OH-467 landed, so the change is committed here rather than kept as a patch. It is fitted over OH-440, OH-448 and OH-467; the only overlap was the comment in `_fault_message`, whose `0 <= address` guard is OH-467's.
