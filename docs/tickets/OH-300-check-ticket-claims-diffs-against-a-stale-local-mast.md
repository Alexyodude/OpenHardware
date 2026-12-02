---
id: OH-300
title: check_ticket_claims diffs against a stale local master in a worktree and blames
  the held ticket for others' work
status: open
priority: P3
created: '2026-12-03'
touches:
- tools/check_ticket_claims.py
- tests/rules/test_check_ticket_claims.py
---

check_ticket_claims.py defaults to --base master, and tools/checkall.py runs it with no --base. In a linked worktree the local master branch is never fast-forwarded, so after origin moves the merge-base falls far back and every file other tickets changed on origin reads as changed by the held ticket. Seen under OH-248: 95 commits behind, the row failed naming OH-271..OH-279, OH-245, OH-202 and OH-297 files; with --base origin/master the same tree is OK (284 tickets). Done when the default base is origin/master where that ref exists (falling back to master), with a test that fails on the old default.
