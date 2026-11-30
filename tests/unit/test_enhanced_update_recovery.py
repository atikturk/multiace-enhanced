"""Offline backup and rollback regression tests."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "multiace/tools/enhanced_update_recovery.py"

spec = importlib.util.spec_from_file_location(
    "enhanced_update_recovery", MODULE
)
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)

PATHS = [
    "klipper/extras/ace.py",
    "config/ace.cfg",
    "web/frontend/app.js",
]


def make_root(root):
    root.mkdir()
    files = [
        (PATHS[0], b"old-ace"),
        (PATHS[1], b"old-cfg"),
    ]
    for name, content in files:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    (root / PATHS[0]).chmod(0o640)


def test_backup_restore_round_trip(tmp_path):
    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    (root / PATHS[0]).write_bytes(b"new-ace")
    (root / PATHS[1]).write_bytes(b"new-cfg")

    new_file = root / PATHS[2]
    new_file.parent.mkdir(parents=True)
    new_file.write_bytes(b"new-ui")

    rec.restore_snapshot(root, backup, PATHS)

    assert (root / PATHS[0]).read_bytes() == b"old-ace"
    assert (root / PATHS[1]).read_bytes() == b"old-cfg"
    assert not new_file.exists()
    assert (root / PATHS[0]).stat().st_mode & 0o777 == 0o640


def test_corrupt_backup_is_rejected_before_restore(tmp_path):
    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    (root / PATHS[0]).write_bytes(b"new")
    (backup / "files" / PATHS[0]).write_bytes(b"tampered")

    with pytest.raises(ValueError, match="checksum"):
        rec.restore_snapshot(root, backup, PATHS)

    assert (root / PATHS[0]).read_bytes() == b"new"


@pytest.mark.parametrize("name", [
    "../tmp/hack",
    "/etc/passwd",
    "a//b",
    "a/./b",
    "a\\b",
])
def test_unsafe_paths_are_rejected(tmp_path, name):
    root = tmp_path / "root"
    make_root(root)

    with pytest.raises(ValueError):
        rec.create_snapshot(
            root, tmp_path / "backup", [name]
        )


def test_symlink_target_is_rejected(tmp_path):
    root = tmp_path / "root"
    make_root(root)

    (root / PATHS[0]).unlink()
    (root / PATHS[0]).symlink_to(root / PATHS[1])

    with pytest.raises(ValueError, match="unsafe"):
        rec.create_snapshot(
            root, tmp_path / "backup", PATHS
        )


def test_interrupted_restore_rolls_back(tmp_path, monkeypatch):
    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    (root / PATHS[0]).write_bytes(b"new-ace")
    (root / PATHS[1]).write_bytes(b"new-cfg")

    original_replace = rec.os.replace
    failures = [0]

    def fail_once(src, dst):
        if Path(dst).name == "ace.cfg" and failures[0] == 0:
            failures[0] += 1
            raise OSError("injected failure")
        return original_replace(src, dst)

    monkeypatch.setattr(rec.os, "replace", fail_once)

    with pytest.raises(OSError, match="injected"):
        rec.restore_snapshot(root, backup, PATHS)

    assert (root / PATHS[0]).read_bytes() == b"new-ace"
    assert (root / PATHS[1]).read_bytes() == b"new-cfg"


def test_snapshot_preserves_owner_and_group(tmp_path):
    import json

    root = tmp_path / "root"
    make_root(root)
    target = root / PATHS[0]
    before = target.stat()

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    manifest = json.loads(
        (backup / "manifest.json").read_text()
    )
    entry = next(
        item for item in manifest["files"]
        if item["path"] == PATHS[0]
    )

    assert entry["uid"] == before.st_uid
    assert entry["gid"] == before.st_gid
    assert entry["mode"] == 0o640

    target.write_bytes(b"new-content")
    target.chmod(0o600)

    rec.restore_snapshot(root, backup, PATHS)

    after = target.stat()
    assert target.read_bytes() == b"old-ace"
    assert after.st_uid == before.st_uid
    assert after.st_gid == before.st_gid
    assert after.st_mode & 0o777 == 0o640


def test_invalid_ownership_metadata_rejected(tmp_path):
    import json

    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    manifest_file = backup / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    manifest["files"][0]["uid"] = "invalid-user"
    manifest_file.write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match="ownership"):
        rec.restore_snapshot(root, backup, PATHS)


def test_owner_restore_failure_rolls_back(tmp_path, monkeypatch):
    import json

    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    target = root / PATHS[0]
    target.write_bytes(b"current-version")

    manifest_file = backup / "manifest.json"
    manifest = json.loads(manifest_file.read_text())

    for entry in manifest["files"]:
        if entry["path"] == PATHS[0]:
            entry["uid"] = target.stat().st_uid + 10000

    manifest_file.write_text(json.dumps(manifest))

    def deny_chown(*args, **kwargs):
        raise PermissionError("ownership change denied")

    monkeypatch.setattr(rec.os, "chown", deny_chown)

    with pytest.raises(
        PermissionError, match="ownership change denied"
    ):
        rec.restore_snapshot(root, backup, PATHS)

    assert target.read_bytes() == b"current-version"
    assert (root / PATHS[1]).read_bytes() == b"old-cfg"


def test_legacy_snapshot_without_owner_metadata(tmp_path):
    import json

    root = tmp_path / "root"
    make_root(root)

    backup = rec.create_snapshot(
        root, tmp_path / "backup", PATHS
    )

    manifest_file = backup / "manifest.json"
    manifest = json.loads(manifest_file.read_text())

    for entry in manifest["files"]:
        entry.pop("uid", None)
        entry.pop("gid", None)

    manifest_file.write_text(json.dumps(manifest))

    (root / PATHS[0]).write_bytes(b"changed")

    rec.restore_snapshot(root, backup, PATHS)

    assert (root / PATHS[0]).read_bytes() == b"old-ace"
