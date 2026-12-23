---
id: OH-381
title: The hand-off's browser tests run in no CI job
status: done
priority: P2
created: '2026-12-23'
---

tests/webui/test_handoff.py holds OH-377's link, its board table and ?board= in Chromium. rules.yml has no Playwright, so it skips there, and pages.yml, which has Playwright, names the files it runs and this is not one. A change that breaks the hand-off turns nothing red. The site browser test that comes with OH-377's milestone 5 covers only ?board= and that the button shows.

Done when: pages.yml's pytest step names tests/webui/test_handoff.py, and a run shows it passing rather than skipped.

.github/workflows/pages.yml is OH-376's until that lands, and the push needs a credential with the workflow scope, which this machine's does not have.

**Note 2026-12-24:** Pages run 51397618709 on master (2e4d01f, 2026-12-23) ran tests/webui/test_handoff.py in its pytest step: 113 passed, none skipped; the step fails if anything skips. The workflow change landed under OH-376.
