---
id: OH-551
title: A misspelt key in electricalOf leaves a part without a number and every test
  passes
status: in-progress
priority: P3
owner: worker/batch-oh-537
created: '2026-12-25'
touches:
- tests/webui/test_board3d.py
---

Found by OH-529's reviewer. `electricalOf` in webui/static/parts.js copies each number a part publishes into the name webui/static/circuit.js reads it by. `test_every_number_a_part_publishes_crosses_into_the_renderer` in tests/webui/test_board3d.py holds only the right-hand side: it looks for the text `spec.<name>`. The name on the left is held by nothing.

Checked on origin/master 9280bd24: with `absoluteAmps: spec.absolute_amps` written as `absoluteAmp: spec.absolute_amps`, no LED on the page can be declared destroyed, and tests/webui/test_bench_drive.py, test_board3d.py, test_circuit.py, test_lit_lens.py and tests/rules/test_import_3d_model.py give 319 passed, 29 skipped and no failure. It is the defect that test's own docstring describes, by the other side of the line.

Needs: the test runs `electricalOf` itself under node on each published part's extras (the function is not exported and needs nothing of three.js, so its source can be cut from the file, as other tests here do), and compares the keys and values with the names `analyse` reads. `JS_NAME` in tests/webui/test_circuit.py is that table today.

Done when a test fails for the misspelling above, and for each other number's key misspelt in turn, and passes on the file as it is. No change to webui/static/parts.js is needed, so this need not wait for OH-161.
