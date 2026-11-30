"""Conditional install plan regression tests, no device access."""
from pathlib import Path
import sys

import pytest

PACKAGE = (
    Path(__file__).resolve().parents[2] / "multiace"
)
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_conditions as conditions


def plan(**kwargs):
    defaults = {
        "install_web": False,
        "is_root": False,
    }
    defaults.update(kwargs)
    return conditions.build_conditional_plan(
        PACKAGE, **defaults
    )


def test_minimal_install_has_no_web_or_system_changes():
    result = plan()
    targets = set(result["direct"]) | set(result["conditional"])

    assert result["inventory_count"] == 87
    assert result["apply_ready"] is False
    assert not any(
        p.startswith("home/lava/multiace_web/")
        for p in targets
    )
    assert not any(p.startswith("etc/") for p in targets)


def test_web_without_root_does_not_install_root_services():
    result = plan(install_web=True)
    assert (
        "home/lava/multiace_web/frontend/app.js"
        in result["direct"]
    )
    assert "etc/init.d/S98multiace-web" not in result["conditional"]
    assert (
        "web_reexec_or_manual_restart"
        in result["operations_not_executed"]
    )


def test_root_dropin_installs_expected_system_files():
    result = plan(
        install_web=True,
        is_root=True,
        nginx_layout="dropin",
        udev_available=True,
        sudoers_available=True,
        merger_target="usr/local/bin",
    )
    targets = result["conditional"]

    for name in (
        "etc/init.d/S59multiace-prewarm",
        "etc/init.d/S98multiace-web",
        "etc/nginx/fluidd.d/multiace-web.conf",
        "etc/udev/rules.d/99-multiace-rs485.rules",
        "etc/sudoers.d/multiace-debug",
        "usr/local/bin/multiace_merge_cfg.py",
    ):
        assert name in targets

    assert result["apply_ready"] is False


def test_fluidd_site_requires_separate_validation():
    result = plan(
        install_web=True,
        is_root=True,
        nginx_layout="fluidd_site",
    )
    assert (
        "nginx_site_injection_and_backup"
        in result["pending_safety_checks"]
    )
    assert (
        "etc/nginx/fluidd.d/multiace-web.conf"
        not in result["conditional"]
    )


def test_no_web_root_does_not_install_web_service():
    result = plan(is_root=True)
    assert "etc/init.d/S59multiace-prewarm" in result["conditional"]
    assert "etc/init.d/S98multiace-web" not in result["conditional"]


def test_active_mode_files_are_separate_verified_copies():
    result = plan()
    assert len(result["mode_copy"]) == 3
    assert all(
        len(entry["sha256"]) == 64
        for entry in result["mode_copy"].values()
    )


def test_preexisting_config_is_not_forced_to_package_hash():
    result = plan()
    for name in result["dynamic_config"]:
        assert name not in result["direct"]
        assert name not in result["conditional"]


def test_optional_updater_fallback():
    default = plan()
    enabled = plan(updater_fallback=True)

    name = "home/lava/multiace/tools/multiace_update.sh"
    assert name not in default["conditional"]
    assert name in enabled["conditional"]


@pytest.mark.parametrize("kwargs", [
    {"nginx_layout": "unknown"},
    {"merger_target": "/usr/local/bin"},
    {"is_root": "yes"},
    {"install_web": 1},
    {"udev_available": "true"},
])
def test_invalid_conditions_rejected(kwargs):
    with pytest.raises(ValueError):
        plan(**kwargs)


def test_plan_never_authorizes_installation():
    for install_web in (False, True):
        for is_root in (False, True):
            result = plan(
                install_web=install_web,
                is_root=is_root,
            )
            assert result["apply_ready"] is False
            assert "klipper_restart_after_update" in (
                result["operations_not_executed"]
            )
