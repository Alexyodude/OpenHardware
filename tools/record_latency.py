#!/usr/bin/env python3
# OpenHardware - record where one run's time goes, by pressing the page's buttons
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Record a run in a real browser and print its slowest stages.

    python tools/record_latency.py                     # the local server
    python tools/record_latency.py --url http://127.0.0.1:8000/site/
    python tools/record_latency.py --overhead          # what recording costs

It opens the emulator page in Chromium, presses Record in the Timing panel,
builds a sketch, runs it, presses Stop and prints the panel's own table, most
time first. `--out` keeps the recording for chrome://tracing, Perfetto or
speedscope, `--stacks` a board tick's flame graph as folded stacks for
`tools/flame_svg.py`, `--screenshot` the panel as it looks.

`--overhead` runs the board with recording off and on by turns and prints how
many ticks a second each reached. Turns, because this machine's other work
changes from one minute to the next, and a run of each would measure that.

Needs Playwright and its Chromium. Exits 3 and says SKIPPED without them.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SKETCH = """void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
}
void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.println("on");
  delay(5);
  digitalWrite(LED_BUILTIN, LOW);
  delay(5);
}
"""

# Counted where the page itself asks, so it is the same count on and off.
COUNT_TICKS = """() => {
    const send = window.fetch;
    window.ticksSeen = 0;
    window.fetch = (input, init) => {
        if (String(input).startsWith('/api/board/run')) window.ticksSeen += 1;
        return send(input, init);
    };
}"""

STAGES = """() => [...document.querySelectorAll('#timing-stages tr')].map(
    (row) => [...row.children].map((cell) => cell.textContent))"""


def until(page, condition: str, seconds: float) -> None:
    """Wait for `condition` to hold. Not `wait_for_function`, which the built
    site's policy refuses."""
    end = time.monotonic() + seconds
    while not page.evaluate(condition):
        if time.monotonic() > end:
            said = page.text_content("#sketch-report")
            raise SystemExit(f"record_latency: not so after {seconds} s: {condition}\n"
                             f"the page says: {said}")
        page.wait_for_timeout(50)


def open_page(context, url: str, board: str):
    page = context.new_page()
    problems: list[str] = []
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.goto(url)
    if page.query_selector("#inpage-status"):
        until(page, "document.getElementById('inpage-status').textContent"
                    ".startsWith('Ready')", 300)
    until(page, "document.getElementById('board-pick').options.length > 0"
                " && Boolean(window.openHardwareTrace)", 60)
    page.select_option("#board-pick", board)
    page.dispatch_event("#board-pick", "change")
    until(page, "!document.getElementById('sketch-build').disabled", 60)
    page.click("#timing > summary")
    return page, problems


def build(page) -> None:
    page.fill("#sketch-source", SKETCH)
    page.click("#sketch-build")
    # Off for the whole round trip, whatever comes of it.
    until(page, "!document.getElementById('sketch-build').disabled", 600)
    said = page.text_content("#sketch-report")
    if "bytes on" not in said:
        raise SystemExit(f"record_latency: the sketch did not build: {said}\n"
                         + page.text_content("#sketch-errors"))


def run_for(page, seconds: float) -> None:
    page.click("#board-go")
    page.wait_for_timeout(seconds * 1000)
    if page.text_content("#board-go") != "Stop":
        raise SystemExit("record_latency: the board stopped by itself: "
                         + page.text_content("#board-report"))
    page.click("#board-go")
    # The tick in flight lands after Stop.
    until(page, "document.getElementById('board-go').textContent === 'Run'", 120)


def record(page, args) -> None:
    page.click("#timing-record")
    build(page)
    run_for(page, args.seconds)
    page.click("#timing-record")
    print(page.text_content("#timing-status"))
    print(page.text_content("#timing-frames"))
    head = ["stage", "who", "own, all", "own median", "own p95", "median", "p95", "times"]
    for row in [head, *page.evaluate(STAGES)]:
        if len(row) == 2:
            print(f"  {row[0]:32} {row[1]}")
        else:
            print(f"  {row[0]:32} {row[1]:13}" + "".join(f"  {cell:>17}" for cell in row[2:]))
    if args.out:
        with page.expect_download() as download:
            page.click("#timing-save")
        download.value.save_as(args.out)
        events = json.loads(pathlib.Path(args.out).read_text(encoding="utf-8"))["traceEvents"]
        print(f"wrote {args.out}: {len(events)} events")
    if args.stacks:
        page.select_option("#timing-root", "board tick")
        with page.expect_download() as download:
            page.click("#timing-save-stacks")
        download.value.save_as(args.stacks)
        print(f"wrote {args.stacks}")
    if args.screenshot:
        page.locator("#timing").screenshot(path=args.screenshot)


def overhead(page, args) -> None:
    build(page)
    page.evaluate(COUNT_TICKS)
    rates: dict[str, list[float]] = {"off": [], "on": []}
    for turn in range(args.turns):
        # Each goes first as often as the other.
        for state in (("off", "on") if turn % 2 == 0 else ("on", "off")):
            if state == "on":
                page.click("#timing-record")
            before, began = page.evaluate("[window.ticksSeen, performance.now()]")
            run_for(page, args.seconds)
            after, ended = page.evaluate("[window.ticksSeen, performance.now()]")
            if state == "on":
                page.click("#timing-record")
            rates[state].append((after - before) / (ended - began) * 1000)
    for state, each in rates.items():
        print(f"recording {state:3}: median {statistics.median(each):.2f} ticks a second"
              f"  ({', '.join(f'{rate:.2f}' for rate in each)})")
    changes = [on / off - 1 for off, on in zip(rates["off"], rates["on"])]
    print(f"change, turn by turn: median {statistics.median(changes):+.1%}"
          f"  ({', '.join(f'{change:+.1%}' for change in changes)})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help="a page already being served; the local "
                                      "server is started when this is not given")
    parser.add_argument("--board", default="Arduino Uno")
    parser.add_argument("--seconds", type=float, default=5, help="how long the board runs")
    parser.add_argument("--out", help="write the recording here")
    parser.add_argument("--stacks", help="write a board tick's folded stacks here")
    parser.add_argument("--screenshot", help="write a picture of the panel here")
    parser.add_argument("--dark", action="store_true", help="in the dark theme")
    parser.add_argument("--overhead", action="store_true")
    parser.add_argument("--turns", type=int, default=6, help="of --overhead")
    args = parser.parse_args(argv)

    try:
        from playwright import sync_api
    except ImportError:
        print("SKIPPED: this needs Playwright (pip install playwright)")
        return 3

    server = None
    if args.url is None:
        from webui import emulator_server
        server = emulator_server.build_server("127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        args.url = "http://{}:{}/".format(*server.server_address[:2])
    try:
        with sync_api.sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch()
            except sync_api.Error as exc:
                print(f"SKIPPED: Playwright has no Chromium here: {exc}")
                return 3
            context = browser.new_context(
                viewport={"width": 1400, "height": 1000},
                color_scheme="dark" if args.dark else "light")
            page, problems = open_page(context, args.url, args.board)
            (overhead if args.overhead else record)(page, args)
            browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    if problems:
        print("errors on the page:", *problems, sep="\n  ")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
