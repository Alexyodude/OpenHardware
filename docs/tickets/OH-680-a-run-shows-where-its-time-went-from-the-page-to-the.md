---
id: OH-680
title: A run shows where its time went, from the page to the cores and the board view,
  as a timeline and a flame graph
status: in-progress
priority: P2
created: '2026-12-26'
touches:
- webui/timing.py
- webui/static/trace.js
- webui/static/trace-panel.js
- webui/static/trace-seams.js
- webui/static/emulator.html
- webui/static/emulator.css
- webui/static/board3d.js
- webui/static/inpage/transport.js
- webui/static/inpage/worker.js
- webui/static/inpage/compile.js
- webui/static/compiler/worker.js
- webui/api.py
- webui/emulator.py
- webui/emulator_server.py
- webui/inpage.py
- tools/build_site.py
- tools/record_latency.py
- tests/webui/test_timing.py
- tests/webui/test_trace.py
- tests/webui/test_trace_seams.py
- tests/webui/test_site_build.py
- tests/webui/test_site_browser.py
- rules/latency-spans.md
- CLAUDE.md
- docs/superpowers/specs/2026-12-26-latency-flame-graphs.md
avoid:
- webui/static/emulator.js
- webui/static/clock.js
- webui/compile.py
---

The owner, 2026-12-26: "latency flame Graphs should be a fundamental for any
system", then "do it".

Nothing here says where a run's time goes. `clock.js` knows how fast the whole
loop is and `compiler/worker.js` prints how long a build took, and neither says
which part was slow.

Spans for the sketch's compile, the load, the messages to and from the worker
or the server, the cores' batches of steps, reading the peripherals out, and
the board view's frame. Shown as a timeline of one run and as a flame graph
over many frames with the median and p95, and saved in Chrome's trace event
format, which local viewers open. Off by default.

The design is docs/superpowers/specs/2026-12-26-latency-flame-graphs.md. The
three files under `avoid` are OH-536's, which is being worked on; they are
timed from outside.
