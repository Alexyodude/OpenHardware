/* OpenHardware - spans of time, how they nest, and what they add up to.
 *
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 *
 * It imports nothing and touches no DOM, so `tests/webui/test_trace.py` runs
 * it under node with made-up times and exact answers (OH-680).
 *
 * A span is `{id, parent, name, lane, start, end, cut, args}`, in milliseconds
 * on the page's clock. A lane is who was busy: spans in one lane that overlap
 * without one holding the other are put on separate tracks, and no total here
 * ever adds overlapping time twice.
 *
 * A name comes from the code and never from what the page holds: no board
 * name, no path, no text of a sketch. `rules/latency-spans.md` has the rest.
 */

export const LANES = {
  page: "Page",
  requests: "Requests",
  view: "Board view",
  server: "Server",
  worker: "Worker: simulator",
  compiler: "Worker: compiler",
};

/* A request never holds another. The pin panel asks for the board's state and
   does not wait, so its request can be open while the next tick makes one, and
   one lying inside the other in time says nothing about whose it is. */
const SIDE_BY_SIDE = new Set(["requests"]);

/* Below this many frames the 95th percentile is only the slowest frame. */
export const P95_FRAMES = 20;

/* The page and its Workers share this clock; `performance.now()` alone starts
   at a different moment in each. */
export function sharedNow() {
  return performance.timeOrigin + performance.now();
}

export class Recorder {
  constructor({ now = sharedNow, limit = 200_000 } = {}) {
    this.now = now;
    this.limit = limit;
    this.on = false;
    this.full = false;
    /** Called when the limit stops a recording, which nobody else would hear of. */
    this.onfull = null;
    this.began = 0;
    this.ended = 0;
    this.spans = [];
  }

  start() {
    this.spans = [];
    this.full = false;
    this.began = this.now();
    this.ended = this.began;
    this.on = true;
  }

  /** Stop, and cut whatever is still open at this moment. */
  stop() {
    if (!this.on) return;
    this.on = false;
    this.ended = this.now();
    for (const span of this.spans) {
      if (span.end === null) {
        span.end = this.ended;
        span.cut = true;
      }
    }
  }

  /** Open a span; the handle is what `end` takes, `null` while not recording. */
  begin(name, lane, { parent = null, args = null } = {}) {
    if (!this.on) return null;
    return this._keep(name, lane, this.now(), null, parent, args);
  }

  /** Close one. After `stop` it does nothing: the span is already cut. */
  end(span, args = null) {
    if (!span || span.end !== null) return;
    span.end = this.now();
    if (args) span.args = { ...span.args, ...args };
  }

  /** A span somebody else measured on this same clock. */
  add(name, lane, start, end, { parent = null, args = null } = {}) {
    // An answer that lands after `stop` belongs to no recording.
    if (!this.on) return null;
    return this._keep(name, lane, start, end, parent, args);
  }

  /** Spans from another clock, `[[name, start, end, parent], ...]` in
   *  microseconds, put in the middle of the page's span that waited for them.
   *
   *  Nothing says how the gap divides between the way there and the way back,
   *  so the middle is off by half the gap at most, and each span carries that. */
  place(spans, parent, lane) {
    if (!this.on || !this._holds(parent) || parent.end === null || spans.length === 0) return [];
    const [, first, last] = spans[0];
    const gap = (parent.end - parent.start) - (last - first) / 1000;
    const offset = parent.start + Math.max(gap, 0) / 2 - first / 1000;
    const within = Math.round(Math.max(gap, 0) / 2 * 1000) / 1000;
    const kept = [];
    for (const [name, start, end, above] of spans) {
      kept.push(this.add(name, lane, offset + start / 1000, offset + end / 1000, {
        parent: above < 0 ? parent : kept[above],
        args: { placed_within_ms: within },
      }));
    }
    return kept;
  }

  /** Spans another `Recorder` measured on this shared clock, as a Worker's
   *  are, kept as they were nested there; what nothing held there, `parent`
   *  holds here. */
  adopt(spans, parent) {
    if (!this.on || !this._holds(parent)) return [];
    const kept = new Map();
    for (const { id, name, lane, start, end, cut, args } of spans) {
      // A Worker's clock can differ from the page's by a little, and a message
      // that seems to arrive before it was sent took no time, not less.
      const span = this._keep(name, lane, start, Math.max(start, end), null, args);
      if (span === null) break;
      span.cut = cut;
      kept.set(id, span);
    }
    for (const node of nodes(spans)) {
      // Full before this one, or before what held it.
      if (!kept.has(node.span.id)) continue;
      kept.get(node.span.id).parent = (kept.get(node.parent?.span.id) ?? parent).id;
    }
    return [...kept.values()];
  }

