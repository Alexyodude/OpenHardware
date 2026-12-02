---
id: OH-260
title: The importer indexes a stale .glb by file presence and fetches the MSOP-8 STEP
  unpinned
status: in-progress
priority: P3
owner: batch-oh-230
created: '2026-11-05'
touches:
- tools/import_3d_model.py
- tests/rules/test_import_3d_model.py
---

Carried through OH-163 from OH-199's and OH-161's reviews. (1) write_index lists every entry, with file None where no .glb is on disk, while the composer (since OH-199) leaves a skipped board out of the index; and an 'import_3d_model.py --all' run re-indexes a stale .glb by file presence alone, so a board whose import now fails keeps an index entry for an old mesh. (2) part_pads parses the footprint twice after the pin check. (3) The MSOP-8 STEP (the MCP9808's, OH-161 step 5 slice 4d) is fetched from KiCad master without a pinned revision or digest, unlike the models fetched by tag.

Paths it will want, claimed when it is started rather than now (open tickets may not share a claim): `tools/import_3d_model.py`, `tests/rules/test_import_3d_model.py`.

**Note 2026-12-03:** Fix: write_index records as 'skipped' the COMPOSED boards a composer's list lacks, and an importer run keeps them out; part_pads parses the pinned bytes once; the MSOP-8 STEP is fetched at kicad-packages3D 6a893991 and held to 125469 bytes and its sha256. Not covered: (a) an index.json written before this change has no 'skipped', so one importer run lists everything until the composer runs again; (b) a fetched MODELS import that raises aborts before write_index and leaves the earlier index, old mesh included; (c) 'compose_board_3d.py --board Y' passes every unskipped composition, so it lists again a board an earlier full run skipped (composer, held by OH-199: follow-up ticket).

**Note 2026-12-03:** Landing came back: the follow-up ticket was filed in a commit on top of the fix, while OH-260 was held. A new ticket owns its own file, so the claim check refused it, and origin had meanwhile taken the same id (OH-285). The filing commit was dropped unpushed; the follow-up is filed after OH-260 is released.

**Note 2026-12-03:** Landing came back: two pushes were rejected because origin moved during the test run, and the third run stopped on origin's own duplicate OH-292 (renumbered since by f40e3ff). No change to OH-260's code.
