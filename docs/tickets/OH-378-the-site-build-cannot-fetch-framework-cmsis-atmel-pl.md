---
id: OH-378
title: 'The site build cannot fetch framework-cmsis-atmel: PlatformIO''s registry
  answers 403 to direct downloads, so no clean build or release works'
status: open
priority: P1
created: '2026-12-23'
---

Filed from MOI-2547. The first Pages run ever (51273453969, sim-haas-lab a910cfe, 2026-12-23) stopped after 56 min in 'Build the site': tools/build_compiler.py's fetch_pinned(CMSIS_ATMEL) got 'HTTP Error 403: Forbidden' from https://dl.registry.platformio.org/download/platformio/tool/framework-cmsis-atmel/1.2.2/framework-cmsis-atmel-1.2.2.tar.gz. It is not a flake or a block on GitHub's runners. From another network the same URL answers 403 to every client tried, with the body 'This download method is not supported. Please use PlatformIO Core to install packages.' So every build with an empty third_party/compiler-cache fails, and OH-376's release cannot be built. Machines that fetched the archive earlier still have it cached and do not see this.

The other 34 pins of build_compiler.py, build_site.py's Pyodide and site_licences.py's five texts all answered on 2026-12-23 with the pinned bytes, some in that run and the rest from MOI-2547.

The change, in tools/build_compiler.py: get CMSIS_ATMEL the way the registry supports. Checked from MOI-2547: PlatformIO Core 6.2.0 in a fresh venv, with PLATFORMIO_CORE_DIR set to an empty temporary directory, running `pio pkg install -g --tool "platformio/framework-cmsis-atmel@1.2.2"`, leaves the untouched archive in <core dir>/.cache/downloads. Its sha256 is the pinned de7778f049e2558e1c8dbb50478f47c5680d4b393bc49e702203ffdd7a6ca60c. The file's name there is a hash, so pick it by sha256, put it in third_party/compiler-cache under the pin's name, and keep fetch_pinned's size and sha256 check on it. Do not send PlatformIO's User-Agent to the old URL: that goes round the refusal. Do not take another copy or loosen the pin either: the comment on CMSIS_ATMEL says why no upstream release has these bytes, and the bundle's source/ ships this exact archive.

In the same function, build() compiles all three toolchains before it fetches BUNDLE_PINS. Fetch every pin first, so a dead download stops the build before the compile and not 56 minutes in.

Waits on two claims. OH-244 holds tools/build_compiler.py, so this ticket does not claim it: OH-244 lends it first, as it lent the site build to OH-376. If PlatformIO Core is installed by a workflow step rather than by build_compiler.py, that step is in .github/workflows/pages.yml, which OH-376 holds, and its push needs a credential with GitHub's workflow scope. Installing it from build_compiler.py, pinned, into a temporary environment avoids both and also fixes a build on a new machine.

Proof it is done: with an empty third_party/compiler-cache, fetching every pin succeeds and the cached framework-cmsis-atmel-1.2.2.tar.gz has the pinned sha256; a test fails if build() compiles before every pin is fetched; and a Pages run gets past 'Build the site'.
