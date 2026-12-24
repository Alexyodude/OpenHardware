---
id: OH-246
title: The static page carries a Content-Security-Policy that Pyodide still runs under
status: in-progress
priority: P2
owner: 7f6b1a85
created: '2026-10-16'
touches:
- tools/build_site.py
- tests/webui/test_site_build.py
- tests/webui/test_site_browser.py
---

From the security review of the static site (OH-243, 2026-10-16), LOW. The hosted page shares the origin https://alexyodude.com with the owner's root site and StoryToVideo's OAuth pages. Uploaded firmware runs in C++ cores inside Pyodide's wasm memory, so a memory-safety bug in a core could become arbitrary Python, then arbitrary JS in the Worker at that origin: no DOM, but same-origin requests and IndexedDB. Defence in depth: a meta CSP in the built index.html, e.g. default-src 'self'; script-src 'self' 'wasm-unsafe-eval' plus hashes of the import map and the inline module; worker-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'. It has to be tested under Pyodide, whose loader may need more. A subdomain would separate the origin outright, but that is a DNS change and the owner's decision. The same review also suggested pinning the workflow's actions to commit SHAs and installing pip packages with --require-hashes; rules.yml pins by tag too, so that is a repository-wide choice rather than this page's. Verify: test_site_browser's samples and boards pass with the CSP in the page, and a test asserts the built page carries it. Claims tools/build_site.py and its tests when taken; OH-243 holds them now.

**Note 2026-12-03:** Skipped by the batch-oh-230 run, no code changed. tools/build_site.py, tests/webui/test_site_build.py and tests/webui/test_site_browser.py are claimed by OH-244 (in-progress), and the CSP's import-map and inline-module hashes have to be computed by that build. Take it once OH-244 is done.

**Note 2026-12-03:** Probe (2026-12-03), a meta CSP injected by hand into a copy of build/site/index.html, served on loopback and driven by Playwright Chromium; no repo file changed. Policy: default-src 'self'; script-src 'self' 'wasm-unsafe-eval' + sha256 of the two inline scripts (the import map and the Clock module, hashed after page() rewrites them, so the hash belongs in build_site.py after page() and before stamp()); worker-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'. Result: Pyodide boots to Ready, window.BoardClock is set, sample 0 runs to halt, no page errors -- 'wasm-unsafe-eval' is enough, no 'unsafe-eval'. The same policy also needs img-src data: (the favicon is a data:image/svg+xml URL) and a style-src allowance for inline style attributes (index.html and the JS both set style=; either 'unsafe-inline' for style-src-attr or move them to emulator.css). test_site_browser.py must stop using page.wait_for_function with string predicates, which CSP refuses as eval; polling page.evaluate works. The finding that matters most: a meta CSP governs the document only. The inpage Worker (new Worker(url, {type:module})) takes its policy from its own response headers, and GitHub Pages sends none, so under this policy the Worker that runs Pyodide still fetched another origin (no-cors, status 0 opaque) and still had indexedDB, while the page's own fetch was refused. So the ticket's stated threat -- a sample's Python reaching off-origin -- is not closed by a meta tag; it needs a header CSP (not possible on Pages) or a separate origin for the site, which is a DNS/hosting decision for the owner. Not landed: every file the fix needs (tools/build_site.py, tests/webui/test_site_build.py, tests/webui/test_site_browser.py) is claimed by OH-244, in-progress and idle since 2026-11-05; rules/ticket-claims.md section 2 forbids a second open claim and taking another ticket's files over is the owner's call. Set to blocked on OH-244.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims tools/build_site.py, nobody claims tests/webui/test_site_build.py, nobody claims tests/webui/test_site_browser.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. The site is on Cloudflare Pages at https://sim.haas-lab.com/ now, an origin of its own, and Cloudflare reads `_headers`; `HEADERS` in tools/build_site.py already sends a three-directive policy with every file. Asked today, the live inpage/worker.js answers with it. So the policy goes in that header, which a Worker does obey, and not in a meta tag alone, which it does not.

## Milestones

- [ ] A build writes a `_headers` whose Content-Security-Policy has script-src hashes equal to the sha256 of each inline script in the index.html beside it, held by a test that needs no build
- [ ] In Chromium, with the built `_headers` sent, the page and Pyodide's Worker start and tests/webui/test_site_browser.py passes with no policy violation reported
- [ ] With the same headers, the compiler's Worker builds the Uno's, the XIAO SAMD21's and the XIAO ESP32-C3's sketches in the tab
- [ ] A test shows script inside the Pyodide Worker is refused a request to another origin, and it fails on the old headers
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master with the full checks run
