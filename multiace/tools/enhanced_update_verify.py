"""Offline preflight and post-install verification for Enhanced updates.

No installation, printer access, service restart or network requests.
"""
import hashlib
import json
from pathlib import Path

import enhanced_update_inventory as inventory
import enhanced_update_journal as journal
import enhanced_update_recovery as recovery

SCHEMA = 1

WEB_HELPERS = {
    "swap_cost.py",
    "job_history.py",
    "post_process_virtual_toolheads.py",
}


def _digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def _source(package, relative):
    package = Path(package).resolve()
    parts = Path(relative).parts
    path = package

    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("symlink package source: " + relative)

    if not path.is_file():
        raise ValueError("missing package source: " + relative)

    if not path.resolve().is_relative_to(package):
        raise ValueError("source outside package: " + relative)

    return path


def build_release_plan(package):
    """Create SHA-256 expectations for direct-copy installation files."""
    package = Path(package)
    result = inventory.build_inventory(package)
    groups = result["groups"]

    mapping = {}

    def add(target, source):
        if target in mapping:
            raise ValueError("duplicate release target: " + target)
        if target not in result["files"]:
            raise ValueError("target outside inventory: " + target)

        mapping[target] = {
            "source": source,
            "sha256": _digest(_source(package, source)),
        }

    for target in groups["installed_klipper"]:
        relative = target.split("/klippy/", 1)[1]
        add(target, "klipper/" + relative)

    prefix = "home/lava/multiace_web/backend/"
    for target in groups["web_backend"]:
        relative = target.removeprefix(prefix)
        if relative in WEB_HELPERS:
            add(target, "tools/" + relative)
        else:
            add(target, "web/backend/" + relative)

    prefix = "home/lava/multiace_web/frontend/"
    for target in groups["web_frontend"]:
        add(target, "web/frontend/" + target.removeprefix(prefix))

    for group in ("config_i18n", "web_i18n"):
        for target in groups[group]:
            relative = target.rsplit("/i18n/", 1)[1]
            add(target, "i18n/" + relative)

    add(
        "home/lava/printer_data/config/extended/multiace/"
        "ace_mode_switch.sh",
        "config/extended/multiace/ace_mode_switch.sh",
    )
    add(
        "home/lava/printer_data/config/extended/multiace/"
        "uninstall_multiace.sh",
        "uninstall_multiace.sh",
    )
    add(
        "home/lava/multiace_update.sh",
        "tools/multiace_update.sh",
    )

    return {
        "schema": SCHEMA,
        "inventory_count": len(result["files"]),
        "targets": dict(sorted(mapping.items())),
    }


def verify_preflight(root, package, storage):
    """Verify that an armed backup matches the current target files."""
    root = recovery._root(root)
    full_inventory = inventory.build_inventory(package)["files"]
    plan = build_release_plan(package)

    active, snapshot, state, paths = journal._load(storage)

    if state["phase"] != "armed":
        raise ValueError("backup journal is not armed")

    if paths != full_inventory:
        raise ValueError("backup inventory does not match installer")

    manifest = json.loads(
        (snapshot / "manifest.json").read_text(encoding="utf-8")
    )

    for entry in manifest["files"]:
        name = entry["path"]
        target = recovery._target(root, name)

        if target.exists() != entry["present"]:
            raise ValueError("file changed after backup: " + name)

        if not entry["present"]:
            continue

        actual = target.stat()

        if _digest(target) != entry["sha256"]:
            raise ValueError("content changed after backup: " + name)

        if (actual.st_mode & 0o777) != entry["mode"]:
            raise ValueError("permissions changed after backup: " + name)

        if "uid" in entry and (
            actual.st_uid != entry["uid"]
            or actual.st_gid != entry["gid"]
        ):
            raise ValueError("ownership changed after backup: " + name)

    return {
        "ok": True,
        "journal": "armed",
        "backup_files": len(paths),
        "release_targets": len(plan["targets"]),
    }


def verify_postflight(root, plan):
    """Read-only comparison of installed files with release hashes."""
    if plan.get("schema") != SCHEMA:
        raise ValueError("invalid release plan")

    root = recovery._root(root)
    targets = plan.get("targets")

    if not isinstance(targets, dict) or not targets:
        raise ValueError("empty release plan")

    errors = []

    for name, expected in sorted(targets.items()):
        recovery._paths([name])

        try:
            target = recovery._target(root, name)
            if not target.is_file():
                errors.append(name + ": missing")
            elif _digest(target) != expected["sha256"]:
                errors.append(name + ": checksum mismatch")
        except (OSError, ValueError) as exc:
            errors.append(name + ": " + str(exc))

    return {
        "ok": not errors,
        "checked": len(targets),
        "errors": errors,
    }
