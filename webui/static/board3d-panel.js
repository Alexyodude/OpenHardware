// OpenHardware — the pin panel: what it fetches, and what it says when it cannot.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## Why this is a second file and not the bottom of board3d.js
//
// `board3d.js` knows three.js and knows nothing about this page. This knows
// the page and does not import three.js at the top level. That split is what
// lets a browser with no WebGL, or a vendored three.js that failed to parse,
// still get the table -- the numbers are the part somebody debugging a sketch
// actually needs, and losing them because a canvas could not be created would
// be the worst possible trade.
//
// ## Why it attaches to `window` rather than being imported
//
// `emulator.js` is a classic script, not a module, and making it one would
// mean touching every function in a 45 KB file to no end. So this module
// publishes two functions on `window.boardPins` and `emulator.js` calls them
// with `?.` -- which means a page where this file failed to load behaves
// exactly as it did before it existed.

const CANVAS = "board-pins-canvas";
const ROWS = "board-pins-rows";
const NOTE = "board-pins-note";
const FALLBACK = "board-pins-fallback";
const MENU = "bench-menu";
const TREE = "bench-tree";
const BENCH_LIST = "bench-list";
const UNWIRE = "bench-clear";
const BENCH_NOTE = "bench-note";

//: Where `tools/import_3d_model.py` writes which board it has a model for.
const MODEL_INDEX = "/models/index.json";

//: What the caption says, and it is the honest-degradation rule in two
//: sentences rather than one.
//:
//: **The static text in `emulator.html` said "a footprint, extruded -- not a
//: model of the board" and was true of every board when OH-30 wrote it.** It
//: stopped being true of nine of them, and a page that goes on disclaiming a
//: model it is now showing is wrong in the same direction as one that claims a
//: model it has not got: both leave a reader unable to tell which they are
//: looking at, which is the only thing the sentence was ever for.
//: What the caption says when there is no board to caption.
//:
//: **The load address is named because that is the step people miss.** A raw
//: `.bin` carries no addresses, so it is refused without one, and "Load" then
//: does nothing visible while the reason sits in a field further up the page.
//: ELF, UF2 and Intel HEX say where they belong and the field is ignored.
//:
//: Written as a caption rather than as an error, because nothing has gone
//: wrong: this is the panel saying what it is waiting for, in the place the
const WAITING =
  "Nothing is loaded yet, so there is no board to draw. Pick one above, " +
  "choose a compiled image, and it appears here — a raw .bin also needs the " +
  "load address beside it, because a .bin cannot say where it belongs.";

//: The note where a pick's pins request got no answer (OH-560).
const LOST = "could not fetch the board's pins";

//: What each state reads as in the table. The 3D view paints the same four
//: from the same stylesheet; this spells them because a colour alone is not a
//: readable answer, and one of the four is not a state at all.
//:
//: `unknown` is missing on purpose -- see `unknownWords` below, because it is
//: the one state that needs two different sentences.
const WORDS = {
  high: "high",
  low: "low",
  input: "input",
};

//: The two ways a pad can be `unknown`, and they are not the same fact.
//:
//: **Found in a browser and by nothing else** (2026-08-26): a `Serial` sketch
//: on an Arduino Uno makes pins 0 and 1 `unknown`, because the USART has taken
//: PD0 and PD1 and the direction register has no trace of it. The row then
//: read `1 | PD1 | not modelled`, which contradicts itself -- the pin is named
//: in the same row that says nothing models it. Every assertion passed: the
//: state really was `unknown`, and the words were what was wrong.
//:
//: `modelled` is the discriminator, and `chip_pin` is not (OH-172).
//: `webui/api.py` sets `modelled` where the board's own level reader answers
//: under the pad's name. `chip_pin` is only the caption in the Chip pin
//: column: a board with no module captions its pads from its own file, and
//: nothing reads them, so a chip pin is no evidence that a level could be.
const NOT_MODELLED = "not modelled";
const IN_USE = "in use elsewhere";
//: The third sentence (OH-164), and it is about there being no program rather
//: than about the pin. Both of the others are claims about a RUNNING one --
//: nothing models this pin, or something running has taken it -- and a board
//: you have picked and not loaded satisfies neither. It read as `IN_USE`,
//: which told you 22 of an Uno's 32 pads were in use while nothing was using
//: anything.
const NOTHING_RUNNING = "no program running";

/**
 * Which of the three sentences an `unknown` pad gets.
 *
 * **Order matters and this is the order.** A pin no module knows is "not
 * modelled" whether or not a program is running, because that is a permanent
 * fact about the board description; only the OTHER branch is about the
 * moment. So a picked board's unmodelled pads keep the words they had, and
 * only the pads that could have been answered for change.
 *
 * `readLevels` comes from the view rather than from the pad, because it is a
 * fact about the fetch and not about any one pin. Working it out here from
 * `unknown === pads.length` would be a guess that is also true of a loaded
 * program driving nothing, which is OH-121's re-derivation all over again.
 *
 * A pad without `modelled` reads as not modelled: a view that does not say
 * something reads the pin has not vouched for a level.
 */
