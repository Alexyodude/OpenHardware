---
id: OH-558
title: The Pages run checks the whole Content-Security-Policy the domain sends, on
  the page and on both Workers
status: in-progress
priority: P3
owner: worker/batch-oh-554
created: '2026-12-25'
touches:
- .github/workflows/pages.yml
- tests/webui/test_pages_workflow.py
---

Found in OH-246's review. The step "The domain answers with this site" in .github/workflows/pages.yml greps the policy sent with `/` for `frame-ancestors 'none'`. The policy before OH-246 passes that too, so a release that went out with the old `_headers`, or whose rule for compiler/worker.js Cloudflare read otherwise than the tests' server does, would pass. Compare the whole header instead, on `/`, `inpage/worker.js` and `compiler/worker.js` (which has a rule of its own, since it starts from blobs). In place of the `get -I ... | grep` lines:

```bash
          sent() { get -I -o /dev/null -w '%header{content-security-policy}' "$at/$1"; }
          policy() { sed -n 's/^  Content-Security-Policy: //p' _headers | sed -n "$1p"; }
          test "$(sent "")" = "$(policy 1)"
          test "$(sent inpage/worker.js)" = "$(policy 1)"
          test "$(sent compiler/worker.js)" = "$(policy 2)"
```

Tried 2026-12-25 against the live site, which still sent the old policy: it fails with the `_headers` OH-246 builds, and passes with the old one (`policy 1` for all three). Not tried in the workflow. tests/webui/test_pages_workflow.py runs the step against a stub that answers with the old header, so it changes too.

The push credential workers have lacks the workflow scope, so the push is the owner's.
