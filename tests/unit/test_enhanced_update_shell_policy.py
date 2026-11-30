"""Prevent direct shell bypass of Enhanced update safety policy."""
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "multiace/tools/multiace_update.sh"


@pytest.mark.parametrize("flags", [
    [],
    ["--force"],
    ["--install-web"],
    ["--force", "--install-web"],
])
def test_direct_shell_apply_is_blocked(tmp_path, flags):
    env = os.environ.copy()
    env.update({
        "MULTIACE_MANAGED": "0",
        "MULTIACE_DISABLE_UPDATES": "0",
        "MULTIACE_MANAGED_MARKER": str(
            tmp_path / "absent-managed-marker"
        ),
        "MULTIACE_UPDATE_REPO": "decay71/multiACE",
    })

    result = subprocess.run(
        ["bash", str(SCRIPT), "apply", *flags],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode == 2
    assert "enhanced_update_apply_blocked" in (
        result.stdout + result.stderr
    )
    assert "STATUS: downloading" not in result.stdout
    assert "STATUS: applying" not in result.stdout


def test_check_and_assets_dispatch_remain_available():
    source = SCRIPT.read_text(encoding="utf-8")

    assert 'shift; cmd_check "$@"' in source
    assert 'shift; cmd_assets "$@"' in source
    assert "enhanced_update_apply_blocked" in source


def test_shell_syntax_is_valid():
    result = subprocess.run(
        ["bash", "-n", str(SCRIPT)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
