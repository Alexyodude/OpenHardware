---
id: OH-659
title: The 8086's Load after a refused list of programs writes a JavaScript error
status: in-progress
priority: P2
owner: worker/oh-659
created: '2026-12-25'
---

Found by OH-650's reviewer in Chromium on 2026-12-25, with /api/samples refused by Playwright. It is older than OH-650, and it is not OH-653, which is about where an 8086 button's refusal is written.

Where the page's own /api/samples is refused, the list of programs stays empty, and the 8086's Load then writes "Cannot read properties of undefined (reading 'hex')" on the detail line. `loadSelected` in webui/static/emulator.js reads the picked sample without asking whether there is one.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650. No claim is made here, because the claim check allows a file one open ticket.

Done when a test has /api/samples refused, presses the 8086's Load, and finds a message that says the programs could not be listed, or finds them listed again and the first one loaded; and fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-658 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. On master, loadSelected still reads the picked sample without asking whether there is one; it goes in after OH-650, as the body says.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-650's local branch, which waits for the same file.

## Milestones

- [ ] 1. A test has /api/samples refused, presses the 8086's Load, and finds a detail line that says the programs could not be listed. It fails without the fix.
- [ ] 2. A test lets /api/samples answer at the next Load, and finds the programs listed and the first one loaded. It fails without the fix.
- [ ] 3. In a real Chromium on the served page, both hold with the fix, and without it Load writes the JavaScript error.
- [ ] 4. The whole of tests/webui passes over OH-650's patch and the ones under it, or fails only where that fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
