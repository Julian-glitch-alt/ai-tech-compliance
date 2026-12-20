"""Run the project export/import store tests (web/js/store.js) under Node, if Node is installed."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_project_store_export_import_validation():
    result = subprocess.run(
        ["node", str(ROOT / "tests" / "project_store_test.mjs")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "project store tests: ok" in result.stdout
