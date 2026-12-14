---
id: OH-300
title: check_ticket_claims diffs against a stale local master in a worktree and blames
  the held ticket for others' work
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/check_ticket_claims.py
- tests/rules/test_check_ticket_claims.py
---

check_ticket_claims.py defaults to --base master, and tools/checkall.py runs it with no --base. In a linked worktree the local master branch is never fast-forwarded, so after origin moves the merge-base falls far back and every file other tickets changed on origin reads as changed by the held ticket. Seen under OH-248: 95 commits behind, the row failed naming OH-271..OH-279, OH-245, OH-202 and OH-297 files; with --base origin/master the same tree is OK (284 tickets). Done when the default base is origin/master where that ref exists (falling back to master), with a test that fails on the old default.

**Note 2026-12-14:** Done 2026-12-14: tools/check_ticket_claims.py's default_base() gives origin/master where that ref resolves to a commit, else master; --base still overrides. tests/rules/test_check_ticket_claims.py builds a throwaway repo: test_a_stale_local_master_does_not_blame_the_held_ticket_for_origins_work was red on the old default (theirs.txt: changed while holding OH-1, but claimed by OH-2) and is green now; test_without_an_origin_the_default_is_still_master asserts a violation is still found with no origin, so a missing fallback cannot pass quietly. tests/rules/test_tickets.py and test_ticket_hooks.py still pass (45 passed with the new file). checkall.py is OH-149's and still runs it with no --base, which now picks origin/master.
