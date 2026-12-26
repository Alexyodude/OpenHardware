# OpenHardware - spans, how they nest and what they add up to, run under node.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`webui/static/trace.js` on made-up times, so every answer is exact (OH-680).

The pattern is `tests/webui/test_clock.py`'s: a few lines of ES module import
the real file, print JSON, and the test asserts on it. It skips without node.
"""

import json
import pathlib
import shutil
import subprocess
import textwrap

import pytest

TRACE = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static" / "trace.js"

HELPERS = """
let at = 1000;
const recorder = new trace.Recorder({ now: () => at });
// One span, at times counted from the start of the recording.
const span = (name, lane, start, end, parent = null) =>
  recorder.add(name, lane, 1000 + start, 1000 + end, { parent });
const name = (node) => node && node.span.name;
"""


def probe(tmp_path, body):
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; trace.js needs one to be run")
    script = tmp_path / "probe.mjs"
    script.write_text(f'import * as trace from "{TRACE.as_uri()}";\n{HELPERS}'
                      f"{textwrap.dedent(body)}", encoding="utf-8")
    done = subprocess.run([node, str(script)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_off_keeps_nothing_and_a_late_end_changes_nothing(tmp_path):
    got = probe(tmp_path, """
        const before = recorder.begin("a", "page");
        recorder.end(before);
        recorder.start();
        const open = recorder.begin("b", "page");
        at = 1007; recorder.stop();
        at = 1050; recorder.end(open);
        recorder.add("late", "page", 1001, 1002);
        console.log(JSON.stringify({ before, spans: recorder.spans }));
    """)
    assert got["before"] is None
    [only] = got["spans"]
    assert (only["name"], only["end"], only["cut"]) == ("b", 1007, True)


def test_overlapping_work_is_never_added_up(tmp_path):
    got = probe(tmp_path, """
        console.log(JSON.stringify([
          trace.busy([[0, 10], [5, 15]]),
          trace.busy([[20, 30], [0, 10], [2, 3]]),
          trace.busy([]),
        ]));
    """)
    assert got == [15, 20, 0]


def test_a_span_belongs_to_the_smallest_one_that_holds_it_whole(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        span("tick", "page", 0, 100);
        span("draw", "page", 60, 100);
        span("inner", "page", 70, 80);
        span("overlaps", "page", 90, 120);
        span("elsewhere", "view", 10, 20);
        console.log(JSON.stringify(Object.fromEntries(
          trace.nodes(recorder.spans).map((n) => [name(n), name(n.parent)]))));
    """)
    assert got == {"tick": None, "draw": "tick", "inner": "draw", "overlaps": None,
                   "elsewhere": None}


def test_a_state_read_still_open_when_the_next_tick_starts_is_nobodys_child(tmp_path):
    """The pin panel asks for the state and does not wait for the answer."""
    got = probe(tmp_path, """
        recorder.start();
        const first = span("run tick", "page", 0, 50);
        span("ask: run", "requests", 0, 20, first);
        span("ask: panel", "requests", 40, 95);
        const second = span("run tick", "page", 50, 100);
        span("ask: run", "requests", 50, 70, second);
        const all = trace.nodes(recorder.spans);
        const [requests] = trace.timeline(recorder.spans)
          .filter((lane) => lane.lane === "requests");
        console.log(JSON.stringify({
          panel: name(all.find((n) => name(n) === "ask: panel").parent),
          parents: all.filter((n) => name(n) === "ask: run").map((n) => n.parent.span.id),
          rows: requests.rows.map((row) => row.map((s) => s.name)),
          flame: trace.flame(recorder.spans, "run tick"),
          threads: trace.chromeTrace(recorder).traceEvents
            .filter((e) => e.ph === "X" && e.name.startsWith("ask"))
            .sort((a, b) => a.ts - b.ts)
            .map((e) => [e.name, e.ts, e.tid]),
        }));
    """)
    assert got["panel"] is None
    assert got["parents"] == [0, 3]
    assert got["rows"] == [["ask: run", "ask: panel"], ["ask: run"]]
    # The panel's 55 ms is in neither tick.
    assert [(c["name"], c["mean"]) for c in got["flame"]["children"]] == [("ask: run", 20)]
    assert got["flame"]["self"] == 30
    # A viewer nests one thread's spans by time, so the two that overlap differ.
    (_, _, run_1), (_, _, panel), (_, _, run_2) = got["threads"]
    assert run_1 == panel != run_2


