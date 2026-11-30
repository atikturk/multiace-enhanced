"""Enhanced Web backend update source regression tests."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "multiace/web/backend/main.py"

ENHANCED = "atikturk/multiace-enhanced"

def isolated_reader(tmp_path, values=None, missing=False):
    """Execute the actual function without starting FastAPI."""
    tree = ast.parse(BACKEND.read_text(encoding="utf-8"))

    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_read_update_cfg"
    ]

    assert len(functions) == 1

    node = functions[0]
    node.decorator_list = []

    isolated = ast.Module(
        body=[node],
        type_ignores=[],
    )
    ast.fix_missing_locations(isolated)

    cfg = tmp_path / "ace.cfg"

    if not missing:
        cfg.write_text(
            "[ace]\\nupdate_prerelease: true\\n",
            encoding="utf-8",
        )

    namespace = {
        "Path": Path,
        "_ENHANCED_UPDATE_REPO": ENHANCED,
        "_resolve_cfg_path": lambda: str(cfg),
        "_extract_params": lambda text: (
            values if values is not None else {},
            {},
        ),
    }

    exec(
        compile(isolated, str(BACKEND), "exec"),
        namespace,
    )

    return namespace["_read_update_cfg"]

@pytest.mark.parametrize("repo", [
    "decay71/multiACE",
    "another-user/another-repo",
    "",
])
def test_repository_override_is_ignored(tmp_path, repo):
    reader = isolated_reader(
        tmp_path,
        {
            "update_repo": repo,
            "update_url_base": "https://untrusted.invalid",
            "update_prerelease": "false",
        },
    )

    result = reader()

    assert result["MULTIACE_UPDATE_REPO"] == ENHANCED
    assert result["MULTIACE_UPDATE_URL_BASE"] == ""
    assert result["MULTIACE_UPDATE_PRERELEASE"] == "0"

@pytest.mark.parametrize("value,expected", [
    ("true", "1"),
    ("1", "1"),
    ("yes", "1"),
    ("on", "1"),
    ("false", "0"),
    ("0", "0"),
    ("invalid", "0"),
])
def test_only_prerelease_preference_is_honored(
    tmp_path, value, expected
):
    reader = isolated_reader(
        tmp_path,
        {
            "update_repo": "untrusted/other",
            "update_url_base": "https://untrusted.invalid",
            "update_prerelease": value,
        },
    )

    result = reader()

    assert result == {
        "MULTIACE_UPDATE_REPO": ENHANCED,
        "MULTIACE_UPDATE_PRERELEASE": expected,
        "MULTIACE_UPDATE_URL_BASE": "",
    }

def test_missing_config_uses_safe_defaults(tmp_path):
    reader = isolated_reader(tmp_path, missing=True)

    assert reader() == {
        "MULTIACE_UPDATE_REPO": ENHANCED,
        "MULTIACE_UPDATE_PRERELEASE": "0",
        "MULTIACE_UPDATE_URL_BASE": "",
    }

def test_web_updater_passes_fixed_policy_to_subprocess():
    source = BACKEND.read_text(encoding="utf-8")

    assert "env.update(_read_update_cfg())" in source
    assert "_ENHANCED_UPDATE_REPO" in source

    assert '"/api/update/check"' in source
    assert '"/api/update/apply"' in source

def test_backend_has_no_config_driven_repo_assignment():
    tree = ast.parse(BACKEND.read_text(encoding="utf-8"))
    reader = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_read_update_cfg"
    )

    code = ast.unparse(reader)

    assert 'main["update_repo"]' not in code
    assert 'main["update_url_base"]' not in code
    assert "_ENHANCED_UPDATE_REPO" in code
