/* OpenHardware - spans round what the emulator page already does.
 *
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 *
 * `emulator.js` is a classic script, so its functions are properties of the
 * window that it calls by name. Putting a timed one in the place of each is
 * what lets that file stay as it is (OH-680). `tests/webui/test_trace_seams.py`
 * runs this against a made-up window, and holds each name below to a function
 * `emulator.js` has.
 *
 * While nothing is recorded a wrapper asks one question and calls the original.
 */

/* `webui/timing.py` has the first two, for the server's own clock. The third
   is a Worker's spans, which are on this page's clock: see `Recorder.adopt`. */
export const HEADER_ASK = "X-OpenHardware-Trace";
export const HEADER_SPANS = "X-OpenHardware-Spans";
export const HEADER_SHARED = "X-OpenHardware-Shared-Spans";

/* What a person asked for, from the click until the page shows the answer, and
   the routes that function asks through `api`. A request for any other route
   while it is open is somebody else's: the page asks for the pins by itself. */
export const ACTIONS = {
  buildSketch: { title: "build the sketch",
    asks: ["/api/board/compile", "/api/board/state"] },
  loadBoardImage: { title: "load a chosen file",
    asks: ["/api/board/load", "/api/board/state"] },
  loadArtefact: { title: "load a compiled file",
    asks: ["/api/board/load-artefact", "/api/board/state"] },
  stepLoadedBoard: { title: "step the board once",
    asks: ["/api/board/run", "/api/board/state"] },
  refresh: { title: "refresh the 8086's panes", asks: ["/api/state"] },
};

export const DRAWINGS = {
  renderBoardState: "draw the board's state",
  renderBoardConsole: "draw the serial console",
  renderRegisters: "draw the registers",
  renderListing: "draw the listing",
  renderMemory: "draw the memory",
};

/* A request is named here and never by its own address, which can hold what
   somebody typed. */
export const ROUTES = {
  "/api/board/artefacts": "request: compiled files",
  "/api/board/compile": "request: compile and load",
  "/api/board/drive": "request: drive a pin",
  "/api/board/load": "request: load an image",
  "/api/board/load-artefact": "request: load a compiled file",
  "/api/board/pins": "request: the board's pins",
  "/api/board/reset": "request: reset the board",
  "/api/board/run": "request: run the board",
  "/api/board/state": "request: the board's state",
  "/api/board/step": "request: step the board",
  "/api/boards": "request: the boards",
  "/api/load": "request: load a sample",
  "/api/reset": "request: reset the 8086",
  "/api/run": "request: run the 8086",
  "/api/samples": "request: the samples",
  "/api/state": "request: the 8086's state",
  "/api/step": "request: step the 8086",
  "/api/targets": "request: the targets",
};

/* The stages a whole run has, and why one of them can be missing. */
export const EXPECTED = {
  "compile the sketch": "no sketch was built while recording",
  "load the core": "nothing was loaded while recording",
  "message there and queue": "no Worker answered; the server did, over HTTP",
  "step the core": "no board ran while recording",
  "read the devices": "no board with devices to read ran while recording",
  "board tick": "the board was not run while recording",
  "board view frame": "the board view drew no frame while recording",
};

/* What no recording holds, so that nobody reads its absence as no time. */
export const NEVER = {
  "one peripheral inside the core": "it is part of \"step the core\"; timing it "
    + "would mean timing single instructions",
  "the server's compiler, tool by tool": "it is part of \"compile the sketch\"",
  "sending the reply": "the server's spans leave before the reply's body does",
  "the browser's own layout and paint": "it happens after the page's code returns",
  "the graphics card's drawing": "\"draw the scene\" is only the page's part of it",
};

function routeOf(address) {
  return address.split("?", 1)[0];
}