def test_a_frames_numbers_cover_the_frames_a_stage_was_in(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        for (let i = 0; i < 20; i += 1) {
          const from = i * 100;
          const tick = span("tick", "page", from, from + 10 + i);
          span("step", "server", from, from + 5, tick);
          span("step", "server", from + 3, from + 8, tick);   // overlaps: 8, not 10
          if (i % 2) span("listing", "page", from + 8, from + 10);
        }
        const flame = trace.flame(recorder.spans, "tick");
        console.log(JSON.stringify({ flame, none: trace.flame(recorder.spans, "nope") }));
    """)
    flame = got["flame"]
    assert got["none"] is None
    assert (flame["frames"], flame["mean"], flame["median"], flame["p95"]) == (
        20, 19.5, 19, 28)
    listing, step = flame["children"]
    assert (step["name"], step["mean"], step["median"], step["seenIn"]) == ("step", 8, 8, 20)
    # In half the frames: a mean over all of them, a median over its own.
    assert (listing["mean"], listing["median"], listing["seenIn"]) == (1, 2, 10)
    assert listing["p95"] is None, "ten frames have no 95th percentile"
    assert flame["self"] == 19.5 - 8 - 1


def test_a_frames_stages_are_in_order_of_name_and_not_of_time(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        span("tick", "page", 0, 100);
        span("quick", "page", 0, 10);
        span("slow", "page", 10, 80);
        span("another", "page", 80, 100);
        console.log(JSON.stringify(trace.flame(recorder.spans, "tick").children.map(
          (child) => child.name)));
    """)
    assert got == ["another", "quick", "slow"]


def test_folded_stacks_hold_each_stacks_own_time_a_frame(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        span("tick", "page", 0, 100);
        span("run", "page", 10, 70);
        span("step", "page", 20, 60);
        span("tick", "page", 200, 250);
        span("run", "page", 200, 220);
        span("build", "page", 300, 900);
        console.log(JSON.stringify([
          trace.folded(recorder.spans, "tick"), trace.folded(recorder.spans, "none")]));
    """)
    # Two ticks, 150 ms in all: 70 of the ticks' own, 40 of the runs', 40 stepping.
    assert got == ["tick 35000\ntick;run 20000\ntick;run;step 20000\n", ""]


def test_folded_stacks_add_up_to_the_frame_when_children_ran_together(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const tick = span("tick", "page", 0, 100);
        const one = span("one", "requests", 0, 80, tick);
        span("two", "requests", 0, 80, tick);
        span("inside", "server", 20, 60, one);
        console.log(JSON.stringify([trace.folded(recorder.spans, "tick"),
          trace.widths(trace.flame(recorder.spans, "tick"), 100)]));
    """)
    # 80 ms were taken by the two together, so each has 40 of them; and the
    # panel's boxes are as wide as the file's.
    assert got == ["tick 20000\ntick;one 20000\ntick;one;inside 20000\ntick;two 40000\n",
                   [40, 40]]


