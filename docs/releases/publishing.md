# Publishing a release

For the operator. Nothing in this repository pushes or tags on its own: each
step below is run by hand, after the secret scan and the owner's yes. Pushing
the tag is what publishes, with no further question: a `v*` tag starts
`.github/workflows/pages.yml`, which builds the static site and tests it, puts
the source of the site's compiler on the tag's GitHub release, and then gives
the site to Cloudflare Pages. Once the steps under "Once, before the first
release" are done, that serves it at https://sim.haas-lab.com/.

Release notes for each version are `docs/releases/<version>.md`; that file is
the release's body on GitHub, so it is written for whoever opens the page.

## Once, before the first release

These need the owner's accounts. Until all four are done a tag builds, tests
and makes its release, and the deploy job fails.

1. **The Cloudflare project**, in the account that holds `haas-lab.com`. It
   takes uploads and is not connected to the repository. `master` is its
   production branch, which is the one the domain serves:

   ```bash
   npx wrangler login
   npx wrangler pages project create openhardware --production-branch master
   ```

2. **The domain.** In the Cloudflare dashboard: Workers & Pages,
   `openhardware`, Custom domains, add `sim.haas-lab.com`. Cloudflare writes
   the DNS record and gets the certificate itself; a CNAME made by hand
   without this step answers 522. `haas-lab.com` is served by a Worker, so
   also check that no Worker route covers `*.haas-lab.com/*`: a route could
   answer before Pages does.

3. **The GitHub environment**, which lets only a `v*` tag use the secrets:

   ```bash
   gh api -X PUT repos/Alexyodude/OpenHardware/environments/cloudflare-pages --input - <<'EOF'
   {"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
   EOF
   gh api -X POST repos/Alexyodude/OpenHardware/environments/cloudflare-pages/deployment-branch-policies \
     -f name='v*' -f type=tag
   ```

4. **Its two secrets.** The token is a custom one, made under My Profile, API
   Tokens, with the single permission Account, Cloudflare Pages, Edit, on that
   one account. Each command asks for the value:

   ```bash
   gh secret set CLOUDFLARE_API_TOKEN  -R Alexyodude/OpenHardware --env cloudflare-pages
   gh secret set CLOUDFLARE_ACCOUNT_ID -R Alexyodude/OpenHardware --env cloudflare-pages
   ```

## Every release

Shown for 0.1.0, the first.

```bash
# 1. The branch, with the release's commits. A push that changes a workflow
#    needs a credential with the `workflow` scope: gh auth refresh -s workflow
git push origin master

# 2. The tag, which starts the workflow. The workflow refuses a tag that is
#    not "v" and pyproject.toml's version.
git tag -a v0.1.0 -m "OpenHardware 0.1.0"
git push origin v0.1.0
gh run list -R Alexyodude/OpenHardware -w Pages -L 3
#    The run for v0.1.0 is listed within a few seconds; watch it by its ID:
gh run watch -R Alexyodude/OpenHardware <run ID>

# 3. The page. Its notice must end with the tag's commit and nothing after:
git rev-parse --short=12 'v0.1.0^{commit}'
#    -> open https://sim.haas-lab.com/ and read
#       "This is OpenHardware 0.1.0, built from <those 12 digits>."
```

The workflow makes the GitHub release itself, from the notes, because the
source has to be public before the site is: the site carries GCC, and its
`compiler/NOTICE.txt` sends a reader to the release for GCC's source.
`PROVENANCE.md` has the reasoning.

## If the run fails

Read the failed step with `gh run view <run ID> --log-failed`.

- **In `build`**, nothing was published. Fix it on master and move the tag to
  the fixed commit, which is the owner's call, since a tag others may have
  fetched then changes under them. To try a fix first, `gh workflow run Pages
  -R Alexyodude/OpenHardware --ref master` builds and tests, and publishes
  nothing.
- **In `release`**, the site has not changed. `cmp` saying the two differ, or a
  checksum that does not match, means the release already has a source archive from a different build, which
  the job will not replace. If no site was deployed from it, delete that
  archive from the release and rerun; if one was, that site's notice points at
  it, so make a new version instead.
- **In `deploy`, at the upload**, the site has not changed. Fix the project or
  the secret, then `gh run rerun <run ID> --failed -R Alexyodude/OpenHardware`,
  which uploads the same tested build again without rebuilding it. GitHub
  keeps that build for the repository's artifact retention, 90 days unless it
  was changed.
- **In `deploy`, at the check of the domain**, the upload worked and the new
  site may already be live. If it is wrong, the project's Deployments page in
  the Cloudflare dashboard rolls back to the one before.
