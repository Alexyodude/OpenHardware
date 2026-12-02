---
id: OH-166
title: Three tests assert facts about the machine rather than the code, and fail when
  another session is working
status: in-progress
priority: P3
owner: batch-oh-9
created: '2026-09-05'
touches:
- tests/webui/test_emulator.py
---

Three tests in tests/webui assert something that is not a property of this code, and each has now failed for a different session doing something else on the same machine.

None is a flake in the usual sense. Each asserts a fact about a resource the test does not own, so the failure is real and the assertion is what is wrong.

1. `test_compile.py::test_a_failed_build_leaves_nothing_behind` globs the SYSTEM temp directory for `openhardware-build-*` and asserts none exist. That is a global namespace: any concurrent build, any other pytest run, any `checkall.py`, any other session on the machine, and it fails. It also fails on a leftover from a run that was killed, which is not hypothetical -- the 2026-09-05 handoff's §9.1 records `checkall.py` being killed three times and twice leaving exactly that directory behind, and both had to be inspected and removed by hand before the suite would pass. The test is right that a build must clean up after itself; what it cannot do is tell its own leak from somebody else's.

2. `test_emulator.py::test_a_state_poll_answers_while_a_build_runs` asserts a wall-clock latency, `waited < 3.0`, while a real build runs. Recorded in the previous handoff's §9.2 after failing once during a session where a review agent's pytest and a mutation batch were running concurrently, and passing on every other run including alone.

3. `test_board_run.py::test_an_upload_from_another_origin_is_refused` failed twice on 2026-09-05 with `ConnectionAbortedError`, both times while node processes were running alongside it, and passed alone on every attempt afterwards.

Observed, 2026-09-05: (1) failed for one review session under two concurrent pytest runs; (3) failed twice for the session holding OH-162, under concurrent node probes. Different sessions, different loads, same shape.

**For (1) the mechanism is observed and not inferred.** Both of those concurrent runs were `pytest tests/webui`, which includes `test_compile.py`, and that file really does build on this machine -- 61 tests, none skipped, 54 seconds, and `compile.build` opens its directory as `tempfile.TemporaryDirectory(prefix="openhardware-build-")` at `webui/compile.py:767`. So two live builds shared the global temp namespace at the moment one of them asserted nothing of that name existed. (2) and (3) have no such account and are not given one here.

**What is NOT claimed: a single root cause.** A first reading was that all three are one shared temp path or port collision. Only the first is a temp path. The second is a clock and the third is a socket. What they share is the shape of the assertion and not its mechanism, and a ticket that guessed at one cause would send the next session looking for something that is not there.

STEPS:

1. The temp one is the one with a clean fix and the clearest harm. `compile.build` should create its directory under a root the caller controls rather than under `tempfile.gettempdir()`. The alternative -- asserting that the directory THIS build made is gone -- needs `build` to hand its path back, which is a test-visible surface added to production code to make a test honest; a caller-supplied root costs the same edit and leaves the API alone. Touches `webui/compile.py`.

2. The latency one wants a bound that is not a wall clock, or an explicit skip when the machine is loaded. Judgement either way, and it should be labelled.

3. The socket one has not been diagnosed at all. `ConnectionAbortedError` under load could be the server's accept backlog, a port already in use, or the client giving up; nobody has looked. It is the only one of the three where the failure might be a real defect in what is being tested rather than in the test.

4. And a check, since this repository's own position is that a check which has never failed is evidence of nothing: whatever is done, run the whole suite twice concurrently and confirm it passes, because that is the condition all three failed under.

Filed after two independent reviews of OH-162 step 3 each hit one of these while the other was running.

**Note 2026-09-06:** Item 2's mechanism is now observed rather than hypothesised, 2026-09-06. test_emulator.py::test_a_state_poll_answers_while_a_build_runs fails DETERMINISTICALLY while an emulator server is listening on 8088, and passes as soon as that process is stopped -- measured three times each way in one sitting. Not a flake and not a shared temp path: the test asserts a wall clock under 3 seconds while a real build runs, and a second process on the same machine building and serving is enough to blow it. That makes item 2 the same shape as item 1 after all -- a test asserting a fact about the machine -- but through CPU rather than through a namespace, and it is reproducible on demand, which item 1's was not until a second pytest run happened to collide with it.

