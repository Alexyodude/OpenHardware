# Latency flame graphs: where a run's time goes

Ticket OH-680. Status: approved with changes by an
opus critic, 2026-12-26; the changes are in the text below.

## What it covers

One recording, started and stopped from the page, holding spans for: the
sketch's compile, the load, the messages to and from whoever answers, the
cores' batches of steps, reading the peripherals out, drawing the panes, and
the board view's frame. Shown as a timeline and as a flame graph over many
frames with median and p95, and saved as a file.

It does not cover: fixing whatever turns out slowest (its own ticket), a hosted
or paid tracing service, the PICSimLab bridge (`webui/bridge.py`), or a deploy.

## Three rules the shape follows

1. **Nothing is timed per instruction.** The smallest core span is one call of
   `BoardSession.run`, up to 200,000 steps.
2. **Off costs next to nothing, and never changes an answer.** A reply's JSON
   is the same bytes with recording on and off; spans travel in a header.
3. **What was not measured is named, with why.** It is never a 0.

## Files

```
webui/timing.py                    Python spans: a no-op unless a request asked
webui/static/trace.js              ES module, no DOM: recorder, nesting, flame
                                   numbers, Chrome trace writer (node tests it)
webui/static/trace-seams.js        ES module: spans round the page's functions,
                                   its clock and its requests
webui/static/trace-panel.js        ES module: Record button and the two drawings
webui/static/emulator.html         one <details id="timing"> and one script tag
webui/static/emulator.css          the panel's styles
webui/static/board3d.js            four spans in animate/redraw
webui/static/inpage/transport.js   passes the ask in, the spans out
webui/static/inpage/worker.js      the same; stamps when it got and answered
webui/static/inpage/compile.js     the same, for the compiler's Worker
webui/static/compiler/worker.js    its existing timing, returned as spans
webui/api.py                       spans in BoardSession.run / state / load
webui/emulator.py                  one span round the 8086's Session.run
webui/emulator_server.py           asks timing.py to record when the header says
webui/inpage.py                    timed_answer(): the same, for the tab
tools/record_latency.py            drives the page, saves a trace, prints stages
tools/flame_svg.py                 folded stacks as an SVG, or two as a difference
tools/build_site.py                ships the three new files
rules/latency-spans.md             the rule: a new stage is timed
CLAUDE.md                          names the rule
tests/webui/test_timing.py  test_trace.py  test_trace_seams.py
```

`emulator.js`, `clock.js` and `compile.py` are not edited: OH-536 has unlanded
work in all three.

## Python

```python
# webui/timing.py
HEADER_ASK = "X-OpenHardware-Trace"      # request: "1"
HEADER_SPANS = "X-OpenHardware-Spans"    # reply: ASCII JSON

@contextlib.contextmanager
def recording() -> Iterator[None]: ...            # sets a ContextVar
def span(name: str) -> ContextManager[None]: ...  # shared no-op when unset
def reply_header() -> str | None: ...    # [[name, start_us, end_us, parent | -1], ...]
```

A ContextVar because the server answers on threads. The clock is
`time.perf_counter_ns`. `span` takes a string literal only; a test reads the
AST and refuses anything else, so no board name, path or sketch text can become
a span name.

```python
# emulator_server.Handler._api  (InPage.timed_answer has the same shape)
with timing.recording(), timing.span("answer the request"):
    with timing.span("compile the sketch"): prepare_compile(...)
    with timing.span("wait for the machine"): ...   # ends once inside the lock
    with self.lock:
        handle_api(...)            # -> BoardSession spans below
    with timing.span("encode the reply"): json.dumps(...)
    # now the header, where the span still open ends, then the body

# api.BoardSession
run    -> "step the core"
load   -> "open the core", "read the image", "load the core"
state  -> "read memory", "read the registers", "read the UART", "read the pins",
          "disassemble", "read the devices"
```

## Page

