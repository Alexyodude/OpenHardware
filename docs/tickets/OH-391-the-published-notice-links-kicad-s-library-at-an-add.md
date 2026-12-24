---
id: OH-391
title: The published NOTICE links KiCad's library at an address that answers 404
status: in-progress
priority: P1
owner: oh-391-worker
created: '2026-12-24'
touches:
- tests/webui/test_site_build.py
---

**Do this before the next `v*` tag.** OH-385 pinned `KICAD_3D` in
`tools/import_3d_model.py` to a commit. `tools/site_licences.py` line 74 takes
the repository's address from it with `removesuffix("-/raw/master")`, which no
longer matches, so `KICAD_PACKAGES3D` is now the whole raw address with the
commit in it. The published NOTICE says "`parts/` holds component meshes from"
that address, and it answers 404 without a file path after it. Each part's own
address in the NOTICE works.

Do:

1. Take the repository's address from `KICAD_3D` by cutting at `/-/raw/`, and
   have the NOTICE name the commit beside it.
2. Name the pinned commit (`Fetch.commit` in `tools/board_sources.py`) on each
   board's line in the NOTICE, so a reader can find the files the licence was
   read beside.
3. `tests/rules/test_site_licences.py` line 22 and
   `tests/webui/test_site_build.py` line 248 build a source address by adding
   `-/raw/master/...` to the constant, which now gives one that cannot exist.
   Build it from `KICAD_3D`.

Done when a test fails if the NOTICE's library address holds `/raw/`, and a
real NOTICE's address answers 200.

Waits for OH-245, which claims `tools/site_licences.py` and its test; claim them
when that ticket is done.

## Milestones

- [ ] 1. A test fails when the NOTICE's library address is not the library's own page, or is missing the full commit beside it
- [ ] 2. A test fails when a shipped board pinned to a commit is listed without it
- [ ] 3. A part at another commit than the pinned one is refused, by a test
- [ ] 4. The library's address in a NOTICE that `build_site.models()` wrote answers 200
- [ ] 5. `tests/webui/test_site_build.py` builds its part's address from `KICAD_3D`, and passes with `tools/site_licences.py` both as it is and fixed
- [ ] 6. The change to `tools/site_licences.py` and its test is on master (OH-245's files)
