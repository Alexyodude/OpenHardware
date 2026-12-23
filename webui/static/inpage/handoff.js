// OpenHardware - the static build's way to a real board (OH-377).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// Two halves of one link between this page and haas-lab.com, which runs code
// on boards it has: "Run on a real board" opens the sketch there, and
// `?board=<name>` opens this page on the board a haas-lab page names. The
// link's format is docs/integrations/haas-lab.md, the same on both sides.
//
// Loaded after emulator.js by the index.html tools/build_site.py writes, and
// never by the page the local server serves. Nothing is sent from here: the
// sketch goes in the new tab's fragment, which a browser keeps from servers.
"use strict";

(() => {
  const HANDOFF = "https://haas-lab.com/ide/openhardware";
  //: The most code haas-lab takes, in UTF-8 bytes.
  const MAX_CODE = 256_000;

  //: The boards haas-lab has a bench type for: its OPENHARDWARE_BOARDS.
  //: tests/webui/test_handoff.py holds these to this repository's boards.
  const BOARDS = new Set([
    "Adafruit QT Py ESP32-C3",
    "Olimex ESP32-C3-DevKit-Lipo",
    "PCBCUPID Glyph C3",
    "SparkFun Pro Micro ESP32-C3",
    "SparkFun Thing Plus ESP32-C5",
    "XIAO-ESP32-C3-DIP",
    "XIAO-ESP32-C3-DIP-SMD",
    "XIAO-ESP32-C3-SMD",
    "XIAO-ESP32-C5-DIP",
    "XIAO-ESP32-C5-SMD",
    "XIAO-ESP32-S3-DIP",
    "XIAO-ESP32-S3-SMD",
    "XIAO-ESP32-S3-SMD_PAD",
  ]);

  const OFFER = "Opens this sketch on haas-lab.com, which runs code on boards it has. " +
    "It cannot build Arduino sketches yet, so for now it will say so instead of running this one.";

  function base64url(bytes) {
    let binary = "";
    for (const byte of bytes) binary += String.fromCharCode(byte);
    return btoa(binary).replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/, "");
  }

  /** The link that opens `source` on haas-lab for `board`; throws a sentence. */
  function link(board, source) {
    const bytes = new TextEncoder().encode(source);
    if (source.trim() === "") throw new Error("There is no sketch to send: the box is empty.");
    if (bytes.length > MAX_CODE) {
      throw new Error(`This sketch is ${bytes.length} bytes and haas-lab takes at most ${MAX_CODE}.`);
    }
    // `return` is left out: haas-lab's default is this page on this board.
    const query = new URLSearchParams({ v: "1", board, lang: "arduino" });
    return `${HANDOFF}?${query}#code=${base64url(bytes)}`;
  }

  /** Select the board `?board=` names, once the list is in. */
  function openOn(picker, say) {
    const wanted = new URLSearchParams(location.search).get("board");
    if (wanted === null) return;
    const select = () => {
      if (picker.options.length === 0) return false;
      if (![...picker.options].some((option) => option.value === wanted)) {
        say(`This page was opened for a board it does not have: "${wanted}".`);
      } else if (picker.value !== wanted) {
        picker.value = wanted;
        picker.dispatchEvent(new Event("change", { bubbles: true }));
      }
      return true;
    };
    if (select()) return;
    const filled = new MutationObserver(() => { if (select()) filled.disconnect(); });
    filled.observe(picker, { childList: true });
  }

  function start() {
    const picker = document.getElementById("board-pick");
    const build = document.getElementById("sketch-build");
    const source = document.getElementById("sketch-source");
    const status = document.getElementById("inpage-board");
    if (!picker || !build || !source || !status) {
      throw new Error("inpage/handoff.js found no #board-pick, #sketch-build, " +
        "#sketch-source or #inpage-board on this page");
    }
    const row = document.createElement("div");
    row.className = "prose handoff";
    row.id = "sketch-handoff";
    row.hidden = true;
    const button = document.createElement("button");
    button.id = "sketch-real";
    button.textContent = "Run on a real board";
    const note = document.createElement("span");
    note.className = "note";
    note.setAttribute("role", "status");
    note.textContent = OFFER;
    row.append(button, note);
    build.parentElement.after(row);

    const offer = () => {
      row.hidden = !BOARDS.has(picker.value);
      note.textContent = OFFER;
    };
    picker.addEventListener("change", offer);
    new MutationObserver(offer).observe(picker, { childList: true });
    button.addEventListener("click", () => {
      try {
        // Read now: emulator.js can set the picker without a change event.
        if (!BOARDS.has(picker.value)) {
          throw new Error(`haas-lab has no board that matches ${picker.value}.`);
        }
        window.open(link(picker.value, source.value), "_blank", "noopener");
        note.textContent = OFFER;
      } catch (exc) {
        note.textContent = exc.message;
      }
    });
    offer();
    openOn(picker, (text) => { status.textContent = text; });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
