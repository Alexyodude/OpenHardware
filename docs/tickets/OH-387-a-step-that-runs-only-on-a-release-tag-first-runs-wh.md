---
id: OH-387
title: 'A step that runs only on a release tag first runs while releasing: each one
  needs a test in which its requests fail once'
status: open
priority: P2
created: '2026-12-24'
---

Filed from MOI-2554. Some steps of `.github/workflows/pages.yml` run only on a v* tag: all of the `release` and `deploy` jobs, and two in `build` with their own `if: github.ref_type == 'tag'`. Each first runs while a release is being made. `tests/webui/test_pages_workflow.py` runs the release step with stand-ins, but nothing ran "The domain answers with this site" before v0.1.0. Its author had planned for a passing error with `curl --retry 3`. Nobody tried that against the error this host gives, a 522, which that curl does not retry, and run 51412199538 failed on a good site (OH-386). haas-lab twice had the related gap, a single network try failing a deploy (HAAS-1513, HAAS-1624).

The change, in `tests/webui/test_pages_workflow.py` and `pages.yml`:

1. A test lists every `run:` step that needs a tag, by its job's `if:` or its own, and fails unless each is one that a test here runs, or is a named exception with its reason. A step that fetches with curl is run against a server that fails once. Today that is four steps, and a new one cannot land untested:
   - the domain step: OH-386 adds its test;
   - the release step: part 2 for its download. Its `gh` calls keep their stand-ins, and whether they should be tried again is not part of this;
   - "The tag names the version pyproject.toml states", in `build`: it makes no request and has no test yet, so run it with a tag that matches and one that does not;
   - the wrangler upload: the one exception, because it needs Cloudflare's token.
2. The release step's last line, `curl -fsSL --retry 5 "$url" | sha256sum --check`, has the same gap. Adding `--retry-all-errors` is not enough there: when a transfer is cut off half way, the retry sends the whole file into a pipe that already holds a part, and the checksum fails (measured with curl 8.5.0). Download to a file with both flags, then check the file. Test it with the real curl against a local server that fails once, as OH-386's `_check_domain` does; the stand-in curl cannot show this.
3. The Blender download in the `build` job already writes to a file, so it only needs `--retry-all-errors`.

Not a rule that greps the workflows for curl flags: `pages.yml` is the only workflow that fetches with curl, such a rule cannot see gh, pip, npx or the fetches in `tools/`, and it would pass the piped form in part 2. An Opus critic rejected that form and proposed this one. The build job's passing errors are left to OH-379 (every pin, daily) and OH-383 (the whole Pages build, weekly). Neither runs a step that needs a tag.

It waits on OH-386, whose test it builds on. `pages.yml` is claimed by OH-245 and `test_pages_workflow.py` by OH-383, so they are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers lack.

Done when: the test fails when a new `run:` step that needs a tag is added, in `deploy` or in `build`, and when the release step's download loses its retry; and it passes on master.

## Milestones

- [ ] 1. A test lists every `run:` step of pages.yml that needs a tag, and fails when one is added to `build`, `release` or `deploy` that no test there runs and no named exception covers.
- [ ] 2. "The tag names the version pyproject.toml states" is run by a test: it passes on the tag that matches and fails on one that does not.
- [ ] 3. The release step's download is run with the real curl against a local server: one 522 and one transfer cut off half way both recover, and each fails the test on master's `curl | sha256sum`.
- [ ] 4. The Blender download has `--retry-all-errors`, and actionlint finds nothing in the edited pages.yml that it does not find in master's.
- [ ] 5. `python tools/checkall.py` passes with the change, but for the claims of OH-245 and OH-383 on the two files.
- [ ] 6. The change is on origin/master (after OH-386's patch, by a push with `workflow` scope).

**Note 2026-12-24:** Taken. OH-386 is still a patch in its ticket, `pages.yml` is still OH-245's and `test_pages_workflow.py` OH-383's, so nothing is claimed here. The work is done in a scratch clone with OH-386's patch applied.
