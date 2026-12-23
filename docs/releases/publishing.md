# Publishing a release

Nothing here pushes a tag or publishes a release on its own: a person or a
session the owner has said yes to runs these steps, after the secret scan. A
`v*` tag starts `.github/workflows/pages.yml`, which

1. builds the static site from the tag and holds it to its tests;
2. publishes the version's GitHub release, with `docs/releases/<version>.md`
   as its text and the compiler sources too large for the site as its files;
3. keeps the site it tested as the run's artifact `site`.

The deploy is a command after that, below. The order is a licence's: the
site's `compiler/NOTICE.txt` says those sources are on the release, so the
release is public before the site is.

The site is a Cloudflare Worker with no script, `openhardware-sim`, described
by `tools/site.wrangler.jsonc`. The first deploy makes the DNS record of
`sim.haas-lab.com` and its certificate; no other record of the haas-lab.com
zone changes. Run without a terminal, as a session runs it, wrangler replaces
a record already at that name and does not ask, so the first deploy checks
that there is none. It uses the login `npx wrangler whoami` shows. That
login may hold several accounts, so the deploy names haas-lab.com's: the
`cloudflareAccountId` in haas-lab's own `deploy/environments.json`. No Cloudflare
token is kept in this repository: one that may deploy this Worker may replace
haas-lab's too.

## Each release

Shown for 0.1.0.

```bash
# 1. The version in pyproject.toml, its docs/releases/<version>.md, and a run
#    by hand, which builds and tests and publishes nothing.
gh workflow run Pages -R Alexyodude/OpenHardware --ref master
gh run list -R Alexyodude/OpenHardware -w Pages -L 3

# 2. The tag, on the commit that run passed on. The workflow refuses one that
#    is not "v" and pyproject.toml's version.
git tag -a v0.1.0 -m "OpenHardware 0.1.0" <commit>
git push origin v0.1.0
gh run watch -R Alexyodude/OpenHardware <run ID>

# 3. The deploy, below. Then open https://sim.haas-lab.com/ and read
#    "This is OpenHardware 0.1.0, built from <the tag's 12 digits>."
```

## The deploy

The site the tag's run built and tested, and no other. Each check has to pass
before the last line is run.

```bash
RUN=<the tag's run ID>
# The run is the tag's; its build and its release passed.
gh run view "$RUN" -R Alexyodude/OpenHardware --json headBranch,headSha,jobs \
  --jq '.headBranch, .headSha, (.jobs[] | .name + " " + .conclusion)'
git rev-parse 'v0.1.0^{commit}'                      # -> the same headSha
# The release is public and has the sources.
gh release view v0.1.0 -R Alexyodude/OpenHardware --json isDraft,assets \
  --jq '.isDraft, .assets[].name'                    # -> false, then the files
# The site, into a new folder, and what it says it is.
gh run download "$RUN" -R Alexyodude/OpenHardware -n site -D site-v0.1.0
grep -A1 'id="inpage-release"' site-v0.1.0/index.html  # -> 0.1.0 and that commit's 12 digits
# The first deploy only: the name is free. -> "Status":3, which is no such name;
# with anything else, stop.
curl -s -H 'accept: application/dns-json' \
  'https://cloudflare-dns.com/dns-query?name=sim.haas-lab.com&type=A'
export CLOUDFLARE_ACCOUNT_ID=<haas-lab.com's account>
npx wrangler@4.128.0 deploy --config tools/site.wrangler.jsonc \
  --assets "$PWD/site-v0.1.0" --message "v0.1.0"
```

## If the run fails

Nothing is replaced: each job runs only after the one before it passes.

- **A step that failed for a passing reason**, a download or a time limit:
  run the failed jobs again (`gh run rerun <run ID> --failed`). A release that
  is still a draft is completed, and a file on it with the wrong bytes is
  replaced; one that is public is only compared.
- **A fault in the commit**: fix it on master and release the next version. A
  tag is never moved: others may have fetched it, and its release names it.

## Undoing a deploy

With the same `CLOUDFLARE_ACCOUNT_ID`,
`npx wrangler@4.128.0 rollback --name openhardware-sim` puts the version before
it back. The first deploy has none before it: take the site down with
`npx wrangler@4.128.0 delete --name openhardware-sim`, then check that its
custom domain and DNS record are gone. The GitHub release stays up, since the sources on it are those of a
program that was given out.