def test_only_the_time_two_stages_ran_at_once_is_shared(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const tick = span("tick", "page", 0, 100);
        span("alone", "requests", 0, 50, tick);
        span("both", "requests", 60, 80, tick);
        span("both", "requests", 70, 90, tick);   // one stage twice: 30 ms, not 40
        span("other", "server", 60, 90, tick);
        span("late", "server", 95, 130, tick);    // 5 ms of it are the tick's
        console.log(JSON.stringify(trace.folded(recorder.spans, "tick")));
    """)
    assert got.splitlines() == ["tick 15000", "tick;alone 50000", "tick;both 15000",
                                "tick;late 5000", "tick;other 15000"]


def test_a_name_cannot_be_read_as_two_frames_or_as_a_count(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        span("read; write", "page", 0, 3);
        const core = span("core 2", "page", 10, 14);
        span("stage", "page", 10, 11, core);
        span("stage", "worker", 11, 12, core);
        span("core 2.5", "page", 20, 21);
        console.log(JSON.stringify(["read; write", "core 2", "core 2.5"].map(
          (stage) => trace.folded(recorder.spans, stage))));
    """)
    # One stage in two lanes is one stack: a folded file has no lanes.
    assert got == ["read, write 3000\n", "core_2 2000\ncore_2;stage 2000\n",
                   "core_2.5 1000\n"]


def test_a_flame_is_of_whole_frames_that_nothing_holds(tmp_path):
    """As many as `roots` has, which is the number the panel's picker shows."""
    got = probe(tmp_path, """
        recorder.start();
        span("read", "requests", 0, 10);
        const tick = span("tick", "page", 20, 60);
        span("read", "requests", 20, 50, tick);
        recorder.begin("read", "requests");
        at = 9000; recorder.stop();
        const { frames, median } = trace.flame(recorder.spans, "read");
        console.log(JSON.stringify([frames, median, trace.roots(recorder.spans).map(name)]));
    """)
    assert got == [1, 10, ["read", "tick"]]


def test_children_that_ran_together_share_their_parents_width(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const tick = span("tick", "page", 0, 10);
        span("a", "server", 0, 10, tick);
        span("b", "view", 0, 10, tick);
        const flame = trace.flame(recorder.spans, "tick");
        console.log(JSON.stringify([flame.self, trace.widths(flame, 600)]));
    """)
    assert got == [0, [300, 300]]


def test_another_clocks_spans_land_in_the_middle_and_say_how_far_off(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const ask = span("ask", "requests", 0, 10);
        recorder.place([["answer", 0, 6000, -1], ["step", 1000, 5000, 0]], ask, "server");
        const all = trace.nodes(recorder.spans);
        console.log(JSON.stringify(all.slice(1).map((n) => [
          name(n), n.span.start - 1000, n.span.end - 1000, name(n.parent),
          n.span.args.placed_within_ms])));
    """)
    assert got == [["answer", 2, 8, "ask", 2], ["step", 3, 7, "answer", 2]]


def test_stages_name_what_was_not_measured_and_leave_out_what_was_cut(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        span("tick", "page", 0, 10);
        span("draw", "page", 2, 9);
        recorder.begin("draw", "page");
        at = 1500; recorder.stop();
        console.log(JSON.stringify(trace.stages(recorder.spans,
          { draw: "no tick ran", "compile the sketch": "nothing was compiled" })));
    """)
    assert got["cut"] == 1
    draw, tick, missing = got["rows"]
    assert (draw["stage"], draw["median"], draw["selfTotal"], draw["seenIn"]) == (
        "draw", 7, 7, 1)
    assert (tick["stage"], tick["median"], tick["selfTotal"]) == ("tick", 10, 3)
    assert missing == {"stage": "compile the sketch", "notMeasured": "nothing was compiled"}


def test_a_length_the_clock_cannot_tell_from_nothing_is_not_a_zero(tmp_path):
    got = probe(tmp_path, """
        let reads = 0;
        const step = trace.clockStep(() => Math.floor((reads += 1) / 4) * 0.1);
        console.log(JSON.stringify([step.toFixed(3), trace.readable(0, 0.1),
          trace.readable(null, 0.1), trace.readable(12.34, 0.1),
          trace.readable(2500, 0.1), trace.readable(0, 0.005)]));
    """)
    assert got == ["0.100", "under 0.1 ms", "not measured", "12.3 ms", "2.50 s",
                   "under 0.005 ms"]


def test_the_file_is_chromes_trace_event_format(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const ask = recorder.begin("ask", "requests");
        at = 1002.5; recorder.end(ask, { failed: true });
        recorder.stop();
        console.log(JSON.stringify(trace.chromeTrace(recorder, { load: "no load" })));
    """)
    spans = [event for event in got["traceEvents"] if event["ph"] == "X"]
    assert spans == [{"ph": "X", "cat": "openhardware", "name": "ask", "pid": 1, "tid": 1,
                      "ts": 0, "dur": 2500, "args": {"failed": True}}]
    assert "Requests" in {event["args"].get("name") for event in got["traceEvents"]}
    assert got["otherData"] == {"not_measured": {"load": "no load"},
                                "stopped_because_full": False}


