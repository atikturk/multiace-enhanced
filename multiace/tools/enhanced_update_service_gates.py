"""Fail-closed service verification contract for Enhanced updates.

This module evaluates supplied observations. It never probes or
controls actual services and must not authorize production updates.
"""

UNRESOLVED = (
    "python_dependency_changes_not_transactional",
    "recursive_directory_ownership_not_fully_restorable",
    "service_restart_and_rollback_not_integrated",
    "release_origin_and_package_trust_not_verified",
    "installer_side_effect_inventory_incomplete",
)


def _true(data, key):
    return data.get(key) is True


def _zero(data, key):
    value = data.get(key)
    return type(value) is int and value == 0


def evaluate_service_gates(plan, before, after):
    """Evaluate a simulated set of pre/post-install observations.

    checks_passed means observations satisfy the declared contract.
    apply_ready intentionally remains False regardless of observations.
    """
    if not all(isinstance(x, dict) for x in (plan, before, after)):
        raise ValueError("plan and observations must be dictionaries")

    if plan.get("apply_ready") is not False:
        raise ValueError("unsafe or unexpected installation plan")

    if type(plan.get("install_web")) is not bool:
        raise ValueError("invalid install_web plan flag")

    if type(plan.get("is_root")) is not bool:
        raise ValueError("invalid is_root plan flag")

    pending = plan.get("pending_safety_checks")
    if not isinstance(pending, list) or not all(
        isinstance(x, str) and x for x in pending
    ):
        raise ValueError("missing pending safety inventory")

    checks = {
        "pre.print_state_idle": (
            before.get("print_state")
            in ("standby", "complete", "cancelled")
        ),
        "pre.moonraker_reachable": _true(
            before, "moonraker_reachable"
        ),
        "pre.klipper_ready": _true(
            before, "klipper_ready"
        ),
        "pre.backup_integrity": _true(
            before, "backup_integrity_verified"
        ),
        "pre.preflight_integrity": _true(
            before, "preflight_verified"
        ),
        "pre.free_space": _true(
            before, "free_space_verified"
        ),
        "post.file_checksums": _true(
            after, "file_checksums_verified"
        ),
        "post.config_preserved": _true(
            after, "config_preserved"
        ),
        "post.active_mode_verified": _true(
            after, "active_mode_verified"
        ),
        "post.owner_and_permissions": _true(
            after, "ownership_verified"
        ),
        "post.dependencies": _true(
            after, "dependencies_verified"
        ),
        "post.klipper_process_restarted": _true(
            after, "klipper_process_restarted"
        ),
        "post.klipper_ready": _true(
            after, "klipper_ready"
        ),
        "post.moonraker_reachable": _true(
            after, "moonraker_reachable"
        ),
    }

    operations = plan.get("operations_not_executed")
    if not isinstance(operations, list):
        raise ValueError("invalid operation inventory")

    if plan["install_web"]:
        checks.update({
            "post.web_process_restarted": _true(
                after, "web_process_restarted"
            ),
            "post.web_port_owner": _true(
                after, "web_port_owner_verified"
            ),
            "post.web_health_http": (
                type(after.get("web_health_status")) is int
                and after["web_health_status"] == 200
            ),
            "post.web_release_identity": _true(
                after, "web_release_identity_verified"
            ),
            "post.websocket": _true(
                after, "websocket_verified"
            ),
            "post.authenticated_route": _true(
                after, "authenticated_route_verified"
            ),
            "post.unauthenticated_rejected": _true(
                after, "unauthenticated_access_rejected"
            ),
        })

    nginx_required = (
        plan["install_web"]
        and plan["is_root"]
        and plan.get("nginx_layout") in ("dropin", "fluidd_site")
    )

    if nginx_required:
        checks.update({
            "post.nginx_config_test": _zero(
                after, "nginx_test_exit_code"
            ),
            "post.nginx_reload": _zero(
                after, "nginx_reload_exit_code"
            ),
        })

    if "udev_reload_and_trigger" in operations:
        checks["post.udev_reload"] = _true(
            after, "udev_reload_verified"
        )

    if "prewarm_service_start" in operations:
        checks["post.prewarm_service"] = _true(
            after, "prewarm_service_verified"
        )

    if "etc/sudoers.d/multiace-debug" in plan.get(
        "conditional", {}
    ):
        checks["post.sudoers_syntax"] = _true(
            after, "sudoers_syntax_verified"
        )

    failures = sorted(
        name for name, passed in checks.items()
        if not passed
    )

    unresolved = sorted(set(UNRESOLVED) | set(pending))

    if plan.get("nginx_layout") == "fluidd_site":
        unresolved.append(
            "nginx_site_injection_requires_transactional_coverage"
        )
        unresolved = sorted(set(unresolved))

    return {
        "schema": 1,
        "checks_passed": not failures,
        "checks": checks,
        "failures": failures,
        "unresolved": unresolved,
        "apply_ready": False,
    }
