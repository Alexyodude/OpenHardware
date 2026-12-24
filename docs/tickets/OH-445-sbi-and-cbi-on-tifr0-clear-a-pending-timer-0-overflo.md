---
id: OH-445
title: sbi and cbi on TIFR0 clear a pending timer 0 overflow they do not name
status: open
priority: P2
created: '2026-12-24'
---

Found while planning OH-435. core/avr/exec.cc runs sbi and cbi as a read of the whole register and a write back. TIFR0 is in reach of both (I/O 0x15) and is write-one-to-clear, so with TOV0 pending, `sbi TIFR0, 1` or `cbi TIFR0, 1` writes TOV0's own 1 back and clears it, and millis() loses a tick. As this ticket's author recalls the ATmega328P datasheet's register summary, a note there says that on this part, unlike most older AVRs, CBI and SBI operate on the specified bit only and so can be used on registers holding such flags; read that note before starting. OH-435 gives PINx its own single-bit write for the same reason and leaves the read and write back elsewhere. Done when a test with TOV0 pending runs `sbi TIFR0, 1`, `cbi TIFR0, 1` and `cbi TIFR0, 0` and TOV0 is still set after each, and `sbi TIFR0, 0` clears it. Files it needs: core/avr/cpu.cc (Cpu::write_bit) and tests/avr/test_timer.py.
