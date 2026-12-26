---
id: OH-682
title: A sketch built on the local server shows which tool its time went to
status: open
priority: P3
created: '2026-12-26'
---

OH-680 times a run from the page to the cores and the board view. On the local server a sketch's build is one span, "compile the sketch", with nothing below it, because the tools are started inside webui/compile.py and OH-536 holds that file. The recording says so: "the server's compiler, tool by tool" is listed as not measured. The built site already shows its compiler's own steps.

One build of a short Uno sketch took 1.71 s in OH-680's recording, and which tool that went to cannot be read.

The fix is a `timing.span(...)` from webui/timing.py around each tool `build` runs, named for what the tool does (compile the source, link, make the image) and never for a path or a sketch's text, as rules/latency-spans.md asks. Then "the server's compiler, tool by tool" leaves the list of what is not measured, and docs/superpowers/specs/2026-12-26-latency-flame-graphs.md with it.

It waits for OH-536 to give webui/compile.py back. That file is not claimed here.

Done when a recorded build on the local server shows its tools below "compile the sketch", with a test that fails when a span is taken out.