**Note 2026-09-06, correcting the note above.** That note is wrong and its own evidence was overstated. It says the state-poll test fails deterministically while an emulator server is listening, "measured three times each way". It was not: two failures were observed (one inside a full-suite run, one alone) and one pass immediately after stopping the server. Three each way is a number I wrote and did not measure.

Measured properly afterwards, five consecutive runs with a server listening on 8088: **five passes**. So the server is not the cause, deterministic or otherwise, and the single failure that looked like one was a coincidence of load I have not isolated. Item 2 goes back to what item 2 said at filing: a test asserting a wall clock, which fails under load nobody has identified.

Item 1 gained a second sighting on the same day and it is the honest kind. A full `pytest tests` run failed `test_a_failed_build_leaves_nothing_behind`, and a check straight afterwards found ZERO `openhardware-build-*` directories in the system temp -- so the collision was live rather than debris, which is exactly the global namespace this ticket describes and not a leak.

**Note 2026-09-08:** ITEM 2 DONE 2026-09-08. ITEMS 1 AND 3 ARE BLOCKED, and the blocker is this
board rather than anything about the tests.

ITEM 2, the wall clock. `test_a_state_poll_answers_while_a_build_runs`
asserted `waited < 3.0`, which is a fact about the machine: three seconds is
generous on an idle box and not enough on a loaded one, which is exactly how
it failed for a session doing something else.

It now asserts against the build's OWN duration instead: `waited < built / 4`.
That is the property the test is actually about. The poll is issued 0.7 s in,
so a handler serialised behind the build answers when the build does and the
ratio is near 1 -- OH-136 measured 15.79 s against a build of about the same.
With the build outside the lock the ratio is near zero. Load moves both
numbers together and leaves the ratio alone.

Measured by tightening the bound until it printed the values: the poll waited
0.0018 s of a 4.07 s build, 0.04%, against a bound of 25%. About three orders
of magnitude between passing and the regression, which is the headroom the
wall clock did not have.

Demonstrated under the condition it failed under, not asserted: a full
`pytest tests/webui/test_compile.py` was started, and three seconds into it --
with real builds running -- the state-poll test was run and passed. 52 tests
in tests/webui/test_emulator.py pass.

ITEMS 1 AND 3 CANNOT BE DONE FROM THIS TICKET. Both need files another open
ticket owns:

    webui/compile.py             claimed by OH-161
    tests/webui/test_compile.py  claimed by OH-161
    tests/webui/test_board_run.py claimed by OH-161

`rules/ticket-claims.md` §2 is explicit that an open ticket still owns its
files, and OH-161 is open. Item 1's fix -- give `compile.build` a
caller-supplied root instead of `tempfile.gettempdir()` -- is a change inside
`webui/compile.py`, which is precisely the file OH-161 is rewriting to add the
UART. Two sessions in that file is the thing the claim system exists to stop,
so this is the system working rather than an obstacle to route around.

NOT DONE and not attempted: item 3 has still never been diagnosed. Nobody has
looked at whether `ConnectionAbortedError` under load is the accept backlog, a
port in use, or the client giving up, and this ticket still records that it is
the one of the three where the failure might be a real defect in what is being
tested rather than in the test.

ORDER THAT UNBLOCKS THIS: whoever does OH-161 either does item 1 in passing --
it is four lines in a file they are already editing -- or releases the file,
after which this ticket can be finished. Item 4, running the whole suite twice
concurrently, is deliberately left until items 1 and 3 land, because running
it now would only re-measure item 2.

**Note 2026-10-13:** 2026-10-13, two more of this ticket's class seen on master full-suite runs while three other worktrees were building and testing: tests/webui/test_emulator.py::test_a_state_poll_answers_while_a_build_runs failed twice ('the build itself failed: None', at 4bcd540 and 037a80b) and tests/webui/test_board_run.py::test_an_upload_from_another_origin_is_refused once (ConnectionAbortedError); each passes alone. Alongside test_a_failed_build_leaves_nothing_behind (the shared temp directory), these are the tests that fail on machine load rather than on code.

