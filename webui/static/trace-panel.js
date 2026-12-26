/* OpenHardware - the Timing panel: record a run, and see where its time went.
 *
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 *
 * `trace.js` does the arithmetic and `trace-seams.js` puts the spans round the
 * page; this is the buttons and the drawings (OH-680). `board3d.js` finds the
 * recorder as `window.openHardwareTrace`, and works the same without one.
 */

import { chromeTrace, clockStep, flame, folded, LANES, P95_FRAMES, readable,
  Recorder, roots, sharedNow, stages, timeline, widths } from "./trace.js";
import { EXPECTED, NEVER, timeThePage } from "./trace-seams.js";

const $ = (id) => document.getElementById(id);

const recorder = new Recorder();
timeThePage(window, recorder);
window.openHardwareTrace = recorder;

const ROW = 18;
const LANE_TITLE = 18;
const AXIS = 20;
// Below this share of the drawing a box is a line nobody can point at.
const LEAST_WIDTH = 0.2;

// The clock's step in this browser, measured at the first Stop.
let step = null;
let lanes = [];
// The part of the recording the timeline shows, in the recorder's time.
let shown = [0, 1];

const length = (ms) => readable(ms, step);

function element(tag, className, text) {
  const made = document.createElement(tag);
  if (className) made.className = className;
  if (text !== undefined) made.textContent = text;
  return made;
}

// --- recording ----------------------------------------------------------------

function record() {
  if (recorder.on) {
    recorder.stop();
    showRecording();
    return;
  }
  recorder.start();
  $("timing-record").textContent = "Stop recording";
  $("timing-save").disabled = true;
  $("timing-result").hidden = true;
  $("timing-status").textContent = "Recording. Build, load or run something, then stop.";
}

/* The limit stops a recording in the middle of whatever was being timed, so it
   is shown after that. Unless Record was pressed again before. */
recorder.onfull = () => setTimeout(() => {
  if (!recorder.on) showRecording();
});

function showRecording() {
  $("timing-record").textContent = "Record";
  if (recorder.spans.length === 0) {
    $("timing-status").textContent = "Nothing happened while it recorded.";
    return;
  }
  step ??= clockStep(sharedNow);
  $("timing-save").disabled = false;
  $("timing-result").hidden = false;
  lanes = timeline(recorder.spans);
  shown = [recorder.began, recorder.ended];
  fillLegend();
  drawTimeline();
  fillRoots();
  drawFlame();
  fillStages();
}

/** Only who was in this recording: one build has a server, the other Workers. */
function fillLegend() {
  $("timing-legend").replaceChildren(...lanes.map(({ lane, title }) => {
    const key = element("li", "lane-key", title);
    key.dataset.lane = lane;
    return key;
  }));
}

function save() {
  download("openhardware-trace.json", "application/json",
    JSON.stringify(chromeTrace(recorder, { ...NEVER, ...missing() })));
}

/** The flame graph as it is drawn: the picked frames and no others. */
function saveStacks() {
  download("openhardware-stacks.folded", "text/plain",
    folded(recorder.spans, $("timing-root").value));
}