function unknownWords(pad, readLevels) {
  if (pad.modelled !== true) return NOT_MODELLED;
  return readLevels ? IN_USE : NOTHING_RUNNING;
}

/**
 * What a pad under PWM says: the counter ticks it is high, out of the ticks
 * in one period, and the same as a percentage (OH-437).
 *
 * The state beside it is still `unknown`, because a duty is not a level, and
 * `circuit.js` must go on refusing to solve a part wired to it.
 */
function dutyWords([high, period]) {
  return `PWM ${high}/${period} (${(100 * high / period).toFixed(1)}%)`;
}

let scene = null;      // the board3d module, once it has loaded
let layout = null;     // the last /api/board/pins answer

//: Which board was last brought into view, so it is brought once and not on
//: every poll. See `reload`, which is called on a timer while a board runs.
let shown = null;

//: The board on the canvas, or null. `layout` is not it: that is set before the
//: drawing is, while the canvas may still hold the board before.
let onCanvas = null;

//: The pick the table and the note are about.
let about = "";
let models = null;     // the model index, fetched once and remembered

//: The newest `/api/board/state` answer, whole, because its `board` says whose
//: pins and parts it carries. `devices` in it is the parts on that board's I2C
//: bus by the id the bench gave each (`Mcp9808.view()` in `webui/devices/`). A
//: part the bench has not got onto the bus is absent, and the row says so
//: rather than showing a reading it has not got.
let reported = null;

//: The temperature field and the served line of each device row as the bench
//: was last drawn, by part id. A state poll repaints the bench many times a
//: second, so a field being edited must be recognised and left standing (see
//: `renderBench`), and its line refreshed in place.
const celsiusFields = new Map();
const servedLines = new Map();

//: The pointers that are down, by id, and whether a rebuild of the bench was
//: put off because one was. A field losing focus rebuilds the bench it had
//: frozen, and the press that took the focus may be on "remove" or an unwire
//: cross in that bench: replaced between the press and its release, the click
//: would land on a node that is gone. A set and not a flag, so that with two
//: fingers down the first one up does not end the press.
const pressing = new Set();
let rebuildOwed = false;

//: The state requests the panel has sent, and the newest of them answered, so
//: that an answer to an older one that lands after a newer one is dropped.
let asked = 0;
let landed = 0;

//: How many `reload`s are waiting for a board's pins, so that a poll does not
//: ask for the same ones again.
let reloading = 0;

//: The pins requests sent, and the newest of them answered with pins.
let sent = 0;
let answered = 0;

//: Whether the last `reload` got no pins for the picked board, so that the
//: next poll asks for them again (OH-512).
let unfetched = false;

/** Rebuild the bench, but not under a pointer that is down: in Chrome a
 *  field's "change" fires inside the focus change that a press caused. */
function rebuildSoon() {
  if (pressing.size) rebuildOwed = true;
  else renderBench();
}

//: What Register 5-7's two bits make one step of TA, in degrees C
//: (DS25095A p.29). The panel states the step so a temperature typed at a
//: finer grain than the register's visibly reads back coarser.
const RESOLUTION_STEPS = [0.5, 0.25, 0.125, 0.0625];

/** Which board has a vendor model, from `models/index.json`.
 *
 * Fetched once and remembered **including the failure**: a checkout that has
 * not run `tools/import_3d_model.py` has no such file, and asking for it again
 * on every board change would put a 404 in the console for each.
 */
function modelIndex() {
  if (models === null) {
    models = fetch(MODEL_INDEX)
      .then((response) => (response.ok ? response.json() : { boards: {} }))
      .catch(() => ({ boards: {} }));
  }
  return models;
}


const $ = (id) => document.getElementById(id);

/** Load three.js and the renderer, once, and only if a board wants drawing. */
async function renderer() {
  if (scene !== null) return scene;
  try {
    scene = await import("/board3d.js");
    scene.mount($(CANVAS));
  } catch (error) {
    // **Reported in the page, not only in the console.** A blank rectangle
    // where a board should be is the kind of thing a person retries three
    // times before opening devtools.
    scene = false;
    const fallback = $(FALLBACK);
    fallback.hidden = false;
    fallback.textContent =
      `The 3D view could not start: ${error}. The table beside it is the same ` +
      `data and does not need WebGL.`;
    $(CANVAS).hidden = true;
  }
  return scene;
}

/**
 * Take back what `model-refused` said, before another board is drawn or the
 * panel draws none (OH-298).
 *
 * **Never the WebGL failure's sentence**, which `renderer` writes into the
 * same paragraph and which stays true for the life of the page: that is the
 * only case where `scene` is false, and before `renderer` has run (`scene`
 * null) no refusal can have been shown.
 */
function hideRefusal() {
  if (!scene) return;
  $(FALLBACK).hidden = true;
  $(FALLBACK).textContent = "";
}

/**
 * Numbered pins first in numeric order -- the pins a sketch drives -- then
 * everything else in natural alphabetical order, digit runs compared as
 * NUMBERS so D10 follows D9 rather than D1 (OH-145).
 *
 * **Self-contained on purpose**: the test that proves D9/BOOT sorts before
 * D10 extracts this function's own text and runs it under node, which it
 * can only do while nothing in here reaches for the DOM or a neighbour.
 */
