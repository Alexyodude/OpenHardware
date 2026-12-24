---
id: OH-286
title: m4_oracle's fixtures are not byte-stable across zlib builds, though _dump says
  they are
status: done
priority: P2
owner: session/oh-286
created: '2026-12-03'
touches:
- tools/fixture_gz.py
- tests/rules/test_fixture_gz.py
- tools/m4_oracle.py
---

Found 2026-12-03 under OH-272 (it needs tools/m4_oracle.py, which OH-272 holds until it lands, so it is not in touches; claim it when taking this). _dump's comment says gzip.compress(..., mtime=0) means 'the same inputs give the same bytes, and a regeneration that changed nothing shows no diff'. That holds only on one zlib build: under zlib 1.4 (this machine's ZLIB_VERSION), regenerating tests/cortexm0/m4/vectors.json.gz and traces.json.gz with nothing changed gives the same JSON but different compressed bytes, so every regeneration shows a binary diff and the claim is false. Done when a no-change regeneration gives no diff on any zlib, e.g. by fixing the compressor (a pinned level and strategy is not enough, since deflate output is not specified across zlib versions), by committing the JSON uncompressed, or by having the regeneration leave a file alone when its decompressed JSON is unchanged; and the comment says which.

**Note 2026-12-20:** Skipped in a batch run: needs tools/m4_oracle.py, which OH-297 (open) claims; a second claim on it fails check_ticket_claims. Take it once OH-297 lands, or after reconsidering whether the two should merge.

