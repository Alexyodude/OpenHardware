---
id: OH-296
title: A model index with no skipped list, or left by a run that raised, can still
  list a stale mesh
status: open
priority: P3
created: '2026-12-03'
---

Left by OH-260 (8fc80da) and named by its completion review. (1) tools/import_3d_model.py write_index reads the boards the composer skipped from the index's 'skipped' key, so an index written before that key lists every COMPOSED board with a .glb on disk until the composer runs again. Falling back to 'COMPOSED boards the old index did not list' only when the key is missing would close it, at the cost of hiding a newly added board until then. (2) A fetched MODELS import that raises ends main() before write_index, so the earlier index stays, and a later --parts or --chip run lists that old mesh by file presence (read, not run). (3) No test covers write_index refusing an index it cannot read. Paths it will want, claimed when it is started: tools/import_3d_model.py, tests/rules/test_import_3d_model.py.
