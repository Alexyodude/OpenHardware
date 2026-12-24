---
id: OH-393
title: The composer's font fetch ends in a traceback when the author's wiki connects
  and goes silent
status: in-progress
priority: P2
owner: oh-393-worktree
created: '2026-12-24'
---

Found under OH-390. `main()` in `tools/compose_board_3d.py` fetches the
newstroke font before composing and catches `urllib.error.URLError`, so that a
wiki that does not answer leaves each KiCad board with text SKIPPED and the
rest compose. `urlopen` wraps only a failure to connect or to send in
`URLError`, and a TLS handshake that never finishes is one of those. A server
that finishes the handshake and then sends nothing, or stops partway through the
file, raises a bare `TimeoutError`, which goes past the `except` and ends the run
in a traceback with no board composed.

Seen on 2026-12-24 by pointing `NEWSTROKE` at a local plain-http socket that
accepts and never answers, with `FETCH_TIMEOUT_S` at 1: `main` raised
`TimeoutError: timed out`. The address it really uses is https, so `urlopen` was
also run against a local TLS server: silent after the handshake, and stopped
partway through the body, each raised `TimeoutError`; no handshake at all raised
`URLError`.

The fix is to catch `OSError` there, which both are. Done when a test in
`tests/rules/test_compose_board_3d.py` that raises `TimeoutError` from `urlopen`
shows `main` naming the fetch and going on; it fails today.

Waits for the tickets that hold the two files: OH-199 has
`tools/compose_board_3d.py` and OH-392 has
`tests/rules/test_compose_board_3d.py`. OH-390 also has a patch waiting for both.
Claim them once those are done.

## Milestones

- [ ] 1. A test runs `main` with `urlopen` raising `TimeoutError`, on connecting and partway through the body: it fails with a traceback on today's master, and with the fix `main` names the fetch and goes on to compose.
- [ ] 2. A real local server that accepts and goes silent, and one that stops partway, each end in the "not fetched" line with the fix and not a traceback.
- [ ] 3. `tests/rules/test_compose_board_3d.py` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on the file OH-199 holds.
- [ ] 4. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py`, and the test passes there.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the fix is in main() of tools/compose_board_3d.py, which OH-199 (in progress) claims, so it cannot be landed now. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read (OH-392 is done). The except is the one around fetch_newstroke() in main(); OH-390's waiting patch does not change it.