```js
// trace.js
export class Recorder {
  constructor({ now, limit = 200_000 } = {})   // now(): timeOrigin + now()
  start(); stop();  get on();
  begin(name, lane, { parent, args }) -> handle | null;  end(handle, args)
  add(name, lane, start, end, { parent, args })
  place(spans, parent, lane)      // another clock's spans, inside a page span
  adopt(spans, parent)            // a Worker's spans, which are on this clock
}
export function nodes(spans)      // -> [{ span, parent, children }]
export function timeline(spans)   // -> [{ lane, title, rows: [[span]] }]
export function busy(intervals)   // length of the union, never a sum
export function percentile(sorted, p)              // nearest rank
export function flame(spans, rootName)  // -> { name, frames, mean, self, seenIn,
                                        //      median, p95 | null, children }
export function folded(spans, rootName)  // -> FlameGraph's folded stacks, text
export function stages(spans, expected)  // -> { rows: [{ stage, lane, median, p95, self }
                                         //      | { stage, notMeasured: why }], cut }
export function chromeTrace(recorder, notMeasured)   // -> JSON object

// trace-seams.js
export const ACTIONS, DRAWINGS     // { function's name: span's name }
export const ROUTES                // { address: span's name }
export const EXPECTED, NEVER       // { stage: why it is missing }
export function timeThePage(page, recorder)   // once; a wrapper asks recorder.on

// trace-panel.js
window.openHardwareTrace = recorder    // what board3d.js reads
```

Call stack of one tick in the local server:

```
run tick                       page     (Clock's run + onTick)
  request POST /api/board/run  page     (fetch, until the body is read)
    answer the request         server   placed, +- x ms
      step the core            server
  read the reply               page     (beside its request, not in it)
  request GET /api/board/state page
    answer the request         server
      read registers, read the pins, ...
  draw the panes               page     (renderBoardState)
board view frame               view     (its own lane: it overlaps the tick)
  move the wires / compare the scene / draw the scene
```

In the tab "answer the request" sits inside "answer in the Worker", which the
Worker times on the page's clock, so "message there and queue" and "message
back" are spans too. They come back in a second header,
`X-OpenHardware-Shared-Spans`, a list of recordings: a build in the tab has the
compiler's and each load's, and joins nothing that numbers its spans alike.

## How the hard parts are handled

- **Whose request it is.** `renderBoardState` starts a state read of its own
  through the pin panel and does not wait for it, so a request can still be open
  when the next tick begins. A request is therefore never the child of another,
  and only the requests a tick itself makes belong to the tick. They are all on
  one lane, "Requests", where nothing is nested by time: a request's parent is
  the tick or the action that made it, given by name, or nothing. A test holds
  this overlap. An action is given a request only for a route its own function
  asks, and only while no other open action asks the same one: the page also
  asks for things by itself while an action waits.
- **Failures.** A tick whose `run` is refused ends its span and marks it failed:
  `Clock` never calls `onTick` for it. `end()` after `stop()` does nothing.
- **A tab's compile loads too.** `compile.js` posts the load itself and builds a
  new reply, so the ask is passed on and the load's spans join the compile's.
- **Seams.** `emulator.js` is a classic script whose functions are properties of
  `window` and whose listeners call them by name, so a timed
  `window.renderBoardState` is what they call. Each is replaced once, when the
  page loads, by one that asks `recorder.on` and calls the original: a run may
  already be going when recording starts. A test holds every seam to a function
  that exists.
- **Two clocks.** Page and Workers share one: `performance.timeOrigin +
  performance.now()`. Python's is separate. Its spans are placed in the middle
  of the page span that waited for them, and carry `placed_within_ms`, half the
  gap: the most they can be off by. In the tab the
  clocks tick in steps, so a stage shorter than the step reads "under" it, with
  the step measured by the page, and never 0.
- **Overlap.** Nesting is decided by containment inside one lane. Two spans that
  overlap without one holding the other go on separate tracks. A span's self
  time is its length less the UNION of its children.
