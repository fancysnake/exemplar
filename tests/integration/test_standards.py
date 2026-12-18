import copy
import json
from pathlib import PurePosixPath

import pytest
from packaging.utils import canonicalize_name

from exemplar.links.repo.filesystem import FilesystemRepoRepository
from exemplar.links.standards.filesystem import FilesystemStandardsRepository
from exemplar.mills import BitCheckService
from exemplar.pacts import FragmentBit


def test_reads_the_kept_standards(request):
    root = request.config.rootpath / "src/exemplar/standards"

    standards = FilesystemStandardsRepository(root).read()

    assert {name: set(category.variants) for name, category in standards.items()} == {
        "ci": {"github"},
        "docs": {"mkdocs-mise", "mkdocs-pyproject"},
        "framework": {"astro", "asyncio", "django", "react"},
        "lang": {"node", "python"},
        "lint": {"oxlint", "ruff"},
        "owner": {"radoslaw-ganczarek"},
        "renovate": {"aube", "hk", "mise-python", "poetry"},
    }


# The check normalises only the repository's requirements, so a constraint or
# a non-normalised spelling in a standard would never match.
def test_pyproject_requirements_are_bare_package_names(request):
    root = request.config.rootpath / "src/exemplar/standards"
    standards = FilesystemStandardsRepository(root).read()
    fragments = [
        bit.content
        for category in standards.values()
        for bits in (category.shared, *(v.bits for v in category.variants.values()))
        for bit in bits
        if isinstance(bit, FragmentBit) and bit.path == PurePosixPath("pyproject.toml")
    ]
    requirements = []
    for fragment in fragments:
        project = fragment.get("project", {})
        for group in (
            project.get("dependencies", []),
            *project.get("optional-dependencies", {}).values(),
            *fragment.get("dependency-groups", {}).values(),
        ):
            requirements.extend(item for item in group if isinstance(item, str))

    assert requirements
    assert [r for r in requirements if r != canonicalize_name(r)] == []


def _reverse(groups):
    groups.reverse()


def _merge_two_groups(groups):
    groups[4:6] = [groups[4] + groups[5]]


def _add_a_name(groups):
    groups[1].append("value-parent")


def _add_a_group(groups):
    groups.append("style")


@pytest.mark.parametrize(
    ("change", "passes"),
    [
        (lambda _: None, True),
        (_reverse, False),
        (_merge_two_groups, False),
        (_add_a_name, False),
        (_add_a_group, False),
    ],
    ids=["as-kept", "reversed", "two-merged", "name-added", "group-added"],
)
def test_oxlint_import_groups_match_in_order(request, tmp_path, change, passes):
    root = request.config.rootpath / "src/exemplar/standards"
    (bit,) = FilesystemStandardsRepository(root).read()["lint"].variants["oxlint"].bits
    config = copy.deepcopy(bit.content)
    change(config["sortImports"]["groups"])
    (tmp_path / bit.path).write_text(json.dumps(config), encoding="utf-8")

    problem = BitCheckService(FilesystemRepoRepository(tmp_path)).check(
        PurePosixPath(), bit
    )

    assert (problem is None) == passes


def _swap_the_rules(rules):
    rules.reverse()


def _add_rules_around(rules):
    rules[:] = [{"enabled": False}, rules[0], {"enabled": True}, rules[1], {}]


@pytest.mark.parametrize(
    ("change", "passes"),
    [(lambda _: None, True), (_add_rules_around, True), (_swap_the_rules, False)],
    ids=["as-kept", "rules-added", "swapped"],
)
def test_renovate_group_rules_match_in_order(request, tmp_path, change, passes):
    root = request.config.rootpath / "src/exemplar/standards"
    (bit,) = (
        bit
        for bit in FilesystemStandardsRepository(root).read()["renovate"].shared
        if bit.fragment == "groups.ordered-arrays.json"
    )
    config = copy.deepcopy(bit.content)
    change(config["packageRules"])
    (tmp_path / bit.path).write_text(json.dumps(config), encoding="utf-8")

    problem = BitCheckService(FilesystemRepoRepository(tmp_path)).check(
        PurePosixPath(), bit
    )

    assert (problem is None) == passes


@pytest.mark.parametrize(
    ("reference", "passes"),
    [
        (f"{'0' * 40}  # v0.0.0", True),
        (f"{'5c' * 20}  # v1.2.3", True),
        ("main", False),
    ],
    ids=["as-kept", "a-release", "a-branch"],
)
def test_ci_workflow_matches_at_any_commit(request, tmp_path, reference, passes):
    root = request.config.rootpath / "src/exemplar/standards"
    (bit,) = FilesystemStandardsRepository(root).read()["ci"].variants["github"].bits
    workflow = tmp_path / bit.path
    workflow.parent.mkdir(parents=True)
    workflow.write_text(
        bit.content.replace(f"{'0' * 40}  # v0.0.0", reference), encoding="utf-8"
    )

    problem = BitCheckService(FilesystemRepoRepository(tmp_path)).check(
        PurePosixPath(), bit
    )

    assert (problem is None) == passes
