---
id: OH-671
title: The rules job's corpus fetch fails when raw.githubusercontent.com refuses it;
  get the files with git instead
status: done
priority: P2
owner: worker/oh-671
created: '2026-12-26'
touches:
- tools/get_8088_tests.sh
- tests/rules/test_get_8088_tests.py
---

From MOI-2875. The rules run on branch flame-openhardware at c4379ee (51916490652, 2026-12-26) stopped in "Fetch a corpus slice". raw.githubusercontent.com answered 503 to 64 requests in four minutes, and 45 of the 50 files arrived (missing: A4, FF.6, 83.5, FE.0, 8E). OH-668's script did what it should: it named them and exited 1. The commit is not at fault. Every step after the fetch, the tests included, did not run, so c4379ee is untested.

THE CAUSE. `tools/get_8088_tests.sh --opcodes` sends one curl per file, 50 to one server. In two runs on GitHub runners in Azure region westus3, this one and 51890584460, that server refused part of the requests over minutes: 64 of 109 here, 33 of 83 there. That the region is the reason is inferred from 2 of 2 runs there against 0 of 17 elsewhere.

- All 19 rules runs from 2026-12-25 17:14Z to this one were read. The two in westus3 had 503s: this one (64), and 51890584460 on master (33, which still got all 50). The 17 in other regions had none.
- The two runs OH-668 could not explain, 51620488075 and 51747774837, were in westus3 too. The reason was hidden then, so that it was the same 503 is likely, not shown.
- More tries is the wrong answer. curl already asks six times over about 31 seconds per file, and five files were refused all six times.

THE CHANGE. Get the slice with git from github.com, the server the job's checkout and its other clones already need: a shallow blobless clone in a temporary directory beside the corpus, a non-cone sparse checkout of the wanted files, then mv each into place. All the files come in one fetch. The patch below was run with the list in rules.yml: 50 files, 131 MB, 18 seconds, every file passes `gzip -t`. A second run asks for nothing (0.5 s). With F4, which the corpus lacks, it exits 1 and names F4. With the server unreachable it exits 128 with git's own reason and leaves nothing behind. Ctrl+C in the middle leaves nothing either; `kill` can leave the temporary directory, but no file where the tests look. rules.yml needs no edit.

- `git checkout HEAD -- <files>` in place of the sparse checkout fetches one file at a time (66 seconds, 50 fetches).
- The job already does this. `tools/import_pindefs.py --fetch` makes six blobless sparse clones from github.com. In westus3 runs 51890584460, 51620488075 and 51747774837 all six worked, starting about 4 seconds after the corpus step ended. This corpus (131 MB) has not been fetched that way from a westus3 runner.
- `sparse-checkout set --no-cone` needs git 2.35 or later. Ubuntu 22.04 has 2.34, where it stops with an error.
- If git fails part way, that run keeps none of its files. Files from earlier runs stay.

IT ALSO FIXES OH-670: a file is moved into place whole, so an interrupted run leaves no part of one behind. It covers OH-670's second point too: git checks each file's hash, so one cut short is refused.

tests/rules/test_get_8088_tests.py runs a local web server in place of `RAW`, so it needs a new stand-in: a local git repository in place of `REPO` (`uploadpack.allowFilter` on). Give `REPO` as a `file://` address: git ignores `--filter` and `--depth` for a plain path. Keep what it proves: a missing file is named and fails, the files that arrived are kept, a group opcode asks for each reg field. The two tests of curl's retries (refused once, long wait) go with curl. Add: the wanted files come in one fetch, an interrupted run leaves no file that the next run takes for whole, and a name given twice is not reported missing.

Done when those tests pass, a rules run on GitHub gets its 50 files, and `RAW` is gone. Say which region that run was in; only a westus3 run tests the cause. Then set OH-672 to open: it waits for this one.

flame-openhardware (OH-680) left master at f56ca59d. It gets this when master is merged into it, and until then its runs can fail the same way.

TURNED DOWN: running the job again, fewer opcodes, and going on with a file missing.

