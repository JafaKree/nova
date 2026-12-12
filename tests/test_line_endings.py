import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def committed_eol():
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    out = subprocess.run(
        ["git", "ls-files", "--eol"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [(line.split()[0], line.split("\t")[-1]) for line in out.splitlines()]


def test_committed_files_use_lf():
    bad = [path for eol, path in committed_eol() if eol in ("i/crlf", "i/mixed")]
    assert bad == [], f"CRLF line endings committed in: {bad}"
