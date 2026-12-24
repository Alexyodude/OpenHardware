---
id: OH-390
title: The board composer downloads without a timeout, and keeps a KiCad model when
  its pinned commit moves
status: open
priority: P2
created: '2026-12-24'
---

OH-385 pinned the published boards' sources and KiCad's component library to
commits. Two things in `tools/compose_board_3d.py` were left, because OH-199
holds that file.

1. Three downloads there pass no timeout: the `urllib.request.urlopen` calls in
   lines 2591, 4912 and 5548 as OH-385 landed. A server that stops answering holds the
   composer until `pages.yml`'s 15 minute step limit. `FETCH_TIMEOUT_S` is
   already what the call at 6459 passes.
2. `cached()` keys a manufacturer's file by its URL, and a KiCad model by its
   name alone. So when KiCad's pinned commit moves, a tree that holds the old
   STEP goes on composing from it and says nothing. A fresh checkout, which is
   what a release builds in, is not affected.

Done when a test fails for any `urlopen` in the file without a timeout, and
another shows that a changed `KICAD_3D` commit fetches a KiCad model afresh.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done.
The tests belong in `tests/rules/test_compose_board_3d.py`.
