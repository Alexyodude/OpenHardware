---
id: OH-279
title: A vendor-built XIAO nRF52840 Blink reaches its first LED toggle
status: in-progress
priority: P2
owner: oh-279
created: '2026-12-03'
touches:
- webui/boards/nrf52840.py
- tests/webui/test_nrf52840_vendor_blink.py
- tests/webui/nrf52840/vendor-blink.*
- tests/webui/test_nrf52840_peripherals.py
---

Split out of OH-273, which modelled the CLOCK, POWER, NVMC, FICR and UICR registers that vendor startup code reaches before main, and proved them with premain.bin, an MIT image built here. No image built by a vendor's own toolchain runs on the board yet.

Done when: an image built by a vendor's own toolchain for the XIAO nRF52840 reaches its first LED toggle on the board by name, watched by a named test. Seeed's Arduino core's Blink is the obvious one. Each peripheral register it touches is modelled from the nRF52840 PS v1.7 and cited.

What still blocks it, as measured under OH-273:
- the FPU (OH-271);
- the Thumb-2 system group and literal loads (OH-272);
- MSP, PSP, BASEPRI and CONTROL, since FreeRTOS tasks run on the process stack (OH-288);
- the NVIC, PendSV and SVC (OH-310);
- RTC1, for the FreeRTOS tick: a board counter that advances and pends IRQ 17 (OH-311), then RTC1's registers here;
- FICR's TEMP calibration words from 0x10000404 and the TEMP registers, which errata 66's workaround in SystemInit reads and writes at revision 3;
- booting at the 0x27000 link base without a SoftDevice.

Done under this ticket: POWER's no-cable USB registers (USBREGSTATUS, DCDCEN, DCDCEN0, INTENSET/INTENCLR), and FICR 0x130/0x134 for the errata checks. USBD is reached only once VBUS is seen, so with no cable it is not a blocker. The ROM-table words 0xF0000FE0/0xF0000FE8 are read only when FICR 0x130 is erased, and stay unmapped.

Depends on OH-271, OH-272, OH-288, OH-310 and OH-311. Needs OH-64.

**Note 2026-12-03:** Milestones (tick only after the check passes): M1 tests/webui/test_nrf52840_vendor_blink.py asserts POWER's no-cable USB registers (USBREGSTATUS 0x438, DCDCEN 0x578, DCDCEN0 0x580, INTENSET/INTENCLR 0x304/0x308) and is red against origin/master. M2 webui/boards/nrf52840.py models them, cited to PS v1.7 section 5.3.7, and M1's tests are green. M3 the errata part-ID words are decided by an opus critic and the decision is tested. M4 follow-up tickets are filed for what OH-279 cannot reach inside its claim (Cortex-M4 exceptions, RTC1 timing) and OH-279's blocker list is updated. M5 python tools/checkall.py and bare pytest pass.

**Note 2026-12-03:** M1 ticked: tests/webui/test_nrf52840_vendor_blink.py written; against the unchanged module 4 of its 5 tests fail (USBREGSTATUS, DCDCEN/DCDCEN0, INTENSET/INTENCLR, FICR 0x130/0x134 each fault at their address). The fifth holds that 0xF0000FE0, 0xF0000FE8 and FICR TEMP.A0 0x10000404 still fault, and passes either way by design. Errata decision (opus critic): FICR 0x130 = 0x08 from the MDK's nrf52_erratas.h, 0x134 = 0x03 as a labelled judgement (revisions 1-3 answer every erratum SystemInit checks the same way; 0 alone differs); the ROM-table words stay unmapped. At 0x03 errata 66 runs, so the next fault on that path is FICR TEMP.A0.

**Note 2026-12-03:** M2 ticked: webui/boards/nrf52840.py maps POWER's USBREGSTATUS (constant 0), DCDCEN and DCDCEN0 (RW, reset 0), and the INTENSET/INTENCLR pair as one set/clear mask shared with CLOCK; the bit split (CLOCK 0,1,3,4,10,11; POWER 2,5-9) was checked against nrf52840_bitfields.h in Seeed's core at 667f05f. M3 ticked: FICR 0x130 = 0x08 and 0x134 = 0x03 are mapped and cited in install_nvm; the ROM-table words stay unmapped and test_what_the_errata_path_does_not_reach_still_faults_by_address holds that. The three nRF52840 test files pass (23 passed).

**Note 2026-12-03:** M4 ticked: filed OH-310 (NVIC, PendSV, SVCall) and OH-311 (a board counter that advances and pends an IRQ, for RTC1), each with --touches naming the core files its fix needs; the blocker list now names them, OH-288, and FICR TEMP for errata 66 as the next in-claim step.

**Note 2026-12-03:** M5 ticked: the three nRF52840 suites pass (23) on the branch rebuilt over origin/master 187ed08 with the core rebuilt. Bare pytest before the rebuild: 2915 passed, 708 skipped, 12 failed, none in a file this ticket changes: 10 in test_compose_board_3d and test_import_3d_model (gitignored vendor assets absent from a fresh worktree, and cadquery-ocp API drift: TDF_LabelSequence, TopoDS.Solid_s); test_discover_boards' non-ASCII filename case also fails on a clean origin/master worktree; test_board3d's drive-landed case passed on rerun (load flake). checkall's claim row failed only because it diffs against the stale local master; --base origin/master passes. The filings were renumbered OH-310 and OH-311 because OH-296 and OH-297 were taken on origin first. Simplify: one pass, the vendor-blink test reuses chip() from the peripherals test.

**Note 2026-12-03:** Landing came back: the first hand-off stopped before rebasing because OH-306 had been taken on origin by a KiCad silkscreen ticket (5ba9079) while this branch waited, the second time a filing's id was taken here. The branch was rebuilt on a fresh origin/master with the NVIC ticket filed as OH-310 and the counter ticket as OH-311, ids left with headroom past origin's highest, OH-306; every reference in this file now names them.

**Note 2026-12-03:** Unfinished, set open at P2: this session landed POWER's no-cable USB registers and FICR 0x130/0x134, and filed OH-310 (NVIC, PendSV, SVCall) and OH-311 (an advancing board counter for RTC1). The next step inside this ticket's claim is FICR TEMP from 0x10000404 and the TEMP registers for errata 66; the rest waits on OH-272, OH-288, OH-310 and OH-311.

**Note 2026-12-03:** Landing came back: OH-310, OH-311 and the eight OH-279 commits landed (2fce462, eb33004, 3412608), and the status commit setting this ticket open at P2 was refused three times as non-fast-forward or a lost ref lock while other sessions pushed; nothing in it was wrong, so it was handed back to land unchanged.
