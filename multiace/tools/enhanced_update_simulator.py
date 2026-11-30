"""Isolated direct-copy update simulation.

Does NOT execute install_multiace.sh or access a printer.
Never use this module as the production update installer.
"""
import os
from pathlib import Path
import shutil
import stat
import tempfile

import enhanced_update_inventory as inventory
import enhanced_update_journal as journal
import enhanced_update_recovery as recovery
import enhanced_update_verify as verify

MARKER = ".enhanced-update-sandbox"
TOKEN = "ENHANCED_UPDATE_SANDBOX_V1"


def _sandbox(root):
    root = recovery._root(root)

    if root == Path("/") or root == Path("/home/lava"):
        raise ValueError("real installation root is forbidden")

    marker = recovery._target(root, MARKER)

    if not marker.is_file() or marker.read_text() != TOKEN:
        raise ValueError("sandbox marker missing or invalid")

    return root


def _fsync_dir(directory):
    fd = os.open(str(directory), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _copy_verified(source, target, digest):
    if verify._digest(source) != digest:
        raise ValueError("package source checksum mismatch")

    target.parent.mkdir(parents=True, exist_ok=True)

    fd, temporary = tempfile.mkstemp(
        prefix=".enhanced-sim-copy-",
        dir=str(target.parent)
    )

    try:
        with os.fdopen(fd, "wb") as out, source.open("rb") as inp:
            shutil.copyfileobj(inp, out)
            out.flush()
            os.fsync(out.fileno())

        if verify._digest(temporary) != digest:
            raise ValueError("staged file checksum mismatch")

        os.chmod(
            temporary,
            stat.S_IMODE(source.stat().st_mode)
        )
        os.replace(temporary, target)
        _fsync_dir(target.parent)

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run_simulation(
    root, package, storage, *,
    install_web=False,
    fail_after=None,
):
    """Simulate only the installer targets with direct-copy hashes.

    Config merges, conditional system changes and service management
    are intentionally excluded and remain unverified.
    """
    root = _sandbox(root)
    package = Path(package).resolve()

    complete = inventory.build_inventory(package)["files"]
    plan = verify.build_release_plan(package)

    selected = {
        name: entry
        for name, entry in plan["targets"].items()
        if install_web
        or not name.startswith("home/lava/multiace_web/")
    }

    if fail_after is not None:
        if (
            type(fail_after) is not int
            or not 0 <= fail_after <= len(selected)
        ):
            raise ValueError("invalid failure injection point")

    journal.begin_transaction(root, storage, complete)

    try:
        preflight = verify.verify_preflight(
            root, package, storage
        )

        for number, (name, entry) in enumerate(
            sorted(selected.items())
        ):
            if fail_after == number:
                raise RuntimeError(
                    "injected installation failure"
                )

            source = verify._source(
                package, entry["source"]
            )
            target = recovery._target(root, name)

            _copy_verified(
                source, target, entry["sha256"]
            )

        if fail_after == len(selected):
            raise RuntimeError(
                "injected installation failure"
            )

        selected_plan = {
            "schema": plan["schema"],
            "targets": selected,
        }

        postflight = verify.verify_postflight(
            root, selected_plan
        )

        if not postflight["ok"]:
            raise ValueError(
                "postflight verification failed: "
                + "; ".join(postflight["errors"])
            )

        journal.commit_transaction(
            storage, verified=postflight["ok"]
        )

        return {
            "ok": True,
            "phase": "committed",
            "backup_files": preflight["backup_files"],
            "verified_files": postflight["checked"],
            "web_installed": bool(install_web),
        }

    except Exception:
        # Leave the recovered journal for inspection.
        # If recovery also fails, its exception remains visible.
        journal.recover_interrupted(root, storage)
        raise