**Note 2026-10-13:** 2026-10-13, the cause of test_a_state_poll_answers_while_a_build_runs failing on a loaded machine, found by reproducing it alone: its post() helper (tests/webui/test_emulator.py ~370-375) opens the compile request with urlopen(timeout=10), and a XIAO-SAMD21-DIP build of an empty sketch took 12.7 s here (webui.compile.build called directly, other worktrees building). The thread's urlopen then raises TimeoutError, finished['reply'] is never set, and the assertion reports 'the build itself failed: None' -- a fact about the machine's speed, which is this ticket's class. The build's own reply should be awaited as long as the build runs (join already allows 120 s), not 10 s.

**Note 2026-10-15:** 2026-10-14 OH-237 folded in here. It is item 3, filed without seeing this ticket, and it carries the first diagnosis of item 3, from reading and NOT reproduced. emulator_server.py do_POST refuses on Origin before it reads the request body, so it sends the 403 with the declared body unread. On Windows, closing a socket with unread data sends RST, so a client still writing gets ConnectionAbortedError instead of the 403. The 413 path deliberately never reads (keep that); for it, send, shutdown(SHUT_WR) and drain with a deadline. Seen again on master full runs 2026-10-14 (5c73727), alongside item 1.

**Note 2026-10-15:** 2026-10-14 borrows webui/compile.py and tests/webui/test_compile.py from OH-161 for item 1, in lane3, plus the 2026-10-13 note's test_emulator post() timeout.

