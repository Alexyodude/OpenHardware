---
id: OH-295
title: compose_board_3d.py --board lists again a board an earlier run skipped
status: open
priority: P2
created: '2026-12-03'
---

Found under OH-260. write_index now records in index.json, as 'skipped', the COMPOSED boards the composer's list lacks, and an importer run keeps them out. The composer's own skip set holds only boards of this run: 'compose_board_3d.py --board Y' passes every composition not skipped in this run, so a board X that an earlier full run skipped is listed again, with whatever .glb is on disk, and leaves 'skipped'. Also, the comment at that write_index call still says 'import_3d_model.py --all' indexes COMPOSED by file presence, which is no longer so. Paths it will want, claimed when it is started rather than now, because OH-199 holds them (open tickets may not share a claim): tools/compose_board_3d.py, tests/rules/test_compose_board_3d.py.

**Note 2026-12-20:** Skipped from the batch: it must edit tools/compose_board_3d.py, which OH-199 (in-progress, oh-199-worktree) claims, and open tickets may not share a claim. Item 5 of OH-199 (a skipped board's stale model) is the same area, so take this after OH-199 is done.