**Note 2026-12-20:** Taken. tools/m4_oracle.py is still claimed by OH-297 (open), so this run does the part that does not need it. Milestones (this repo's tickets.py has no milestone command, so they live in this note and get ticked in later notes): 1. tools/fixture_gz.py writes gzipped JSON and leaves a file alone when its decompressed JSON is unchanged, whatever compressed bytes it has. Checked by tests/rules/test_fixture_gz.py, which fails against a plain gzip.compress writer. 2. A strict-xfail test in that file says m4_oracle._dump does not yet leave an unchanged fixture alone, so it starts failing once _dump is switched over. 3. python tools/checkall.py and bare pytest pass. 4. (blocked on OH-297) _dump calls fixture_gz and its comment says which fix it uses. Regenerating with nothing changed then gives no git diff.

**Note 2026-12-20:** Milestones 1-3 done: tools/fixture_gz.py and tests/rules/test_fixture_gz.py. The test fails against a plain gzip writer (checked by stubbing out the compare). The strict xfail (raises=AssertionError) fails as soon as _dump is monkeypatched to fixture_gz.dump. tools/checkall.py: all 12 checks pass under zlib 1.4. An opus critic approved the shape: leave-alone over uncompressed JSON (about 5.2 MB of single-line JSON, and the loaders in OH-297's test_vfp.py would have to change too) and over pinning the compressor (not deterministic across zlib). All four committed m4 fixtures are already canonical under fixture_gz.encode, so after the switch the first no-change regeneration leaves them alone. Milestone 4 stays BLOCKED: tools/m4_oracle.py is claimed by OH-297 (open, unheld). When it is free: add tools/m4_oracle.py to touches; make _dump call fixture_gz.dump and rewrite its comment to say the file is left alone when its decompressed JSON is unchanged; reword lines 987-988 ('byte for byte as it was'); have main() print 'unchanged' when dump returns False; delete the xfail marker in tests/rules/test_fixture_gz.py; regenerate and check that git shows no diff.

**Note 2026-12-20:** Landing came back: checkall failed on tests/rules/test_tickets.py::test_this_repositorys_tickets_parse_and_do_not_collide. The cause is claims overlap [('OH-287', 'OH-288', 'tests/cortexm0/test_thumb2_exec.py')], which origin/master 2857faa (OH-288 taken) brought in. A clean origin/master worktree fails the same test with none of OH-286's commits. OH-286 does not touch either ticket or that file, so it is not fixed here. The landing waits for master to be green again.

**Note 2026-12-20:** Landed: the overlap was fixed on master at 950683e, and the second landing pushed a890a70, 59a22be and a536f59 to origin/master. An architect re-checked on 2026-12-20: checkall all 12 pass, check_ticket_claims OK, the xfail tripwire XPASSes(strict) with _dump patched to fixture_gz.dump. Still blocked on OH-297 for milestone 4, as above.

**Note 2026-12-20:** Reopened by MOI's blocked sweep: what it waited on holds: OH-297 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again: OH-297 is done and tools/m4_oracle.py is unclaimed, so it is in touches now. The hand-out names tools/tickets/tickets.mjs, which this repository does not have; tools/tickets.py is used, and it has no milestone command, so the milestones for what is left live here and later notes tick them. 1. m4_oracle._dump leaves a file alone when its decompressed JSON is unchanged: test_m4_oracle_leaves_an_unchanged_fixture_alone passes with no xfail marker, and fails with the old _dump. 2. A real regeneration of all four fixtures with nothing changed, on a zlib build other than the one that wrote them, gives no git diff. 3. _dump's comment, the groups comment and what main() prints say what happens (left alone, or written). 4. checkall and bare pytest pass, and the change is on origin/master.

**Note 2026-12-25:** Milestones 1 to 3 of the last list are done. `m4_oracle._dump` writes through `fixture_gz.dump` and prints `unchanged` or `wrote`. 1. The renamed test_m4_oracle_leaves_an_unchanged_fixture_alone_and_says_so passes with no xfail marker and fails with the old `_dump` body put back. 2. Regenerated on zlib 1.3, whose own compression of all four fixtures differs from the committed bytes: fp_vectors, traces and groups printed `unchanged` and git showed no diff. vectors printed `wrote`, and rightly: its JSON has really changed (5293 cases committed, 9064 drawn), because OH-285 taught the disassembler more mnemonics and the draw follows it. The file that run wrote was then regenerated on zlib 1.4, whose compression of it differs: `unchanged`, same sha256. So the committed vectors.json.gz still shows a diff when regenerated, for a reason that is not zlib. It is left as it was, because the core's vector test fails on the new draw; a follow-up ticket has the evidence. 3. The comments on `_dump` and on the groups now say that the file is left alone. An architect (sonnet) approved the diff.

**Note 2026-12-25:** Milestone 4, first half: every checkall row passes with pytest split into five parts (3 rows SKIPPED for want of PICSimLab source, as on master). The landing is the other half.

**Note 2026-12-25:** Milestone 4 done: landed on origin/master as 3ed6c2e4.

**Note 2026-12-25:** MOI's spec review: passed; no item is unmet in what landed (2 commits; 2 met, 0 unmet, 3 unverified).

- MET: `m4_oracle._dump` leaves a fixture alone when its decompressed JSON is unchanged, with a test and no xfail marker that the old body would fail (In 3ed6c2e4, `_dump` calls `fixture_gz.dump`, which compares decompressed text. The xfail is removed from `tests/rules/test_fixture_gz.py`, and the test's level-1 input would be rewritten by the old `)
- UNVERIFIED: A real no-change regeneration of all four fixtures, on a zlib other than the one that wrote them, gives no git diff (Running the regeneration on such a build and checking `git status` would show it. The diff shows only the leave-alone mechanism and a stand-in test using a different compression level.)
- MET: `_dump`'s comment, the groups comment and the printed output say what happens (left alone or written), naming the chosen fix (In `tools/m4_oracle.py`, the `_dump` comment names leave-alone on unchanged JSON and the groups comment now says "alone". `_dump` prints `wrote` or `unchanged`, and the unconditional `wrote` prints ar)
- UNVERIFIED: `checkall` and bare `pytest` pass (A run of `python tools/checkall.py` and `pytest` on the landed commits would show it.)
- UNVERIFIED: The change is on origin/master (The remote's history containing 3ed6c2e4 would show it.)

Walk test of the brief MOI handed out for it, against the repository after the work landed, warnings only (MOI-2502):

- checks: the brief asks for pnpm checks, but the repository has no package.json, so they check nothing: name its own test command
- paths: the brief names tools/tickets/tickets.mjs, which is not in the repository
- paths: the brief names .claude/CLAUDE.md, which is not in the repository