function pinOrder(a, b) {
  // The tilde is Arduino's PWM mark: part of ~11's LABEL, not of its
  // place -- stripped for ordering only, so ~3 sits between 2 and 4
  // instead of after VIN.
  a = a.replace(/^~/, "");
  b = b.replace(/^~/, "");
  const digits = /^\d+$/;
  if (digits.test(a) !== digits.test(b)) return digits.test(a) ? -1 : 1;
  if (digits.test(a)) return Number(a) - Number(b);
  const at = a.match(/\d+|\D+/g) ?? [];
  const bt = b.match(/\d+|\D+/g) ?? [];
  for (let i = 0; i < Math.max(at.length, bt.length); i += 1) {
    const x = at[i];
    const y = bt[i];
    if (x === undefined || y === undefined) return x === undefined ? -1 : 1;
    const nx = digits.test(x);
    const ny = digits.test(y);
    if (nx !== ny) return nx ? -1 : 1;
    if (nx) {
      if (Number(x) !== Number(y)) return Number(x) - Number(y);
    } else if (x !== y) {
      return x < y ? -1 : 1;
    }
  }
  return 0;
}

/**
 * A chip pin's caption as the runs the Chip pin column draws: plain text,
 * and KiCad's `~{X}` -- X with a bar over it, the active-low mark -- as an
 * overlined run (OH-172's review). The nRF54L15's reset pad is `~{RESET}`
 * in its vendor's footprint, and the table printed the markup raw, beside
 * an Uno's `~11` whose tilde means PWM.
 *
 * Only the markup is read; the caption stays verbatim in the data and in
 * the cell's title. Nothing else is rewritten: `SWDIO_G2` keeps its ball,
 * because what is a ball suffix is a fact about a package, not a spelling.
 * Self-contained, as `pinOrder` is, so a test runs it under node.
 */
function captionParts(text) {
  const parts = [];
  let at = 0;
  for (const found of text.matchAll(/~\{([^}]*)\}/g)) {
    if (found.index > at) parts.push({ text: text.slice(at, found.index), over: false });
    parts.push({ text: found[1], over: true });
    at = found.index + found[0].length;
  }
  if (at < text.length) parts.push({ text: text.slice(at), over: false });
  return parts;
}

function renderTable(pads) {
  const body = $(ROWS);
  body.textContent = "";
  // Read once for the whole table, from the same place `renderCount` reads
  // `layout.pads`: it is a fact about the fetch, so every row shares it. The
  // three callers that pass no pads leave `layout` null and render nothing,
  // so the default never reaches a screen.
  const readLevels = layout?.read_levels ?? false;
  // A sorted COPY: `layout.pads` keeps the vendor's order for the scene and
  // the solver, which never cared. The table is the one place a reader looks
  // a pin UP, and a lookup wants an order -- the C3's own file walks
  // D6, D5, D4, D3, D2, D1, D0, D7 (OH-145).
  for (const pad of [...pads].sort((a, b) => pinOrder(a.label, b.label))) {
    const row = document.createElement("tr");
    row.dataset.state = pad.state;
    row.dataset.pin = pad.pin;

    const label = document.createElement("td");
    label.textContent = pad.label;
    // A pin with no coordinate is on the board rather than on the header, and
    // saying so in the row is the whole reason it is listed at all: the XIAO's
    // user LED is the pin a stock Blink drives, and it is not a pad.
    if (pad.x === null) {
      const aside = document.createElement("span");
      aside.className = "note";
      aside.textContent = " on board";
      label.append(aside);
    }

    const pin = document.createElement("td");
    pin.className = "mono";
    if (pad.chip_pin == null) {
      pin.textContent = "—";
    } else {
      pin.title = pad.chip_pin;
      for (const part of captionParts(pad.chip_pin)) {
        if (!part.over) {
          pin.append(part.text);
          continue;
        }
        const bar = document.createElement("span");
        bar.style.textDecoration = "overline";
        bar.textContent = part.text;
        pin.append(bar);
      }
    }

    const state = document.createElement("td");
    // A duty is the better answer where the board has one, so it goes first.
    // Only `unknown` takes the three-sentence path. Anything else falls back
    // to its own name, which is what makes a state this panel has never heard
    // of show up as itself rather than as one of these sentences.
    if (pad.duty) {
      row.dataset.duty = "";
      state.textContent = dutyWords(pad.duty);
    } else {
      state.textContent = pad.state === "unknown"
        ? unknownWords(pad, readLevels)
        : WORDS[pad.state] ?? pad.state;
    }

    row.append(label, pin, state);
    body.append(row);
  }
}

/** Fetch the layout for the board the picker names, and draw it.
 *
 * **"whatever board is loaded" is what this used to say, and it was the bug.**
 * The pin view existed only after a firmware load, so choosing a board drew
 * nothing at all -- and since this function is the ONLY thing that draws the
 * board, there was no other way for a picked board to appear. OH-89 made the
 * panel say what it was waiting for, which was the right fix to the symptom
 * and left this.
 *
 * The board is named in the request, so the answer is about the board the
 * reader is looking at rather than the one the server happens to be running.
 * `webui/emulator_server.py` merges live levels in when those are the same
 * board and reports every pad as `unknown` when they are not.
 */
