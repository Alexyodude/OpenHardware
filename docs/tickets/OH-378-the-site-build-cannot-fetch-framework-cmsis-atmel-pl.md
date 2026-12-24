---
id: OH-378
title: 'The site build cannot fetch framework-cmsis-atmel: PlatformIO''s registry
  answers 403 to direct downloads, so no clean build or release works'
status: in-progress
priority: P1
owner: oh-378-worker
created: '2026-12-23'
touches:
- tools/compiler_pins.py
- tests/webui/test_compiler_pins.py
- tools/build_site.py
- tests/webui/test_site_build.py
---

Filed from MOI-2547. The first Pages run ever (51273453969, sim-haas-lab a910cfe, 2026-12-23) stopped after 56 min in 'Build the site': tools/build_compiler.py's fetch_pinned(CMSIS_ATMEL) got 'HTTP Error 403: Forbidden' from https://dl.registry.platformio.org/download/platformio/tool/framework-cmsis-atmel/1.2.2/framework-cmsis-atmel-1.2.2.tar.gz. It is not a flake or a block on GitHub's runners. From another network the same URL answers 403 to every client tried, with the body 'This download method is not supported. Please use PlatformIO Core to install packages.' So every build with an empty third_party/compiler-cache fails, and OH-376's release cannot be built. Machines that fetched the archive earlier still have it cached and do not see this.

The other 34 pins of build_compiler.py, build_site.py's Pyodide and site_licences.py's five texts all answered on 2026-12-23 with the pinned bytes, some in that run and the rest from MOI-2547.

The change, in tools/build_compiler.py: get CMSIS_ATMEL the way the registry supports. Checked from MOI-2547: PlatformIO Core 6.2.0 in a fresh venv, with PLATFORMIO_CORE_DIR set to an empty temporary directory, running `pio pkg install -g --tool "platformio/framework-cmsis-atmel@1.2.2"`, leaves the untouched archive in <core dir>/.cache/downloads. Its sha256 is the pinned de7778f049e2558e1c8dbb50478f47c5680d4b393bc49e702203ffdd7a6ca60c. The file's name there is a hash, so pick it by sha256, put it in third_party/compiler-cache under the pin's name, and keep fetch_pinned's size and sha256 check on it. Do not send PlatformIO's User-Agent to the old URL: that goes round the refusal. Do not loosen the pin or substitute another release either: the comment on CMSIS_ATMEL says no upstream release has these bytes. The other way is to host this exact archive as an asset on an OpenHardware GitHub release and change only the pin's URL, which keeps PlatformIO out of the build. That needs its licence terms checked and publishes a file in the owner's name, so ask the owner before choosing it.

In the same file, build() compiles all three toolchains before it fetches BUNDLE_PINS. Fetch every pin first, so a dead download stops the build before the compile and not 56 minutes in.

Waits on OH-244, which holds tools/build_compiler.py, so this ticket does not claim it: OH-244 lends it first, as it lent the site build to OH-376. OH-244 also holds tests/webui/test_compile_wasm.py and test_compiler_page.py, so put the new test in a file of its own. If PlatformIO Core is installed by a workflow step rather than by build_compiler.py, that step is in .github/workflows/pages.yml, which OH-376 holds, and its push needs a credential with GitHub's workflow scope. Installing it from build_compiler.py, pinned, into a temporary environment avoids both and also fixes a build on a new machine.

Proof it is done: with an empty third_party/compiler-cache, fetching every pin succeeds and the cached framework-cmsis-atmel-1.2.2.tar.gz has the pinned sha256; a test fails if build() compiles before every pin is fetched; and a Pages run gets past 'Build the site'. Do not start that run on master to prove it: on 2026-12-23 master's pages.yml deploys publicly on a run started by hand. The version on the branch sim-haas-lab, where the failed run was, releases only on a v* tag. That branch is not merged, so if the release is built from it, the fix has to reach it too.

## Milestones

- [x] `tools/compiler_pins.py`, run with an empty `third_party/compiler-cache`, gets every pin of `tools/build_compiler.py`, and the cached `framework-cmsis-atmel-1.2.2.tar.gz` has the pinned sha256.
- [x] `tools/build_site.py` gets every compiler pin before it compiles or lays out anything: a test fails when the fetch is taken out or moved after a compile.
- [x] Tests with no network show that the PlatformIO route is taken for the registry's pins only, picks the archive by sha256, refuses by name when no download matches, and leaves the pin's size and sha256 check in place.
- [x] A Pages run gets past 'Build the site'.
- [x] What still waits on OH-244's claim, `build_compiler.py` run on its own, is a ticket of its own.

**Note 2026-12-24:** OH-244 still claims tools/build_compiler.py and no one has lent it, so this ticket does not edit it. The fix goes where nothing is claimed: a new tools/compiler_pins.py gets every pin, the registry's through PlatformIO Core, and tools/build_site.py calls it before it does anything else. Since this was filed, c2952518 (OH-376) gave pages.yml a step that runs PlatformIO before the build, so Pages itself is unblocked; a clean build anywhere else, and the late failure, are not.

**Note 2026-12-24:** Pages run 51397618709 (master 2e4d01f1, 2026-12-23) passed 'Build the site' and the whole build job, with that workflow step.

**Note 2026-12-24:** tools/compiler_pins.py and its tests are written, and tools/build_site.py calls it first. PlatformIO Core 6.2.0 got framework-cmsis-atmel-1.2.2.tar.gz here, into an empty cache, and it has the pinned sha256; the same URL still answers a plain download from this machine with 403. Milestones 2 and 3 were checked by breaking the code: taking the fetch out of the site build, moving it after the parts, and eight other changes each turn a test red, with no network. Milestone 4 rests on the Pages run above, which used the workflow's own PlatformIO step and not this code. Milestone 1 waits on this network: ftp.gnu.org answers at under 10 kB/s, so getting every pin takes hours.

**Note 2026-12-24:** Codex wrote a version of its own and reviewed this one. From it came the compiler's lock around the downloads, a named error for a dead address, and BUNDLE_PINS first. An opus critic approved the shape and asked for two things. The site test that reached the network when it failed is fixed. The HTTP 403 paragraph in docs/releases/0.1.0.md stays: it is about a checkout of v0.1.0, which was published without this fix. The branch sim-haas-lab does not have this fix either, so a release built from it needs these commits.

**Note 2026-12-24:** OH-389 is `build_compiler.py` run on its own, which waits on OH-244.

**Note 2026-12-24:** Milestone 1: starting from an empty cache, all 35 pins came down and passed their size and sha256 checks. This network is slow and dropped two of them on DNS, so a script of ours called compiler_pins.fetch for eight at a time, and got those two again in a second run. `python tools/compiler_pins.py` then found every pin and exited 0. With framework-cmsis-atmel-1.2.2.tar.gz taken out of the cache, the same command got it again through PlatformIO, the same bytes, and left nothing in the temporary directory. No Pages run of this code has been made yet. The proof's clause about build() is met for the site build only: build_compiler.build() run on its own still compiles before it downloads, which is OH-389.
