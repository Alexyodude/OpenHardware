---
id: OH-680
title: A run shows where its time went, from the page to the cores and the board view,
  as a timeline and a flame graph
status: done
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
- tests/webui/test_trace_panel.py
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

**Note 2026-12-26:** Measured on a 12-core Linux machine that other work was keeping busy, so a time here is long and a difference under about 10% is noise. An Uno run from the page, built, loaded and left running about 5 s. Built site: 32 ticks, median 116 ms, p95 282 ms; slowest stage 'step the core', 4.91 s of 6.31 s its own, median 113 ms, p95 269 ms. Local server: 25 ticks, median 200 ms, p95 293 ms; 'step the core' again, 3.20 s, median 119 ms, p95 182 ms; then 'read the reply', median 39 ms, which is OH-665.

**Note 2026-12-26:** Overhead. Not recording, ticks a second before this ticket and after, ten turns each way: 4.84 and 4.66, paired median -2.0% inside a spread of -13% to +17%. Recording against not: -2.9% on the server and -1.5% in the tab, inside wider spreads. The small numbers say it better: not recording, a span in Python costs 235 ns and the page's guard under 3 ns, with some twenty spans a tick; recording costs about 0.3 ms a request in the tab.

**Note 2026-12-26:** Reviewed twice by a separate agent. The first pass asked for changes: a recording that filled up was lost, a request could be put under the wrong button press, the flame graph and its picker counted differently, a failed compile looked cut off, and the panel had no test of its own. All were fixed and the second pass approved the code. Kept on purpose: the Workers import trace.js statically, because a build without it should fail and not go quiet; and in the flame graph Down goes in and Right goes to the neighbour, which follows the drawing and not the usual tree keys.

**Note 2026-12-26:** Landed as 5eb1c341 and the rules run on it passed. The slowest stage, 'step the core', is OH-681. The local server's compiler is still one span; its tools are OH-682, which waits for OH-536. The files lent by OH-149, OH-161 and OH-244 go back with this.
