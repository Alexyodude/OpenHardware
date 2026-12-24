---
id: OH-400
title: 'Release 0.1.1: the hosted boards show their pins, and ten draw their own model'
status: in-progress
priority: P1
owner: oh-400-worktree
created: '2026-12-24'
touches:
- pyproject.toml
- README.md
- docs/releases/0.1.1.md
- docs/releases/publishing.md
- tests/webui/test_release_notes.py
---

sim.haas-lab.com runs 0.1.0, whose boards draw as blank slabs and whose bench offers no part. The fixes (OH-384, OH-245, OH-391, OH-394) are on master and no release carries them. This ticket is the version bump, the notes, and the README, which still says the page will be live once 0.1.0 is released. Done when a Pages run dispatched on master passes on the bumped commit; the tag waits for the owner's yes.

## Milestones

- [x] `pyproject.toml` states 0.1.1 and `docs/releases/0.1.1.md` exists, as the tag's checks need
- [x] Each fix the notes claim (OH-384, OH-245, OH-391, OH-394) is on master at the bumped commit
- [x] The notes' lists of boards and parts match what `tools/site_licences.py` lets the site publish
- [x] The notes and README have been read against the code by a second model, and what it found is settled
- [x] A Pages run dispatched on master passes on the bumped commit

**Note 2026-12-24:** Codex read the notes, the README and pages.yml against the code (moi-duel is not installed on this machine, so its half was run with codex exec -s read-only). No blocker for the tag. Settled in the notes: a sketch does leave the tab when Run on a real board is pressed; the redraw figures now are OH-245's recorded ones; a local server does not build for every other board; 1/10 of real time was 1/11; CMake and Node were missing from the build steps; the PlatformIO 403 advice was stale since OH-378. publishing.md now shows 0.1.1's commands. Not taken: that the notes say the page is live some minutes before the deploy ends. The curl retries it named are OH-386 and OH-387.

**Note 2026-12-24, later:** Codex read the notes four times and settled on the fourth. A separate architect review then found that 23 of 685 pads have no room for their name, so the notes now say a pin is named where there is room and in the table beside the view. Filed from this reading: OH-404, the hosted page's line that nothing you load leaves the tab.

**Note 2026-12-24, the run:** Pages run 51511979136, dispatched on master at ba61b784, passed: 116 tests of the built site, release and deploy skipped as they are without a tag. Later commits touch only docs, tickets, tests and `tools/tickets.py`, none of which the site carries. The notes' size table held a local build's figures, about 127 kB over this run's, and now holds the run's; the per-chip sizes are from the live site's compiler manifest, whose total is the run's to the byte. `v0.1.1` is not tagged: that waits for the owner's yes.
