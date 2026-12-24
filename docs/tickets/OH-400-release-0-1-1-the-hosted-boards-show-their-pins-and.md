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
---

sim.haas-lab.com runs 0.1.0, whose boards draw as blank slabs and whose bench offers no part. The fixes (OH-384, OH-245, OH-391, OH-394) are on master and no release carries them. This ticket is the version bump, the notes, and the README, which still says the page will be live once 0.1.0 is released. Done when a Pages run dispatched on master passes on the bumped commit; the tag waits for the owner's yes.

## Milestones

- [ ] `pyproject.toml` states 0.1.1 and `docs/releases/0.1.1.md` exists, as the tag's checks need
- [ ] Each fix the notes claim (OH-384, OH-245, OH-391, OH-394) is on master at the bumped commit
- [ ] The notes' lists of boards and parts match what `tools/site_licences.py` lets the site publish
- [ ] The notes and README have been read against the code by a second model, and what it found is settled
- [ ] A Pages run dispatched on master passes on the bumped commit
