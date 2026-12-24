---
id: OH-379
title: 'A pinned download that stops answering is found only while releasing: fetch
  every pin daily into an empty cache'
status: in-progress
priority: P2
owner: oh-379-worktree
created: '2026-12-23'
touches:
- tools/check_pinned_downloads.py
- tests/rules/test_pinned_downloads.py
- .github/workflows/pinned-downloads.yml
---

Filed from MOI-2547. The instance is the 403 on framework-cmsis-atmel that stopped Pages run 51273453969 (OH-378). The site build fetches about 1 GB from 41 pinned URLs on other people's servers, and nothing asks whether they still answer. fetch_pinned only goes to the network when third_party/compiler-cache lacks the file, so on a machine that has built once a dead URL is never asked for again. The rules workflow runs on every push but never fetches a pin. The one build that starts with an empty cache is Pages, which runs on a release tag or by hand, so a withdrawn download is found while releasing.

The change: a daily scheduled workflow of its own, .github/workflows/pinned-downloads.yml, that runs a new tools/check_pinned_downloads.py. The checker collects every pin from build_compiler.py, build_site.py and site_licences.py by reading those modules, not from a second list, so a new pin is covered the day it is added. It gets each one through the build's own fetch into an empty temporary cache, with no compiling, so the size and sha256 are checked and a pin with its own route (the PlatformIO one) is tested by that route. It goes on past a failure, prints every pin that failed with its error, and exits non-zero if any did. A schedule runs only from the default branch, so it has to be on master.

Land it after OH-378: before that it is red every day for a known reason. All three files it claims are new, so it needs no other ticket's claim. The push adds a file under .github/workflows/, which needs a credential with GitHub's workflow scope; MOI's Linux workers' gh token has none (OH-346, OH-375), so a worker without it hands the push to the owner.

Proof it is done: tests/rules/test_pinned_downloads.py, with no network, fails if a pin of any of the three modules is left out, and shows one refused and one wrong-content pin both named in one run with a non-zero exit; and a run of the workflow on master gets every pin.

## Milestones

- [x] 1. tools/check_pinned_downloads.py finds every pin of the three modules by reading them, and the test fails when one is left out
- [x] 2. With no network, one refused pin and one wrong-content pin are both named in one run that exits non-zero, and the pins after them are still asked for
- [x] 3. A server that accepts and then says nothing fails its own pin instead of hanging the run
- [ ] 4. A real run from this machine, starting from an empty cache, gets every pin, the PlatformIO one by the build's own route (OH-378)
- [ ] 5. The daily workflow is written, with a test that it runs daily and runs the checker
- [ ] 6. A run of the workflow on master gets every pin

**Note 2026-12-24:** Milestones 4 and 5 reworded: OH-378 puts the PlatformIO route in tools/compiler_pins.py, with a fetch(pin) that raises on failure, agreed with its worker today. The checker calls that, so the workflow needs no copy of Pages' PlatformIO step. The checker imports compiler_pins, so it cannot land before OH-378.

**Note 2026-12-24:** Milestones 1 to 3 checked: tests/rules/test_pinned_downloads.py passes, and fails when any one of the three modules, or pins kept in a dict, is left out, when a failure exits 0, when the build's real cache is used, and when the PlatformIO route is skipped. With the silence limit taken out the silent-server test hangs.
