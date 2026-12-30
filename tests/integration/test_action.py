import os
import subprocess
import sys

import pytest

# Logs each call's arguments and answers `issue list` with GH_ISSUE
GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
if [[ "$1 $2" == "issue list" && -n "${GH_ISSUE:-}" ]]; then
  echo "$GH_ISSUE"
fi
"""
LIST = "issue list --label exemplar --state all --limit 1 --json number --jq .[].number"
LABEL = "label create exemplar --force --description The checklist issue exemplar keeps"
CREATE = "issue create --title exemplar checklist --label exemplar --body-file {}"
PATCH = "api --method PATCH --silent repos/owner/repo/issues/7 -F body=@{} -f state="


@pytest.fixture(name="keep")
def keep_fixture(request, tmp_path, monkeypatch):
    stub = tmp_path / "bin" / "gh"
    stub.parent.mkdir()
    stub.write_text(GH)
    stub.chmod(0o755)
    log = tmp_path / "gh.log"
    log.touch()
    monkeypatch.setenv("PATH", f"{stub.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GH_LOG", str(log))
    monkeypatch.setenv("GH_REPO", "owner/repo")
    monkeypatch.setenv("CHECKLIST", str(tmp_path / "checklist.md"))
    script = request.config.rootpath / "action" / "issue.sh"

    def keep(status, issue, checklist="- [ ] package.json\n"):
        (tmp_path / "checklist.md").write_text(checklist)
        monkeypatch.setenv("STATUS", status)
        monkeypatch.setenv("GH_ISSUE", issue)
        subprocess.run(["bash", script], check=True)
        return log.read_text().splitlines()

    return keep


@pytest.mark.parametrize(
    ("status", "issue", "calls"),
    [
        pytest.param("1", "", [LIST, LABEL, CREATE], id="creates"),
        pytest.param("0", "", [LIST], id="creates-nothing-ticked"),
        pytest.param("0", "7", [LIST, PATCH + "closed"], id="closes"),
        pytest.param("1", "7", [LIST, PATCH + "open"], id="opens"),
    ],
)
def test_keeps_the_checklist_issue(keep, tmp_path, status, issue, calls):
    checklist = tmp_path / "checklist.md"

    assert keep(status, issue) == [call.format(checklist) for call in calls]


def test_leaves_the_issue_without_a_checklist(keep):
    assert not keep("1", "7", checklist="")


LOCK = """
[[package]]
name = "plain"
version = "1.0"
optional = false
groups = ["main", "dev"]
files = [
    {file = "plain-1.0.whl", hash = "sha256:aa"},
    {file = "plain-1.0.tar.gz", hash = "sha256:bb"},
]

[[package]]
name = "marked"
version = "2.0"
optional = false
groups = ["main"]
files = [{file = "marked-2.0.whl", hash = "sha256:cc"}]
markers = "sys_platform == \\"win32\\""

[[package]]
name = "marked-by-group"
version = "3.0"
optional = false
groups = ["main", "dev"]
files = [{file = "marked_by_group-3.0.whl", hash = "sha256:dd"}]
markers = {main = "os_name == \\"nt\\"", dev = "os_name == \\"posix\\""}

[[package]]
name = "marked-in-dev"
version = "4.0"
optional = false
groups = ["main", "dev"]
files = [{file = "marked_in_dev-4.0.whl", hash = "sha256:ee"}]
markers = {dev = "os_name == \\"nt\\""}

[[package]]
name = "dev-only"
version = "5.0"
optional = false
groups = ["dev"]
files = [{file = "dev_only-5.0.whl", hash = "sha256:ff"}]

[[package]]
name = "extra-only"
version = "6.0"
optional = true
groups = ["main"]
files = [{file = "extra_only-6.0.whl", hash = "sha256:00"}]
"""


def test_lists_the_main_group_of_the_lock_file(request, tmp_path):
    lock = tmp_path / "poetry.lock"
    lock.write_text(LOCK)
    script = request.config.rootpath / "action" / "requirements.py"

    done = subprocess.run(
        [sys.executable, script, lock], check=True, capture_output=True, text=True
    )

    assert done.stdout.splitlines() == [
        "plain==1.0 --hash=sha256:aa --hash=sha256:bb",
        'marked==2.0 ; sys_platform == "win32" --hash=sha256:cc',
        'marked-by-group==3.0 ; os_name == "nt" --hash=sha256:dd',
        "marked-in-dev==4.0 --hash=sha256:ee",
    ]
