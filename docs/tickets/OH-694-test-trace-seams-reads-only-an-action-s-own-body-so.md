---
id: OH-694
title: test_trace_seams reads only an action's own body, so OH-511's waiting patch
  fails it
status: done
priority: P2
owner: worker/oh-694
created: '2026-12-29'
touches:
- tests/webui/test_trace_seams.py
---

Found while re-testing OH-649's waiting patch on master at 5d673436, on 2026-12-29.

`test_an_action_lists_the_routes_its_function_asks` in tests/webui/test_trace_seams.py (OH-680) reads the `api(...)` calls in the body of each action's own function. OH-511's patch, the second of the queue that waits for webui/static/emulator.js, moves those calls out of `buildSketch`, `loadBoardImage` and `loadArtefact`: `replaceBoard(route, request)` asks for the route it is handed, and `drawLoadedBoard()` asks for the state. So the test fails with `AssertionError: buildSketch`, `[]` against the two routes, on OH-511's commit and on each of the eleven after it up to OH-649's f5f27e7f. It passes on master and with OH-503's patch alone.

Only the test's reading is out of date: the same routes are asked, and trace-seams.js gives a request to the open action by its route, whichever function asks. That was read, and not run with a recording.

The test's file is not claimed, so this can land before OH-511 does, and then the queue needs no change for it. The patch below was run on 2026-12-29: 19 passed on master, with OH-511's emulator.js, and with OH-649's. With `buildSketch` made to ask for `/api/board/load` the test still fails and names it. The later branches of the queue (OH-646, OH-650 and on) were not tried.

Done when the test passes with master's emulator.js and with OH-511's, and fails where an action asks for a route it does not list.

## The patch

```diff
diff --git a/tests/webui/test_trace_seams.py b/tests/webui/test_trace_seams.py
index f179a791..70c88d56 100644
--- a/tests/webui/test_trace_seams.py
+++ b/tests/webui/test_trace_seams.py
@@ -164,8 +164,14 @@ def test_an_action_lists_the_routes_its_function_asks(tmp_path):
     page = (STATIC / "emulator.js").read_text(encoding="utf-8")
     # Two addresses the page puts together, and the routes they are of.
     page = page.replace("api(boardStateUrl())", 'api("/api/board/state")')
+    # OH-511 gives the three that load a board two helpers: one asks the route it
+    # is handed, the other asks for the state.
+    helpers = re.findall(r"^async function drawLoadedBoard\(.*?^}", page, re.M | re.S)
+    page = page.replace("replaceBoard(", "api(")
     for name, action in actions.items():
         [body] = re.findall(rf"^async function {name}\(.*?^}}", page, re.M | re.S)
+        if "drawLoadedBoard(" in body:
+            body += helpers[0]
         asked = re.findall(r"\bapi\(([^,)]+)", body)
         routes = {re.match(r"[\"`](/api/[a-z0-9/-]+)", one)[1] for one in asked}
         assert sorted(routes) == sorted(action["asks"]), name
```

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] tests/webui/test_trace_seams.py passes on master's emulator.js.
- [x] test_an_action_lists_the_routes_its_function_asks passes with the emulator.js of OH-511 and of every later branch of that queue. (This said the whole file, which OH-455 fails for another reason: OH-695.)
- [x] It fails, naming the action, where an action asks for a route it does not list, by itself or through a helper, on master's emulator.js and on OH-511's.
- [x] The rows of tools/checkall.py this change can move pass, and the change is on origin/master.

**Note 2026-12-29:** Fixed, and not with the patch above. The test now reads the routes written in every function of the page an action reaches, so no helper is named in it and the line that stood in for boardStateUrl() is gone. Run with the emulator.js of master and of 50 branches (OH-503 to OH-667) in a copy: 49 of the 51 pass, where the old test passed on 2. The other two are OH-455's, which fail another test in the file over a route with no name, and that is OH-695. On master, OH-511, OH-649 and OH-667 the test fails and names the action where its own body, or a function it calls, asks for an unlisted route, and where a listed one is not asked.

**Note 2026-12-29:** A sonnet architect reviewed it and approved. What the test no longer sees: a route put together from parts or held in a name outside every function, which the old one failed on with a TypeError, and a route asked by fetch and not by api. Neither is in emulator.js on master, where the one fetch is in api.

**Note 2026-12-29:** Landing came back at claim check: the commit that files OH-695 was among this ticket's, and a new ticket's file has to be checked and pushed under its own id. It is now pushed by itself, after these.

**Note 2026-12-29:** Landed on master as 9c78f6e8.