  /** Whether `span` is of this recording. An answer can land after another
   *  one has started, and its span's id means a different span there. */
  _holds(span) {
    return Boolean(span) && this.spans[span.id] === span;
  }

  _keep(name, lane, start, end, parent, args) {
    if (this.spans.length >= this.limit) {
      if (this.on) {
        this.stop();
        this.full = true;
        this.onfull?.();
      }
      return null;
    }
    const span = {
      id: this.spans.length, parent: this._holds(parent) ? parent.id : null,
      name, lane, start, end, cut: false, args,
    };
    this.spans.push(span);
    return span;
  }
}

/** Length of the union of `[start, end]` pairs, never their sum. */
export function busy(intervals) {
  let total = 0;
  let reach = -Infinity;
  for (const [start, end] of [...intervals].sort((a, b) => a[0] - b[0])) {
    if (end <= reach) continue;
    total += end - Math.max(start, reach);
    reach = end;
  }
  return total;
}

/** Nearest rank: always a value that was measured. */
export function percentile(sorted, p) {
  return sorted[Math.max(0, Math.ceil((p / 100) * sorted.length) - 1)];
}

/** Every span as a node, joined to what holds it.
 *
 *  A span that says its parent is given it. One that does not gets the
 *  smallest span of its own lane that holds it whole; one that only overlaps
 *  another is nobody's child. */
export function nodes(spans) {
  const all = spans.map((span) => ({ span, parent: null, children: [] }));
  const byId = new Map(all.map((node) => [node.span.id, node]));
  const lanes = new Map();
  for (const node of all) {
    if (!lanes.has(node.span.lane)) lanes.set(node.span.lane, []);
    lanes.get(node.span.lane).push(node);
  }
  for (const lane of lanes.values()) {
    lane.sort((a, b) => a.span.start - b.span.start || b.span.end - a.span.end
      || a.span.id - b.span.id);
    let open = [];
    for (const node of lane) {
      open = open.filter((other) => other.span.end > node.span.start);
      if (node.span.parent !== null) {
        node.parent = byId.get(node.span.parent) ?? null;
      } else if (!SIDE_BY_SIDE.has(node.span.lane)) {
        const holding = open.filter((other) => other.span.end >= node.span.end);
        node.parent = holding.reduce((least, other) => (least === null
          || other.span.end - other.span.start <= least.span.end - least.span.start
          ? other : least), null);
      }
      open.push(node);
    }
  }
  for (const node of all) if (node.parent) node.parent.children.push(node);
  for (const node of all) node.children.sort((a, b) => a.span.start - b.span.start);
  return all;
}

/** Rows to draw a timeline in: one entry a lane, holding tracks, and each track
 *  holding rows of spans that do not overlap. */
export function timeline(spans) {
  const all = nodes(spans);
  const lanes = [];
  for (const [key, title] of Object.entries(LANES)) {
    const mine = all.filter((node) => node.span.lane === key)
      .sort((a, b) => a.span.start - b.span.start || b.span.end - a.span.end);
    if (mine.length === 0) continue;
    const rows = [];
    const rowOf = new Map();
    for (const node of mine) {
      // Under its parent where the parent is in this lane, else from the top;
      // and lower still while the row is taken, which is a second track.
      let row = node.parent && rowOf.has(node.parent) ? rowOf.get(node.parent) + 1 : 0;
      while (rows[row] && rows[row].reach > node.span.start) row += 1;
      rows[row] ??= { spans: [], reach: -Infinity };
      rows[row].spans.push(node.span);
      rows[row].reach = node.span.end;
      rowOf.set(node, row);
    }
    lanes.push({ lane: key, title, rows: rows.map((row) => row.spans) });
  }
  return lanes;
}

function clipped(children, within) {
  return children
    .map((child) => [Math.max(child.span.start, within.start),
      Math.min(child.span.end, within.end)])
    .filter(([start, end]) => end > start);
}

/** One frame's time split between the kinds of stage in it: a stretch that
 *  several ran in is shared evenly, and one that a single kind ran in is its. */
