# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog],
and this project adheres to [Semantic Versioning].

## [Unreleased]

### Changed

- `lint` standard: the category is required. A repository that picks
  `lint = "none"` fails the check with ``lint: required, cannot pick `none` ``;
  pick `ruff` or `oxlint`.
- The action installs the dependency versions that `poetry.lock` records at
  its commit, and checks each download against the hash in the lock file. It
  installed the newest versions that the ranges in `pyproject.toml` allow, so
  a new release of a dependency ran in every repository at once. The build
  backend still comes at its newest version.

### Fixed

- A YAML file that holds a tag with no standard meaning is read. A MkDocs
  config with `!!python/name:` or `!ENV` was reported as `unreadable`. The
  tagged value reads as its YAML text, and no Python object is built from it.

## [0.5.0] - 2026-12-23

### Added

- A fragment's name may pin the order of its arrays. In
  `<name>.ordered-arrays.<suffix>`, the repository's array must hold the
  fragment's items in the fragment's order, and may hold more. In
  `<name>.exact-arrays.<suffix>`, it must hold the same items in the same
  order, and no more.

### Changed

- `ci` standard, `github` variant: `.github/workflows/exemplar.yml` must name
  the shared workflow at a commit with its release in a comment,
  `check.yml@<commit>  # v<version>`, not at `@main`. The line is 108
  characters and cannot wrap, so a repository that runs yamllint needs a
  `line-length` of 108 or more. The shared workflow runs the action of its
  own commit, so a push to `main` here reaches a repository only when the
  repository merges a new pin.
- `ci` standard, `github` variant: `renovate.json` no longer has to turn
  Renovate off for `fancysnake/exemplar`. Remove that rule, so that Renovate
  proposes each release.
- A whole-file bit matches a reference held at a commit,
  `@<commit>  # v<version>`, at any commit and version.
- `lint` standard, `oxlint` variant: the `.oxfmtrc.json` import groups must
  be in the standard's order, with no group merged, added or extended. The
  checklist item is `.oxfmtrc.json ⊇ imports.exact-arrays.json`.
- `renovate` standard: the 0.x rule in `packageRules` must come after the
  rule that groups the non-major updates, as Renovate needs. Each
  `matchUpdateTypes` in the two rules must be in the standard's order. The
  checklist item is `renovate.json ⊇ groups.ordered-arrays.json`.
- `docs` standard, `mkdocs-mise` variant: `mise.toml` must hold
  `pipx:mkdocs-material` as the tool, installed by pipx with
  `--include-deps`, not `pipx:mkdocs` with a uv argument. The repository adds
  the version, so Renovate updates mkdocs-material. The `site:material` task
  and the `site:build` and `site:dev` dependencies on it are no longer
  required.

### Fixed

- A `tsconfig*.json` with comments or trailing commas is read the way
  TypeScript reads it, not reported as invalid JSON. Other JSON files stay
  strict.

## [0.4.0] - 2026-11-28

### Added

- `exemplar check` without `--standards` checks by the standards tree that
  exemplar ships with, so one pipx command checks a repository on any Python.

### Changed

- The standards tree moved from `standards/` to `src/exemplar/standards/`.
- `renovate` standard, `mise-python` variant: `renovate.json` need not turn
  off the update to the next Python minor.

## [0.3.0] - 2026-11-27

### Added

- `renovate` standard, optional: the `renovate.json` settings the maintained
  repositories share, and one variant for each package system: `poetry`,
  `mise-python`, `aube` and `hk`. A repository picks every variant that it
  uses, such as `renovate = ["poetry", "hk"]`. Every `exemplar.toml` picks
  `renovate`, a variant or `none`.

### Changed

- `docs` standard, `mkdocs-mise` variant: `mise.toml` must also hold the
  `site:material` task, and `site:build` and `site:dev` must depend on it. The
  task fails with the repair command when the mkdocs install has no
  mkdocs-material.

## [0.2.0] - 2026-11-20

### Added

- `framework` standard, optional: the `astro`, `asyncio`, `django` and `react`
  variants hold the `tsconfig.json`, `package.json` and `pyproject.toml`
  settings the maintained repositories share. A repository may pick several,
  such as `framework = ["astro", "react"]`.
- `lint` standard: the `oxlint` variant holds the `.oxfmtrc.json` import
  groups the maintained repositories share.
- `owner` standard, optional: the `radoslaw-ganczarek` variant holds the
  `pyproject.toml` author.

### Changed

- Every `exemplar.toml` picks `framework` and `owner`, each a variant or
  `none`.
- The `python` variant of the `lang` standard leaves the author to the `owner`
  standard, so a repository with another owner can pick it.
- A dependency that a `pyproject.toml` fragment requires matches by package
  name, under any version constraint. The `mkdocs-pyproject` variant leaves
  the `mkdocs-material` version to the repository.

## [0.1.0] - 2026-11-16

### Added

- `exemplar` command line, printing its version.
- `exemplar check`: checks a repository against the standards tree and prints
  a markdown checklist of every bit under each root; exits 1 while any item is
  open.
- YAML is read by the YAML 1.2 core schema: `on` and `12:30` stay strings and
  `0755` is decimal. Merge keys (`<<`) still merge.
- An `exemplar.toml` whose category, variant, root or unknown key holds a
  non-printable character, such as a line break, is refused whole, so it
  cannot forge a ticked checklist item.
- `lang` standard: `python` and `node` variants, holding the `pyproject.toml`,
  `mise.toml` and `package.json` settings every maintained repository shares.
- `lint` standard, optional: the `ruff` variant holds the `pyproject.toml`
  settings the maintained repositories share, with every rule selected.
- `docs` standard, optional: the `mkdocs.yml` settings every variant shares,
  and the `mkdocs-pyproject` and `mkdocs-mise` variants, which install
  mkdocs-material from `pyproject.toml` or from `mise.toml`.
- GitHub Action `fancysnake/exemplar@main`: runs `exemplar check` on the
  checked-out repository against the standards it ships with, writes the
  checklist to the job summary and fails while any item is open.
- The action keeps one checklist issue, labelled `exemplar`, in the repository
  on a push to the default branch: opened while an item is open, closed once
  all are ticked, reopened when one opens again. `issue: false` on a direct
  call to the action turns it off; the standard workflow takes no inputs.
- `ci` standard: `github` variant, the whole `.github/workflows/exemplar.yml`
  and the `renovate.json` rule that keeps Renovate from pinning it. The
  workflow runs on pull requests, on pushes to `main` or `master` and every
  Monday, and calls the reusable `check.yml`, so a repository always runs
  exemplar at `@main`.
- Documentation site at <https://exemplar.fancysnake.dev>, with pages on
  adopting exemplar in a repository and on adding a category, variant or bit
  to the standards.

[unreleased]: https://github.com/fancysnake/exemplar/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/fancysnake/exemplar/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/fancysnake/exemplar/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/fancysnake/exemplar/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/fancysnake/exemplar/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/fancysnake/exemplar/releases/tag/v0.1.0
[Keep a Changelog]: https://keepachangelog.com/en/1.1.0/
[Semantic Versioning]: https://semver.org/spec/v2.0.0.html
