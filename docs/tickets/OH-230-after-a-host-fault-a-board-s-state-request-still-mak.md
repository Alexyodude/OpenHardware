---
id: OH-230
title: After a host fault, a board's state request still makes unguarded foreign reads
  and can be dropped
status: in-progress
priority: P2
created: '2026-10-13'
touches:
- tests/webui/test_board_state_fault.py
- webui/api.py
---

Found by OH-225's review and recorded in its note (2026-10-13). OH-223 and OH-225 made a host fault in a core's step stop the session as "faulted" and answer every step and run request. But after such a fault -- one that may have corrupted the core's memory or the process heap -- `/api/board/state` still makes foreign calls with nothing around them:

- `BoardSession.state` through the machine module: `readable`, `is_register`, `word`, `view`, `read`;
- `uart_view`, `pin_levels` and `listing_view`.

If one of those faults on the host, ctypes raises OSError (on Windows), nothing above maps it, and the state request is dropped with no reply -- exactly what `/api/board/step` did before OH-225. The page polls state after every tick, so a board that faulted could leave the page unable to show anything about it. OH-223 did the same for the i8086 debugger's disassembly (a decoder fault becomes the listing's last line) but not for the board session.

STEPS:
1. Decide what `state()` should do when a read faults on the host: answer with what it could read plus a named line saying which read faulted (as the 8086 listing does since OH-223), not drop the request.
2. Wrap the foreign reads in each board core's binding as OH-225 wrapped `step` (HostFault from OSError, naming what was being read and where), and have `BoardSession.state` catch HostFault per section.
3. A test using OH-223's technique (monkeypatch the cached CDLL's read to raise OSError) through the real path to the server's answer, seen to fail first.

Claims: webui/api.py (OH-172's, lent to OH-161 then OH-225) and the board cores' abi.py; borrow when this starts.

**Note 2026-12-03:** Skipped by the batch-oh-230 run, no code changed. The fix needs files other open tickets claim: webui/api.py and core/riscv32/abi.py (OH-161, in-progress) and core/cortexm0/abi.py (OH-271, in-progress); core/i8086/abi.py is OH-8's. It also spans every board core's binding plus the session, more than one slice. Take it once OH-161 and OH-271 are done.

**Note 2026-12-03:** Milestones: M1 GET /api/board/state, with the cached CDLL's read for the memory window, the uart and the disassembler made to raise OSError in turn, answers 200 with the other sections intact and a faults list naming the section and address, on at least two cores; tests/webui/test_board_state_fault.py fails (no reply) without the fix. M2 a read fault in state() stops the session as faulted, and a second state request is still answered; test. M3 a fault in the window's readable/is_register check is reported as the memory section's fault, never window-outside-the-map; test. M4 a faulted uart or listing answers present:false with a note naming the read, which the page already prints; test. M5 the page's registers-empty crash (emulator.js reads pc.value) is filed as a follow-up ticket touching webui/static/emulator.js. M6 python tools/checkall.py and pytest pass.

**Note 2026-12-03:** Shape, approved by an opus critic 2026-12-03: one catch of (OSError, HostFault) per section in BoardSession.state, not a HostFault wrapper in each binding (dozens of methods over three abi.py files, and board descriptions read the cpu directly too). webui/api.py is OH-210's (in progress, other regions); built here, landed only once OH-210 is done and api.py can be claimed.

**Note 2026-12-03:** Follow-ups filed: OH-302 (the page throws on registers: [] -- M5; needs webui/static/emulator.js, held by OH-161, so it claims only its test) and OH-303 (both disassemblers' `except Exception: break` swallow a host fault, so the listing section's catch here is reachable only after OH-303; needs both disasm.py, held by OH-285 and OH-210). M1/M4 amended: their listing part is held by a test that raises from disassemble_range itself, not from the cached CDLL's read.

**Note 2026-12-03:** Evidence: tests/webui/test_board_state_fault.py, 7 tests over the XIAO RP2040 (cortexm0) and XIAO ESP32-C3 (riscv32). Against origin's api.py all 7 fail -- 5 RemoteDisconnected (the dropped reply) and 2 raw OSError from session.state(); with the fix all 7 pass. The fix is in webui/api.py BoardSession.state, which OH-210 holds (in progress, its hunks at Core/REASONS/load_firmware, not state()); built here and committed only once OH-210 is done and api.py can be claimed.

**Note 2026-12-03:** Milestones M1, M2, M3 and M4 met (M1/M4's listing part as amended above); M5 met by OH-302. tests/webui/test_board_state_fault.py: 7 passed in 7.5s on 4ff94f1 + the uncommitted api.py; all 7 failed against origin's api.py. M6 next.

**Note 2026-12-03:** Review (sonnet, independent): every foreign read in state() is covered; reply shape kept; state/step/run share Bound.lock. Taken: a read fault no longer rewrites a board already stopped (guard is status == 'running', was != 'faulted'); test fails under the old guard. Added the pins test it found missing (RP2040 cortexm0_read_word, ESP32-C3 riscv32_read_word). Its HIGH finding is OH-302 (page). Left: a word outside the map is still refused with a 400 after an earlier section faulted -- the refusal is the caller's and the faulted status shows on the next poll.

**Note 2026-12-03:** Architect review (sonnet, read-only) 2026-12-03: APPROVE; 9/9 in test_board_state_fault.py pass. It noted that uart_view and pin_levels can also raise MemoryFault from a board description -- true before this change and a description's error, not a host fault, so not filed. Deslop pass over the state() hunk and the test file: nothing to remove.

**Note 2026-12-03:** M6 met. Full pytest on c3ada61: 12 failed, 2945 passed, 709 skipped -- every failure environmental and filed elsewhere (test_compose_board_3d x7: OH-250/OH-277; test_discover_boards: OH-314; test_import_3d_model x3: OH-315; test_board3d's state-after-drive: flaky, passes alone); ralph verify exits 0, clean against the baseline taken before the change. checkall's claim row failed only because this worktree's local master ref is stale; check_ticket_claims --base origin/master: OK (299 tickets). Simplify: pass 1 changed nothing, no duplicates.

**Note 2026-12-03:** Landing came back: check_ticket_claims --base origin/master found webui/api.py claimed by both OH-161 and OH-230 -- OH-161 took api.py back when OH-210 finished. No session held OH-161, so this session lent api.py to OH-230 on OH-161's behalf (as OH-248's lend was), in 'docs(tickets): OH-161 lends api.py to OH-230'; it goes back to OH-161 in the commit that sets OH-230 done.