async function reload() {
  // Read from the DOM rather than passed in, because all four callers would
  // otherwise have to agree on it -- and a caller that forgot would silently
  // ask about a different board than the one on screen.
  const pick = () => document.getElementById("board-pick")?.value ?? "";
  const picked = pick();
  // **A board the picker has left comes off the canvas before anything is
  // awaited** (OH-477). A state poll that arrived while the new board's pins
  // were being fetched was solved on the old one and posted in its name, to a
  // session that may already run the new one. Its table and note go with it,
  // since the new board's answer may never come (OH-541).
  if (about !== picked) {
    about = picked;
    answered = 0;
    layout = null;
    hideRefusal();
    renderTable([]);
    $(NOTE).textContent = "";
    if (onCanvas !== null) {
      scene.showBoard(null);
      onCanvas = null;
    }
    renderBench();
  }
  if (!picked) {
    unfetched = false;
    // **The cold page used to ask about no board in particular** (OH-142)
    // and collect the 400 the server deliberately answers -- one console
    // error on every fresh load, reported and re-explained in two
    // handoffs. Nothing is picked, so there is nothing to ask: this is the
    // 400 handler's exact outcome without the doomed round-trip.
    // **The waiting sentence goes on the note line** (OH-168). The
    // caption under the canvas was removed with the geometry sentences it
    // carried, and this one is not about geometry: it is the only place
    // the page says why the canvas is blank and what to do about it. The
    // panel's own comments record that silence being reported twice as
    // "no 3D model on 127.0.0.1:8088".
    $(NOTE).textContent = WAITING;
    $(CANVAS).hidden = true;
    return;
  }
  let response, view;
  const mine = ++sent;
  reloading += 1;
  try {
    response = await fetch(
      `/api/board/pins?board=${encodeURIComponent(picked)}`);
    view = response.ok ? await response.json() : null;
  } catch (error) {
    // Not thrown on: the lines below have the next poll ask again (OH-512).
    console.warn(`Could not fetch the board's pins: ${error}`);
  } finally {
    reloading -= 1;
  }
  // Nor is an answer for a board picked before drawn over a later pick's.
  if (pick() !== picked) return;
  // Nor is one asked before the pins in hand: a late failure had the next poll
  // draw the board again, which drops the bench's wires (OH-541).
  if (mine < answered) return;
  unfetched = !view;
  if (view) answered = mine;
  // No answer at all: the panel keeps what it has drawn until one comes. With
  // no pins in hand for this pick and none still asked for, it says why it is
  // empty (OH-560).
  if (view === undefined) {
    if (!answered && mine === sent) $(NOTE).textContent = LOST;
    return;
  }
  if (!response.ok) {
    // **It used to set `layout` and return, saying nothing at all.** The canvas
    // kept its 300 x 150 default, the caption kept whatever it last held, and
    // the page offered no hint that an image has to be loaded before there is
    // a board to draw -- reported twice as "no 3D model on 127.0.0.1:8088",
    // which is exactly what it looks like. The `!view.present` branch below
    // has always spoken; this is the exit that forgot to.
    layout = null;
    hideRefusal();
    renderTable([]);
    // **The waiting sentence goes on the note line** (OH-168). The
    // caption under the canvas was removed with the geometry sentences it
    // carried, and this one is not about geometry: it is the only place
    // the page says why the canvas is blank and what to do about it. The
    // panel's own comments record that silence being reported twice as
    // "no 3D model on 127.0.0.1:8088".
    $(NOTE).textContent = WAITING;
    $(CANVAS).hidden = true;
    return;
  }
  if (!view.present) {
    // The same sentence the console pane uses for a board with no UART, and
    // for the same reason: an empty table reads as a program that has driven
    // nothing, which is a claim about the sketch rather than about the model.
    layout = null;
    hideRefusal();
    renderTable([]);
    $(NOTE).textContent =
      `no header pins in this board description — ${view.note}`;
    $(CANVAS).hidden = true;
    (await renderer()) && scene.showBoard(null);
    return;
  }

  layout = view;
  // Here and at each `layout = null` above, rather than once at the top:
  // `layout` is what the listener checks a refusal against, so a refusal of
  // the last board that arrives during the awaits above is shown and then
  // taken back here, and one that arrives after this line is ignored unless
  // it is this board's. Hidden only at the top, the first kind would stay
  // beside a board that placed its model.
  hideRefusal();
  renderTable(view.pads);
  renderCount();
  $(CANVAS).hidden = false;

  const model = (await modelIndex()).boards?.[view.board] ?? null;

  const drawn = await renderer();
  // `layout` has moved on where the pick left and came back, or a later answer
  // replaced this one (OH-541).
  if (pick() !== picked || layout !== view) return;
  if (drawn) {
    drawn.showBoard(view, model);
    onCanvas = view.board;
  }
  renderBench();

  // **Bring it into view the first time it is drawn, and only then.**
  // Moving the canvas above its caption got it on screen at every width
  // measured except 1366 x 768, where two columns put the whole load-and-run
  // panel above it in the same column and it starts 1,266 px down. Shortening
  // that panel's prose to win a screenful is the trade this repository has
  // refused before, so the board comes to the reader instead.
  //
  // `block: "nearest"` scrolls the least that will do, so a reader who can
  // already see it is not moved at all -- and `shown` means this happens when
  // the board CHANGES rather than on every poll, which would drag the page
  // out from under anyone reading the panel above while a blink runs.
  if (view.board !== shown) {
    shown = view.board;
    $(CANVAS).scrollIntoView({ block: "nearest" });
  }
}

