"""Declarative conditional install plan for Enhanced.

Planning only: no installation, filesystem mutation or service control.
"""
from pathlib import Path

import enhanced_update_inventory as inventory
import enhanced_update_verify as verify

SYSTEM_SOURCES = {
    "etc/init.d/S59multiace-prewarm":
        "deploy/S59multiace-prewarm",
    "etc/udev/rules.d/99-multiace-rs485.rules":
        "deploy/99-multiace-rs485.rules",
    "etc/init.d/S98multiace-web":
        "web/deploy/S98multiace-web",
    "etc/nginx/fluidd.d/multiace-web.conf":
        "web/deploy/multiace-web.nginx.conf",
    "etc/sudoers.d/multiace-debug":
        "web/deploy/multiace-debug.sudoers",
}

MODE_COPY_SOURCES = {
    "home/lava/klipper/klippy/extras/filament_feed.py":
        "klipper/extras/filament_feed_ace.py",
    "home/lava/klipper/klippy/extras/filament_switch_sensor.py":
        "klipper/extras/filament_switch_sensor_ace.py",
    "home/lava/klipper/klippy/kinematics/extruder.py":
        "klipper/kinematics/extruder_ace.py",
}

DYNAMIC_CONFIG = (
    "home/lava/printer_data/config/printer.cfg",
    "home/lava/printer_data/config/extended/ace.cfg",
    "home/lava/printer_data/config/extended/multiace/ace_vars.cfg",
)


def build_conditional_plan(
    package,
    *,
    install_web,
    is_root,
    nginx_layout="none",
    udev_available=False,
    sudoers_available=False,
    merger_target="none",
    updater_fallback=False,
):
    """Calculate a plan from explicitly supplied host capabilities.

    Host detection must be a separate, read-only, validated step.
    """
    if type(install_web) is not bool or type(is_root) is not bool:
        raise ValueError("install_web and is_root must be booleans")

    if nginx_layout not in ("none", "dropin", "fluidd_site"):
        raise ValueError("unsupported nginx layout")

    if merger_target not in (
        "none", "usr/local/bin", "home/lava/bin"
    ):
        raise ValueError("unsupported merger destination")

    for flag in (
        udev_available, sudoers_available, updater_fallback
    ):
        if type(flag) is not bool:
            raise ValueError("capability flags must be booleans")

    package = Path(package)
    allowed = set(inventory.build_inventory(package)["files"])
    release = verify.build_release_plan(package)

    direct = {
        name: entry.copy()
        for name, entry in release["targets"].items()
        if install_web
        or not name.startswith("home/lava/multiace_web/")
    }

    conditional = {}
    mode_copy = {}
    operations = []
    pending_checks = []

    def add(mapping, target, source):
        if target not in allowed:
            raise ValueError("target not in backup inventory: " + target)

        if target in direct or target in conditional or target in mode_copy:
            raise ValueError("duplicate destination: " + target)

        path = verify._source(package, source)
        mapping[target] = {
            "source": source,
            "sha256": verify._digest(path),
        }

    for target, source in MODE_COPY_SOURCES.items():
        add(mode_copy, target, source)

    if merger_target != "none":
        add(
            conditional,
            merger_target + "/multiace_merge_cfg.py",
            "tools/merge_ace_cfg.py",
        )

    if updater_fallback:
        add(
            conditional,
            "home/lava/multiace/tools/multiace_update.sh",
            "tools/multiace_update.sh",
        )

    if is_root:
        add(
            conditional,
            "etc/init.d/S59multiace-prewarm",
            SYSTEM_SOURCES["etc/init.d/S59multiace-prewarm"],
        )
        operations.append("prewarm_service_start")

        if udev_available:
            target = "etc/udev/rules.d/99-multiace-rs485.rules"
            add(conditional, target, SYSTEM_SOURCES[target])
            operations.append("udev_reload_and_trigger")

        if install_web:
            target = "etc/init.d/S98multiace-web"
            add(conditional, target, SYSTEM_SOURCES[target])
            operations.append("web_service_restart_or_reexec")

            if nginx_layout == "dropin":
                target = "etc/nginx/fluidd.d/multiace-web.conf"
                add(conditional, target, SYSTEM_SOURCES[target])
                operations.append("nginx_validate_and_reload")

            elif nginx_layout == "fluidd_site":
                pending_checks.append(
                    "nginx_site_injection_and_backup"
                )
                operations.append("nginx_validate_and_reload")

            if sudoers_available:
                target = "etc/sudoers.d/multiace-debug"
                add(conditional, target, SYSTEM_SOURCES[target])
                pending_checks.append(
                    "sudoers_validate_before_install"
                )

    if install_web and not is_root:
        operations.append("web_reexec_or_manual_restart")

    operations.extend((
        "merge_or_preserve_ace_cfg",
        "preserve_or_create_ace_vars",
        "printer_cfg_include_if_missing",
        "activate_ace_mode",
    ))

    pending_checks.extend((
        "config_merge_semantics",
        "printer_cfg_change_verification",
        "legacy_file_cleanup",
        "temporary_config_backups",
        "directory_ownership_and_permissions",
        "service_health_after_restart",
        "power_loss_and_recovery_integration",
    ))

    # The original updater restarts Klipper after installation.
    # No restart is executed or approved by this plan.
    operations.append("klipper_restart_after_update")

    all_destinations = set(direct) | set(conditional) | set(mode_copy)
    dynamic = set(DYNAMIC_CONFIG)

    if not all_destinations.issubset(allowed):
        raise ValueError("installation targets exceed inventory")

    return {
        "schema": 1,
        "inventory_count": len(allowed),
        "install_web": install_web,
        "is_root": is_root,
        "nginx_layout": nginx_layout,
        "direct": dict(sorted(direct.items())),
        "conditional": dict(sorted(conditional.items())),
        "mode_copy": dict(sorted(mode_copy.items())),
        "dynamic_config": sorted(dynamic),
        "operations_not_executed": operations,
        "pending_safety_checks": pending_checks,
        "apply_ready": False,
    }
