---
id: OH-315
title: 'import_3d_model breaks on cadquery-ocp 8: TopoDS.Solid_s is gone and Bnd_Box.Get
  no longer converts'
status: done
priority: P3
created: '2026-12-03'
touches:
- tests/rules/test_import_3d_model_ocp.py
- tools/import_3d_model.py
- tests/rules/test_import_3d_model.py
- tests/rules/test_eagle.py
---

Found under OH-230 (2026-12-03). With cadquery-ocp 8.0.1.1.0, the version pip installs today, three tests in tests/rules/test_import_3d_model.py fail instead of passing or skipping: test_the_pcb_solids_own_faces_are_never_taken_for_a_film_on_it (tools/import_3d_model.py:521, AttributeError: module 'OCP.OCP.TopoDS.TopoDS' has no attribute 'Solid_s'), test_one_named_product_comes_out_of_an_assembly_in_its_own_frame and test_a_product_the_file_does_not_name_is_refused_naming_those_it_does (tools/import_3d_model.py:468, TypeError: Unable to convert function return value to a Python type, from Bnd_Box.Get()). The code is written against OCP 7's static-method names (the _s suffix) and nothing pins the version CLAUDE.md tells you to install. Either pin cadquery-ocp below 8 where the install is documented, or make import_3d_model work with both. tools/import_3d_model.py and tests/rules/test_import_3d_model.py are held by OH-263; this ticket claims only its own test until they are free.

**Note 2026-12-20:** Fixed for both OCP 7 and 8 (tested against cadquery-ocp 8.0.1.1.0 in a throwaway venv): topo_cast replaces TopoDS.Face_s/Solid_s, box_of reads CornerMin/CornerMax, ocp_collections finds TDF_LabelSequence and the XCAFPrs style map under their OCP 8 template names. Beyond the two the ticket named, read() and read_product() also broke on those typedefs. No pin needed. tests/rules/test_import_3d_model_ocp.py holds the casts and the box read with no OCP.