/** How many pads this repository can answer for, right now.
 *
 * **Counted from the pads and not read from `view.unknown`, because the count
 * moves.** It did not used to: before OH-70 a pad was `unknown` because the
 * board's table had no row for it, which is fixed for the life of a board, so
 * the number the layout fetch carried stayed true however long the sketch ran.
 * Then the Uno's USART started taking PD0 and PD1 while a `Serial` sketch runs
 * — and the note went on reading `22 of 32` beside two rows that had stopped
 * answering. Recomputing costs one pass over thirty-two rows.
 *
 * `/api/board/pins` still carries its own `unknown`, and it is not wrong: it
 * is that endpoint's answer at the moment it was asked. What it cannot be is
 * current, because the states arrive afterwards from a different endpoint —
 * `/api/board/state`, many times a second, carrying levels and no geometry.
 *
 * The count is the honest half of this panel: it is what tells a reader
 * whether they are looking at a thin model or a quiet program, and it is the
 * number a person would otherwise work out by reading every row.
 */
function renderCount() {
  const answerable = layout.pads.filter(
    (p) => p.state !== "unknown" || p.duty).length;
  $(NOTE).textContent =
    `${answerable} of ${layout.pads.length} pads answerable · ${layout.board}`;
}

/** `reload` for a caller that does not wait on it: `levels`, and `emulator.js`
 * through `window.boardPins`.
 *
 * `reload` logs a lost pins request itself. What it throws after that, while
 * drawing the board or filling the table, is logged here (OH-542) and goes no
 * further, so a caller that drops what it is given cannot lose it and one that
 * catches nothing does not print it a second time (OH-556).
 */
function redraw() {
  return reload().catch((error) => console.warn("Could not redraw the board:", error));
}

/**
 * Read the board's state and repaint from it.
 *
 * **The state is read here and not taken from the caller** (OH-485).
 * `emulator.js` calls this on each poll with the pins and devices of a state
 * it has, and neither says which board it is about. The answer names its board,
 * and the session can move to another one without this page asking for pins
 * again: a load from a second tab, or a picker changed during a load. Painted
 * by pin name, that board's levels were solved on the drawn board's pads and
 * posted in its name, which the server refuses. Handed the whole state by
 * `emulator.js`, this would need no request of its own.
 *
 * `pins` in the answer is `{pinName: state}`, `devices` is `{partId: view}`
 * for the parts on the board's I2C bus (OH-161 step 5), and `duties` is
 * `{pinName: [high, period]}` for the pads under PWM (OH-437). A server may
 * send none of the last two.
 *
 * The clock does not wait for this read, so answers can overlap. One older
 * than the last painted is dropped, and one with a newer question still out is
 * painted, or a slow server would leave the board unpainted.
 */
async function levels() {
  // **Before `layout` is asked for**: a refused answer leaves it null, and the
  // session may run the new board all the same (OH-512).
  if (unfetched && !reloading) redraw();
  if (!layout) return;
  const mine = ++asked;
  let state;
  try {
    const response = await fetch("/api/board/state");
    if (!response.ok) {
      throw new Error(`/api/board/state answered ${response.status}`);
    }
    state = await response.json();
  } catch (error) {
    console.warn(`Could not read back what the board reports: ${error}`);
    return;
  }
  if (mine < landed) return;
  landed = mine;
  reported = state;
  // `layout` is read now and not before the wait: the picker may have moved.
  // **`read_levels` is `/api/board/pins` saying the session ran this board,
  // and a poll never sets it** (OH-164, OH-479). `loadBoardImage` calls this
  // one line before `reload()`, so on a board not run before, that paint is
  // skipped unless the new pins land first; `reload()` draws it either way.
  if (layout?.read_levels && state.board === layout.board && state.pins) {
    for (const pad of layout.pads) {
      pad.state = state.pins[pad.pin] ?? "unknown";
      pad.duty = state.duties?.[pad.pin];
    }
    renderTable(layout.pads);
    renderCount();
    if (scene) scene.setLevels(state.pins);
  }
  // A load whose own state fetch failed never reached its `reload()`, and the
  // session runs the drawn board all the same (OH-487).
  if (layout && !layout.read_levels && state.board === layout.board && !reloading) {
    redraw();  // the next poll asks again
  }
  // For another board's state too, so no reading of its parts stays on screen.
  rebuildSoon();
}

/** Re-read the palette when the theme changes. */
function theme() {
  if (scene) scene.refreshTheme();
}

