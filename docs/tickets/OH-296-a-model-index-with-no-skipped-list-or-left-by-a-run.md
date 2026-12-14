---
id: OH-296
title: A model index with no skipped list, or left by a run that raised, can still
  list a stale mesh
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/import_3d_model.py
- tests/rules/test_import_3d_model.py
---

Left by OH-260 (8fc80da) and named by its completion review. (1) tools/import_3d_model.py write_index reads the boards the composer skipped from the index's 'skipped' key, so an index written before that key lists every COMPOSED board with a .glb on disk until the composer runs again. Falling back to 'COMPOSED boards the old index did not list' only when the key is missing would close it, at the cost of hiding a newly added board until then. (2) A fetched MODELS import that raises ends main() before write_index, so the earlier index stays, and a later --parts or --chip run lists that old mesh by file presence (read, not run). (3) No test covers write_index refusing an index it cannot read. Paths it will want, claimed when it is started: tools/import_3d_model.py, tests/rules/test_import_3d_model.py.

**Note 2026-12-14:** Done 2026-12-14 (762348d, 54d5ff0), without OCP: write_index and its tests do not import it. (1) An index with no 'skipped' key takes the COMPOSED boards it did not list as skipped, and writes them down; the cost is a board new to COMPOSED since, kept out until the composer names it. (2) main writes the index before a model's raise goes on, with that chip under a new 'failed' list and its boards at file None; later runs keep a failed chip out until an import of it succeeds (write_index's converted/failed arguments). Unavailable (no OCP) and --check still write nothing. (3) read_index refuses, by path, a document that is not an object, boards that are not an object, and skipped or failed that are not lists of names. Tests in tests/rules/test_import_3d_model.py, red on the old code and green now: test_an_index_from_before_the_skipped_list_does_not_bring_back_a_board (Skipped served from its old .glb), test_a_model_whose_import_raised_is_not_served_from_its_old_mesh (Broken Board still /models/Broken.glb after main raised), test_an_index_that_does_not_read_as_one_is_refused_by_path (four of six shapes accepted; one test, not parametrised, since test_inventory counts each def once). The composer's write_index call now reads the old index too, so a corrupt one refuses there instead of being overwritten. Parts (convert_part) are not covered by 'failed'. python3 tools/checkall.py --quiet: all 12 checks pass.
