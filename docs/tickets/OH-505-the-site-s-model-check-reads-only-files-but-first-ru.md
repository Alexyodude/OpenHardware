---
id: OH-505
title: 'The site''s model check reads only files, but first runs in Pages: run it
  on every push over placeholder models'
status: done
priority: P2
owner: worker/oh-505
created: '2026-12-25'
touches:
- tests/webui/test_site_build.py
- tests/webui/test_site_browser.py
---

Pages run 51598999857 on b0dfb4f failed in 'Check the built site' on test_the_site_carries_every_model_it_may, 15 boards against 14 files. OH-498 has corrected the test. This is about why nobody saw it when OH-425 was pushed: the test reads only the built files and drives no browser, but it lives in tests/webui/test_site_browser.py, which skips whole without Playwright, and it wants a built site. So the rules run skipped it on that push, and it first ran in a Pages run started by hand, about 50 minutes into it.

The change: move that one test to tests/webui/test_site_build.py, which runs on every push and is already in the Pages step, on a fixture with two parameters.

- `placeholders`: a folder with a placeholder .glb for every row of site_licences.BOARD_MODELS and every import_3d_model.PARTS, indexed by the real import_3d_model.write_index() (OUT monkeypatched) and selected by the real build_site.models(). Runs everywhere.
- `built`: build/site/models, skipped by name where there is no build or it carries no models. In Pages a skip already fails the step, so nothing checked there is lost.

One test and not a helper with two callers: an assertion added to it runs on both sources, so the Pages copy cannot differ from the per-push one.

Tried as a prototype on 59f31cc0 and on b0dfb4f2, with no Playwright and no build/site: the old count fails 15 against 14 on `placeholders`, today's comparison passes there, `built` skips by name, all in under 0.1 s.

For whoever builds it:
- Do not import anything from test_site_browser.py: its module-level importorskip would skip all of test_site_build.py on every push, and the run would stay green.
- test_site_build.py already has a `_models(root, boards)` meaning something else, and the browser file still needs its own `_models()` for the tests that draw.
- A board's placeholder needs a glTF header, since write_index() reads its extras; 12 bytes of header and a `{"asset":{}}` chunk will do.
- Patch build_site.fetch_pinned, as the MIT notice test there does, or the test goes to the network.
- The module's docstring says "checked without building a site"; it will need a word on `built`.
- Leave a line at test_site_browser.py's `_models()` saying a check of the index alone belongs in test_site_build.py.

What it does not catch: a new check of the site's data written only in a module Pages alone runs; a board missing from the index while another board that shares its file is there (OH-498 says the same); anything about the real models, the page, the compiler or Pyodide. It is mostly a guard on the check itself, since the lists of boards are already compared on every push by tests/rules/test_compose_board_3d.py and test_site_models.py.

Turned down: moving the check into site_models.missing(), which runs for real only in Pages and reads the source folder, not the site; running the browser tests on every push, which needs Playwright, Emscripten and Pyodide for a check that needs none; waiting for OH-383's weekly run, which finds it up to a week late.

Done when: with the old count put back, `placeholders` fails with 15 against 14 without Playwright or a built site; with today's comparison it passes and `built` skips by name; and the next Pages run shows `built` passed and not skipped.

From MasterOrchInfinity's MOI-2613.

**Note 2026-12-25:** Taken. Both files are free and claimed here.

**Note 2026-12-25:** Written. One change from the plan above: subtests in one test, not a fixture with two parameters. CLAUDE.md and tools/inventory.py keep every test here one `def` to one collected test, and no test is parametrised. pytest's own `subtests` (in 9.0.2, which rules.yml and pages.yml both pin) still names each source, and its `SUBSKIPPED[built]` line is matched by the `grep -q SKIPPED` in the Pages step. Shown without Playwright: the old count fails on `placeholders` with 15 against 14; today's passes and `built` skips by name. On a build/site/models written by build_site.models() from placeholders, `built` passes, fails with a board file, a part or an index row taken out, and skips by name with an empty index.

**Note 2026-12-25:** Reviewed and tested. An opus architect that did not write it approved it, having failed `built` five ways on a models folder of its own. On b327c62e every suite passes (the pytest row run in five parts) and every checker passes, but for the three that want a PICSimLab source checkout and say SKIPPED. What is left after the landing is the Pages run; the ticket is done only once that shows `built` passed.

**Note 2026-12-25:** Landed as 42c69ebc. Pages run 51621483471, by hand on 5897392a, passed 'Check the built site' with "123 passed, 2 subtests passed" and nothing skipped, so `built` ran on the real site; release and deploy were skipped, as they are without a tag. The rules run on the same commit, 51621433818, passed `placeholders` and skipped `built` by name.

## Milestones

- [x] With the old count put back, the `placeholders` run fails with 15 boards against 14 files, without Playwright and without a built site
- [x] With today's comparison `placeholders` passes and `built` skips by name on a checkout with no build
- [x] `built` passes on a build/site/models the real build_site.models() wrote, fails when a model or a part is taken out of it, and skips by name when the build carries no models
- [x] No check is lost: tests/webui/test_site_browser.py keeps the tests that draw, and test_site_build.py passes and imports nothing from it
- [x] The checkers and the full pytest fail only where origin/master does
- [x] A reviewer who did not write the change approves it
- [x] A Pages run by hand on master, which publishes nothing, with the change in it shows `built` passed and not skipped
