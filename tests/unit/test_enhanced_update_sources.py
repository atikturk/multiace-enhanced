import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "multiace/tools/multiace_update.sh"

ENHANCED = (
    "https://api.github.com/repos/"
    "atikturk/multiace-enhanced/releases/latest"
)
UPSTREAM = (
    "https://api.github.com/repos/"
    "decay71/multiACE/releases/latest"
)


def invoke(tmp_path, command, *flags):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)

    log = tmp_path / "urls.txt"
    mock = bin_dir / "curl"

    mock.write_text('''#!/bin/sh
printf '%s\\n' "$2" >> "$UPDATE_TEST_URL_LOG"
case "$2" in
  https://api.github.com/repos/atikturk/multiace-enhanced/releases/latest)
    cat <<'JSON'
{"tag_name":"v9.9","published_at":"2026-11-30T00:00:00Z",
"assets":[
{"browser_download_url":"https://github.com/atikturk/multiace-enhanced/releases/download/v9.9/multiace-v9.9.tar.gz"},
{"browser_download_url":"https://github.com/atikturk/multiace-enhanced/releases/download/v9.9/multiace-v9.9.tar.gz.sha256"}
]}
JSON
    ;;
  https://api.github.com/repos/decay71/multiACE/releases/latest)
    echo '{"tag_name":"v1.99","published_at":"2026-11-30T00:00:00Z"}'
    ;;
  *)
    echo "unexpected URL: $2" >&2
    exit 19
    ;;
esac
''', encoding="utf-8")

    mock.chmod(0o755)

    env = os.environ.copy()
    env.update({
        "PATH": str(bin_dir) + ":" + env["PATH"],
        "UPDATE_TEST_URL_LOG": str(log),
        "MULTIACE_MANAGED": "0",
        "MULTIACE_DISABLE_UPDATES": "0",
        "MULTIACE_MANAGED_MARKER": str(tmp_path / "absent"),
        "MULTIACE_UPDATE_REPO": "untrusted/other",
        "MULTIACE_UPDATE_URL_BASE": "https://untrusted.invalid",
        "MULTIACE_UPDATE_PRERELEASE": "0",
    })

    result = subprocess.run(
        ["bash", str(SCRIPT), command, *flags],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=10,
    )

    urls = log.read_text().splitlines() if log.exists() else []
    return result, urls


def test_fixed_policy_without_network(tmp_path):
    result, urls = invoke(tmp_path, "policy")

    assert result.returncode == 0, result.stderr
    assert "enhanced_repo=atikturk/multiace-enhanced" in result.stdout
    assert "upstream_repo=decay71/multiACE" in result.stdout
    assert "informational_only=1" in result.stdout
    assert "apply_ready=0" in result.stdout
    assert urls == []


@pytest.mark.parametrize("command", ["check", "assets"])
def test_enhanced_ignores_repo_and_mirror_overrides(tmp_path, command):
    result, urls = invoke(tmp_path, command)

    assert result.returncode == 0, result.stderr
    assert urls == [ENHANCED]
    assert "untrusted.invalid" not in result.stdout
    assert "decay71/multiACE" not in result.stdout


def test_upstream_is_informational_only(tmp_path):
    result, urls = invoke(tmp_path, "upstream-check")

    assert result.returncode == 0, result.stderr
    assert urls == [UPSTREAM]
    assert "upstream_latest=v1.99" in result.stdout
    assert "informational_only=1" in result.stdout
    assert "TARBALL_URL=" not in result.stdout


@pytest.mark.parametrize("flags", [
    (),
    ("--force",),
    ("--install-web",),
    ("--force", "--install-web"),
])
def test_apply_cannot_bypass_lock(tmp_path, flags):
    result, urls = invoke(tmp_path, "apply", *flags)

    assert result.returncode == 2
    assert "enhanced_update_apply_blocked" in (
        result.stdout + result.stderr
    )
    assert urls == []


def test_shell_syntax():
    result = subprocess.run(
        ["bash", "-n", str(SCRIPT)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