/**
 * The catalogue, as nested folders.
 *
 * **KiCad's own library tree and not a taxonomy invented here.** The index
 * `tools/import_3d_model.py` writes has one entry per library folder --
 * `LED_THT`, `Buzzer_Beeper` -- and this renders exactly that, so somebody who
 * knows the library finds the same names and this page has no second
 * classification to keep true.
 *
 * `<details>` rather than a `<select>` with `<optgroup>`: a select gives one
 * level of grouping and this needs two, and a native disclosure is keyboard
 * reachable and closes on Escape without a line of script.
 */
async function renderTree() {
  const tree = $(TREE);
  if (tree.dataset.built === "yes") return;
  const index = await modelIndex();
  const catalogue = index.parts;
  tree.textContent = "";
  if (!catalogue || !Object.keys(catalogue.libraries ?? {}).length) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent =
      "This copy was built without part models, so there is nothing to place.";
    tree.append(empty);
    tree.dataset.built = "yes";
    return;
  }

  const root = document.createElement("details");
  root.open = true;
  const rootName = document.createElement("summary");
  rootName.textContent = "KiCad packages3D";
  root.append(rootName);

  for (const [library, entries] of Object.entries(catalogue.libraries)) {
    const folder = document.createElement("details");
    const name = document.createElement("summary");
    name.textContent = library;
    folder.append(name);
    for (const part of entries) {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "bench-part";
      item.textContent = part.label;
      // A part whose mesh was never fetched is shown and refused, rather than
      // hidden: "run the importer" is a fixable answer and an absence is not.
      item.disabled = !part.file;
      item.title = part.file ? part.name : `${part.name} — not imported`;
      item.addEventListener("click", () => addPart(part.slug));
      folder.append(item);
    }
    root.append(folder);
  }
  const note = document.createElement("p");
  note.className = "hint";
  note.textContent = catalogue.source;
  root.append(note);
  tree.append(root);
  tree.dataset.built = "yes";
}

/** Put one part on the bench. */
async function addPart(slug) {
  // The renderer is loaded lazily, so the first part is also what pays for
  // three.js. A browser with no WebGL gets the table and a message rather than
  // a button that silently does nothing.
  const drawn = await renderer();
  if (!drawn) {
    $(BENCH_NOTE).textContent =
      "The 3D view could not start, so there is nowhere to put a part.";
    return;
  }
  await drawn.addPart(slug);
  $(MENU).open = false;
  renderBench();
}

/**
 * What the board would report for a part with a temperature, in a sentence.
 *
 * **From what the board served and not from the field next to it.** The field
 * is what the person typed; this is what the register would read, at the
 * resolution it is set to, so 25.3 C reads "25 C" at 0.5 C a step. Where the
 * part would report nothing -- unpowered, or a read the model refuses -- it
 * says so, with the model's own reason, and no temperature is made up.
 */
function servedWords(part) {
  // Another board's session may hold a part of the same id (OH-485).
  const seen = reported?.board === layout?.board
    ? reported?.devices?.[part.id] : undefined;
  if (!seen) {
    // The bench note leads with the board's refusal, and "not told yet" would
    // be false of a part it was told of and refused.
    const said = scene.circuit();
    if (said?.refused) {
      return "The board refused what the bench drives, so this part is not on " +
             "its bus: the bench note says why.";
    }
    if (said?.unreached) {
      return "What the bench drives did not reach the board, so this part is " +
             "not on its bus: the bench note says why.";
    }
    return "The board has not been told of this part yet: it joins the bus " +
           "once a program is running and the part is fully wired.";
  }
  const where = `0x${seen.address.toString(16)}`;
  if (!seen.powered) {
    return `${where} · ${seen.why ?? "unpowered"} ` +
           `(it acknowledges nothing and reports no temperature)`;
  }
  if (seen.ta === null) return `${where} · TA cannot be reported: ${seen.why}`;
  const hex4 = (word) => `0x${word.toString(16).toUpperCase().padStart(4, "0")}`;
  // TA<12:0> is a 13-bit two's complement count of sixteenths of a degree
  // (Register 5-4, p.24); bits 15:13 are the alert flags, shown in the hex.
  const sixteenths = ((seen.ta & 0x1FFF) ^ 0x1000) - 0x1000;
  const celsius = Number((sixteenths / 16).toFixed(4));
  return `${where} · TA ${hex4(seen.ta)} = ${celsius} °C ` +
         `(${RESOLUTION_STEPS[seen.resolution]} °C a step) · ` +
         `pointer ${seen.pointer} · CONFIG ${hex4(seen.config)}`;
}

/** Re-say each served line in place, leaving the rest of the bench standing. */
function refreshServed() {
  for (const part of scene.parts()) {
    const line = servedLines.get(part.id);
    if (line) line.textContent = servedWords(part);
  }
}

/**
 * Ask the board what it reports now, once, after the drive of a new
 * temperature has landed.
 *
 * A running board brings the new word with its next poll; a stopped one has
 * none, and the line would keep the old temperature until Run or Step.
 */
async function askForTheState() {
  await scene.whenPosted();
  await levels();
}