function shares(kinds) {
  const edges = [...kinds].flatMap(([key, found]) => found.flatMap((child) => clipped(
    [child], child.parent.span).flatMap(([start, end]) => [[start, key, 1], [end, key, -1]])));
  edges.sort((a, b) => a[0] - b[0]);
  const given = new Map([...kinds.keys()].map((key) => [key, 0]));
  const open = new Map();
  let last = 0;
  for (const [at, key, step] of edges) {
    for (const other of open.keys()) given.set(other, given.get(other) + (at - last) / open.size);
    last = at;
    const now = (open.get(key) ?? 0) + step;
    if (now === 0) open.delete(key); else open.set(key, now);
  }
  return given;
}

function numbers(perFrame) {
  const sorted = [...perFrame].sort((a, b) => a - b);
  return {
    seenIn: sorted.length,
    median: percentile(sorted, 50),
    p95: sorted.length >= P95_FRAMES ? percentile(sorted, 95) : null,
  };
}

/* By name, as FlameGraph draws: time already is the width, and a stage that
   keeps its place can be found again in the next recording. */
function byName(a, b) {
  if (a.name !== b.name) return a.name < b.name ? -1 : 1;
  return a.lane < b.lane ? -1 : 1;
}

/** The spans that can be laid over one another as frames: each that ended and
 *  that nothing holds. */
export function roots(spans) {
  return nodes(spans).filter(({ span, parent }) => parent === null && !span.cut);
}

/** Every one of `roots` named `rootName`, laid over one another; `null` if none.
 *
 *  `mean` is time per frame over ALL the frames and is what a box's width is,
 *  because means add up and medians do not. `median` and `p95` cover the
 *  `seenIn` frames the stage happened in. `self` is the part of `mean` no
 *  child covers, and a child's `share` its part of the rest: children that ran
 *  at the same time share that time, so `self` and the shares add up to `mean`. */
export function flame(spans, rootName) {
  const frames = roots(spans).filter((node) => node.span.name === rootName);
  if (frames.length === 0) return null;
  const count = frames.length;

  // `instances` is one entry a frame: that frame's spans of this name here.
  const gather = (name, lane, instances) => {
    const lengths = instances.map((list) => busy(
      list.map((node) => [node.span.start, node.span.end])));
    const alone = instances.map((list) => busy(list.map((n) => [n.span.start, n.span.end]))
      - busy(list.flatMap((node) => clipped(node.children, node.span))));
    const kinds = new Map();
    const shared = new Map();
    for (const list of instances) {
      const here = new Map();
      for (const child of list.flatMap((node) => node.children)) {
        const key = `${child.span.lane}\n${child.span.name}`;
        if (!here.has(key)) here.set(key, []);
        here.get(key).push(child);
      }
      for (const [key, found] of here) {
        if (!kinds.has(key)) kinds.set(key, []);
        kinds.get(key).push(found);
      }
      for (const [key, ms] of shares(here)) shared.set(key, (shared.get(key) ?? 0) + ms);
    }
    const total = lengths.reduce((sum, length) => sum + length, 0);
    return {
      name, lane, total, mean: total / count,
      self: alone.reduce((sum, length) => sum + length, 0) / count,
      ...numbers(lengths),
      children: [...kinds].map(([key, found]) => {
        const [childLane, childName] = key.split("\n");
        return { ...gather(childName, childLane, found), share: shared.get(key) / count };
      }).sort(byName),
    };
  };
  return {
    ...gather(rootName, frames[0].span.lane, frames.map((node) => [node])),
    frames: count,
  };
}

/** How wide to draw each child in `room`, the width its parent was drawn. */
export function widths(node, room) {
  return node.children.map((child) => (node.mean > 0 ? room * child.share / node.mean : 0));
}

/** What `flame` draws, as FlameGraph's folded stacks: a line for each stack,
 *  its frames joined by ";", then a space and its own time a frame in whole
 *  microseconds. `tools/flame_svg.py` draws the file, or two as a difference.
 *
 *  A stack that rounds to 0 has no line. */
export function folded(spans, rootName) {
  const root = flame(spans, rootName);
  if (root === null) return "";
  const own = new Map();
  // `room` is the time this box is as wide as: its mean, less what it shares.
  const walk = (node, above, room) => {
    // A ";" would read as two frames, and a last word of digits as a count.
    const stack = above + node.name.replaceAll(";", ",").replace(/ (?=\d+(\.\d*)?$)/, "_");
    const rooms = widths(node, room);
    own.set(stack, (own.get(stack) ?? 0) + (node.mean > 0 ? room * node.self / node.mean : 0));
    node.children.forEach((child, i) => walk(child, `${stack};`, rooms[i]));
  };
  walk(root, "", root.mean);
  return [...own].map(([stack, ms]) => [stack, Math.round(ms * 1000)])
    .filter(([, us]) => us > 0).map(([stack, us]) => `${stack} ${us}\n`).sort().join("");
}

