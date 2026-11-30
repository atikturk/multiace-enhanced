"""Conditional installation simulation in an isolated fake printer root.

Never executes install scripts, restarts services, or contacts hardware.
"""
from pathlib import Path

import enhanced_update_conditions as conditions
import enhanced_update_config_simulator as config_sim
import enhanced_update_inventory as inventory
import enhanced_update_install_audit as install_audit
import enhanced_update_journal as journal
import enhanced_update_recovery as recovery
import enhanced_update_simulator as simulator
import enhanced_update_verify as verify


def build_copy_targets(plan):
    """Combine checked direct, conditional and active-mode copies."""
    targets = {}

    for group in ("direct", "conditional", "mode_copy"):
        for name, item in plan[group].items():
            if name in targets:
                raise ValueError("duplicate destination: " + name)
            targets[name] = dict(item)

    return dict(sorted(targets.items()))


def run_conditional_simulation(
    root,
    package,
    storage,
    *,
    install_web=False,
    is_root=False,
    nginx_layout="none",
    udev_available=False,
    sudoers_available=False,
    merger_target="none",
    updater_fallback=False,
    fail_before=None,
    include_configuration=False,
    keep_config=False,
    fail_after_configuration=False,
    synthetic_postflight_gate=None,
):
    """Simulate file copies and config changes in one transaction.

    Deliberately excludes config merging and service operations.
    """
    root = simulator._sandbox(root)
    package = Path(package).resolve()

    # Installer identity must match the reviewed baseline BEFORE
    # building a transaction or touching any simulated target.
    audit = install_audit.audit_installer(package)

    if (
        audit.get("read_only") is not True
        or audit.get("source_changed") is not False
        or audit.get("missing_markers") != []
        or audit.get("apply_ready") is not False
    ):
        raise ValueError(
            "installer audit mismatch: reviewed baseline required"
        )

    plan = conditions.build_conditional_plan(
        package,
        install_web=install_web,
        is_root=is_root,
        nginx_layout=nginx_layout,
        udev_available=udev_available,
        sudoers_available=sudoers_available,
        merger_target=merger_target,
        updater_fallback=updater_fallback,
    )

    if plan["apply_ready"]:
        raise ValueError(
            "conditional simulator must not authorize real installation"
        )

    targets = build_copy_targets(plan)
    full_inventory = inventory.build_inventory(package)["files"]

    for flag in (
        include_configuration,
        keep_config,
        fail_after_configuration,
    ):
        if type(flag) is not bool:
            raise ValueError("configuration flags must be booleans")

    if fail_after_configuration and not include_configuration:
        raise ValueError(
            "failure injection requires configuration simulation"
        )

    if (
        synthetic_postflight_gate is not None
        and not callable(synthetic_postflight_gate)
    ):
        raise TypeError("synthetic postflight gate must be callable")

    # Determine whether configuration is safe to merge BEFORE
    # creating a journal or changing any installation target.
    config_changes = (
        config_sim.prepare_config_plan(
            root, package, keep_config=keep_config
        )
        if include_configuration else {}
    )

    if not set(config_changes).issubset(set(full_inventory)):
        raise ValueError(
            "configuration changes exceed backup inventory"
        )

    if fail_before is not None and fail_before not in targets:
        raise ValueError("unknown failure injection target")

    if not set(targets).issubset(set(full_inventory)):
        raise ValueError("copy targets exceed backup inventory")

    # The complete snapshot includes files which may be changed by
    # real installation but which this simulation deliberately leaves
    # untouched (config, ownership changes, service integration).
    journal.begin_transaction(root, storage, full_inventory)

    try:
        preflight = verify.verify_preflight(
            root, package, storage
        )

        for name, entry in targets.items():
            if name == fail_before:
                raise RuntimeError(
                    "injected conditional installation failure"
                )

            src = verify._source(
                package, entry["source"]
            )
            dst = recovery._target(root, name)

            simulator._copy_verified(
                src, dst, entry["sha256"]
            )

        # All changes use the same pre-install journal.
        for name, content in sorted(config_changes.items()):
            config_sim._atomic_write(root, name, content)

        # Verify configuration bytes independently of package hashes:
        # merged user configuration is not supposed to equal defaults.
        for name, content in config_changes.items():
            target = recovery._target(root, name)
            if not target.is_file() or target.read_bytes() != content:
                raise ValueError(
                    "configuration verification failed: " + name
                )

        if fail_after_configuration:
            raise RuntimeError(
                "injected integrated configuration failure"
            )

        result = verify.verify_postflight(
            root,
            {
                "schema": 1,
                "targets": targets,
            },
        )

        if not result["ok"]:
            raise RuntimeError(
                "conditional postflight failed: "
                + "; ".join(result["errors"])
            )

        # Synthetic gate only: no actual service operations occur.
        # A veto or exception triggers the journal rollback below.
        if synthetic_postflight_gate is not None:
            accepted = synthetic_postflight_gate(
                dict(plan), dict(result)
            )
            if accepted is not True:
                raise RuntimeError(
                    "synthetic postflight gate denied commit"
                )

        journal.commit_transaction(
            storage, verified=True
        )

        return {
            "ok": True,
            "phase": "committed",
            "backup_files": preflight["backup_files"],
            "verified_files": result["checked"],
            "configuration_simulated": include_configuration,
            "changed_config_files": sorted(config_changes),
            "install_web": install_web,
            "is_root": is_root,
            "pending_safety_checks": plan["pending_safety_checks"],
            "operations_not_executed": plan["operations_not_executed"],
        }

    except Exception:
        # The journal is deliberately retained after rollback.
        journal.recover_interrupted(root, storage)
        raise
