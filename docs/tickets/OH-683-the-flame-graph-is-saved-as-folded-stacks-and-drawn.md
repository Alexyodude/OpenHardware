---
id: OH-683
title: The flame graph is saved as folded stacks and drawn as an SVG, alone or before
  and after
status: done
priority: P2
created: '2026-12-26'
touches:
- webui/static/trace.js
- webui/static/trace-panel.js
- webui/static/emulator.html
- tools/record_latency.py
- tools/flame_svg.py
- tests/webui/test_trace.py
- tests/webui/test_trace_panel.py
- tests/webui/test_flame_svg.py
- rules/latency-spans.md
- rules/licence-hygiene.md
- docs/superpowers/specs/2026-12-26-latency-flame-graphs.md
---

The owner, 2026-12-26, named two references for the flame graphs OH-680 added: brendangregg/FlameGraph first, then flamegraph-rs/flamegraph. What they ask for: "folded stacks" text as the interchange format, an SVG flame graph like flamegraph.pl draws (as wide as its time, parents under children, sorted by name and not by time), and a differential view for before and after. Both may be used as tools once their licences are read and recorded.

OH-680 landed without any of the three: it saves only Chrome's trace format, draws only on the page, sorts a frame's stages by time, and has nothing to compare two recordings with.

Done when:

- the Timing panel sorts a frame's stages by name, and saves the flame graph it shows as folded stacks, each stack's own time a frame in microseconds, with work that ran at the same time never added up;
- a tool draws such a file as an SVG with flamegraph.pl, and two of them as a before and after with difffolded.pl, both scripts fetched by commit and sha256 and never tracked;
- their licences are in rules/licence-hygiene.md's table;
- the design document says where OH-680's design still differs from the references and why.

**Note 2026-12-26:** Both references read at pinned commits before use: flamegraph.pl is CDDL-1.0 and difffolded.pl GPL-2.0-or-later by their own headers; flamegraph-rs/flamegraph is MIT OR Apache-2.0 and jonhoo/inferno, which it draws with, CDDL-1.0. The two Perl scripts are used, as programs; the Rust ones are not, as there is no Rust toolchain here and they draw the same picture. intel/iaprof (Apache-2.0) was neither installed nor run: it profiles compute kernels on Intel Xe2 GPUs, with root and a patched driver stack, and a run's time here goes to the cores on the CPU.

**Note 2026-12-26:** Checked with four recordings of an Uno run on a busy machine. The same code gave 187, 214, 272 and 217 ms a board tick, so a before and after needs a quiet machine or several runs each way. Reviewed twice by a separate agent. The first pass found that a difference's colours are of a stage's own time and the text did not say so, and that the panel and the saved stacks shared overlapping time differently; both are fixed and the second pass approved. Known and kept: flamegraph.pl draws a stage as two boxes when a neighbour's name is its name, a space and more, which no two names here are.
