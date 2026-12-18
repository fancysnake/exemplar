# Checking a repository

`exemplar check` reads the repository's picks from `exemplar.toml`, checks
every bit of every pick under each of its roots, and prints a markdown
checklist:

```bash
exemplar check path/to/repo
```

The repository defaults to the current directory. exemplar ships with its
standards tree and checks by it. `--standards path/to/standards` names another
tree: one directory per category, one per variant inside it.

## From any machine

exemplar runs on Python 3.14 only. The repository it checks may use any
Python. pipx fetches Python 3.14 when the machine has none, installs exemplar
from GitHub into a temporary environment and runs it:

```bash
pipx run --fetch-python=missing --python 3.14 \
  --spec git+https://github.com/fancysnake/exemplar@main exemplar check .
```

An older pipx names the flag `--fetch-missing-python`.

## The checklist

Each pick gets a section per root; a root other than the repository's own is
named in brackets. A whole-file bit is listed by its path, a fragment bit as
`file ⊇ fragment`. An open item says what is wrong.

```markdown
### exemplar.toml

- [ ] docs: not picked

### lint: ruff

- [ ] pyproject.toml ⊇ lint.toml — tool.ruff.line-length: expected 88, got 100

### lang: node (frontend)

- [ ] .nvmrc — missing
```

The `exemplar.toml` section appears only when a pick is wrong: an unknown
category or variant, a category left unpicked, a root outside the repository.
A broken pick checks no bits.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | every item is ticked |
| 1 | at least one item is open |
| 2 | the command line or the standards tree is wrong; nothing was checked |

## In CI

exemplar is also a GitHub Action, and it ships with its own standards tree. The
[`ci` standard](standards.md#ci) gives every repository the same workflow.
Each repository holds its own commit of exemplar in it, so each one is checked
against the standards of that commit:

```yaml
--8<-- "standards/ci/github/.github/workflows/exemplar.yml"
```

The workflow calls `check.yml` in this repository at that commit, which checks
the repository out and runs the action of the same commit.

The action installs its own Python and leaves the job's toolchain alone, then
runs `exemplar check`. It fails while any item is open. The checklist goes to
the log and to the job summary.

On a push to the default branch, the action also keeps one checklist issue in
the repository. It opens the issue when an item is first open, rewrites it on
every push, closes it once every item is ticked and reopens it when one opens
again. The `exemplar` label identifies the issue, so retitling it is safe;
removing the label makes the next failing push open a new one. Scheduled,
manual and pull request runs leave the issue alone. The standard workflow runs
on pushes to `main` and `master` only, so a repository with another default
branch gets no issue.

These inputs and outputs apply when a workflow calls the action directly. The
standard workflow takes no inputs, and its file is frozen but for the commit,
so a repository on it keeps the defaults.

| input | default | meaning |
| --- | --- | --- |
| `path` | `.` | the repository to check, relative to the workspace |
| `issue` | `true` | keep the checklist issue; `false` turns it off |
| `token` | `github.token` | the token the issue is written with; needs `issues: write` |

| output | meaning |
| --- | --- |
| `checklist` | the markdown checklist file the run wrote |
