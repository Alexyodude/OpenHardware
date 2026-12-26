---
rule: latency-spans
mechanisms:
  - tier: TEST-ENFORCED
    checker: tests/webui/test_timing.py
    armed: true
  - tier: TEST-ENFORCED
    checker: tests/webui/test_trace_seams.py
    armed: true
---

# Latency spans

Work that a person waits for is inside a span, so the Timing panel can say
which part of a run was slow. A new stage that nobody times is invisible: its
time is charged to whatever holds it, and the next person to look optimises the
wrong thing.

## 1. 2026-12-26 — time a new stage where you add it

| You add | You write |
|---|---|
| a stage of answering a request, in Python | `with timing.span("read the pins"):` round it |
| a route the page asks for | its name in `ROUTES`, in `webui/static/trace-seams.js` |
| a pane `emulator.js` draws | its function in `DRAWINGS`, there |
| a button that starts work | its function in `ACTIONS`, there, with the routes it asks |
| a stage of a Worker | `begin` and `end` on that Worker's own `Recorder` |
| a stage of the board view's frame | `begin` and `end` on `window.openHardwareTrace` |
| a lane, for something new that can be busy | its title in `LANES`, in `webui/static/trace.js` |

A board, a core or a part that goes through `BoardSession` is inside "step the
core" and "read the devices" already and needs nothing.

A route without a name, a name for a function the page does not have, and an
expected stage that no code opens each fail `test_trace_seams.py`. That a new
stage inside something already timed was given a span of its own is not checked
by anything; it is on whoever adds it, and on the review.

## 2. 2026-12-26 — a span goes round a batch, never one instruction

The smallest span over a core is one call that steps it many thousands of
times. A span inside a loop would cost more than what it measures.
`test_timing.py` refuses one written inside a loop in `webui/` or `core/`.

## 3. 2026-12-26 — a span's name is written in the code

Never put together from a board's name, a path, an address or anything typed or
loaded: a recording is a file people send each other. `test_timing.py` holds
the Python to string literals and `test_trace_seams.py` the Workers.

## 4. 2026-12-26 — recording changes nothing it records

- Nothing is timed until a person presses Record.
- Spans travel in reply headers, so a reply's JSON is the same bytes either way.
  `test_timing.py` compares them, through both transports.
- No simulated state reads a clock for a span's sake. `rules/determinism.md`
  still stands: spans belong round a core and not in it.

## 5. 2026-12-26 — say what was not measured, and never add up overlaps

A stage that cannot be timed goes in `NEVER`, in `trace-seams.js`, with why; one
that can be missing from a recording goes in `EXPECTED`. Neither is a 0. A total
is the union of its spans, never their sum, since a Worker, the page and the
board view are busy at the same time.

## Looking at one

Press Record under Timing on the emulator's page, or:

```bash
python tools/record_latency.py --out run.json     # prints the slowest stages
python tools/record_latency.py --overhead         # what recording costs
```

The file opens in chrome://tracing, Perfetto or speedscope, none of which has to
be sent anything.

## Comparing two

**Save stacks** in the panel, or `--stacks`, writes the flame graph as folded
stacks: a stack a line, its frames joined by `;`, a space, and its own time a
frame in whole microseconds. It is FlameGraph's format, so FlameGraph draws it:

```bash
python tools/record_latency.py --stacks before.folded
# make the change, then
python tools/record_latency.py --stacks after.folded
python tools/flame_svg.py after.folded --before before.folded --out change.svg
```

Red took longer than before and blue less, **in the stage's own time**: a stage
whose colour is pale may hold one that is red. A box's second percentage is that
same change, as a share of the whole frame that drawing shows. For a stage with
all that is in it, compare its first figure in the two files the tool writes.

The colours are scaled to the biggest change, however small it is. So record the
same code twice first, to see how much a run differs from itself.