/**
 * The temperature field of a part that has one, and the line saying what the
 * board would report for it once the bench has stated the part.
 *
 * **"change", not "input"**: the value is committed when the person has meant
 * it, and there is no min or max -- the server is the only range and says so
 * where it refuses (OH-161 step 5, design item 7). The scene refuses what is
 * not a finite number, and the field then goes back to the temperature the
 * part really has.
 */
function deviceControls(index, part) {
  const field = document.createElement("input");
  field.type = "number";
  field.step = "0.0625";
  field.value = String(part.celsius);
  field.dataset.celsius = part.id;
  field.setAttribute("aria-label", `${part.label} temperature in degrees Celsius`);
  field.addEventListener("change", () => {
    // **By id, when the event fires**: the list is not rebuilt while this
    // field has focus, so the position it was drawn at may belong to another
    // part by now, or to none.
    const at = scene.parts().findIndex((one) => one.id === part.id);
    if (at < 0) return;
    if (scene.setCelsius(at, field.valueAsNumber)) {
      askForTheState();
    } else {
      field.value = String(scene.parts()[at].celsius);
    }
    rebuildSoon();
  });
  field.addEventListener("blur", rebuildSoon);
  celsiusFields.set(part.id, field);
  const heading = document.createElement("p");
  heading.className = "bench-why";
  heading.append("Temperature ", field, " °C");
  const controls = [heading];
  // Only a part the bench has stated is described: one that is not has a
  // reason on its row already, and a reading would be about nothing.
  if (part.device !== null) {
    const line = document.createElement("p");
    line.className = "bench-why";
    line.dataset.served = part.id;
    line.textContent = servedWords(part);
    servedLines.set(part.id, line);
    controls.push(line);
  }
  return controls;
}

/**
 * What is on the bench, what is wired to what, and what the circuit makes of it.
 *
 * **One row per PART rather than per wire, and that is this ticket's change.**
 * A wire is not a claim about anything on its own -- an LED needs two of them
 * and a return path before it can be said to be doing something -- so the row a
 * reader looks at is the part, carrying its wires, the sentence `circuit.js`
 * wrote about it, and any warning that came with it.
 */
function renderBench() {
  if (!scene) return;
  // **A temperature field that has focus is not rebuilt.** This runs on every
  // state poll, and a number field replaced under the hand loses its caret,
  // its half-typed value and a held spinner arrow. The served lines are
  // refreshed in place and the rest of the bench catches up when focus leaves
  // -- but the note and Unwire-all are not part of the list, and a refusal of
  // the number just typed has to show while the field still has focus.
  if ([...celsiusFields.values()].includes(document.activeElement)) {
    refreshServed();
    renderSummary();
    return;
  }
  const joined = scene.connections();
  const onBench = scene.parts();

  const list = $(BENCH_LIST);
  list.textContent = "";
  celsiusFields.clear();
  servedLines.clear();
  for (const [index, part] of onBench.entries()) {
    const row = document.createElement("li");
    row.dataset.drive = part.drive;

    const head = document.createElement("div");
    head.className = "bench-head";
    const what = document.createElement("span");
    what.className = "bench-name";
    // **Named, not counted.** "5 mm LED — anode on D0" is a sentence a reader
    // can check against the table beside it; "1 connected" is one they have to
    // trust.
    what.textContent = part.label;
    head.append(what);

    // **The broken indicator, and it is a word rather than only a colour.**
    // `parts.js` paints a destroyed lens `--halt`, which is a cue and not a
    // claim: at the size a 5 mm LED is drawn, a broken red one and a lit red
    // one are both red. This is the half a reader can be sure of.
    if (part.destroyed) {
      const badge = document.createElement("span");
      badge.className = "bench-dead";
      badge.textContent = "destroyed";
      head.append(badge);
    }

    for (const wire of joined.filter((w) => w.part === index)) {
      const chip = document.createElement("span");
      chip.className = "bench-wire";
      // A pad wire says "anode on 13"; a part-to-part wire (OH-116) says
      // which part and terminal its other end grips instead.
      chip.append(document.createTextNode(wire.pin === undefined
        ? `${wire.terminal} \u2194 ${wire.fromLabel}'s ${wire.fromTerminal}`
        : `${wire.terminal} on ${wire.pin}`));
      const off = document.createElement("button");
      off.type = "button";
      off.className = "bench-off";
      off.textContent = "×";
      off.title = wire.pin === undefined
        ? `Unwire ${wire.label} from ${wire.fromLabel}`
        : `Unwire ${wire.label} from ${wire.pin}`;
      off.setAttribute("aria-label", off.title);
      off.addEventListener("click", () => {
        scene.disconnect(wire.id);
        renderBench();
      });
      chip.append(off);
      head.append(chip);
    }
    // **The hatch `destroyed` depends on** (OH-131). The verdict latches for
    // the part's whole stay on the bench, and `circuit.js`'s justification
    // for that is "the only thing that undoes it is removePart, which is
    // what a person does with a burnt LED" -- but until this button,
    // `removePart` was exported with no caller anywhere in the page, so a
    // burnt part sat on the bench for the life of the tab. Not only for
    // burnt parts: taking a part off is ordinary bench housekeeping.
    const drop = document.createElement("button");
    drop.type = "button";
    drop.className = "bench-off bench-remove";
    drop.textContent = "remove";
    drop.title = `Take ${part.label} off the bench`;
    drop.setAttribute("aria-label", drop.title);
    drop.addEventListener("click", () => {
      scene.removePart(index);
      renderBench();
    });
    head.append(drop);
    row.append(head);

    if (part.celsius !== null) row.append(...deviceControls(index, part));

    if (part.reason) {
      const why = document.createElement("p");
      // A destroyed part's reason IS the warning -- it names the limit that
      // killed it -- so it is red rather than the quiet grey every other
      // verdict gets. `circuit.js` clears `warning` in that case for the same
      // reason: one sentence, not the same fact twice.
      why.className = part.destroyed ? "bench-warn" : "bench-why";
      // The current comes first when there is one, because it is the number a
      // reader is here for and the rest of the sentence is why it is that.
      why.textContent = part.reason;
      row.append(why);
    }
    if (part.warning) {
      const warn = document.createElement("p");
      warn.className = "bench-warn";
      warn.textContent = part.warning;
      row.append(warn);
    }
    list.append(row);
  }
  renderSummary();
}

