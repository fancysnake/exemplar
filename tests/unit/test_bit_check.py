from pathlib import PurePosixPath
from unittest.mock import MagicMock, call

import pytest

from exemplar.mills import BitCheckService
from exemplar.pacts import FileBit, FragmentBit, RepoError

BIT = FileBit(path=PurePosixPath(".github/renovate.json"), content="{}\n")


# The problem under each root; `None` where the bit passed.
def check(contents, *roots, bit=BIT):
    repo = MagicMock()
    read = repo.read if isinstance(bit, FileBit) else repo.read_table
    read.side_effect = contents
    paths = tuple(PurePosixPath(root) for root in roots or (".",))
    service = BitCheckService(repo)
    problems = tuple(service.check(path, bit) for path in paths)
    assert read.call_args_list == [call(path / bit.path) for path in paths]
    return problems


def test_identical_file_passes():
    assert check(["{}\n"]) == (None,)


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (None, "missing"),
        ("{ }\n", "differs from the standard"),
        ("{}\r\n", "differs from the standard"),
        ("{}", "differs from the standard"),
    ],
    ids=["missing", "different", "line-endings", "no-final-newline"],
)
def test_file_not_matching_fails(text, problem):
    assert check([text]) == (problem,)


def test_unreadable_file_fails():
    assert check([RepoError("not UTF-8 text")]) == ("unreadable: not UTF-8 text",)


def test_bit_is_read_under_its_root():
    assert check([None, "{}\n", "{ }\n"], "frontend", "admin", "api") == (
        "missing",
        None,
        "differs from the standard",
    )


USES = "    uses: owner/repo/.github/workflows/check.yml@"
PINNED = FileBit(
    path=PurePosixPath(".github/workflows/check.yml"),
    content=f"jobs:\n{USES}{'0' * 40}  # v0.0.0\n",
)


@pytest.mark.parametrize(
    "pin",
    [f"{'0' * 40}  # v0.0.0", f"{'1f' * 20}  # v1.20.3", f"{'a' * 40}  # v7"],
    ids=["standard", "release", "major-tag"],
)
def test_file_passes_at_any_commit_and_version(pin):
    assert check([f"jobs:\n{USES}{pin}\n"], bit=PINNED) == (None,)


@pytest.mark.parametrize(
    "text",
    [
        f"jobs:\n{USES}main\n",
        f"jobs:\n{USES}v1.2.3\n",
        f"jobs:\n{USES}{'a' * 40}\n",
        f"jobs:\n{USES}{'a' * 7}  # v1.2.3\n",
        f"jobs:\n{USES}{'A' * 40}  # v1.2.3\n",
        f"jobs:\n{USES}{'a' * 40}  # main\n",
        f"jobs:\n{USES}{'a' * 40} # v1.2.3\n",
        f"jobs:\n{USES}{'a' * 40}  # v1.2.3 and more\n",
        f"jobs:\n{USES.replace('owner', 'other')}{'a' * 40}  # v1.2.3\n",
    ],
    ids=[
        "branch",
        "tag",
        "no-version",
        "short-commit",
        "upper-case-commit",
        "branch-comment",
        "other-spacing",
        "longer-comment",
        "other-repository",
    ],
)
def test_file_without_a_commit_and_version_fails(text):
    assert check([text], bit=PINNED) == ("differs from the standard",)


FRAGMENT = {"tool": {"ruff": {"line-length": 88, "select": ["E", "F"]}}}


def check_fragment(target, fragment=None, path="pyproject.toml", *, arrays="unordered"):
    bit = FragmentBit(
        path=PurePosixPath(path),
        fragment="ruff.toml",
        content=fragment or FRAGMENT,
        arrays=arrays,
    )
    (problem,) = check([target], bit=bit)
    return problem


def test_equal_fragment_passes():
    assert check_fragment(FRAGMENT) is None


def test_extra_keys_and_items_pass():
    target = {
        "project": {"name": "x"},
        "tool": {"ruff": {"line-length": 88, "select": ["I", "F", "E"], "fix": True}},
    }

    assert check_fragment(target) is None


