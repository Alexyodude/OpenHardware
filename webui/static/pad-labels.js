// SPDX-License-Identifier: MIT
// Where each pad's name goes on a board drawn without a model (OH-384).
//
// Pure geometry in the pin view's own pixels: no three.js and no DOM, so
// `tests/webui/test_pad_labels.py` runs this very file under node. A name is
// placed only where it covers no pad and no other name and stays on the
// board; one that fits nowhere is left off the picture and returned in
// `missed`, never drawn over its neighbour. The table beside the canvas names
// every pad either way.

//: Letter heights tried, largest first, in pin-view pixels (8 to a mm).
const HEIGHTS = [11, 9, 7, 5.5];

//: Clear space kept around a pad, a name and the board's edge, in pixels.
const GAP = 1.5;

//: Two pads within this of the same x or y are in one row, in pixels.
const ROW = 4;

function overlaps(a, b) {
  return a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
}

//: What KiCad calls a net its author did not name: a component and a pad, not
//: a name for the pin, so it is never drawn as one.
const UNNAMED_NET = /^(unconnected|Net)-\(/;

/** The name as stated, then its first word: "IO8/SDA (STEMMA)", "IO8".
 *  `{slash}` is KiCad's escape for "/", and is drawn as what it stands for; a
 *  leading "/" is the sheet its net is on, "/SDA", and no part of the name. */
function spellings(label) {
  if (UNNAMED_NET.test(label)) return [];
  const name = label.replace(/^\//, "").replaceAll("{slash}", "/");
  const first = name.split(/[\s/\\(,]/)[0];
  return first && first !== name ? [name, first] : [name];
}

/** A name in plain and overlined runs: KiCad's `~{RST}` is RST with a bar
 *  over it, the active-low mark, and so is EAGLE's `!RST!`, whose closing
 *  mark may be left off at the end. */
function runsOf(name) {
  return name.split(/(~\{[^}]*\}|![^!]+!?)/).filter(Boolean).map((run) =>
    /^(~\{|!.)/.test(run)
      ? { text: run.replace(/^(~\{|!)|[}!]$/g, ""), over: true }
      : { text: run, over: false });
}

/** The box a name takes when it runs from `pad` toward `(dx, dy)`. */
function boxOf(pad, dx, dy, long, height, radius) {
  const near = radius + GAP;
  const far = near + long;
  const half = height / 2;
  return dx
    ? { x0: Math.min(dx * near, dx * far) + pad.x, x1: Math.max(dx * near, dx * far) + pad.x,
        y0: pad.y - half, y1: pad.y + half }
    : { x0: pad.x - half, x1: pad.x + half,
        y0: Math.min(dy * near, dy * far) + pad.y, y1: Math.max(dy * near, dy * far) + pad.y };
}

/**
 * Place the names of one face's pads.
 *
 * `measure(text, height)` is the width of `text` in pixels at that letter
 * height. Returns `{placed, missed}`: each placed name has its `text`, the
 * `runs` of it that are plain and overlined, its centre, its `height` and
 * whether it is `upright` (turned a quarter); `missed` lists the labels that
 * fit nowhere and the ones KiCad made up for a net with no name.
 */
export function placeLabels(pads, width, height, radius, measure) {
  const discs = pads.map((pad) => ({
    x0: pad.x - radius, x1: pad.x + radius, y0: pad.y - radius, y1: pad.y + radius }));
  const taken = [];
  const placed = [];
  const missed = [];
  for (const pad of pads) {
    // Names run across a row, not along it, and inward before outward.
    const column = pads.filter((other) => Math.abs(other.x - pad.x) < ROW).length;
    const row = pads.filter((other) => Math.abs(other.y - pad.y) < ROW).length;
    const inX = pad.x < width / 2 ? 1 : -1;
    const inY = pad.y < height / 2 ? 1 : -1;
    const across = [[inX, 0], [-inX, 0]];
    const along = [[0, inY], [0, -inY]];
    const ways = column >= row ? [...across, ...along] : [...along, ...across];

    let found = null;
    for (const name of spellings(pad.label)) {
      const runs = runsOf(name);
      const text = runs.map((run) => run.text).join("");
      for (const size of HEIGHTS) {
        const long = measure(text, size);
        for (const [dx, dy] of ways) {
          const box = boxOf(pad, dx, dy, long, size, radius);
          if (box.x0 < GAP || box.y0 < GAP
              || box.x1 > width - GAP || box.y1 > height - GAP) continue;
          if (discs.some((disc) => overlaps(box, disc))) continue;
          if (taken.some((other) => overlaps(box, other))) continue;
          found = { text, runs, height: size, upright: !dx, box,
                    x: (box.x0 + box.x1) / 2, y: (box.y0 + box.y1) / 2 };
          break;
        }
        if (found) break;
      }
      if (found) break;
    }
    if (!found) { missed.push(pad.label); continue; }
    taken.push(found.box);
    placed.push({ pin: pad.pin, ...found });
  }
  return { placed, missed };
}
