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

**Note 2026-12-25:** Built and tested; waiting only to land. tools/build_site.py writes the whole policy into `_headers`, with the sha256 of each of the two inline scripts in the index.html it has just written.

- A header and not a meta tag, because a Worker takes its policy from its own answer (the 2026-12-03 probe). A host that ignores `_headers`, `python -m http.server` among them, therefore sends none.
- `/compiler/worker.js` gets its own policy, which also allows `blob:`, since that Worker imports each tool's script from one. `! Content-Security-Policy` takes the page's away there first; two would both be enforced.
- Under it in Chromium: the samples and boards run, and a sketch builds for the Uno, the XIAO SAMD21 and the XIAO ESP32-C3, with no breach reported. The test server applies the built `_headers` and collects the browser's reports, which is how a breach inside a Worker is heard of.
- On the old headers the Worker's script could fetch and import from another origin, import a blob and `eval`; the new test fails there. It is refused all four now.
- What script in a taken-over Worker can still do: ask the site itself, and use its IndexedDB and Cache Storage. compiler/worker.js checks each cached file's sha256 again before using it.
- Not tested: Firefox and Safari.
- After the next release, ask the live `/compiler/worker.js` once by hand for its headers (one policy, with `blob:`) and press Build: the Pages run checks one directive on `/` only, until OH-558. A returning visitor may keep the old answer for up to four hours (`max-age=14400`).
- The board-redraw test failed now and then because a click Playwright had retried left the canvas below the window, under the old headers as under the new, so it now scrolls the canvas into view first. OH-561 is two composer tests found failing on the way, from another cause.
- An opus critic confirmed the design with changes, all made. An opus reviewer approved the change; closing the tab in a `finally`, its one optional suggestion, was made after that. tools/checkall.py passes, three source checks skipped for want of a PICSimLab checkout.

## Milestones

- [x] A build writes a `_headers` whose Content-Security-Policy has script-src hashes equal to the sha256 of each inline script in the index.html beside it, held by a test that needs no build
- [x] In Chromium, with the built `_headers` sent, the page and Pyodide's Worker start and tests/webui/test_site_browser.py passes with no policy violation reported
- [x] With the same headers, the compiler's Worker builds the Uno's, the XIAO SAMD21's and the XIAO ESP32-C3's sketches in the tab
- [x] A test shows script inside the Pyodide Worker is refused a request to another origin, and it fails on the old headers
- [x] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master with the full checks run