@pytest.mark.parametrize(
    ("ruff", "mismatch"),
    [
        ({"select": ["E", "F"]}, "tool.ruff.line-length: missing"),
        (
            {"line-length": 100, "select": ["E", "F"]},
            "tool.ruff.line-length: expected 88, got 100",
        ),
        (
            {"line-length": True, "select": ["E", "F"]},
            "tool.ruff.line-length: expected 88, got true",
        ),
        ({"line-length": 88, "select": ["E"]}, 'tool.ruff.select: missing "F"'),
        (
            {"line-length": 88, "select": "E"},
            'tool.ruff.select: expected an array, got "E"',
        ),
    ],
    ids=[
        "missing-key",
        "different-value",
        "bool-is-not-int",
        "missing-item",
        "not-an-array",
    ],
)
def test_first_mismatch_fails(ruff, mismatch):
    assert check_fragment({"tool": {"ruff": ruff}}) == mismatch


def test_table_replaced_by_value_fails():
    assert check_fragment({"tool": {"ruff": 1}}) == "tool.ruff: expected a table, got 1"


def test_array_items_match_as_fragments():
    fragment = {"repos": [{"repo": "ruff", "hooks": ["check"]}]}
    target = {"repos": [{"repo": "black"}, {"repo": "ruff", "hooks": ["fmt", "check"]}]}

    assert check_fragment(target, fragment) is None


GROUPS = {"sort": {"groups": ["type", ["builtin", "external"], {"name": "own"}]}}


def test_exact_arrays_pass_with_extra_keys():
    target = {
        "sort": {
            "groups": ["type", ["builtin", "external"], {"name": "own", "x": 1}],
            "order": "asc",
        }
    }

    assert check_fragment(target, GROUPS, arrays="exact") is None


@pytest.mark.parametrize(
    ("groups", "mismatch"),
    [
        (
            [{"name": "own"}, ["builtin", "external"], "type"],
            'sort.groups[0]: expected "type", got {"name":"own"}',
        ),
        (
            ["type", ["external", "builtin"], {"name": "own"}],
            'sort.groups[1][0]: expected "builtin", got "external"',
        ),
        (
            ["type", ["builtin", "external", "parent"], {"name": "own"}],
            "sort.groups[1]: expected 2 items, got 3",
        ),
        (
            ["type", ["builtin", "external"], {"name": "own"}, "unknown"],
            "sort.groups: expected 3 items, got 4",
        ),
        (["type", ["builtin", "external"]], "sort.groups: expected 3 items, got 2"),
        (
            ["type", "builtin", {"name": "own"}],
            'sort.groups[1]: expected an array, got "builtin"',
        ),
        (
            ["type", ["builtin", "external"], {"name": "other"}],
            'sort.groups[2].name: expected "own", got "other"',
        ),
    ],
    ids=[
        "reordered",
        "nested-reordered",
        "nested-extra-item",
        "extra-item",
        "missing-item",
        "not-an-array",
        "table-item",
    ],
)
def test_exact_arrays_fail_on_order_or_length(groups, mismatch):
    target = {"sort": {"groups": groups}}

    assert check_fragment(target, GROUPS, arrays="exact") == mismatch


RULES = {"rules": [{"group": "all", "types": ["minor", "patch"]}, {"group": None}]}


def test_ordered_arrays_pass_with_extra_items_between():
    target = {
        "rules": [
            {"off": True},
            {"group": "all", "types": ["major", "minor", "digest", "patch"]},
            {"off": False},
            {"group": None, "types": ["minor"]},
        ]
    }

    assert check_fragment(target, RULES, arrays="ordered") is None


@pytest.mark.parametrize(
    ("rules", "mismatch"),
    [
        (
            [{"group": None}, {"group": "all", "types": ["minor", "patch"]}],
            'rules: {"group":null} out of order',
        ),
        (
            [{"group": "all", "types": ["minor", "patch"]}],
            'rules: missing {"group":null}',
        ),
        (
            [{"group": "all", "types": ["patch", "minor"]}, {"group": None}],
            'rules: missing {"group":"all","types":["minor","patch"]}',
        ),
    ],
    ids=["reordered", "missing-item", "nested-reordered"],
)
def test_ordered_arrays_fail_on_order(rules, mismatch):
    assert check_fragment({"rules": rules}, RULES, arrays="ordered") == mismatch


def test_ordered_items_do_not_share_a_target_item():
    fragment = {"rules": [{"group": "all"}, {"types": ["minor"]}]}
    target = {"rules": [{"group": "all", "types": ["minor"]}]}

    assert check_fragment(target, fragment) is None
    assert (
        check_fragment(target, fragment, arrays="ordered")
        == 'rules: {"types":["minor"]} out of order'
    )


