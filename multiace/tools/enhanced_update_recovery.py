"""Enhanced update snapshots for an explicit file inventory.

Library only: not connected to the updater or physical printer.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import uuid

SCHEMA = 1


def _paths(paths):
    result = []
    for name in paths:
        if (not isinstance(name, str) or not name
                or "\\" in name
                or any(p in ("", ".", "..") for p in name.split("/"))):
            raise ValueError("unsafe relative path: %r" % (name,))
        if name in result:
            raise ValueError("duplicate path: " + name)
        result.append(name)
    if not result:
        raise ValueError("empty file inventory")
    return result


def _root(root):
    path = Path(root).absolute()
    if path.is_symlink() or not path.is_dir():
        raise ValueError("invalid target root")
    return path


def _target(root, name):
    path = root
    parts = name.split("/")
    for part in parts[:-1]:
        path = path / part
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError("unsafe parent directory: " + name)
    path = path / parts[-1]
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("unsafe file target: " + name)
    return path


def _sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def create_snapshot(root, destination, paths):
    """Create a verified snapshot without overwriting an existing one."""
    root = _root(root)
    paths = _paths(paths)
    destination = Path(destination).absolute()

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))

    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(
        prefix=".enhanced-snapshot-",
        dir=str(destination.parent)
    ))

    try:
        entries = []
        for name in paths:
            src = _target(root, name)
            item = {"path": name, "present": src.exists()}

            if src.exists():
                src_stat = src.stat()
                mode = stat.S_IMODE(src_stat.st_mode)
                payload = staging / "files" / name
                payload.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, payload)

                item.update(
                    mode=mode,
                    uid=src_stat.st_uid,
                    gid=src_stat.st_gid,
                    sha256=_sha(payload),
                )
                if _sha(src) != item["sha256"]:
                    raise ValueError(
                        "source changed during backup: " + name
                    )

            entries.append(item)

        (staging / "manifest.json").write_text(
            json.dumps(
                {"schema": SCHEMA, "files": entries},
                indent=2
            ),
            encoding="utf-8"
        )

        staging.rename(destination)
        return destination

    finally:
        if staging.exists():
            shutil.rmtree(staging)


def _verified(snapshot, expected):
    snapshot = Path(snapshot).absolute()

    if snapshot.is_symlink() or not snapshot.is_dir():
        raise ValueError("unsafe snapshot directory")

    raw = json.loads(
        (snapshot / "manifest.json").read_text(encoding="utf-8")
    )

    if (raw.get("schema") != SCHEMA
            or not isinstance(raw.get("files"), list)):
        raise ValueError("invalid snapshot manifest")

    items = raw["files"]

    if (len(items) != len(expected)
            or set(i.get("path") for i in items) != set(expected)):
        raise ValueError(
            "snapshot inventory does not match approved paths"
        )

    for item in items:
        name = item["path"]

        if type(item.get("present")) is not bool:
            raise ValueError("invalid entry state: " + name)

        if item["present"]:
            payload = _target(snapshot / "files", name)

            if (not payload.is_file()
                    or _sha(payload) != item.get("sha256")):
                raise ValueError(
                    "snapshot checksum mismatch: " + name
                )

            mode = item.get("mode")
            if type(mode) is not int or not 0 <= mode <= 0o777:
                raise ValueError("invalid file mode: " + name)

            # Legacy snapshots remain readable, but new snapshots
            # always include both ownership fields.
            has_uid = "uid" in item
            has_gid = "gid" in item
            if has_uid != has_gid:
                raise ValueError("incomplete ownership: " + name)

            if has_uid:
                for field in ("uid", "gid"):
                    value = item[field]
                    if (type(value) is not int
                            or not 0 <= value < 2**32):
                        raise ValueError(
                            "invalid ownership: " + name
                        )

    return items


def _apply(root, snapshot, entries):
    for item in entries:
        name = item["path"]
        dst = _target(root, name)

        if not item["present"]:
            if dst.exists():
                dst.unlink()
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)

        fd, tmp = tempfile.mkstemp(
            prefix=".enhanced-restore-",
            dir=str(dst.parent)
        )

        try:
            with os.fdopen(fd, "wb") as out, (
                snapshot / "files" / name
            ).open("rb") as src:
                shutil.copyfileobj(src, out)
                out.flush()
                os.fsync(out.fileno())

            # Restore ownership BEFORE chmod: chown can clear
            # special permission bits on some filesystems.
            if "uid" in item:
                current = os.stat(tmp)
                if (current.st_uid, current.st_gid) != (
                    item["uid"], item["gid"]
                ):
                    os.chown(
                        tmp, item["uid"], item["gid"]
                    )

            os.chmod(tmp, item["mode"])
            os.replace(tmp, dst)

        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def restore_snapshot(root, snapshot, paths):
    """Verify first, and restore the pre-operation state on failure."""
    root = _root(root)
    paths = _paths(paths)
    snapshot = Path(snapshot).absolute()

    entries = _verified(snapshot, paths)

    for name in paths:
        _target(root, name)

    journal = snapshot.parent / (
        ".enhanced-pre-restore-" + uuid.uuid4().hex
    )

    create_snapshot(root, journal, paths)

    try:
        _apply(root, snapshot, entries)

    except Exception:
        try:
            _apply(
                root,
                journal,
                _verified(journal, paths)
            )
        except Exception as rollback_error:
            raise RuntimeError(
                "restore rollback failed; recovery journal: %s"
                % journal
            ) from rollback_error

        shutil.rmtree(journal)
        raise

    else:
        shutil.rmtree(journal)
