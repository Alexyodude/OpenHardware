---
id: OH-389
title: build_compiler.py run on its own still stops at PlatformIO's 403, after its
  toolchains have compiled
status: in-progress
priority: P2
owner: oh-389-worker
created: '2026-12-24'
---

Left over from OH-378, which could not edit tools/build_compiler.py because OH-244 claims it. This waits on OH-244: do it once that ticket is done or lends the file.

OH-378 added tools/compiler_pins.py, which gets every pin of build_compiler.py, the one on PlatformIO's registry through PlatformIO Core, and tools/build_site.py calls it before anything compiles. A run of tools/build_compiler.py on its own does not go through it. With an empty third_party/compiler-cache, build() compiles the three toolchains first, then calls fetch_pinned on each of BUNDLE_PINS, and stops at CMSIS_ATMEL with HTTP 403, most of an hour in. Until this is done, run tools/compiler_pins.py first: build_compiler.py then finds every pin in its cache.

The change: build() gets every pin, BUNDLE_PINS and each toolchain's sources, before wasm_tools is called, and gets the registry's pin the way compiler_pins.fetch does. The simplest place for that code is then build_compiler.py itself, inside fetch_pinned, with tools/compiler_pins.py kept only as the command that gets everything, or removed. compiler_pins.fetch_all takes build_compiler's lock, and the lock refuses a second holder, so build() must not call fetch_all while it holds it. Keep the size and sha256 check on what PlatformIO gives.

In the same function, fetch_pinned renames its .partial file to the pin's name before checking it. A download cut short by the server, where the size was stated, raises nothing, so the short file is kept under the pin's name and refused on every later run until someone deletes it. Check the size and sha256 on the .partial file, and rename it only when they are right. The review of OH-378 reproduced this.

Proof it is done: a test with no network fails if build() compiles before every pin is fetched, and another fails if build_compiler.py asks the registry's address for the file directly. After that the PlatformIO step of .github/workflows/pages.yml has nothing left to do. Removing it needs a push credential with GitHub's workflow scope, so it is not part of this ticket.

## Milestones

- [ ] A test with no network fails when `build()` compiles before every pin is fetched.
- [ ] A test with no network fails when `build_compiler.py` asks PlatformIO's registry for the file directly.
- [ ] A test with no network fails when a short or wrong download is kept under the pin's name.
- [ ] The change is in `tools/build_compiler.py` on master, which needs OH-244's claim on that file.

**Note 2026-12-24:** Taken. OH-244 is still in progress and claims tools/build_compiler.py, and nobody has lent it. OH-378 is still in progress and claims tools/compiler_pins.py, tools/build_site.py and their tests. So this session edits none of them: it writes the change in a scratch copy, checks it there, and leaves it here to be applied.
