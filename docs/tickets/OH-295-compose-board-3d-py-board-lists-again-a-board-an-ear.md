---
id: OH-295
title: compose_board_3d.py --board lists again a board an earlier run skipped
status: in-progress
priority: P2
owner: chat/oh-295
created: '2026-12-03'
touches:
- tools/compose_board_3d.py
- tools/import_3d_model.py
- tests/rules/test_import_3d_model.py
---

Found under OH-260. write_index now records in index.json, as 'skipped', the COMPOSED boards the composer's list lacks, and an importer run keeps them out. The composer's own skip set holds only boards of this run: 'compose_board_3d.py --board Y' passes every composition not skipped in this run, so a board X that an earlier full run skipped is listed again, with whatever .glb is on disk, and leaves 'skipped'. Also, the comment at that write_index call still says 'import_3d_model.py --all' indexes COMPOSED by file presence, which is no longer so. Paths it will want, claimed when it is started rather than now, because OH-199 holds them (open tickets may not share a claim): tools/compose_board_3d.py, tests/rules/test_compose_board_3d.py.

**Note 2026-12-20:** Skipped from the batch: it must edit tools/compose_board_3d.py, which OH-199 (in-progress, oh-199-worktree) claims, and open tickets may not share a claim. Item 5 of OH-199 (a skipped board's stale model) is the same area, so take this after OH-199 is done.

**Note 2026-12-20:** Skipped again (2026-12-20 run): tools/compose_board_3d.py is still claimed by OH-199 (in-progress, oh-199-worktree), and nothing was edited. tests/rules/test_compose_board_3d.py is unclaimed now. The fix cannot move into the unclaimed tools/import_3d_model.py: write_index cannot tell a board composed this run from one the composer merely passed along, and keying on the .glb's digest at skip time fails rules/determinism.md (a deterministic re-compose writes the same bytes, so the board would stay skipped for good). Confirmed in write_index as read: with a composed list, skipped = COMPOSED boards that list does not name, so 'compose_board_3d.py --board Y' (which passes every COMPOSITION not skipped this run) brings an earlier-skipped X back. Design for the taker: in main(), when --board is given, leave out of write_index's tuple, beside this run's skipped, every spec not in 'wanted' whose board read_index(OUT / 'index.json') lists under 'skipped' (the importer's read_index already refuses a malformed index); a full run still re-decides every board. Red test in test_compose_board_3d.py: a full main() that skips X (layout present, schematic missing, as OH-199's test does), then main(['--board', Y]), and X must be absent from index.json's boards and present under skipped; then a full run with X composable brings it back. Also rewrite the comment at that write_index call: since OH-260 the importer keeps the index's skipped boards out, so 'indexes COMPOSED by file presence' is no longer true. Blocked only on OH-199's claim; set blocked so it stops being handed out, as OH-278 was.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims tools/compose_board_3d.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. tests/rules/test_compose_board_3d.py is claimed by OH-536 (in-progress), so the tests go in tests/rules/test_import_3d_model.py, beside the ones that hold the index's `skipped` list. An index written before that list existed says nothing under `skipped`; write_index already reads its unlisted boards as the skipped ones (OH-296), and `--board` has to read it the same way, so that reading becomes one function both call, in tools/import_3d_model.py.

**Note 2026-12-25:** Fixed. `main()` leaves out of the list it gives `write_index` each board this run was not asked for and the last index says was skipped; `skipped_before()` in tools/import_3d_model.py reads that, for `main()` and for an importer's run alike. Both new tests fail against origin/master's tools and pass here; tests/rules, run in five parts, had no failure (1051 passed, 396 skipped for vendor files or OpenCASCADE not here, 1 xfailed). check_layering, check_board_contract and check_part_schemas said SKIPPED: no PICSimLab source here. An architect agent (sonnet) that did not write it approved it. The composer itself is stood in for in the tests: no board was composed from vendor files.

## Milestones

- [x] 1. A test runs the composer in full with board X skipped, then with `--board Y`, and finds X absent from the index's boards, with the boards it serves, and present under `skipped`; it fails on the code before
- [x] 2. The same test holds that `--board X` with X composable, and a full run, each bring X back
- [x] 3. A test holds the same for an index written before the `skipped` list existed; it fails on the code before
- [x] 4. tests/rules passes with the change, or fails only where its base does
- [x] 5. A reviewer who did not write the change approves it
- [ ] 6. The change is on origin/master
