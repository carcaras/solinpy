# Releasing SolInPy

Publishing to PyPI is automated by [`.github/workflows/publish.yml`](.github/workflows/publish.yml). Maintainers decide **when** a release is warranted; the workflow takes care of the rest.

## Release types

We follow [semantic versioning](https://semver.org/). There are two kinds of release:

| Release | Contains | Version bump | Example |
|---|---|---|---|
| **Major update** | New features (new public API, new modules, new capabilities), usually together with bug fixes | **Minor**: `0.X.0` | `0.1.8` → `0.2.0` |
| **Minor / security update** | Only bug fixes, security fixes and derived changes (docs, dependency bumps, internal refactors), with no new features | **Patch**: `0.x.Y` | `0.2.0` → `0.2.1` |

How to decide:

- If the release adds **anything new to the public API**, it's a major update (minor bump), even when most of the changes are fixes.
- **Security fixes** ship as a patch release as soon as the fix is merged. Don't wait to bundle them with other changes.
- **Breaking changes**, such as removing or renaming public API or dropping a dependency that users may rely on, also need a minor bump while the SDK is `0.x`. Call them out in the release notes. Prefer deprecating first (see `solinpy.client.execptions`), and remove the old API in a later minor release.

Release notes should group changes under **Added**, **Fixed**, **Security**, **Deprecated** and **Removed**, and call out any dependency changes.

## How to release

1. **Bump the version in a PR.** Update `version` in `pyproject.toml`, open a PR (e.g. `chore(release): bump version to 0.1.9`) and merge it once CI is green.
2. **Publish a GitHub Release** from that merge commit on `main`:
   - Tag: `v<version>`, matching `pyproject.toml` exactly (e.g. `v0.1.9`).
   - Notes: what changed. Call out dependency changes and security fixes explicitly.
   - Leave "Set as a pre-release" unchecked. The workflow skips pre-releases.
3. **The workflow then:**
   1. checks that the tagged commit is on `main`;
   2. runs `ruff`, `mypy` and `pytest`;
   3. builds the wheel and sdist, and checks that the tag matches the built version;
   4. runs `twine check --strict`;
   5. publishes to PyPI via [Trusted Publishing](https://docs.pypi.org/trusted-publishers/), so no API token is stored in the repository.

If any check fails, nothing is published. Fix the problem with a new PR, then delete and recreate the release and tag.

## One-time setup (repository admin)

1. **Create the PyPI trusted publisher.** On pypi.org, go to *solinpy → Manage → Publishing → Add a new publisher → GitHub* and enter:
   - Owner: `carcaras`
   - Repository: `solinpy`
   - Workflow: `publish.yml`
   - Environment: `pypi`
2. **Create the `pypi` environment.** In the GitHub repository, go to *Settings → Environments → New environment* and name it `pypi`. Recommended: add **required reviewers**, so every upload needs a second maintainer's approval, and restrict deployments to tags matching `v*`.
3. Once Trusted Publishing works, revoke any old PyPI API tokens that were used for manual uploads.
