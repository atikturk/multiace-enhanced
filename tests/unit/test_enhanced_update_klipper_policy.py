"""Klipper Enhanced update policy without starting a printer."""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ACE = ROOT / "multiace/klipper/extras/ace.py"
CFG = ROOT / "multiace/config/extended/ace.cfg"


def tree():
    return ast.parse(ACE.read_text(encoding="utf-8"))


def method(name):
    found = [
        node for node in ast.walk(tree())
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]
    assert len(found) == 1
    return found[0]


def test_source_is_fixed_in_klipper():
    source = ACE.read_text(encoding="utf-8")

    assert (
        "self._update_repo = 'atikturk/multiace-enhanced'"
        in source
    )
    assert "self._update_url_base = ''" in source

    assert "config.get('update_repo', 'decay71/multiACE')" in source
    assert "self._update_repo = config.get(" not in source
    assert "config.get('update_url_base', '')" in source
    assert "self._update_url_base = config.get(" not in source
    assert (
        "config.getboolean('update_prerelease', False)"
        in source
    )


@pytest.mark.parametrize("force", [0, 1])
def test_apply_rejected_before_running_updater(force):
    node = method("cmd_ACE_UPDATE_APPLY")

    isolated = ast.Module(body=[node], type_ignores=[])
    ast.fix_missing_locations(isolated)

    namespace = {}
    exec(
        compile(isolated, str(ACE), "exec"),
        namespace,
    )

    class FakeSelf:
        def _run_update_script(self, *args, **kwargs):
            raise AssertionError("Updater must not run")

    class FakeGcmd:
        def get_int(self, name, default=0):
            raise AssertionError("FORCE must not be parsed")

        def error(self, message):
            return RuntimeError(message)

    with pytest.raises(RuntimeError, match="disabled"):
        namespace["cmd_ACE_UPDATE_APPLY"](
            FakeSelf(), FakeGcmd()
        )


def test_check_command_remains_available():
    code = ast.unparse(method("cmd_ACE_UPDATE_CHECK"))

    assert "_run_update_script" in code
    assert "['check']" in code


def test_gcode_macro_is_not_misleading():
    cfg = CFG.read_text(encoding="utf-8")

    assert "[gcode_macro ACEH__Update_Check]" in cfg
    assert "[gcode_macro ACEH__Update_Apply]" in cfg
    assert "Enhanced update installation currently disabled" in cfg

    source = ACE.read_text(encoding="utf-8")
    assert "Update installation currently disabled" in source


def test_no_apply_subprocess_in_handler():
    code = ast.unparse(method("cmd_ACE_UPDATE_APPLY"))

    assert "_run_update_script" not in code
    assert "subprocess" not in code
    assert "cmd_apply" not in code