/** Put a span round each of the above on `page`, a window, for `recorder`. */
export function timeThePage(page, recorder) {
  // What the page's synchronous code is doing at this moment: a request begun
  // inside it is its own. Nothing here survives an `await`, which is why an
  // unrelated request made while a tick waits is never taken for the tick's.
  let tick = null;
  let throughApi = false;
  // The actions still open, each span with the routes it asks. A request made
  // through `api` belongs to the only one that asks its route; when two do,
  // nothing says which, and it is given to neither.
  const open = new Map();

  function during(span, work) {
    const before = tick;
    tick = span;
    try {
      return work();
    } finally {
      tick = before;
    }
  }

  function replace(name, wrap) {
    const original = page[name];
    if (typeof original !== "function") {
      throw new Error(`trace-seams.js times ${name}(), and this page has ${typeof original} there`);
    }
    page[name] = wrap(original);
  }

  for (const [name, title] of Object.entries(DRAWINGS)) {
    replace(name, (original) => function timed(...args) {
      if (!recorder.on) return original.apply(this, args);
      const span = recorder.begin(title, "page");
      try {
        return original.apply(this, args);
      } finally {
        recorder.end(span);
      }
    });
  }

  for (const [name, { title, asks }] of Object.entries(ACTIONS)) {
    replace(name, (original) => async function timed(...args) {
      if (!recorder.on) return original.apply(this, args);
      const span = recorder.begin(title, "page");
      open.set(span, asks);
      try {
        return await original.apply(this, args);
      } finally {
        open.delete(span);
        recorder.end(span);
      }
    });
  }

  replace("api", (original) => function timed(...args) {
    if (!recorder.on) return original.apply(this, args);
    throughApi = true;
    try {
      return original.apply(this, args);
    } finally {
      throughApi = false;
    }
  });

  // Absent when clock.js did not load, which emulator.js reports on Run.
  if (page.BoardClock) {
    page.BoardClock = {
      ...page.BoardClock,
      Clock: timedClock(page.BoardClock.Clock, recorder, during),
    };
  }

  function actionAsking(route) {
    const asking = [...open].filter(([, asks]) => asks.includes(route));
    return asking.length === 1 ? asking[0][0] : null;
  }

  const send = page.fetch.bind(page);
  page.fetch = (input, init) => {
    if (!recorder.on || typeof input !== "string" || !input.startsWith("/api/")) {
      return send(input, init);
    }
    const parent = tick ?? (throughApi ? actionAsking(routeOf(input)) : null);
    return timedRequest(send, recorder, parent, input, init);
  };
}

/** `Clock`, with one span from asking for the instructions to having drawn
 *  what they did. */
function timedClock(Clock, recorder, during) {
  return class TimedClock extends Clock {
    constructor({ run, now, onTick = async () => {} }) {
      let tick = null;
      super({
        now,
        run: async (steps) => {
          tick = recorder.begin("board tick", "page", { args: { steps } });
          try {
            return await during(tick, () => run(steps));
          } catch (error) {
            // The clock stops here and never calls `onTick`.
            recorder.end(tick, { failed: true });
            throw error;
          }
        },
        onTick: async (report) => {
          try {
            await during(tick, () => onTick(report));
          } finally {
            recorder.end(tick);
          }
        },
      });
    }
  };
}

async function timedRequest(send, recorder, parent, address, init) {
  const name = ROUTES[routeOf(address)] ?? "request: another";
  const request = recorder.begin(name, "requests", { parent });
  const headers = new Headers(init?.headers);
  headers.set(HEADER_ASK, "1");
  let response;
  try {
    response = await send(address, { ...init, headers });
  } catch (error) {
    recorder.end(request, { failed: true });
    throw error;
  }
  recorder.end(request, response.ok ? null : { status: response.status });
  const server = response.headers.get(HEADER_SPANS);
  if (server !== null) recorder.place(JSON.parse(server), request, "server");
  for (const spans of JSON.parse(response.headers.get(HEADER_SHARED) ?? "[]")) {
    recorder.adopt(spans, request);
  }
  // Beside the request and not inside it: a request ends when its headers come.
  for (const way of ["json", "text"]) {
    const read = response[way].bind(response);
    response[way] = async () => {
      const span = recorder.begin("read the reply", "requests", { parent });
      try {
        return await read();
      } finally {
        recorder.end(span);
      }
    };
  }
  return response;
}
