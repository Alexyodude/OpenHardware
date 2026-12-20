---
id: OH-348
title: i8086 register-inspect and step have no rcontrol oracle to bind to
status: in-progress
priority: P3
created: '2026-12-03'
touches:
- docs/features/i8086.md
- tests/rules/test_i8086_ledger_oracles.py
---

docs/features/i8086.md lists i8086.dbg.register-inspect with oracle 'rcontrol dumpr', but dumpr dumps memory, not CPU registers; rcontrol has no command that reads a board's registers, so the cell cannot be proved over rcontrol as written. Either bind it to a real oracle (an rcontrol extension in a patch, or the board's own debug view read another way) or re-scope the cell. OH-9 left it planned.

The fix edits docs/features/i8086.md, which OH-9 claimed when this was filed; claim it with `tickets set --touch` once OH-9 is done.

The same holds for the step part of i8086.dbg.step-run-reset: rcontrol has no step command (src/lib/rcontrol.cc), so the CI probe proves run (sim stop/start) and reset only, and OH-9 left that cell in-progress.