@pytest.mark.parametrize(
    ("fragment", "target"),
    [
        (
            {"dependency-groups": {"docs": ["mkdocs-material"]}},
            {"dependency-groups": {"docs": ["mkdocs-material (>=9.6,<10.0)"]}},
        ),
        (
            {"dependency-groups": {"docs": ["mkdocs-material"]}},
            {"dependency-groups": {"docs": ["Mkdocs_Material[imaging]>=9"]}},
        ),
        (
            {"dependency-groups": {"docs": ["mkdocs-material"]}},
            {"dependency-groups": {"docs": [" mkdocs-material>=9"]}},
        ),
        (
            {"project": {"dependencies": ["mkdocs-material"]}},
            {"project": {"dependencies": ["mkdocs.material"]}},
        ),
        (
            {"project": {"optional-dependencies": {"docs": ["mkdocs-material"]}}},
            {"project": {"optional-dependencies": {"docs": ["mkdocs-material==9.6"]}}},
        ),
    ],
    ids=[
        "constraint",
        "spelling-and-extras",
        "leading-whitespace",
        "dependencies",
        "optional",
    ],
)
def test_requirements_match_by_package_name(fragment, target):
    assert check_fragment(target, fragment) is None


def test_requirement_of_another_package_fails():
    fragment = {"dependency-groups": {"docs": ["mkdocs-material"]}}
    target = {"dependency-groups": {"docs": [{"include-group": "dev"}, "mkdocs>=1"]}}

    assert check_fragment(target, fragment) == (
        'dependency-groups.docs: missing "mkdocs-material"'
    )


@pytest.mark.parametrize(
    ("fragment", "target", "mismatch"),
    [
        (
            {"project": {"dependencies": ["mkdocs-material"]}},
            {"project": {"dependencies": "mkdocs-material"}},
            'project.dependencies: expected an array, got "mkdocs-material"',
        ),
        (
            {"project": {"optional-dependencies": {"docs": ["mkdocs-material"]}}},
            {"project": {"optional-dependencies": ["mkdocs-material"]}},
            'project.optional-dependencies: expected a table, got ["mkdocs-material"]',
        ),
    ],
    ids=["dependencies-not-an-array", "groups-not-a-table"],
)
def test_misshapen_requirements_fail(fragment, target, mismatch):
    assert check_fragment(target, fragment) == mismatch


def test_invalid_requirement_fails():
    fragment = {"project": {"dependencies": ["mkdocs-material"]}}
    target = {"project": {"dependencies": ["mkdocs-material >= >= 9"]}}

    assert check_fragment(target, fragment) == (
        'project.dependencies: missing "mkdocs-material"'
    )


@pytest.mark.parametrize(
    ("fragment", "target", "path", "mismatch"),
    [
        (
            {"tool": {"dependencies": ["mkdocs-material"]}},
            {"tool": {"dependencies": ["mkdocs-material>=9"]}},
            "pyproject.toml",
            'tool.dependencies: missing "mkdocs-material"',
        ),
        (
            {"project.dependencies": ["mkdocs-material"]},
            {"project.dependencies": ["mkdocs-material>=9"]},
            "pyproject.toml",
            'project.dependencies: missing "mkdocs-material"',
        ),
        (
            {"dependency-groups": {"docs": ["mkdocs-material"]}},
            {"dependency-groups": {"docs": ["mkdocs-material>=9"]}},
            "uv.toml",
            'dependency-groups.docs: missing "mkdocs-material"',
        ),
    ],
    ids=["other-table", "dotted-key", "other-file"],
)
def test_strings_outside_requirement_arrays_match_exactly(
    fragment, target, path, mismatch
):
    assert check_fragment(target, fragment, path) == mismatch


def test_non_string_keys_match_at_every_depth():
    fragment = {200: "ok", "codes": {404: "missing"}}
    target = {200: "ok", "codes": {404: "missing", 500: "error"}}

    assert check_fragment(target, fragment) is None
    assert check_fragment({"codes": {}}, fragment) == "200: missing"
    assert check_fragment({200: "ok", "codes": {}}, fragment) == "codes.404: missing"


def test_unreadable_target_fails():
    assert check_fragment(RepoError("not valid toml: bad")) == (
        "unreadable: not valid toml: bad"
    )


def test_missing_target_fails():
    assert check_fragment(None) == "missing"


def test_fragment_is_checked_under_each_root():
    bit = FragmentBit(
        path=PurePosixPath("pyproject.toml"), fragment="ruff.toml", content=FRAGMENT
    )

    assert check([FRAGMENT, {"tool": {}}], "a", "b", bit=bit) == (
        None,
        "tool.ruff: missing",
    )
