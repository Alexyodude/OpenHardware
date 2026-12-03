---
id: OH-9
title: 'PICSimLab adapter: bsim_i8086 and board_x86'
status: in-progress
priority: P2
owner: session/adapter
created: '2026-08-23'
touches:
- core/picsimlab/**
- patches/0002-*.patch
- .github/workflows/x86-board-probe.yml
- tests/rules/test_patch_0002.py
- docs/features/i8086.md
- patches/README.md
- tools/x86_board_probe.py
- patches/0001-board-arch-x86.patch
---

Slices 2a and 2f. BLOCKED: needs a working PICSimLab build, and known-issues 4a.6 records that the NOGUI build cannot link (LTO ICE, GCC 11.4).

**Note 2026-08-24:** 2026-08-24, verified locally while scoping ESP support.

The ESP route runs through this ticket. PICSimLab ships an ESP32-C3-DevKitC-02 backed by an in-process QEMU fork (lcgamboa/qemu, branch picsimlab-esp32) built as shared libraries -- libqemu-riscv32 and libqemu-xtensa -- with a callback ABI for pins, UART, I2C, SPI and RMT. A XIAO ESP32-C3 is the same die on a different breakout, so on a WORKING PICSimLab it is board artwork plus an eleven-pin table.

Three things stand between here and that, and only the last is small:

1. No PICSimLab binary exists on this machine, and ../picsimlab-reference is source only. It carries share/ with 23 boards, which is all install_root() needs, but nothing executable.
2. The QEMU shared libraries are NOT in that tree -- src/sim_backend/bsim_qemu.cc is the consumer, and the libs it dlopens come from a separate fork that must also be built. Same for the ESP ROM images (esp32c3-rom.bin) it loads, which are a redistribution question of their own.
3. Only then is the XIAO board definition days of work.

Also: 4a.6 records that the NOGUI build fails to link but 'the WX GUI build is unaffected and works'. So the blocker is narrower than this ticket implies -- it is the NOGUI build specifically. Worth re-testing the GUI build, and worth checking whether upstream publishes prebuilt releases at all, since install_root() accepts a binary install and that would sidestep the compiler problem entirely.

**Note 2026-08-24:** 2026-08-24, correction. This ticket is NARROWER-BLOCKED than recorded, on two counts.

1. known-issues 4a.6 asserted that GCC 11.4 on Ubuntu 22.04 cannot link the NOGUI build. Upstream's own CI disproves it: .github/workflows/linux-release.yml runs a [ubuntu-22.04, ubuntu-24.04] matrix, gates the appimage step to 22.04, and that step performs the NOGUI link on every master push. The published AppImage was built from 62e8b5b -- the commit this reference clone is on. The local ICE is environmental, not inherent. 4a.6 now says so.

2. Nothing in this ticket needs NOGUI. The adapter work (bsim_i8086, board_x86) compiles into PICSimLab either way, and 4a.6 records that the WX GUI build works on this machine. So development can proceed against the GUI build now; NOGUI is a packaging concern for spec section 8.4 only.

And for the ESP route specifically: the prebuilt NOGUI AppImage bundles lib/qemu -- libqemu-riscv32, libqemu-xtensa and the ESP ROM images -- because build_appimage.sh copies it into the AppDir. That is exactly the stack the ESP path needs, with no build at all. Verified: the asset is 16,435,704 bytes and returns HTTP 200.

**Note 2026-11-22:** 2026-11-22: the prebuilt PICSimLab AppImage exists (see the 2026-08-24 correction above), so the blocker is gone. Open.

**Note 2026-12-03:** Skipped by the batch-oh-9 small-ticket run and raised to P2: this is not a small ticket. It is ledger slices 2a and 2f of docs/features/i8086.md (i8086.int.bsim-skeleton, board-skeleton, registration are all planned): a new bsim_i8086 backend and board_x86 board compiled into PICSimLab, carried as patches/0002, with an oracle that needs a built, running PICSimLab. This worktree's machine has no ../picsimlab-reference, no ../picsimlab and no picsimlab on PATH, so nothing of it could be verified here. Nothing was edited.

**Note 2026-12-03:** Milestones (tools/tickets.py has no milestone command, so they are listed here and ticked by later notes): M1 patches/0002 (bsim_i8086, board_x86, share/boards entry) applies on top of 0001 to a clean PICSimLab checkout, held by a pytest test that skips without source; M2 the patched bsim_i8086.cc and board_x86.cc compile against the patched headers and cboard_x86 is not abstract (static_assert), held by a g++ -fsyntax-only pytest test that skips without a compiler or picsim headers; M3 a CI run of a patched NOGUI PICSimLab lists the board in rcontrol blist and, started as picsimlab_NOGUI <board> <proc>, names it in info -- run URL recorded here; M4 in that run libi8086 executes a loaded Intel HEX image: after sim start, dumpr shows the bytes the program stored and dumpf shows the image, sim stop and reset answer Ok -- run URL recorded; M5 python tools/checkall.py passes and the 2a/2f cells of docs/features/i8086.md name their fixtures.

**Note 2026-12-03:** M1 ticked: patches/0002 adds six new files only (bsim_i8086.{h,cc}, board_x86.{h,cc}, share/boards/x86/board.{map,svg}; the share dir is x86/ because board::GetMapFile() is GetName()+'/board.map'). tests/rules/test_patch_0002.py applies 0001 then 0002 to a git-archive copy of the reference and asserts the reference's git status is unchanged; skips via the upstream fixture without source. M2 ticked: the same file runs g++ -std=c++17 -fsyntax-only on both .cc files and a probe that static_asserts cboard_x86 is concrete and built on bsim_i8086 (-D_WIN_ on mingw, upstream's Makefile.cross define, since mingw has no dlfcn.h); test_probe_fails_when_an_override_is_missing removes MGetArchitecture and requires the compile to fail with 'abstract'/'pure virtual'. 7 passed in 44.8s with PICSIMLAB_ROOT and PICSIM_INCLUDE set; skips name g++ or PICSIM_INCLUDE otherwise. The Linux dlopen branch has not been compiled yet; the workflow's NOGUI build is its first. CI oracle: tools/x86_board_probe.py + .github/workflows/x86-board-probe.yml (push to master on patches/**, core/i8086/**; workflow_dispatch). Design deviation found by the probe author: -fno-lto via EFLAGS cannot work (Makefile.Common appends EFLAGS before Makefile.NOGUI's own -flto=auto), so the workflow retries with a CXX wrapper only on an LTO ICE.

**Note 2026-12-03:** Review (architect, opus) of 04bf386, acted on: (1) a race. sim stop only stops new timer ticks, so a queued tick still ran Run_CPU, and rcontrol's reset called i8086_reset on the rcontrol thread while the simulation thread could be inside i8086_step. Now Run_CPU returns while !GetSimulationRun(), and MReset only sets an atomic reset_pending that MStep performs on the simulation thread. The probe's step 5 (stop, reset, hold 2 s, counter unchanged) is the run-time check. (2) the loader now also refuses a library whose i8086_regs_size differs from sizeof(i8086_regs_t). Not acted on: (3) a pull_request trigger for the workflow, because this repo lands by pushing to master and has no PRs, so push plus workflow_dispatch covers every path a change takes; (4) aligning the Windows DLL path with Linux, because <exe dir>/lib/i8086/i8086.dll mirrors upstream bsim_qemu's own <exe dir>/lib/qemu/ (bsim_qemu.cc:286). Patch tests 7 passed with the fix; check_deltas, check_licenses, check_banned_symbols and check_layering (on a patched copy) OK.

**Note 2026-12-03:** M3/M4 were blocked by 0001, not 0002: CI run https://github.com/Alexyodude/OpenHardware/actions/runs/46985177921 failed at 'Apply our patches' because upstream (cbc638a) added ARCH_ESP32 to the one enum line 0001 rewrote, and rules.yml's 'patches still apply' has failed on master since for the same reason. 0001 was unclaimed and is the arch-enum cell of this ledger, so OH-9 now claims it. Re-cut: ARCH_X86 is its own enum, ARCH_UNKNOWN + 1, placed after output_t, outside the context lines of upstream's enum, so it applies to both 62e8b5b and cbc638a and renumbers nothing upstream has. The old 0001 fails git apply --check on cbc638a; the new one passes tests/rules/test_patch_0002.py, test_check_deltas and test_check_licenses (39 passed) with PICSIMLAB_ROOT at the reference and again at a cbc638a clone, and check_board_contract (44 pure virtuals) and check_layering (on the patched cbc638a tree) are OK.

**Note 2026-12-03:** CI run 46991338271 got past every build (patches applied to upstream HEAD, NOGUI compiled with 0002's dlopen branch, core built) and died at the first launch: 'cannot create directories: Permission denied [/home//.picsimlab]'. lxrad_nogui's lxGetUserDataDir (lib/lxutils.cc:779) is "/home/" + getlogin() + "/.picsimlab", and a runner job has no login session, so getlogin() is empty. The workflow now makes /home/.picsimlab owned by the runner before the first launch and looks for the ini there too. Full local pytest: 11 failed, all in test_compose_board_3d, test_import_3d_model and test_discover_boards, none touching OH-9's paths (OH-250/OH-277 territory).

**Note 2026-12-03:** Run 46999487139: the probe's info got EOF after blist. Root cause is upstream rcontrol_loop (src/lib/rcontrol.cc): one function-scoped ret is shared across its 4 client slots, so the --wait-port check's EOF in slot 0 closed the probe's connection in slot 1 right after it answered. The probe now waits by retrying its own refused connect (Probe.connect, --timeout) and never opens a second connection; --wait-port is gone from the probe and the workflow. Tests: test_probe_retries_a_refused_connect_and_opens_one_connection, test_probe_does_not_reconnect_after_an_accepted_connection_drops.

**Note 2026-12-03:** M3 ticked: CI run https://github.com/Alexyodude/OpenHardware/actions/runs/47012285884 (b199a47) built patched NOGUI PICSimLab; blist lists x86 and info answers Board: x86, Processor: 8086 for picsimlab_NOGUI x86 8086 demo.hex. M4 ticked in the same run: dumpf FFF0 5 = EA 00 01 00 00 (the image's reset jump), dumpr 500 5 = A5 5A C3 3C 01 after startup (libi8086 executed it), reset re-ran it (0504 = 02, RAM kept), sim stop held 0504 across a reset, sim start resumed (03), exit Ok. Ledger: arch-enum, bsim-skeleton, board-skeleton done with tests/rules/test_patch_0002.py; registration, memory-dump, step-run-reset done with tools/x86_board_probe.py (both superseded in the two notes below). loader and register-inspect stay planned (register-inspect has no rcontrol oracle: OH-348). Follow-ups filed: OH-345 (upstream rcontrol shared ret), OH-346 (upstream getlogin config dir), OH-347 (nogui-probe's git archive drops the patches).

**Note 2026-12-03:** Review fixes: test_probe_does_not_retry_a_connect_closed_before_the_banner pins that an accepted connect closed before the banner is not retried (a close-then-retry-everything mutant of Probe.connect fails only this test). bsim-skeleton and board-skeleton now name tools/x86_board_probe.py: their oracle is 'the board loads and runs', which run 47012285884 proved, while test_patch_0002.py's compile test skips in CI without PICSIM_INCLUDE.

**Note 2026-12-03:** Second review: arch-enum also names tools/x86_board_probe.py (the CI build is what compiles ARCH_X86 into 0002's MGetArchitecture; the compile tests skip in CI). step-run-reset is in-progress, not done: rcontrol has no step command, so the probe proves run and reset only; the step oracle gap is added to OH-348.

**Note 2026-12-03:** M5 met. python tools/checkall.py's only failures are baseline ones owned by other open tickets, none in a file this branch changes (it changes docs and tests/rules/test_patch_0002.py). The claim check against the stale local master flagged core/i8086/abi.py (OH-8), which this branch does not touch; against origin/master it passes. Pytest, run per suite in parallel: i8086, avr, cortexm0 (294 passed), riscv32 (385), rv32 (28) pass. cortexm0, riscv32 and rv32 first failed on build/lib DLLs left stale by the rebase, and passed after python tools/build_core.py. tests/rules: 11 failed, 939 passed. Their owners: OH-250 (the curved-wire, circle and curved-outline pin-one tests, the USB-C obround, every_composed_board_draws_its_routing), OH-277 (a_usb_socket_faces_off_the_board), OH-315 (three test_import_3d_model tests and a_boards_thickness_is_its_top_face; cadquery-ocp 8), OH-314 (test_discover_boards non-ASCII path). tests/webui: 1 failed, 1065 passed. The failure is test_board3d::test_the_state_is_asked_for_only_after_the_drive_has_landed, which passed alone (1 passed in 0.86s) and is OH-313's item 7, a timing flake under load. The 2a/2f cells name tools/x86_board_probe.py, proved by CI run 47012285884; register-inspect and the step oracle are OH-348.