def test_a_full_recording_stops_and_says_so(tmp_path):
    got = probe(tmp_path, """
        const small = new trace.Recorder({ now: () => at, limit: 2 });
        let told = 0;
        small.onfull = () => { told += 1; };
        small.start();
        for (let i = 0; i < 5; i += 1) small.end(small.begin("a", "page"));
        console.log(JSON.stringify([small.on, small.full, small.spans.length, told]));
    """)
    assert got == [False, True, 2, 1]


def test_a_recording_filled_by_a_workers_spans_keeps_whose_they_are(tmp_path):
    got = probe(tmp_path, """
        const small = new trace.Recorder({ now: () => at, limit: 3 });
        small.start();
        const asked = small.add("ask", "requests", 1000, 1100);
        const made = (id, parent) => ({ id, parent, name: `s${id}`, lane: "worker",
          start: 1010 + id, end: 1090 - id, cut: false, args: null });
        small.adopt([made(0, null), made(1, 0), made(2, 1)], asked);
        console.log(JSON.stringify([small.full, small.spans.map((s) => [s.name, s.parent])]));
    """)
    assert got == [True, [["ask", None], ["s0", 0], ["s1", 1]]]


def test_a_workers_span_is_never_shorter_than_nothing(tmp_path):
    got = probe(tmp_path, """
        recorder.start();
        const asked = span("ask", "requests", 0, 100);
        const [kept] = recorder.adopt([{ id: 0, parent: null, name: "message", lane: "requests",
          start: 1005, end: 1004, cut: false, args: null }], asked);
        console.log(JSON.stringify([kept.start, kept.end]));
    """)
    assert got == [1005, 1005]


def test_a_workers_spans_keep_the_nesting_they_had_there(tmp_path):
    """Its ids start at nought too, so they are this recording's anew; and one
    that only its times put inside another is still inside it."""
    got = probe(tmp_path, """
        recorder.start();
        span("other", "page", 0, 1);
        const asked = span("ask", "requests", 0, 100);
        const there = [
          { id: 0, parent: null, name: "root", lane: "worker", start: 1010, end: 1090, cut: false, args: null },
          { id: 1, parent: 0, name: "told", lane: "worker", start: 1020, end: 1030, cut: false, args: null },
          { id: 2, parent: null, name: "held", lane: "worker", start: 1040, end: 1050, cut: true, args: null },
        ];
        const kept = recorder.adopt(there, asked);
        console.log(JSON.stringify(kept.map((s) => [s.name, s.id, s.parent, s.cut])));
    """)
    assert got == [["root", 2, 1, False], ["told", 3, 2, False], ["held", 4, 2, True]]


def test_an_answer_to_an_earlier_recording_is_not_in_this_one(tmp_path):
    """A span's id means another span once a second recording has begun."""
    got = probe(tmp_path, """
        recorder.start();
        const asked = span("ask", "requests", 0, 100);
        recorder.stop();
        recorder.start();
        span("unrelated", "page", 0, 100);
        const placed = recorder.place([["root", 0, 10, -1]], asked, "server");
        const adopted = recorder.adopt([{ id: 0, parent: null, name: "root",
          lane: "worker", start: 1001, end: 1002, cut: false, args: null }], asked);
        span("child", "page", 200, 300, asked);
        console.log(JSON.stringify([placed, adopted,
          recorder.spans.map((s) => [s.name, s.parent])]));
    """)
    assert got == [[], [], [["unrelated", None], ["child", None]]]
