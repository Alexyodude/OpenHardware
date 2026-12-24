---
id: OH-401
title: One dropped download fails the whole build in the tab
status: in-progress
priority: P2
owner: oh-401-worktree
created: '2026-12-24'
---

webui/static/compiler/worker.js, fetchBytes: a compiler file whose fetch rejects ends the build with 'the compiler in this tab failed: Failed to fetch', though the file is there and pressing Build again succeeds. Seen twice on 2026-12-24 in local runs of the SAMD21 browser tests, over loopback; a visitor fetching tens of megabytes over a real network can meet it too. Wanted: try a fetch that rejects once more before failing, and name the file in the error if both fail; an HTTP error status is still reported at once. Waits for OH-244, which holds the file, so this claims no path yet.

## Milestones

- [ ] 1. In Chromium, a build in which one compiler file's fetch is dropped once ends in "bytes on Arduino Uno": the test fails on master's worker.js and passes with the fix.
- [ ] 2. A file whose fetch is dropped twice fails the build with an error naming that file, and is asked for twice and no more.
- [ ] 3. A connection that closes partway through a file's body is tried again too, against a real loopback server.
- [ ] 4. An HTTP error status is still reported at once: that file is asked for once.
- [ ] 5. The rest of tests/webui/test_compiler_page.py and every row of tools/checkall.py are as on master with the fix, but for the claim check on the files OH-244 holds.
- [ ] 6. The change is on origin/master, once OH-244 lets go of worker.js and test_compiler_page.py, and the tests pass there. Until then the ticket carries it as a patch that applies to origin/master.

**Note 2026-12-24:** Taken. OH-244 (in progress) still claims webui/static/compiler/** and tests/webui/test_compiler_page.py, so neither is claimed or edited here. The fix is built and tested in a scratch clone and goes into this ticket as a patch.
