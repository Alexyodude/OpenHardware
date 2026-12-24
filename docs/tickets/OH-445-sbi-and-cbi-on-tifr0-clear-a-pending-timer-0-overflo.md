---
id: OH-445
title: sbi and cbi on TIFR0 clear a pending timer 0 overflow they do not name
status: in-progress
priority: P2
owner: worker/oh-445
created: '2026-12-24'
touches:
- tests/avr/test_timer.py
- core/avr/cpu.cc
---

Found while planning OH-435. core/avr/exec.cc runs sbi and cbi as a read of the whole register and a write back. TIFR0 is in reach of both (I/O 0x15) and is write-one-to-clear, so with TOV0 pending, `sbi TIFR0, 1` or `cbi TIFR0, 1` writes TOV0's own 1 back and clears it, and millis() loses a tick. As this ticket's author recalls the ATmega328P datasheet's register summary, a note there says that on this part, unlike most older AVRs, CBI and SBI operate on the specified bit only and so can be used on registers holding such flags; read that note before starting. OH-435 gives PINx its own single-bit write for the same reason and leaves the read and write back elsewhere. Done when a test with TOV0 pending runs `sbi TIFR0, 1`, `cbi TIFR0, 1` and `cbi TIFR0, 0` and TOV0 is still set after each, and `sbi TIFR0, 0` clears it. Files it needs: core/avr/cpu.cc (Cpu::write_bit) and tests/avr/test_timer.py.

## Milestones

- [x] With TOV0 pending, `sbi TIFR0, 1`, `cbi TIFR0, 1` and `cbi TIFR0, 0` each leave it set, and `sbi TIFR0, 0` clears it: the new test in tests/avr/test_timer.py passes, and fails on the core as it was.
- [x] The datasheet's own note on CBI and SBI is read, and the code says which of its sentences the model follows.
- [x] Every other test under tests/avr passes with the change, among them OH-435's sbi and cbi on PINx.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr/cpu.cc while it lands the input pins, and adds the Cpu::write_bit this fix edits. This ticket claims only tests/avr/test_timer.py until OH-435 is done; the fix is built on OH-435's commit in a copy meanwhile.

**Note 2026-12-24:** OH-435 is done, so this claims core/avr/cpu.cc and the fix is on top of it. The note is in the ATmega328P datasheet 7810D, section 7.5, page 19, and Cpu::write_bit quotes it: `sbi` writes the one bit it names and `cbi` writes nothing, since a zero clears no flag. The new test fails on the core as OH-435 left it. Rebased onto origin/master, all seven suites pass, with avr-g++ on PATH so the compiled sketches run too, and every checker of tools/checkall.py passes but the three that need a PICSimLab source checkout, which say SKIPPED. OH-436 extends the same rule to TIFR2.

**Note 2026-12-24:** Landing came back: one webui test, test_an_accepted_temperature_refreshes_what_the_board_reports_once, failed once in the full run. It is not this change: origin/master fails it the same way when its event loop is stalled, and that is OH-454.
