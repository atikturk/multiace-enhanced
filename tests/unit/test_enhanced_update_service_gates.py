"""Service gate contract tests; all observations are synthetic."""
from pathlib import Path
import sys

import pytest

PACKAGE = Path(__file__).resolve().parents[2] / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_conditions as conditions
import enhanced_update_service_gates as gates


def make_plan(**changes):
    options = {
        "install_web": True,
        "is_root": True,
        "nginx_layout": "dropin",
        "udev_available": True,
        "sudoers_available": True,
    }
    options.update(changes)
    return conditions.build_conditional_plan(
        PACKAGE, **options
    )


def observations():
    before = {
        "print_state": "standby",
        "moonraker_reachable": True,
        "klipper_ready": True,
        "backup_integrity_verified": True,
        "preflight_verified": True,
        "free_space_verified": True,
    }

    after = {
        "file_checksums_verified": True,
        "config_preserved": True,
        "active_mode_verified": True,
        "ownership_verified": True,
        "dependencies_verified": True,
        "klipper_process_restarted": True,
        "klipper_ready": True,
        "moonraker_reachable": True,
        "web_process_restarted": True,
        "web_port_owner_verified": True,
        "web_health_status": 200,
        "web_release_identity_verified": True,
        "websocket_verified": True,
        "authenticated_route_verified": True,
        "unauthenticated_access_rejected": True,
        "nginx_test_exit_code": 0,
        "nginx_reload_exit_code": 0,
        "udev_reload_verified": True,
        "prewarm_service_verified": True,
        "sudoers_syntax_verified": True,
    }

    return before, after


def evaluate(plan=None, before=None, after=None):
    default_before, default_after = observations()
    return gates.evaluate_service_gates(
        plan if plan is not None else make_plan(),
        before if before is not None else default_before,
        after if after is not None else default_after,
    )


def test_all_synthetic_observations_pass_but_install_stays_locked():
    result = evaluate()

    assert result["checks_passed"] is True
    assert result["failures"] == []
    assert result["apply_ready"] is False
    assert result["unresolved"]


@pytest.mark.parametrize(
    "state", ["printing", "paused", "error", "unknown", None]
)
def test_busy_or_unknown_printer_blocks_update(state):
    before, after = observations()
    before["print_state"] = state

    result = evaluate(before=before, after=after)

    assert not result["checks_passed"]
    assert "pre.print_state_idle" in result["failures"]


@pytest.mark.parametrize(
    "key", [
        "moonraker_reachable",
        "klipper_ready",
        "backup_integrity_verified",
        "preflight_verified",
        "free_space_verified",
    ]
)
def test_failed_preflight_blocks_update(key):
    before, after = observations()
    before[key] = False

    result = evaluate(before=before, after=after)

    assert not result["checks_passed"]


@pytest.mark.parametrize(
    "key", [
        "file_checksums_verified",
        "config_preserved",
        "active_mode_verified",
        "ownership_verified",
        "dependencies_verified",
        "klipper_process_restarted",
        "klipper_ready",
        "moonraker_reachable",
    ]
)
def test_failed_install_or_klipper_health_blocks_update(key):
    before, after = observations()
    after[key] = False

    assert not evaluate(
        before=before, after=after
    )["checks_passed"]


@pytest.mark.parametrize(
    "key", [
        "web_process_restarted",
        "web_port_owner_verified",
        "web_release_identity_verified",
        "websocket_verified",
        "authenticated_route_verified",
        "unauthenticated_access_rejected",
    ]
)
def test_failed_web_health_blocks_update(key):
    before, after = observations()
    after[key] = False

    assert not evaluate(
        before=before, after=after
    )["checks_passed"]


def test_http_200_without_owning_port_is_not_sufficient():
    before, after = observations()
    after["web_port_owner_verified"] = False

    result = evaluate(before=before, after=after)

    assert "post.web_port_owner" in result["failures"]
    assert not result["checks_passed"]


@pytest.mark.parametrize(
    "field", ["nginx_test_exit_code", "nginx_reload_exit_code"]
)
def test_nginx_failures_block_validation(field):
    before, after = observations()
    after[field] = 1

    result = evaluate(before=before, after=after)

    assert not result["checks_passed"]


def test_boolean_is_not_accepted_as_nginx_exit_code():
    before, after = observations()
    after["nginx_test_exit_code"] = False

    result = evaluate(before=before, after=after)

    assert "post.nginx_config_test" in result["failures"]


def test_unauthenticated_access_must_be_rejected():
    before, after = observations()
    after["unauthenticated_access_rejected"] = False

    result = evaluate(before=before, after=after)

    assert "post.unauthenticated_rejected" in result["failures"]


def test_root_system_checks_are_required():
    before, after = observations()
    after["udev_reload_verified"] = False
    after["prewarm_service_verified"] = False
    after["sudoers_syntax_verified"] = False

    result = evaluate(before=before, after=after)

    assert "post.udev_reload" in result["failures"]
    assert "post.prewarm_service" in result["failures"]
    assert "post.sudoers_syntax" in result["failures"]


def test_minimal_install_does_not_require_web():
    before, after = observations()
    plan = make_plan(
        install_web=False,
        is_root=False,
        nginx_layout="none",
        udev_available=False,
        sudoers_available=False,
    )

    for key in (
        "web_process_restarted",
        "web_port_owner_verified",
        "web_release_identity_verified",
        "websocket_verified",
    ):
        after.pop(key)

    result = evaluate(plan, before, after)

    assert result["checks_passed"]
    assert result["apply_ready"] is False


def test_fluidd_site_still_requires_extra_safety_work():
    result = evaluate(make_plan(nginx_layout="fluidd_site"))

    assert result["checks_passed"]
    assert result["apply_ready"] is False
    assert (
        "nginx_site_injection_requires_transactional_coverage"
        in result["unresolved"]
    )


def test_unverified_python_dependencies_prevent_release():
    result = evaluate()

    assert (
        "python_dependency_changes_not_transactional"
        in result["unresolved"]
    )
    assert not result["apply_ready"]


def test_unverified_directory_ownership_prevents_release():
    result = evaluate()

    assert (
        "recursive_directory_ownership_not_fully_restorable"
        in result["unresolved"]
    )


def test_invalid_plan_cannot_authorize_update():
    plan = make_plan()
    plan["apply_ready"] = True

    with pytest.raises(ValueError, match="unsafe"):
        evaluate(plan)


def test_missing_service_result_fails_closed():
    before, after = observations()
    after.pop("web_health_status")
    after.pop("nginx_test_exit_code")

    result = evaluate(before=before, after=after)

    assert not result["checks_passed"]
    assert result["apply_ready"] is False
