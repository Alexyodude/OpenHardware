// OpenHardware - a sketch handed to a real board on haas-lab, and the board a
// link asks for (OH-377).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// For the static build's index.html, after the page's markup and before
// emulator.js, so that it is watching the picker when emulator.js fills it. The page
// the local server serves does not load it, and offers no hand-off.
//
// ## The link, version 1
//
//   https://haas-lab.com/ide/openhardware?v=1&board=<board>&lang=<lang>#code=<code>
//
// The format is docs/integrations/haas-lab-handoff.md, and a change to it is a
// change to haas-lab too. `board` is the name in the picker. `lang` is
// `esp-idf-c` for C with an app_main() and `arduino` for anything else; which
// of them it builds is haas-lab's to say, on the page this opens. `code` is the
// sketch as base64url of its UTF-8, in the fragment because a browser never
// sends one: the sketch reaches no server until the person runs it there.
//
// The format's optional `return` is left out: haas-lab refuses the whole link
// for an address it does not know, and has its own way back without one.
//
// ## ?board=
//
// haas-lab's own link here, "Try it in the simulator first", names a board.

"use strict";

(() => {
  const RECEIVER = "https://haas-lab.com/ide/openhardware";
  // The most bytes of source one haas-lab job carries (its MAX_SOURCE_BYTES).
  const MAX_CODE_BYTES = 256000;
  // The board the page opens on when the address names none.
  const DEFAULT_BOARD = "Arduino Uno";
  // The boards whose chip is on a haas-lab bench: the format's board table.
  const MAPPED = new Set([
    "Adafruit QT Py ESP32-C3",
    "Olimex ESP32-C3-DevKit-Lipo",
    "PCBCUPID Glyph C3",
    "SparkFun Pro Micro ESP32-C3",
    "XIAO-ESP32-C3-DIP",
    "XIAO-ESP32-C3-DIP-SMD",
    "XIAO-ESP32-C3-SMD",
    "SparkFun Thing Plus ESP32-C5",
    "XIAO-ESP32-C5-DIP",
    "XIAO-ESP32-C5-SMD",
    "XIAO-ESP32-S3-DIP",
    "XIAO-ESP32-S3-SMD",
    "XIAO-ESP32-S3-SMD_PAD",
  ]);

  /** The format's `lang` for a sketch: whether it defines app_main(), which a
   *  declaration alone does not. Strings and comments are dropped first,
   *  together, since either can hold what opens the other: "// no void
   *  app_main() here" is not one, and the // in "http://" starts no comment. */
  function language(source) {
    const code = source.replace(
      /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|\/\*[\s\S]*?\*\/|\/\/.*/g, " ");
    return /\bapp_main\s*\([^)]*\)\s*\{/.test(code) ? "esp-idf-c" : "arduino";
  }

  function link(board, source) {
    let bytes = "";
    for (const byte of new TextEncoder().encode(source)) bytes += String.fromCharCode(byte);
    const code = btoa(bytes).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
    const query = new URLSearchParams({ v: "1", board, lang: language(source) });
    return `${RECEIVER}?${query}#code=${code}`;
  }

  /** Why haas-lab would refuse this sketch whatever the board, or null. */
  function refusal(source) {
    if (source.trim() === "") return "There is no sketch to send.";
    const size = new TextEncoder().encode(source).length;
    return size <= MAX_CODE_BYTES ? null
      : `This sketch is ${size} bytes; haas-lab takes at most ${MAX_CODE_BYTES}.`;
  }

  /** Pick a board as a reader would. */
  function pick(picker, board) {
    picker.value = board;
    picker.dispatchEvent(new Event("change"));
  }

  /** The board ?board= names. */
  function openOnAskedBoard(picker) {
    const asked = new URLSearchParams(location.search).get("board");
    if (!asked) return;
    if ([...picker.options].some((option) => option.value === asked)) {
      pick(picker, asked);
      return;
    }
    missing.textContent = `The link asked for a board called "${asked}", which this copy ` +
      `does not have. It opened on ${picker.value} instead.`;
  }

  // In the page before it says anything: a screen reader announces a change to
  // a status line, and may miss one that arrives with its text.
  const missing = document.createElement("p");
  missing.id = "handoff-missing";
  missing.setAttribute("role", "status");
  document.querySelector(".inpage").append(missing);

  const picker = document.getElementById("board-pick");
  const sketch = document.getElementById("sketch-source");
  const row = document.createElement("div");
  row.className = "prose handoff";
  row.id = "handoff";
  const button = document.createElement("button");
  button.id = "handoff-open";
  button.textContent = "Run on a real board";
  const note = document.createElement("span");
  note.className = "note";
  row.append(button, note);

  function reflect() {
    button.hidden = !MAPPED.has(picker.value);
    if (button.hidden) {
      note.textContent = "haas-lab.com has ESP32-C3, C5 and S3 boards. Pick one to run " +
        "this sketch there.";
      return;
    }
    const reason = refusal(sketch.value);
    button.disabled = reason !== null;
    note.textContent = reason ?? "Opens haas-lab.com in a new tab with this sketch. It " +
      "says there whether its boards can build it.";
  }

  button.addEventListener("click", () =>
    window.open(link(picker.value, sketch.value), "_blank", "noopener,noreferrer"));
  picker.addEventListener("change", reflect);
  sketch.addEventListener("input", reflect);
  // emulator.js fills the picker once, and choosing its default fires no
  // `change`. This runs after both, and before the board is first drawn. That
  // default is the first name in the alphabet; the board most sketches are
  // written for, which this copy also compiles for, is the better one.
  new MutationObserver((_, filled) => {
    if (!picker.value) return;
    filled.disconnect();
    pick(picker, DEFAULT_BOARD);
    openOnAskedBoard(picker);
    reflect();
  }).observe(picker, { childList: true });

  reflect();
  document.getElementById("sketch-errors").after(row);
})();