/** The bench note and the Unwire-all button: what the bench says about itself
 *  apart from its rows. */
function renderSummary() {
  const joined = scene.connections();
  const onBench = scene.parts();
  const solved = scene.circuit();
  $(UNWIRE).disabled = joined.length === 0;
  if (!onBench.length) {
    $(BENCH_NOTE).textContent =
      "Drag from a pad to a part's terminal to wire it. A part needs a " +
      "complete circuit — both legs, and a path back — before it does " +
      "anything; nothing flows back into the chip.";
    return;
  }
  // **The circuit's own sentence wins over the counting one**, because it is
  // the one that says why nothing can be computed — no supply for this board,
  // a part with no published model, a short. A count is what to say when there
  // is nothing more interesting to say.
  if (solved?.note) {
    $(BENCH_NOTE).textContent = solved.note;
    return;
  }
  const loose = onBench.length - new Set(joined.map((w) => w.part)).size;
  $(BENCH_NOTE).textContent = loose
    ? `${loose} part${loose === 1 ? "" : "s"} not wired yet. Drag from a pad ` +
      `to a terminal.`
    : "Every part is wired. Drag from another pad to wire another.";
}

/** Wire up the bench controls. Called once, when this module loads. */
function mountBench() {
  // A wire made by dragging happens inside the canvas and nothing else sees
  // it; `board3d.js` says so with an event rather than calling in here.
  $(CANVAS).addEventListener("wires-changed", renderBench);
  // **A vendor model the page would not place is said here** (OH-298), and
  // only for the board on screen: a refusal is decided after a mesh has
  // arrived, by which time the reader may have picked another board.
  $(CANVAS).addEventListener("model-refused", (event) => {
    const { board, reason } = event.detail ?? {};
    if (!layout || board !== layout.board) return;
    const fallback = $(FALLBACK);
    fallback.hidden = false;
    fallback.textContent =
      `The vendor model was not drawn: ${reason}. The footprint ` +
      `is drawn instead.`;
  });
  // After the click that follows the release, not before it.
  const flush = () => {
    if (pressing.size || !rebuildOwed) return;
    rebuildOwed = false;
    setTimeout(renderBench, 0);
  };
  const lifted = (event) => {
    pressing.delete(event.pointerId);
    flush();
  };
  // A release that never comes -- a context menu that swallowed it, a
  // switch to another window mid-press -- must not hold the bench back for
  // good, so losing the window ends every press too.
  const abandoned = () => {
    pressing.clear();
    flush();
  };
  document.addEventListener("pointerdown", (event) => pressing.add(event.pointerId));
  document.addEventListener("pointerup", lifted);
  document.addEventListener("pointercancel", lifted);
  window.addEventListener("blur", abandoned);
  document.addEventListener("visibilitychange", abandoned);
  $(MENU).addEventListener("toggle", () => {
    if ($(MENU).open) renderTree();
  });
  $(UNWIRE).addEventListener("click", () => {
    if (scene) scene.clearBench();
    renderBench();
  });
}

mountBench();

window.boardPins = { reload: redraw, levels, theme };

// **Startup lives in `fillBoardPicker` now, and this is why it moved.**
//
// OH-89 put an unconditional `reload()` here, because nothing asked the server
// anything on a fresh page: the panel sat on the static caption and the canvas
// sat at its 300 x 150 default. That was right, and OH-94 makes it redundant
// -- `emulator.js` now draws whenever the picker is filled or changed, which
// covers page load as well.
//
// **Redundant is not free here.** This call runs before `/api/boards` has come
// back, so the picker is still empty and it can only ask about no board in
// particular. With nothing loaded that is a 400 -- the correct refusal, and a
// second console error on every fresh page load beside the one the picker's
// own probe already makes. Two requests to learn one thing, one of which
// cannot succeed.
//
// So the single startup path is: `/api/boards` fills the picker, the picker
// asks once whether the server already has a board, and then it draws.
