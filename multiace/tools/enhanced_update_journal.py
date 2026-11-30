"""Persistent recovery journal for Enhanced updates.

Not wired to the updater. All paths are supplied explicitly.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

import enhanced_update_recovery as recovery

SCHEMA = 1
ACTIVE = "active"


def _fsync_dir(directory):
    fd = os.open(str(directory), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def _write_state(folder, data):
    fd, temporary = tempfile.mkstemp(
        prefix=".state-", dir=str(folder)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(temporary, folder / "state.json")
        _fsync_dir(folder)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _storage(directory):
    directory = Path(directory).absolute()
    if directory.is_symlink():
        raise ValueError("symlink journal directory")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _load(directory):
    storage = _storage(directory)
    active = storage / ACTIVE

    if active.is_symlink() or not active.is_dir():
        raise ValueError("missing or unsafe active journal")

    state_file = active / "state.json"
    snapshot = active / "snapshot"

    if state_file.is_symlink() or snapshot.is_symlink():
        raise ValueError("unsafe journal component")

    data = json.loads(state_file.read_text(encoding="utf-8"))

    if data.get("schema") != SCHEMA:
        raise ValueError("invalid journal schema")

    if data.get("phase") not in (
        "armed", "restored", "committed"
    ):
        raise ValueError("invalid journal phase")

    paths = recovery._paths(data.get("paths"))

    if data.get("manifest_sha256") != _digest(
        snapshot / "manifest.json"
    ):
        raise ValueError("journal manifest checksum mismatch")

    recovery._verified(snapshot, paths)

    return active, snapshot, data, paths


def begin_transaction(root, storage, paths):
    """Create and durably arm a pre-update snapshot."""
    root = recovery._root(root)
    paths = recovery._paths(paths)
    storage = _storage(storage)

    active = storage / ACTIVE
    if active.exists() or active.is_symlink():
        raise FileExistsError("unfinished update journal exists")

    staging = storage / (".enhanced-txn-" + uuid.uuid4().hex)
    staging.mkdir()

    try:
        snapshot = recovery.create_snapshot(
            root, staging / "snapshot", paths
        )
        recovery._verified(snapshot, paths)

        data = {
            "schema": SCHEMA,
            "phase": "armed",
            "paths": paths,
            "manifest_sha256": _digest(
                snapshot / "manifest.json"
            ),
        }

        _write_state(staging, data)

        # Flush backup payloads and directory metadata before arming.
        for path in sorted(
            staging.rglob("*"),
            key=lambda p: len(p.parts),
            reverse=True,
        ):
            if path.is_symlink():
                raise ValueError("unsafe journal symlink")
            if path.is_file():
                with path.open("rb") as stream:
                    os.fsync(stream.fileno())
            elif path.is_dir():
                _fsync_dir(path)

        _fsync_dir(staging)
        os.rename(staging, active)
        _fsync_dir(storage)
        return active

    finally:
        if staging.exists():
            shutil.rmtree(staging)


def recover_interrupted(root, storage):
    """Restore the armed snapshot after interrupted installation.

    Safe to retry after another interruption.
    """
    active, snapshot, data, paths = _load(storage)

    if data["phase"] == "committed":
        return "committed"

    if data["phase"] == "restored":
        return "restored"

    recovery.restore_snapshot(root, snapshot, paths)

    data["phase"] = "restored"
    _write_state(active, data)
    return "restored"


def commit_transaction(storage, *, verified=False):
    """Commit only after external installation checks have passed."""
    active, snapshot, data, paths = _load(storage)

    if not verified:
        raise ValueError("installation is not verified")

    if data["phase"] != "armed":
        raise ValueError("journal is not armed")

    data["phase"] = "committed"
    _write_state(active, data)
    return "committed"


def cleanup_completed(storage):
    """Explicitly remove a completed or restored journal."""
    active, snapshot, data, paths = _load(storage)

    if data["phase"] not in ("restored", "committed"):
        raise ValueError("cannot delete an armed recovery journal")

    shutil.rmtree(active)
    _fsync_dir(Path(storage).absolute())
    return True
