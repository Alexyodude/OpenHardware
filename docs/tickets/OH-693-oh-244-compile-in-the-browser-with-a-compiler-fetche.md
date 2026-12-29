---
id: OH-693
title: 'OH-244: compile in the browser with a compiler fetched and cached on first
  build'
status: in-progress
priority: P2
owner: worker/oh-693
created: '2026-12-29'
---

A proposal from MOI's inbox:

What to build: Extend OH-244 so the static build's 'Build and run' compiles the sketch in the browser, loading an open-source WebAssembly compiler only when first needed. Start with one emulated board and measure it before covering others. Nothing is copied from the linked repository, which states no licence.

Steps, as the inbox proposed them:
- Step 1: Check what OH-244 already decides, and pick one emulated board whose target an open-source compiler can build for in WebAssembly
- Step 2: Check the candidate compiler's licence, download size and what it executes, reading it in an empty sandbox folder first
- Step 3: Write our own loader: fetch on first Build, show progress, cache in the browser, run in a Web Worker
- Step 4: Connect the compiled output to the emulated board's run path and show compiler errors in the editor
- Step 5: Test in the static build with no server, and record download size and first and repeat build times

Size: M (S is an afternoon, M a few days, L more).

## Outside code

Outside code is never installed, copied or run as-is. A worker first reads it in a sandbox (a new, empty folder, nothing in it executed), checks its licence and what it would execute and write, then rewrites only the idea in our own code: MOI's own copy of the approach, none of its code. This holds for any code the link shows or points to (MOI-1180).

## Where it came from

The link the owner shared: https://lnkd.in/p/ddJgwh6Y

What it says: Sergey Lyubka announces an STM32 IDE that runs in a browser: edit, build, flash and debug bare-metal CMSIS C on a Nucleo board with nothing to install, with code written by hand or by AI. A commenter says the first build downloads a 28 MB compiler. The linked repository (cpq/cpq.github.io) is a personal site with an stm32 folder, no README, no stated licence and 12 stars, and the IDE page could not be read without a browser, so how it works is unverified. Read: the post and 2 of the 7 links it points to (repo on github.com; article on another site). Not read: article on another site (almost no text without a browser (0 characters)); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name). Scouts (Haiku, reading only): 2 of 2 wrote a note: cpq/cpq.github.io (A GitHub repository with no README, whose top level holds 14 folders (bits, ble, books, bugs, css, ecc, history, js, quotes, stars, stm32, summaries, timeline,…); article on another site (An open-source electronics platform with boards such as UNO and Nano, the Arduino IDE, Arduino Cloud and kits for building projects, from beginner to pro.).

Why it matters: It matters mostly to OpenHardware, whose open P1 ticket OH-244 wants sketches to compile in the browser in the static build, and this post presents a working case of in-browser compiling for a microcontroller. haas-lab gets a smaller product idea, and nothing here is STM32 work the owner already has.

What it teaches each area it touches:
- OpenHardware: A static web page is presented as compiling microcontroller C in the browser, with the compiler fetched on first build (28 MB according to a commenter). This covers STM32 with bare CMSIS only and does not show that the toolchains OpenHardware's boards need will work the same way. Improvement: In OH-244, load the compiler only on the first Build, show the download's progress, cache it for later builds, and record its size and the first and repeat build times for one board.
- haas-lab: The author pitches a no-install browser IDE for workshops, hackathons and sharing sketches, which is an audience close to that of remote boards flashed from a browser. Improvement: If haas-lab lacks it, add a share link that opens the editor with a given sketch and board type preselected, so a workshop host can hand out one URL.

Filed from MOI's inbox (item my87zvaz-0b566e) when the owner pressed Approve.

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
