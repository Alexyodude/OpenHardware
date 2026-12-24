---
id: OH-387
title: 'A step that runs only on a release tag first runs while releasing: each one
  needs a test in which its requests fail once'
status: open
priority: P2
created: '2026-12-24'
---

Filed from MOI-2554. The steps of the `release` and `deploy` jobs in `.github/workflows/pages.yml` run only on a v* tag, so each one first runs while a release is being made. `tests/webui/test_pages_workflow.py` runs the release step with stand-ins, but nothing ran "The domain answers with this site" before v0.1.0. Its author had planned for a passing error with `curl --retry 3`. Nobody tried that against the error this host gives, a 522, which that curl does not retry, and run 51412199538 failed on a good site (OH-386). haas-lab had the same class twice (HAAS-1513, HAAS-1624).

The change, in `tests/webui/test_pages_workflow.py` and `pages.yml`:

1. A test lists the `run:` steps of every job that needs a tag, and fails unless each is one that a test here runs against requests that fail once, or is a named exception with its reason. Today that is three steps: the domain step (OH-386 adds its test), the release step (part 2), and the wrangler upload, the one exception, because it needs Cloudflare's token. So a new tag-only step cannot land untested.
2. The release step's last line, `curl -fsSL --retry 5 "$url" | sha256sum --check`, has the same gap. Adding `--retry-all-errors` is not enough there: when a transfer is cut off half way, the retry sends the whole file into a pipe that already holds a part, and the checksum fails (measured with curl 8.5.0). Download to a file with both flags, then check the file. Test it with the real curl against a local server that fails once, as OH-386's `_check_domain` does; the stand-in curl cannot show this.
3. The Blender download in the `build` job already writes to a file, so it only needs `--retry-all-errors`.

Not a rule that greps the workflows for curl flags: `pages.yml` is the only workflow that fetches with curl, such a rule cannot see gh, pip, npx or the fetches in `tools/`, and it would pass the piped form in part 2. An Opus critic rejected that form and proposed this one. The build job's passing errors are left to OH-379 (every pin, daily) and OH-383 (the whole Pages build, weekly). Neither runs a tag-only step.

It waits on OH-386, whose test it builds on. `pages.yml` is claimed by OH-245 and OH-383 wants both files, so they are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers lack.

Done when: the test fails when a fourth `run:` step is added to `deploy`, and when the release step's download loses its retry; and it passes on master.