/** The smallest step this clock is seen to take. Browsers round theirs, so
 *  nothing shorter than this can be told from nothing. */
export function clockStep(now = sharedNow) {
  let least = Infinity;
  for (let i = 0; i < 20; i += 1) {
    const before = now();
    let after = now();
    while (after === before) after = now();
    least = Math.min(least, after - before);
  }
  return least;
}

/** A length as a person reads it; one below the clock's step is never a 0. */
export function readable(ms, step) {
  if (ms === null || ms === undefined) return "not measured";
  if (ms < step) return `under ${step >= 0.1 ? step.toFixed(1) : step.toPrecision(1)} ms`;
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)} s`;
  if (ms >= 100) return `${ms.toFixed(0)} ms`;
  return `${ms.toFixed(ms >= 10 ? 1 : 2)} ms`;
}

/** One line a stage, slowest median of its own time first, then what is missing.
 *
 *  `self` is time in the stage and in nothing it is made of, so the first line
 *  is a place to look and not only the outermost box. `expected` is
 *  `{name: why it may be missing}`. */
export function stages(spans, expected = {}) {
  const found = new Map();
  let cut = 0;
  for (const node of nodes(spans)) {
    if (node.span.cut) {
      cut += 1;
      continue;
    }
    const key = `${node.span.lane}\n${node.span.name}`;
    if (!found.has(key)) found.set(key, { lengths: [], alone: [] });
    const length = node.span.end - node.span.start;
    found.get(key).lengths.push(length);
    found.get(key).alone.push(length - busy(clipped(node.children, node.span)));
  }
  const rows = [...found].map(([key, { lengths, alone }]) => {
    const [lane, stage] = key.split("\n");
    return {
      stage, lane, ...numbers(lengths), self: numbers(alone),
      selfTotal: alone.reduce((sum, length) => sum + length, 0),
    };
  }).sort((a, b) => b.selfTotal - a.selfTotal);
  const seen = new Set(rows.map((row) => row.stage));
  for (const [stage, why] of Object.entries(expected)) {
    if (!seen.has(stage)) rows.push({ stage, notMeasured: why });
  }
  return { rows, cut };
}

/** The recording in Chrome's Trace Event format, which chrome://tracing,
 *  Perfetto and speedscope open from a file. Times there are microseconds. */
export function chromeTrace(recorder, notMeasured = {}) {
  const events = [];
  const us = (ms) => Math.round((ms - recorder.began) * 1000 * 10) / 10;
  let thread = 0;
  for (const { lane, title, rows } of timeline(recorder.spans)) {
    for (const [row, spans] of threadsOf(rows, SIDE_BY_SIDE.has(lane)).entries()) {
      thread += 1;
      events.push({
        ph: "M", name: "thread_name", pid: 1, tid: thread, ts: 0,
        args: { name: row === 0 ? title : `${title} (at the same time, ${row + 1})` },
      }, { ph: "M", name: "thread_sort_index", pid: 1, tid: thread, ts: 0,
        args: { sort_index: thread } });
      for (const span of spans) {
        events.push({
          ph: "X", cat: "openhardware", name: span.name, pid: 1, tid: thread,
          ts: us(span.start), dur: Math.round((span.end - span.start) * 10000) / 10,
          args: { ...span.args, ...(span.cut ? { cut_by_stopping: true } : {}) },
        });
      }
    }
  }
  return {
    traceEvents: events,
    displayTimeUnit: "ms",
    otherData: { not_measured: notMeasured, stopped_because_full: recorder.full },
  };
}

/* A viewer nests a thread's events by containment, so a thread may hold only
   spans that nest. Rows that do are one thread; an overlap starts another. */
function threadsOf(rows, sideBySide) {
  const threads = [];
  for (const span of rows.flat().sort((a, b) => a.start - b.start || b.end - a.end)) {
    let placed = false;
    for (const thread of threads) {
      while (thread.open.length && thread.open.at(-1).end <= span.start) thread.open.pop();
      if (thread.open.length === 0
          || (!sideBySide && thread.open.at(-1).end >= span.end)) {
        thread.open.push(span);
        thread.spans.push(span);
        placed = true;
        break;
      }
    }
    if (!placed) threads.push({ open: [span], spans: [span] });
  }
  return threads.map((thread) => thread.spans);
}