- **Flame width** is mean time per frame (total over frames), because medians of
  children do not add up to a parent's median. The median and p95 are written on
  the box and in the table.
- **One stage many times in a frame** counts as the union of its spans. The
  median and p95 cover the frames the stage happened in, and that number of
  frames is shown. Siblings that overlap share their parent's width.
- **p95 needs 20 frames.** Below that it says so instead of showing the maximum.
- **Cut spans.** A span still open when recording stops is drawn to the edge,
  marked, and left out of the statistics.
- **Full.** At the limit the recorder stops and tells the panel, which shows the
  recording and says why it ended, as if Stop had been pressed.
- **Format.** Chrome Trace Event JSON: `X` events with `M` thread names. Opened
  by chrome://tracing, by Perfetto and by speedscope. No library is added.
  The flame graph alone is saved as folded stacks: see the next section.

## Against the references (OH-683)

The owner named two on 2026-12-26, after OH-680 had landed:
[brendangregg/FlameGraph](https://github.com/brendangregg/FlameGraph) and
[flamegraph-rs/flamegraph](https://github.com/flamegraph-rs/flamegraph).

Changed to follow them:

- A frame's stages are sorted by name. They were sorted by time.
- The flame graph is saved as folded stacks. It is the picked stage and its time
  a frame, not the recording's total, because two recordings of one length hold
  different numbers of frames and their totals would compare that instead.
- `flamegraph.pl` draws the file as an SVG, and `difffolded.pl` two of them as a
  before and after. Both are run as they are, pinned, and not tracked.

Still different, on purpose:

- **Chrome's trace format stays**, beside the folded stacks. A folded stack has
  no start, no lane and no single frame, so the timeline, the median and the p95
  cannot be read out of one.
- **The panel draws its own graph**, with the frame on top and its stages below,
  coloured by who was busy. `flamegraph.pl` needs perl, and the page has to work
  with nothing but a browser. The SVG has the frame at the bottom, as theirs do.
- **A width is measured time and not a count of samples.** While two stages
  run at the same time each is given an equal part of it, in the panel and in
  the stacks, where a sampler would count both in full. What is inside a stage
  that shared time is scaled with it evenly, even a part that ran alone.
- **The difference is only an SVG.** The panel holds one recording.

flamegraph-rs (MIT OR Apache-2.0) is not used. It samples a real process through
`perf` and has no place for spans; it is the one to take when a question is
inside "step the core", where no span may go. It draws with inferno, which is
CDDL-1.0 and reads the same folded stacks as `flamegraph.pl`; it would need a
Rust toolchain to draw what perl draws already.

## Not measured, and said so in the panel

- Peripherals modelled inside a core advance with each instruction. Their time
  is inside "step the core".
- The GPU's own drawing time, and the browser's layout and paint.
- The server's compiler, tool by tool: `compile.py` is OH-536's. The compile is
  one span there. In the tab each tool has its own.
- Sending the reply: the header has to be written before the body goes out.
- Any stage that did not happen while recording.

## Slices, each with its check

1. `timing.py`, header, server and `InPage` spans. Check: `test_inpage.py`'s own
   `STEPS`, recording off and on, through both transports, the same body bytes.
2. `trace.js`. Check: node tests on made-up spans with exact numbers.
3. Panel with Record and Save, seams, requests, clock; board view frames.
   Check: Chromium records a real run.
4. In-tab transport and compiler. Check: the site in Chromium.
5. The two drawings. Check: screenshots, light and dark.
6. `record_latency.py`, overhead off and on against the commit before, the rule.

## Least sure of (the critic kept all four)

1. Wrapping `emulator.js`'s functions from outside, rather than waiting for
   OH-536 and writing the spans in it.
2. Mean width with the median and p95 as numbers.
3. Leaving riscv32's host-side doorbell services inside "step the core" rather
   than adding them up per batch.
4. A header for the spans. A long one could pass a limit: `http.server` has none
   for replies, and Chromium's is 256 KB for all headers together.