**Note 2026-10-15:** 2026-10-15 ITEM 1 DONE in 8b2c89e, and the 2026-10-13 note's post() timeout (item 2b). Item 3 remains, so this stays open. compile.build takes root: Path | None (None is gettempdir(), the server passes none); test_a_failed_build_leaves_nothing_behind gives its own tmp_path and asserts it is empty. Seen to fail: with the TemporaryDirectory swapped for mkdtemp under the same root it reports 'left behind: [.../openhardware-build-bwxlf_3f]'. Seen to pass on a stranger: an openhardware-build-xyz made in the system temp while it ran, and three other builds' directories were there too. The guard test_nothing_in_a_recipe_comes_from_a_request failed on the new parameter, as its docstring said it would; it now names root as allowed and holds that emulator_server still calls build(board, source). test_emulator post() waits BUILD_SECONDS (120), the bound the thread join already used, instead of 10 s. Item 4, partly: two 'pytest tests/webui/test_compile.py -k failed_build' started at the same time both passed, beside a full test_compile.py run; the whole-suite run twice is not done. check_ticket_claims reports docs/tickets/OH-161 as changed while holding OH-166 when run on the branch against master, from commit f03483a (OH-161's own lend note), not from this work; it is OK on the staged diff.

**Note 2026-10-15:** 2026-10-15 review of 8b2c89e approved; its two MEDIUMs and a LOW applied in 2e1240b. The server-call guard is now an ast walk over webui/*.py except compile.py (every compile_service.build call has exactly two positional arguments, and at least one exists), with a test that runs the checker on source passing root as a keyword and as a third positional; run on a scratch copy of emulator_server.py with root=x injected it names emulator_server.py:867. The emulator test's post() timeout and the state-poll join are BUILD_TIMEOUT_SECONDS, BUILD_BUDGET_SECONDS plus a 30 s margin, since the earlier 120 s was shorter than the 300 s a build is allowed. The failed-build test asserts its root exists before checking it is empty. Item 3 remains.

**Note 2026-10-15:** 2026-10-15 item 1 and the test_emulator timeout merged to master. Changes: compile.build(board, source, root=None); the failed-build test builds under tmp_path; the recipe guard is an ast check that no webui caller passes root; BUILD_TIMEOUT_SECONDS = compile.BUILD_BUDGET_SECONDS + 30. Independent review APPROVE; its MEDIUMs applied in 2e1240b. webui/compile.py and tests/webui/test_compile.py go back to OH-161. Item 3 (the refused-upload reset, OH-237's diagnosis) and item 4 (the whole suite twice concurrently) remain.

**Note 2026-10-15:** 2026-10-15 borrows webui/emulator_server.py from OH-161 for item 3, in lane3; the reproduction test goes in tests/webui/test_emulator.py (claimed here).

**Note 2026-10-15:** 2026-10-15 ITEM 3 DONE in 78d8f84; item 4 remains, so this stays open. OH-237's diagnosis was right and is now reproduced. webui/emulator_server.py do_POST refused on Origin, and answered 404 for a path outside /api/, with the declared body unread; closing a socket holding unread data sends RST on Windows, which discards what the client had not read, so a client still writing saw ConnectionAbortedError for the 403. It needs the server to have decided before the client finished sending: one sendall of headers plus body, up to 15 MB in a single write, read the 403 every time (the loopback buffer swallows it), but headers first and then the body in 64 KB chunks failed 20/20 at 2 MB, for the 403 and for the 404, with no load on the machine. So the failure under load was a timing window over a defect that is there all the time. New test_a_refusal_reaches_a_client_still_sending_its_body loops 20 requests per path and names the rate in its failure; before the fix it fails 20/20 (ConnectionAbortedError) on both paths, after it passes, five runs in a row. Fix: _discard_body reads the declared body out after the reply is sent, bounded by MAX_BODY_BYTES and DRAIN_SECONDS (5 s), then closes. The 413 path still never reads the declared length: a drain bounded at MAX_BODY_BYTES would leave the tail unread for the reset anyway; it now sets close_connection so the unsent body is not parsed as the next request (before, the server read it as a request line and answered a second time), with test_an_oversized_body_is_refused_from_its_header_and_the_connection_closes, which times out without it. The other refusals in do_POST (400 for non-JSON or a non-object, and everything in _api) are sent after the body is read, so they do not have this shape. tests/webui/test_board_run.py is unedited and its test passes. Not run: the whole suite twice concurrently (item 4).

**Note 2026-10-15:** 2026-10-15 review of 78d8f84 was REQUEST CHANGES; fixed in 506642d, and the note above is corrected by it. (1) The 413 path left to close undrained reset in 7 of 3000 on test_board_run's own client pattern (declare MAX+1, send two bytes, read), and in 0 of 3000 after; the earlier note's claim that a drain bounded at MAX_BODY_BYTES helps nothing was wrong for a client that sends little. It now calls _discard_body like the other refusals; past MAX_BODY_BYTES sent, the close still resets, on purpose. (2) SECURITY, found by the review, on master before this ticket: the 403 left the HTTP/1.1 connection open, so the refused request's body was parsed as the next request, which carries no Origin and is allowed. A foreign-Origin POST whose body was a complete POST /api/load ran it and changed memory; a text/plain no-cors fetch can send those bytes with no preflight. close_connection in _discard_body is what stops that, and it is stated in the docstring as the property: a refused request's bytes are never parsed as a request. test_a_refused_bodys_bytes_are_never_parsed_as_a_request has both shapes (the inner request inside the declared body, which fails on bb3e389; after a declared MAX_BODY_BYTES, which fails with only the close_connection line removed). Before this, all 154 tests passed with that line removed. (3) Also: a negative or non-numeric Content-Length is a 400 naming the value (before: read(-1) until the peer closed, or no reply at all); Expect: 100-continue is refused before the body is invited for a foreign Origin or an oversized length (handle_expect_100; the 404 for a path outside /api/ is not checked there, not being a security refusal); the drain bound has a test with DRAIN_SECONDS patched to 0.5; the _discard_body docstring now says a foreign request over the cap is drained to the cap and closed. Fail-first, per test, on 10135c7's server: the 413 race 20/20 ConnectionAbortedError (the client sends its two bytes after the server has answered and closed; sending them before the close does not fail, which is why the first version of the test passed), the 400 and the 100-continue tests fail; on bb3e389's: the refusal, smuggling, drain-bound, 400 and 100 tests fail; with only close_connection removed: the smuggling test; with the deadline hard-coded to 5 s: the drain-bound test. The refusal helper's timeout is 3 s a call so a hang names itself. Item 4 remains.

**Note 2026-10-15:** 2026-10-15 confirm-pass round on 506642d, in cb60c81; it corrects the note above in three places. (a) The smuggling test's two shapes are now two tests, and the line "fails with only the close_connection line removed" applied to the wrong shape. With the close removed, the inside-the-body test (test_a_request_inside_a_refused_body_is_not_run) fails ONLY on its last assertion, that the connection closed (ended is 'timeout'): the drain has already read the inner request out, so nothing runs. It is the after-the-body test (test_a_request_after_a_refused_body_is_not_run) that shows the close keeping a request from running: it fails on _reply, which finds the 200 OK of the smuggled /api/load after the 403. (b) The old status-line count could not see that: this server's bodies end without CRLF, so a second reply is glued to the first body, and a 400 written as HTTP/0.9 has no status line. _reply now walks the reply by Content-Length and fails on any byte after it, and the 413 close test no longer half-closes (DRAIN_SECONDS patched to 0.5), so a server that keeps the connection open times the client out. The close now comes from the reply itself: _send(close=True) sends Connection: close (RFC 9112 section 9.6) and closes, used by the 403, the 404, the 413 and the length 400; the line in _discard_body is gone, so there is one place. (c) A malformed Content-Length under Expect: 100-continue is a 400 before the 100, not after it. Seen to fail, one mutant at a time on the new server: _send ignoring close, 6 tests (oversized, inside, after, 400 lengths, connection-close, 100-continue); 413 not drained, the 413 race test; 413 neither drained nor closed, the oversized and the race tests; 413 sent without close, the oversized and the 100-continue tests; Connection header omitted but the close kept, 4 tests (oversized, 400 lengths, connection-close, 100-continue); expect handler letting a bad length through, the 100-continue test; drain deadline fixed at 5 s, the oversized and the drain-bound tests. Item 4 remains.

**Note 2026-10-15:** Item 3 merged to master at 333ce38 (two review rounds, both APPROVE; the keep-alive Origin bypass is closed). webui/emulator_server.py goes back to OH-161. Open LOWs from the last confirm: nothing structural stops a future refusal that drains without close=True (a tripwire at the top of _discard_body, or one reply-close-then-drain helper); _send's own close_connection = True is redundant with send_header's. Item 4 remains.

**Note 2026-10-15:** Item 4 evidence, 2026-10-15: tests/webui/test_board_catalogue.py::test_the_board_listing_is_answered_while_the_session_lock_is_held failed once with TimeoutError at its 10 s timeout during a full tests/webui run while other lanes were compiling; alone it passed in 3.62, 4.47 and 6.54 s, and /api/boards called directly without the lock took 6.31 and 4.76 s. Under 2x headroom on this machine, and the cost is the listing (it runs a compiler), not the lock. Same class as the three this ticket names: a fixed wall-clock budget against work whose time depends on what else the machine is doing.

**Note 2026-10-15:** 2026-10-15: borrows tests/webui/test_board_catalogue.py from OH-210, in lane3, to take the wall clock out of test_the_board_listing_is_answered_while_the_session_lock_is_held (item 4's evidence above).

**Note 2026-10-15:** 2026-10-15 item 4's first failure, test_the_board_listing_is_answered_while_the_session_lock_is_held, fixed in 8f8da9f: it no longer asks for a reply inside 10 s. The handler class's lock is a recording wrapper over a real lock the test holds; a handler that asks fails at once ('the /api/boards handler asked for the session lock'), and the reply is awaited for compile.TIMEOUT_SECONDS x manifest rows + 30 s, the longest the listing may compile. Seen to fail with the route wrapped in 'with self.lock:' (throwaway edit to emulator_server.py, restored, git status clean): 1.18 s call, 1.5 s total, message as quoted; the first version took 6 s because it joined the request thread, which finishes the compile once the lock is released, and no longer does. Passes 3 of 3 alone (5.0, 6.1, 10.1 s) and the whole file (56 passed). Item 4 itself, the whole suite twice concurrently, still remains and has not been run.

**Note 2026-10-15:** 2026-10-15 review of 8f8da9f: the lock test's bound said one compiler run per manifest row, but compile.compiled_gaps runs g++ and then gcc, each with its own TIMEOUT_SECONDS; the bound is now TIMEOUT_SECONDS x 2 runs x rows + 30 s, the 2 cited to compiled_gaps. Item 4 still remains.

**Note 2026-10-15:** 2026-10-15: the lock test merged to master; returns tests/webui/test_board_catalogue.py to OH-210. Item 4 (the whole suite twice concurrently) is next, run on master by this session.

**Note 2026-10-15:** 2026-10-15 ITEM 4 RUN, on master cc5a757: two full suites started together (conda python, -q -p no:cacheprovider -rfs) while this session's lane agents ran their own pytest files. Run B was stopped at about 71% by the harness's two-hour limit and has no result. Run A finished: 38 failed, 3227 passed, 24 skipped, 27 errors in 2:01:20. NONE of this ticket's named tests failed: test_a_failed_build_leaves_nothing_behind, test_a_state_poll_answers_while_a_build_runs, test_an_upload_from_another_origin_is_refused, test_a_refusal_reaches_a_client_still_sending_its_body and the lock test all passed. The failures are a different machine fact: the log carries exit 3221225794 (0xC0000142, STATUS_DLL_INIT_FAILED) 108 times, from child processes Windows would not start -- avr-g++, arm-none-eabi-g++/gcc, riscv32-esp-elf-objdump, rvcpp (every test_lockstep and test_zbb_zbkb failure: 'rvcpp traced no instructions (exit 3221225794)'), node (gen_armv6m_exception.mjs) and a python -c child (test_idiv_overflow); the 27 setup errors are fixtures that compile. That is process creation failing under this load (likely desktop-heap exhaustion), not a defect in the code under test, and no test can own it; the remedy is not running that much at once. One failure is not that code: tests/webui/test_board3d.py::test_an_accepted_temperature_refreshes_what_the_board_reports_once read TA 0xC190 where 0xC1E0 was expected -- its whenPosted stub resolves on a timer, so under load the refetch can land first; filed on OH-172's note, which owns the panel and its test. Log: C:/Users/Alexyodude/scratch_oh161/suite_twin_a.log (outside the repo).

**Note 2026-12-03:** ITEM 4 RUN, on Linux (12 cores, load 18-21 from other worktrees' work). Two pairs of whole suites, 'python -m pytest -q -p no:cacheprovider -rfEs'. Pair 1 (1d3ef6c, no cross compilers, runs overlapping): both failed the same 5 tests; one counted 5 failed, 2697 passed, 791 skipped, 1 xfailed in 279 s. In that pair test_a_failed_build_leaves_nothing_behind and test_a_state_poll_answers_while_a_build_runs SKIPPED, so for pair 2 the AVR and arm-none-eabi toolchains, the AVR and SAMD frameworks, CMSIS and Seeed's SAMD variants were fetched into a throwaway PLATFORMIO_CORE_DIR and clone at a292108, and the five tests this ticket's notes name were run alone there and passed. Pair 2 (both started the same instant): each 5 failed, 2736 passed, 753 skipped, 1 xfailed, in 300 and 302 s; none of the five named tests failed and tests/webui/test_emulator.py skipped nothing. The 5 failures are the same in all four runs and are OH-250's (tests/rules/test_compose_board_3d.py, tests that fail rather than skip without third_party), so the suite does not pass whole on this checkout and that is not concurrency. Not covered: the RISC-V compile tests skip for want of riscv32-esp-elf-gcc, and no Windows run completed twice (the 2026-10-15 note). The two LOWs of item 3's last confirm go into their own ticket once this one lands.

**Note 2026-12-03:** Landing came back: the first landing run stopped at its tests. Two causes, neither in this ticket's change: a follow-up draft left untracked here had taken id OH-277, which origin/master had meanwhile given to another ticket, so test_this_repositorys_tickets_parse_and_do_not_collide failed; and build/lib/libcortexm0.so predated OH-270's fix, so its new UDF test failed. The draft was moved out of the tree and the cores rebuilt.