```diff
--- a/tools/get_8088_tests.sh
+++ b/tools/get_8088_tests.sh
@@ -51,28 +51,27 @@
   done
   set -- "${names[@]}"
   mkdir -p "$DEST/$SET"
-  fetched=0
-  missing=""
+  wanted=()
   for op in "$@"; do
     upper=$(printf '%s' "$op" | tr '[:lower:]' '[:upper:]')
-    out="$DEST/$SET/${upper}.json.gz"
-    if [ -s "$out" ]; then
-      fetched=$((fetched + 1))
-      continue
-    fi
-    # -S prints curl's own reason, so a file the corpus does not have (404)
-    # and a download that failed read differently in the log. The time limit is
-    # for a server that asks for a long wait: --retry obeys it otherwise. curl
-    # 8.18 gives up on such a wait with exit 0 and no file, or an empty one after
-    # a transfer cut short, so look at the file too.
-    if curl -fsSL --retry 5 --retry-all-errors --retry-max-time 120 \
-        "$RAW/$SET/${upper}.json.gz" -o "$out" && [ -s "$out" ]; then
-      fetched=$((fetched + 1))
-    else
-      rm -f "$out"
-      missing="$missing $upper"
-    fi
+    [ -s "$DEST/$SET/$upper.json.gz" ] || wanted+=("$upper")
   done
+  missing=""
+  if [ ${#wanted[@]} -gt 0 ]; then
+    # Beside the corpus, so that mv is a rename and a file is whole or absent.
+    tmp=$(mktemp -d "$DEST/fetch.XXXXXX")
+    trap 'rm -rf "$tmp"' EXIT
+    git clone -q --filter=blob:none --no-checkout --depth 1 "$REPO" "$tmp/c"
+    printf "/$SET/%s.json.gz\n" "${wanted[@]}" |
+      git -C "$tmp/c" sparse-checkout set --no-cone --stdin
+    git -C "$tmp/c" checkout -q
+    for upper in "${wanted[@]}"; do
+      # A name given twice has already been moved.
+      [ ! -s "$tmp/c/$SET/$upper.json.gz" ] || mv "$tmp/c/$SET/$upper.json.gz" "$DEST/$SET/"
+      [ -s "$DEST/$SET/$upper.json.gz" ] || missing="$missing $upper"
+    done
+  fi
+  fetched=$(($# - $(wc -w <<<"$missing")))
   # Nothing after this can tell that a file is missing: the tests check
   # whatever files they find, and zero cases report zero failures.
   if [ -n "$missing" ]; then
```

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] A slice asked for by `--opcodes` arrives whole from a git repository, all wanted files in one fetch, and a second run asks for nothing (`tests/rules/test_get_8088_tests.py`, red on the curl script).
- [x] A file the corpus lacks is named and fails the run, the files that arrived are kept, a group opcode asks for each reg field, and a name given twice is not reported missing (same file).
- [x] A run killed in the middle leaves no file that the next run takes for whole, and a git that fails leaves its own reason and no temporary directory (same file, red when the clone is made in place).
- [x] `RAW` and curl are gone from `tools/get_8088_tests.sh`, and the list in `rules.yml` gets its 50 files from github.com, each passing `gzip -t`.
- [x] The rules run on GitHub for the landed commit gets its 50 files; its region is written here.

**Note 2026-12-26:** The patch is applied with one comment added (--no-cone needs git 2.35). With the list in rules.yml, on this machine: 50 files, 131 MB, 17 seconds, all pass gzip -t; the same command again takes 0.3 s; 00 F4 exits 1 and names F4. The seven tests all fail on master's script (curl stubbed out), and each of five broken versions fails the test meant for it: clone made in place, one fetch a file, no look at what is there already, mv without the check for a name given twice, no trap.

**Note 2026-12-26:** Review found that a GIT_DIR in the environment, as git sets for a hook, would have put the tests' stand-in commits in the caller's repository. The tests now drop every GIT_ variable, checked with GIT_DIR set.

**Note 2026-12-26:** Landed as bc42b12e. Its rules run on GitHub (51922096810) is green: 50 files in 3.5 seconds, 3855 tests passed. The runner's region was us-west-2, not westus3, so the cause itself, refusals to runners in westus3, is still untested. The next rules run whose log says 'Region: westus3' under 'Set up job' shows it. An older fault in the same script, the whole-set fetch stopping after --opcodes, is OH-673.
