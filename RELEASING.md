# Releasing pyutils_generic

Publishing is automated: creating a **GitHub Release** runs
[`.github/workflows/release.yml`](.github/workflows/release.yml), which runs the full CI suite,
builds the wheel and sdist, and uploads them to PyPI through trusted publishing. Everything
below happens **before** you create that release.

## Checklist

### 1. Make sure everything you mean to ship is on `develop`

- [ ] Every feature branch for this release is merged, **and was pushed before merging**:

  ```bash
  git fetch origin
  # for each feature branch in the release; must print nothing
  git log --oneline origin/<branch>..<branch>
  ```

  > Why: in 0.2.0, `enforce_class` and `ReadOnlyClassAttr` were documented in the README and
  > CHANGELOG, but their commits were never pushed, so the release shipped without them.

- [ ] CI is green on `develop` (tests on every supported Python, lint, coverage).
- [ ] Every API named in the README "What's New" section and in the CHANGELOG exists:

  ```bash
  python -c "import pyutils_generic.<module> as m; print(m.__all__)"
  ```

- [ ] Every example runs:

  ```bash
  for f in examples/*.py; do python "$f" > /dev/null || echo "FAILED: $f"; done
  ```

### 2. Cut the release branch

- [ ] `git switch -c release/vX.Y.Z develop`
- [ ] Bump `version` in `pyproject.toml`. That is the only place the version lives;
      `pyutils_generic.__version__` reads it from the installed metadata.
- [ ] `CHANGELOG.md`: rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`, add a fresh empty
      `## [Unreleased]` above it, and update the compare links at the bottom:

  ```markdown
  [Unreleased]: https://github.com/masterPiece93/pyutils-generic/compare/vX.Y.Z...HEAD
  [X.Y.Z]: https://github.com/masterPiece93/pyutils-generic/compare/vPREVIOUS...vX.Y.Z
  ```

- [ ] README "What's New": move the "Unreleased" entries under a `X.Y.Z` heading.
- [ ] Build and check locally:

  ```bash
  python -m build
  check-wheel-contents dist/*.whl
  twine check dist/*
  ```

### 3. Merge and publish

- [ ] Open a PR `release/vX.Y.Z` → `main`. Merge it once CI passes.
- [ ] Create a GitHub Release from `main` with tag `vX.Y.Z` and paste the CHANGELOG section as
      the notes. Publishing the release starts `release.yml`.
- [ ] Check the run, then check that <https://pypi.org/project/pyutils-generic/> shows `X.Y.Z`.

### 4. After the release

- [ ] Merge `main` back into `develop` (PR `release/vX.Y.Z` → `develop`, as in previous
      releases) so the version bump and CHANGELOG don't diverge.
- [ ] Close the milestone `vX.Y.Z` on GitHub and move any open issues to the next one.
- [ ] Update your local `main`: `git switch main && git pull`.

## Versioning

- Semantic versioning. While below `1.0`, a **behaviour-breaking change bumps the minor**
  (`0.x.0`); fixes and additions bump the patch (`0.x.y`).
- Every breaking change gets a `### Changed` entry in the CHANGELOG with migration notes.
- Deprecations use `warnings.warn(..., DeprecationWarning, stacklevel=2)`, name the version that
  will remove the API, and get a `### Deprecated` entry.

## If a release goes wrong

- A file on PyPI can't be replaced. Fix the problem and release a new patch version.
- If a release is broken enough that nobody should install it, **yank** it on PyPI (project →
  Manage → Releases → Options → Yank). Pinned users can still install it, but resolvers skip it.
