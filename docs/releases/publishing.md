# Publishing a release

Nothing here pushes a tag or publishes a release on its own: a person or a
session the owner has said yes to runs these steps, after the secret scan. A
`v*` tag starts `.github/workflows/pages.yml`, which

1. builds the static site from the tag and holds it to its tests;
2. publishes the version's GitHub release, with `docs/releases/<version>.md`
   as its text and the compiler sources too large for the site as its files;
3. gives the site to Cloudflare Pages, which serves https://sim.haas-lab.com/.

The order is a licence's: the site's `compiler/NOTICE.txt` says those sources
are on the release, so the release is public before the site is.

## Once, for the repository

```bash
# The Cloudflare Pages project. Its production branch is the name every
# deploy below gives; it is not a branch of this repository.
npx wrangler@4.128.0 pages project create openhardware-sim --production-branch main

# The environment the deploy job runs in, which only a v* tag may use.
gh api -X PUT repos/Alexyodude/OpenHardware/environments/sim --input - <<'EOF'
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
EOF
gh api -X POST repos/Alexyodude/OpenHardware/environments/sim/deployment-branch-policies \
  -f name='v*' -f type=tag
```

`sim.haas-lab.com` is a custom domain of that Pages project (Cloudflare
dashboard, Workers & Pages, openhardware-sim, Custom domains), which makes its
DNS record in the haas-lab.com zone. No other record of that zone changes.

For the workflow to deploy by itself, the owner puts two secrets in the
environment `sim`: `CLOUDFLARE_API_TOKEN`, a token whose only permission is
Cloudflare Pages: Edit, and `CLOUDFLARE_ACCOUNT_ID`. Without them the deploy
job warns that it was skipped, and the deploy is the by-hand one below.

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

# 3. The page. Its notice must end with the tag's commit and nothing after:
git rev-parse --short=12 'v0.1.0^{commit}'
#    -> open https://sim.haas-lab.com/ and read
#       "This is OpenHardware 0.1.0, built from <those 12 digits>."
```

## The deploy by hand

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
npx wrangler@4.128.0 pages deploy site-v0.1.0 --project-name openhardware-sim \
  --branch main --commit-hash "$(git rev-parse 'v0.1.0^{commit}')"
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

Cloudflare Pages keeps each deployment: Workers & Pages, openhardware-sim,
Deployments, and Rollback on the one before. The GitHub release stays up, since
the sources on it are those of a program that was given out.
