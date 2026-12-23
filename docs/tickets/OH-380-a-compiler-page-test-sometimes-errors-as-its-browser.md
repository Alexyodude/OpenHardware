---
id: OH-380
title: A compiler page test sometimes errors as its browser closes, and the release
  workflow runs it
status: done
priority: P1
created: '2026-12-23'
---

`tests/webui/test_compiler_page.py::test_a_page_served_over_plain_http_from_another_host_has_build_off_and_says_why` errors now and then after it has passed, while its browser closes:

    Browser.close: Route.fulfill: Fetch response has been disposed

The test ends while a route it set is still answering a request, so the close and the answer race. Measured on OH-376's branch, 2026-12-23, the test alone, 20 runs each: 8 errored as it stands; 0 errored on a scratch copy with one more line at the end of the test:

    fresh.context.unroute_all(behavior="wait")

A second reader ran the unchanged test 8 times and saw no error, so how often it happens depends on the machine or the moment.

Why it matters now: `.github/workflows/pages.yml` runs this file before it publishes, so the first v* tag can fail on it with nothing wrong in the site. It should be fixed before that tag is pushed.

This waits on OH-244, which is open and claims `tests/webui/test_compiler_page.py`. The file is named here and not in `touches`, because two open tickets may not claim one file: add it once OH-244 is done, or OH-244 takes the line itself.

Done when: the test alone runs 20 times with no error, and what it checks about the page is unchanged.

**Note 2026-12-24:** Seen in CI: Pages run 51378007260 (master 471804a, 2026-12-23) errored on this test with these words, beside a second and different fault in the same file, OH-382. Seen again on 2026-12-24 on a Linux desktop, in one run of the whole file. (From MOI-2551.)

**Note 2026-12-24:** Fixed under OH-244 with behavior="ignoreErrors", not the "wait" suggested above. With "wait" Playwright stops intercepting when the first answer lands and the others fail as "Route is already handled!"; that happened in a whole-suite run. Measured with 40 answers in flight, 25 closes each: ignoreErrors 25 clean, as it stood 23, wait 0. The test alone then passed 20 of 20, and what it checks is unchanged.
