---
id: OH-401
title: One dropped download fails the whole build in the tab
status: open
priority: P2
created: '2026-12-24'
---

webui/static/compiler/worker.js, fetchBytes: a compiler file whose fetch rejects ends the build with 'the compiler in this tab failed: Failed to fetch', though the file is there and pressing Build again succeeds. Seen twice on 2026-12-24 in local runs of the SAMD21 browser tests, over loopback; a visitor fetching tens of megabytes over a real network can meet it too. Wanted: try a fetch that rejects once more before failing, and name the file in the error if both fail; an HTTP error status is still reported at once. Waits for OH-244, which holds the file, so this claims no path yet.
