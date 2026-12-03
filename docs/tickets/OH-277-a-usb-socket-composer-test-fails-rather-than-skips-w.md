---
id: OH-277
title: A USB socket composer test fails rather than skips where OCP is installed and
  the modelled socket is not built
status: in-progress
priority: P3
owner: batch-oh-263
created: '2026-12-03'
touches:
- tests/rules/test_compose_board_3d.py
---

Found 2026-12-03 under OH-245, in a worktree with cadquery-ocp 7.9.3.1.1 installed and third_party/ never fetched. tests/rules/test_compose_board_3d.py::test_a_usb_socket_faces_off_the_board_a_cable_can_reach fails with tools.import_3d_model.Unavailable: third_party/modelled/USB2.0-TYPE-C.obj has not been built. Run: python tools/model_from_datasheet.py --part USB2.0-TYPE-C (line ~1448). It is the sixth of the class OH-250 names five of; OH-250 did not see it because the test importorskips OCP first, so it fails only where OpenCASCADE is installed, which is where it is meant to run. Done when: it skips naming the file and the command when that model is not built, still fails when the model is present and wrong, and a test shows the skip, red with the old behaviour. Fold into OH-250 if whoever takes OH-250 prefers one ticket.

**Note 2026-12-03:** Fixed: test_a_usb_socket_faces_off_the_board_a_cable_can_reach skips, naming third_party/modelled/USB2.0-TYPE-C.obj and the command that builds it, where that model is not built. New test test_the_usb_socket_test_skips_where_its_model_is_not_built failed with tools.import_3d_model.Unavailable before the fix and passes after it. Live check, with the model and XIAO layouts read from the main checkout: the test passes with the real model, and fails (does not skip) with every vertex of the model halved.
