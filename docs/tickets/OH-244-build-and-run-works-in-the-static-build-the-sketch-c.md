---
id: OH-244
title: 'Build and run works in the static build: the sketch compiles in the browser
  tab, avr-gcc as WebAssembly, Uno first, the same bytes as the server'
status: in-progress
priority: P1
created: '2026-10-16'
touches:
- tools/wasm_toolchain/**
- webui/static/compiler/build.js
- webui/static/compiler/worker.js
- tests/webui/test_compiler_page.py
- webui/static/inpage/compile.js
- tests/webui/test_compile_wasm.py
- docs/superpowers/plans/2026-10-16-web-compile.md
- docs/research/web-compile/**
- tests/webui/compile_wasm_runner.mjs
avoid:
- webui/compile.py
- webui/emulator_server.py
- webui/api.py
- webui/inpage.py
- webui/static/emulator.js
- webui/static/emulator.html
- webui/static/inpage/transport.js
- webui/static/inpage/worker.js
---

The owner, 2026-10-16: 'CAN YOU MAKE IT SO WEB COMPILE IS POSSIBLE AND RUNNING?', then chose 'In the browser', with no server. Builds on the static build (OH-238..OH-243, T-62): the page's Build and run must work there without PlatformIO. avr-gcc 7.3.0 and binutils 2.26 -- the exact sources of Arduino's 7.3.0-atmel3.6.1-arduino7, whose executables are byte-identical to PlatformIO's toolchain-atmelavr 3.70300.220127 that webui/compile.py runs -- are compiled to WebAssembly by tools/wasm_toolchain/ (Docker, pinned emsdk), fetched only when Build is pressed and cached; the Arduino core objects are precompiled by the same wasm compiler at build time. webui/static/inpage/compile.js wraps fetch after transport.js: /api/board/compile runs the wasm compiler in its own Worker and, on success only, POSTs the image to the unchanged /api/board/load, so a failed build leaves the board unchanged and diagnostics keep their sketch.cpp:LINE. Same bytes as the server: tests/webui/test_compile_wasm.py builds the samples both ways and compares. Then SAMD21 the same way; RP2040 has no server recipe to match; ESP32 measured and, if it does not fit, those boards say to build locally. GCC is GPL and the Arduino cores LGPL: source offer and notices ship beside the binaries and PROVENANCE.md records it (borrowed when free). tools/build_site.py is OH-238's chain's until OH-243 is done; until then the page is tested through a post-step over build/site. webui/compile.py, the server's compile path, is not changed. No push, tag or publish.

## Progress, 2026-10-16

The Uno is done: in the post-step's `build/site-with-compiler/` served as plain files, Blink
builds in the tab (6.3 s the first time in headed Chrome, 21.1 MB fetched;
0.1 s after), PB5 changes every 8,000,000 instructions at delay(500) and
every 4,000,000 at delay(250), a syntax error is reported at
`sketch.cpp:2:23` with its line quoted and the board left as it was, and no
request leaves the site. Five samples are the server's bytes. The toolchain
rebuilds from nothing in Docker, byte for byte. Measurements:
`docs/research/web-compile/README.md`.

Since OH-243 handed it over (3ea2e1f), `tools/build_site.py` builds the
compiler into `build/site/compiler/` itself, and the post-step and
`build/site-with-compiler/` are gone. A board the copy has no compiler for
has Build off and says to use the local server.

## Progress, 2026-10-17

The XIAO SAMD21 builds in the tab too. arm-none-eabi GCC 12.3.1 and
binutils 2.40 are compiled to WebAssembly from the Arm sources xPack builds
from, in the same Docker image as the AVR's (whose tools rebuilt there to the
same bytes), and `libgcc.a`, libstdc++ and newlib are xPack's own, because the
server's toolchain is xPack's build and Arm's Cortex-M0+ libraries differ from
it in bytes. GCC 12.3 does not compile against Emscripten's libc++ (PR
111632); `build-arm.sh` swaps in the 12 branch's fixed `system.h`, after
checking the file it replaces. Five samples are the server's bytes, a
syntax error's and a header note's words are the server's, and a link error is
too but for three spellings the test names. One difference is known and is
the server's: a sketch that builds an SPI bus of its own links SPI.cpp's
assert, whose `__FILE__` on the server is its own install path, so no other
build can match it; the test holds it by name, and OH-247 is the fix. In
the page, a sketch built in the tab drives D0 both ways, the XIAO fetches the
ARM share and none of the AVR's, and nothing leaves the site. A XIAO's first
Build fetches 60.2 MB in 1,176 files, 13.6 MB gzipped, and took 30.6 s on a
quiet machine. PROVENANCE.md records the ARM licences, and one judgement for
the owner: Atmel's device headers "may only be redistributed and used in
connection with an Atmel microcontroller product".

## Progress, 2026-11-05

The three XIAO ESP32s -- C3, C5 and C6 -- build in the tab too. They build
bare metal against the repository's own core, so the framework costs nothing
to ship and the cost is one compiler: Espressif's GCC 8.4.0 and binutils
2.35.1 forks, at the commits their esp-2021r2-patch5 release (PlatformIO's
`toolchain-riscv32-esp`, byte for byte) was built from, compiled to
WebAssembly by `tools/wasm_toolchain/build-riscv.sh` in the same image, with
the headers and `libm.a` from that release. On each chip Blink and the core's
idioms with Wire are the server's bytes, as is the C3's Blink with its delay
edited; a syntax error's words are the server's, and a header note's and a
link error's are too but for the spellings the tests name. In the page, a
C3's Blink builds in the tab to the server's 300 bytes. Its first Build
fetches 32.9 MB in 941 files, 9.4 MB gzipped, and took 143.3 s with the CPU
at 100% from other work (the Uno's took 23.1 s in the same minutes, 3.1 s
quiet); a second took 0.8 s. The link needed `build.js` to make each `-L`
directory, which ld walks through by name.
PROVENANCE.md records the riscv licences. A board-manifest row on an ESP32,
the Adafruit QT Py ESP32-C3, has a server recipe of its own and still says to
build locally.

Left:

- The RP2040 has no server recipe, so there is nothing to match.
- OH-247: SPI.cpp's `__FILE__` in a SAMD21 image, which waits on
  `webui/compile.py`.
- PROVENANCE.md goes back to OH-163's touches: the ESP32s' licence record,
  this ticket's last, is in.

**Note 2026-12-04:** Drops PROVENANCE.md from touches, as the Left item above says: the ESP32s' licence record, this ticket's last edit to it, landed in d34804e, and no worktree or branch held an unlanded edit to it on 2026-12-04. It goes to OH-253, which records core/i8086/muldiv.cc as a port of MartyPC, rather than back to OH-163, which is done. Done by OH-253's session with the owner's approval; nothing else in this ticket changed.

**Note 2026-12-23:** Lends tools/build_site.py, tests/webui/test_site_build.py, tests/webui/test_site_browser.py and .github/workflows/pages.yml to OH-376, which moves the release to sim.haas-lab.com on Cloudflare Pages. This ticket's branch holds no unlanded work on them.

**Note 2026-12-24:** Lends webui/static/compiler/worker.js and tests/webui/test_compiler_page.py to OH-401, whose fix for a dropped download is tested and waited only on this claim. No worktree or branch here held unlanded work on either file on 2026-12-24. The rest of webui/static/compiler/** is named file by file until they come back.

**Note 2026-12-24:** Has worker.js and test_compiler_page.py back: OH-401 landed and is done.

**Note 2026-12-24:** Lends tools/build_compiler.py to OH-389, whose fix to fetch_pinned and build() is written and waited only on this claim. No worktree or branch here held unlanded work on it for this ticket on 2026-12-24.

**Note 2026-12-26:** Lends webui/static/compiler/worker.js and webui/static/inpage/compile.js to OH-680, which passes the compiler's own timing back to the page; dropped from touches until OH-680 lands. No session held OH-244, and its worktree held no unlanded work on either file, on 2026-12-26.

**Note 2026-12-26:** webui/static/compiler/worker.js and webui/static/inpage/compile.js are back from OH-680, which landed and is done.

**Note 2026-12-29:** Lends webui/static/compiler/worker.js, tests/webui/test_compiler_page.py and docs/research/web-compile/README.md (the only file under docs/research/web-compile/**, so that pattern is dropped whole) to OH-693, whose fix makes the compiler's progress line move while a large file arrives; it is written, tested and reviewed and waited only on this claim. Dropped from touches until OH-693 lands. Checked on 2026-12-29: no session held OH-244, no worktree held an uncommitted change to the three files, and the branches that still differ from master there are earlier versions of work that landed (OH-380, OH-401, OH-680).

**Note 2026-12-29:** webui/static/compiler/worker.js, tests/webui/test_compiler_page.py and docs/research/web-compile/** are back from OH-693, which landed (55588114) and is done. This ticket looks finished and is ready for a closing check: the Uno, the XIAO SAMD21 and the XIAO ESP32-C3, C5 and C6 build in the tab, all 45 tests of tests/webui/test_compiler_page.py passed on 2026-12-29 on a site built from 55588114, and no session, worktree or branch was found holding work of its own still to land. Under Left, the RP2040 has no server recipe to match and the SAMD21's __FILE__ is OH-247's. Not checked on 2026-12-29: tests/webui/test_compile_wasm.py, which holds the bytes to the server's. Whoever closes it decides; it is left in-progress.
