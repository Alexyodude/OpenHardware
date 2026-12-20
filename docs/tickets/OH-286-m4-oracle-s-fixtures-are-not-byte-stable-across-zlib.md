---
id: OH-286
title: m4_oracle's fixtures are not byte-stable across zlib builds, though _dump says
  they are
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tools/fixture_gz.py
- tests/rules/test_fixture_gz.py
---

Found 2026-12-03 under OH-272 (it needs tools/m4_oracle.py, which OH-272 holds until it lands, so it is not in touches; claim it when taking this). _dump's comment says gzip.compress(..., mtime=0) means 'the same inputs give the same bytes, and a regeneration that changed nothing shows no diff'. That holds only on one zlib build: under zlib 1.4 (this machine's ZLIB_VERSION), regenerating tests/cortexm0/m4/vectors.json.gz and traces.json.gz with nothing changed gives the same JSON but different compressed bytes, so every regeneration shows a binary diff and the claim is false. Done when a no-change regeneration gives no diff on any zlib, e.g. by fixing the compressor (a pinned level and strategy is not enough, since deflate output is not specified across zlib versions), by committing the JSON uncompressed, or by having the regeneration leave a file alone when its decompressed JSON is unchanged; and the comment says which.

**Note 2026-12-20:** Skipped in a batch run: needs tools/m4_oracle.py, which OH-297 (open) claims; a second claim on it fails check_ticket_claims. Take it once OH-297 lands, or after reconsidering whether the two should merge.

**Note 2026-12-20:** Taken. tools/m4_oracle.py is still claimed by OH-297 (open), so this run does the part that does not need it. Milestones (this repo's tickets.py has no milestone command, so they live in this note and get ticked in later notes): 1. tools/fixture_gz.py writes gzipped JSON and leaves a file alone when its decompressed JSON is unchanged, whatever compressed bytes it has. Checked by tests/rules/test_fixture_gz.py, which fails against a plain gzip.compress writer. 2. A strict-xfail test in that file says m4_oracle._dump does not yet leave an unchanged fixture alone, so it starts failing once _dump is switched over. 3. python tools/checkall.py and bare pytest pass. 4. (blocked on OH-297) _dump calls fixture_gz and its comment says which fix it uses. Regenerating with nothing changed then gives no git diff.
