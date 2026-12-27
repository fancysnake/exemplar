# Adopting exemplar

A repository adopts exemplar in one pull request. The workflow runs on that
pull request, so the checklist shows what is left before the merge.

## 1. Pick the variants

Write `exemplar.toml` at the repository root, with one line per category.
[Standards](standards.md) lists the categories and the variants of each.

```toml
ci = "github"
lang = "python"
```

A variant that lives in a subdirectory takes a table with a `root`;
[Standards](standards.md) shows the form.

## 2. Add the workflow

Add the files of your `ci` variant as [Standards § ci](standards.md#ci) shows
them.

The `github` workflow names exemplar at a commit. Replace the placeholder with
the commit and the version of the newest release. This command prints both:

```bash
git ls-remote --tags --sort=-v:refname \
  https://github.com/fancysnake/exemplar 'v*' | head -n 1
```

For the output `d2fff5e…69f8 refs/tags/v0.4.0`, the line ends in
`check.yml@d2fff5e…69f8  # v0.4.0`, with the commit in full. The line is 108
characters long and cannot wrap, so a repository that runs yamllint needs a
`line-length` of 108 or more.

A formatter must leave the workflow alone, because the check compares the file
with the standard character by character. oxfmt, for one, puts one space before
the version comment where the standard has two. A repository that formats YAML
adds `.github/workflows/exemplar.yml` to the ignore list of its formatter:
`ignorePatterns` in `.oxfmtrc.json`.

After that, Renovate proposes each new release as a pull request. Read what the release
changes before you merge it: new standards reach the repository only through
that pull request.

## 3. Open the pull request

The `exemplar` job prints the checklist in its summary and fails while any
item is open. Each open item names the file and what is wrong with it. Fix the
files, push, and repeat until the job passes.

## 4. Merge

From now on the workflow runs on every pull request, on every push to `main` or
`master`, and every Monday; [Checking a repository](checking.md#in-ci) says
when it opens the checklist issue.