function download(name, type, text) {
  const link = element("a");
  link.href = URL.createObjectURL(new Blob([text], { type }));
  link.download = name;
  link.click();
  // Not at once: some browsers read it only after the click has been handled.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

function missing() {
  const { rows } = stages(recorder.spans, EXPECTED);
  return Object.fromEntries(rows.filter((row) => row.notMeasured)
    .map((row) => [row.stage, row.notMeasured]));
}

// --- one run, in order --------------------------------------------------------

/** Each row of the timeline: where it is drawn and what is in it. */
function layOut() {
  const rows = [];
  let top = AXIS;
  for (const { lane, title, rows: tracks } of lanes) {
    rows.push({ title, top });
    top += LANE_TITLE;
    for (const spans of tracks) {
      rows.push({ lane, spans, top });
      top += ROW;
    }
    top += 6;
  }
  return { rows, height: top };
}

function colours() {
  const style = getComputedStyle($("timing"));
  const read = (name) => style.getPropertyValue(name).trim();
  return {
    ink: read("--ink"), muted: read("--muted"), line: read("--line"),
    lanes: Object.fromEntries(Object.keys(LANES).map((lane) => [lane,
      { edge: read(`--lane-${lane}`), fill: read(`--lane-${lane}-fill`) }])),
  };
}

/** A round step that puts about `count` marks in `room`. */
function markEvery(room, count) {
  const rough = room / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  return [1, 2, 5, 10].map((times) => times * power).find((each) => each >= rough);
}

function drawTimeline() {
  const canvas = $("timing-line");
  const wide = canvas.parentElement.clientWidth;
  if (!wide || lanes.length === 0) return;
  const { rows, height } = layOut();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(wide * ratio);
  canvas.height = Math.round(height * ratio);
  canvas.style.height = `${height}px`;
  const pen = canvas.getContext("2d");
  pen.scale(ratio, ratio);
  const paint = colours();
  const font = getComputedStyle(canvas).fontFamily;
  const [from, to] = shown;
  const at = (time) => ((time - from) / (to - from)) * wide;

  pen.font = `11px ${font}`;
  pen.textBaseline = "middle";
  const each = markEvery(to - from, Math.max(2, wide / 110));
  const first = Math.ceil((from - recorder.began) / each) * each;
  for (let time = first; time <= to - recorder.began; time += each) {
    const x = at(recorder.began + time);
    pen.fillStyle = paint.line;
    pen.fillRect(Math.round(x), AXIS - 4, 1, height - AXIS);
    pen.fillStyle = paint.muted;
    const mark = each >= 100 ? `${Number((time / 1000).toPrecision(6))} s`
      : `${Number(time.toPrecision(6))} ms`;
    if (x + pen.measureText(mark).width < wide) pen.fillText(mark, x + 3, 8);
  }

  for (const row of rows) {
    if (row.title) {
      pen.fillStyle = paint.muted;
      pen.font = `600 12px ${font}`;
      pen.fillText(row.title, 4, row.top + LANE_TITLE / 2);
      pen.font = `11px ${font}`;
      continue;
    }
    const { edge, fill } = paint.lanes[row.lane];
    let drawnTo = -1;
    for (const span of row.spans) {
      if (span.end < from || span.start > to) continue;
      const left = Math.max(at(span.start), 0);
      const right = Math.min(at(span.end), wide);
      // Thousands of spans fit in one pixel; one of them is enough to see.
      if (right <= drawnTo) continue;
      const width = Math.max(right - left - (right - left > 4 ? 1 : 0), 1);
      drawnTo = left + width;
      pen.fillStyle = width > 3 ? fill : edge;
      pen.fillRect(left, row.top, width, ROW - 2);
      if (width <= 3) continue;
      pen.fillStyle = edge;
      pen.fillRect(left, row.top, 2, ROW - 2);
      if (width > 24 && pen.measureText(span.name).width < width - 10) {
        pen.fillStyle = paint.ink;
        pen.fillText(span.name, left + 6, row.top + ROW / 2 - 1);
      }
    }
  }
  $("timing-shown").textContent = `Showing ${length(to - from)} of `
    + `${length(recorder.ended - recorder.began)}`;
}

/** Zoom by `factor` about `middle`, a share of the drawing's width. */
function zoom(factor, middle = 0.5) {
  const [from, to] = shown;
  const whole = recorder.ended - recorder.began;
  const room = Math.min(Math.max((to - from) * factor, 0.01), whole);
  move(from + (to - from) * middle - room * middle, room);
}

function move(from, room) {
  const start = Math.min(Math.max(from, recorder.began), recorder.ended - room);
  shown = [start, start + room];
  drawTimeline();
}

function spanAt(event) {
  const box = $("timing-line").getBoundingClientRect();
  const y = event.clientY - box.top;
  const row = layOut().rows.find((each) => each.spans
    && y >= each.top && y < each.top + ROW);
  if (!row) return null;
  const perPixel = (shown[1] - shown[0]) / box.width;
  const time = shown[0] + (event.clientX - box.left) * perPixel;
  // Two pixels either side, or a short span could not be pointed at.
  return row.spans.find((span) => time >= span.start - 2 * perPixel
    && time <= span.end + 2 * perPixel) ?? null;
}

function tell(tip, lines, event, within) {
  tip.replaceChildren(...lines.map((line, i) => element("div", i ? "" : "tip-name", line)));
  tip.hidden = false;
  const box = within.getBoundingClientRect();
  const x = Math.min(event.clientX - box.left + 12, box.width - tip.offsetWidth - 4);
  tip.style.left = `${Math.max(x, 0)}px`;
  tip.style.top = `${event.clientY - box.top + 16}px`;
}

function tellSpan(event) {
  const tip = $("timing-line-tip");
  const span = spanAt(event);
  if (span === null) {
    tip.hidden = true;
    return;
  }
  const lines = [span.name,
    `${LANES[span.lane]}: ${length(span.end - span.start)}, `
      + `${length(span.start - recorder.began)} in`];
  if (span.args?.placed_within_ms !== undefined) {
    lines.push(`On its own clock: placed here to within ${length(span.args.placed_within_ms)}`);
  }
  if (span.args?.failed) lines.push("It failed");
  if (span.args?.status) lines.push(`Answered ${span.args.status}`);
  if (span.cut) lines.push("Still open when recording stopped, so longer than this");
  tell(tip, lines, event, $("timing-line").parentElement);
}

function watchTimeline() {
  const canvas = $("timing-line");
  let held = null;
  canvas.addEventListener("pointerdown", (event) => {
    held = { x: event.clientX, from: shown[0] };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointerup", () => { held = null; });
  canvas.addEventListener("pointercancel", () => { held = null; });
  canvas.addEventListener("pointermove", (event) => {
    if (held === null) {
      tellSpan(event);
      return;
    }
    const room = shown[1] - shown[0];
    move(held.from - ((event.clientX - held.x) / canvas.clientWidth) * room, room);
  });
  canvas.addEventListener("pointerleave", () => { $("timing-line-tip").hidden = true; });
  // Only with Ctrl, so that scrolling the page past the drawing still scrolls.
  canvas.addEventListener("wheel", (event) => {
    if (!event.ctrlKey) return;
    event.preventDefault();
    zoom(event.deltaY > 0 ? 1.25 : 0.8, event.offsetX / canvas.clientWidth);
  }, { passive: false });
  canvas.addEventListener("keydown", (event) => {
    const room = shown[1] - shown[0];
    const keys = {
      ArrowLeft: () => move(shown[0] - room / 5, room),
      ArrowRight: () => move(shown[0] + room / 5, room),
      "+": () => zoom(0.5), "=": () => zoom(0.5), "-": () => zoom(2),
      0: () => zoom(Infinity),
    };
    if (!keys[event.key] || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    keys[event.key]();
  });
  $("timing-in").addEventListener("click", () => zoom(0.5));
  $("timing-out").addEventListener("click", () => zoom(2));
  $("timing-all").addEventListener("click", () => zoom(Infinity));
  new ResizeObserver(drawTimeline).observe(canvas.parentElement);
  new MutationObserver(drawTimeline).observe(document.documentElement,
    { attributes: true, attributeFilter: ["data-theme"] });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawTimeline);
}

// --- many frames, over one another --------------------------------------------

/** What can be laid over itself. */
function fillRoots() {
  const counts = new Map();
  for (const { span } of roots(recorder.spans)) {
    if (span.name !== "read the reply") {
      counts.set(span.name, (counts.get(span.name) ?? 0) + 1);
    }
  }
  const pick = $("timing-root");
  const before = pick.value;
  pick.replaceChildren(...[...counts].sort((a, b) => b[1] - a[1]).map(([name, count]) => {
    const option = element("option", "", `${name} (${count})`);
    option.value = name;
    return option;
  }));
  const wanted = [before, "board tick"].find((name) => counts.has(name));
  if (wanted) pick.value = wanted;
}

// Each box drawn: the one it is part of, and its own parts from left to right.
const around = new Map();

function drawFlame() {
  const into = $("timing-flame");
  const name = $("timing-root").value;
  const root = name ? flame(recorder.spans, name) : null;
  into.replaceChildren();
  around.clear();
  $("timing-save-stacks").disabled = root === null;
  if (root === null) {
    $("timing-frames").textContent = "Nothing ended while it recorded.";
    into.style.height = "0";
    return;
  }
  let deepest = 0;
  let narrow = 0;
  const place = (node, left, room, depth, above) => {
    if (room < LEAST_WIDTH) {
      narrow += 1;
      return;
    }
    deepest = Math.max(deepest, depth);
    // One letter of a name says less than none; pointing at the box says it all.
    const box = element("div", "flame-box", room / 100 * into.clientWidth < 40 ? "" : node.name);
    box.dataset.lane = node.lane;
    // One stop for Tab, and the arrows from there: see `watchFlame`.
    box.tabIndex = above === null ? 0 : -1;
    box.setAttribute("role", "treeitem");
    box.setAttribute("aria-level", depth + 1);
    around.set(box, { above, below: [] });
    if (above !== null) around.get(above).below.push(box);
    box.style.left = `${left}%`;
    box.style.width = `${room}%`;
    box.style.top = `${depth * 26}px`;
    const facts = [node.name, ...flameFacts(node, root.frames)];
    box.setAttribute("aria-label", facts.join(". "));
    box.addEventListener("pointermove", (event) => {
      tell($("timing-flame-tip"), facts, event, into.parentElement);
    });
    box.addEventListener("focus", () => {
      const at = box.getBoundingClientRect();
      tell($("timing-flame-tip"), facts, { clientX: at.left, clientY: at.top + 12 },
        into.parentElement);
    });
    for (const gone of ["pointerleave", "blur"]) {
      box.addEventListener(gone, () => { $("timing-flame-tip").hidden = true; });
    }
    into.append(box);
    let next = left;
    const rooms = widths(node, room);
    node.children.forEach((child, i) => {
      place(child, next, rooms[i], depth + 1, box);
      next += rooms[i];
    });
  };
  place(root, 0, 100, 0, null);
  into.style.height = `${(deepest + 1) * 26}px`;
  $("timing-frames").textContent = `${root.frames} frame${root.frames === 1 ? "" : "s"}, `
    + `median ${length(root.median)}, p95 ${p95(root)}. A box is as wide as its mean `
    + `time a frame; stages that ran at once share theirs.${narrow ? ` ${narrow} too narrow to draw; the table has them.` : ""}`;
}

/** Arrow keys go to the box that is there: down into a stage, up out of it. */
function watchFlame() {
  $("timing-flame").addEventListener("keydown", (event) => {
    const here = around.get(event.target);
    if (!here || event.ctrlKey || event.metaKey || event.altKey) return;
    const beside = here.above === null ? [] : around.get(here.above).below;
    const at = beside.indexOf(event.target);
    const keys = { ArrowUp: here.above, ArrowDown: here.below[0],
      ArrowLeft: beside[at - 1], ArrowRight: beside[at + 1] };
    if (!Object.hasOwn(keys, event.key)) return;
    event.preventDefault();
    const next = keys[event.key];
    if (!next) return;
    for (const box of around.keys()) box.tabIndex = -1;
    next.tabIndex = 0;
    next.focus();
  });
}

function p95({ p95: value }) {
  return value === null ? `needs ${P95_FRAMES} of them` : length(value);
}

function flameFacts(node, frames) {
  return [
    `${LANES[node.lane]}, in ${node.seenIn} of ${frames} frames`,
    `Median ${length(node.median)}, p95 ${p95(node)}`,
    `Mean ${length(node.mean)} a frame, ${length(node.self)} of it in nothing below`,
  ];
}

// --- every stage --------------------------------------------------------------

function fillStages() {
  const { rows, cut } = stages(recorder.spans, { ...EXPECTED, ...NEVER });
  const measured = rows.filter((row) => !row.notMeasured);
  $("timing-stages").replaceChildren(...rows.map((row) => {
    const line = element("tr");
    const name = element("th", "", row.stage);
    name.scope = "row";
    line.append(name);
    if (row.notMeasured) {
      const why = element("td", "hint", `Not measured: ${row.notMeasured}.`);
      why.colSpan = 7;
      line.append(why);
      return line;
    }
    const lane = element("td");
    const key = element("span", "lane-key", LANES[row.lane]);
    key.dataset.lane = row.lane;
    lane.append(key);
    line.append(lane);
    for (const value of [length(row.selfTotal), length(row.self.median), p95(row.self),
      length(row.median), p95(row), String(row.seenIn)]) {
      line.append(element("td", "number", value));
    }
    return line;
  }));
  const said = [`${length(recorder.ended - recorder.began)} recorded.`];
  if (measured.length) {
    said.push(`Most time: ${measured[0].stage}, ${length(measured[0].selfTotal)} of its own.`);
  }
  if (cut) said.push(`${cut} still open at the end, in no number here.`);
  if (recorder.full) said.push("It stopped by itself: it holds no more spans than this.");
  $("timing-status").textContent = said.join(" ");
}

$("timing-record").addEventListener("click", record);
$("timing-save").addEventListener("click", save);
$("timing-save-stacks").addEventListener("click", saveStacks);
$("timing-root").addEventListener("change", drawFlame);
watchTimeline();
watchFlame();
