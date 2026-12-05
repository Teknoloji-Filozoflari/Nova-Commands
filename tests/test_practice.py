"""Practice exercises: every solution must turn its check from false to true
inside a fresh sandbox seeded from metadata/practice-sandbox.json."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "metadata" / "practice-sandbox.json").read_text(encoding="utf-8"))


def _exercises():
    for path in sorted((ROOT / "commands").glob("*/*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for i, ex in enumerate(data.get("practice") or []):
            yield pytest.param(data["id"], ex, id=f"{data['id']}-{i}")


def _seed(tmp: Path) -> None:
    for rel, body in SEED["files"].items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    for rel in SEED["dirs"]:
        (tmp / rel).mkdir(parents=True, exist_ok=True)


def _check(tmp: Path, check: dict) -> bool:
    p = tmp / check["path"]
    kind = check["kind"]
    if kind == "exists":
        return p.exists()
    if kind == "dir":
        return p.is_dir()
    if kind == "missing":
        return not os.path.lexists(p)
    if kind == "executable":
        return p.is_file() and os.access(p, os.X_OK)
    if kind == "symlink":
        return p.is_symlink()
    if kind == "contains":
        if not p.is_file():
            return False
        body = p.read_text(encoding="utf-8")
        return check["text"] in body and not (check.get("absent") and check["absent"] in body)
    raise AssertionError(f"unknown check kind {kind}")


def test_seed_paths_are_relative():
    for rel in list(SEED["files"]) + SEED["dirs"]:
        assert not rel.startswith("/") and ".." not in rel.split("/")


@pytest.mark.skipif(sys.platform == "win32", reason="practice runs in a POSIX shell")
@pytest.mark.parametrize("cid,exercise", list(_exercises()))
def test_practice_solution_passes_check(tmp_path: Path, cid: str, exercise: dict):
    check = exercise["check"]
    assert ".." not in check["path"].split("/")
    tool = exercise["solution"].split()[0]
    if shutil.which(tool) is None:
        pytest.skip(f"{tool} not installed")
    _seed(tmp_path)
    assert not _check(tmp_path, check), f"{cid}: check already true before solving"
    subprocess.run(["bash", "-c", exercise["solution"]], cwd=tmp_path, check=False, timeout=20)
    assert _check(tmp_path, check), f"{cid}: solution did not satisfy check"
