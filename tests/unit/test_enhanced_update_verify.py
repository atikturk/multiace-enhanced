"""Isolated preflight and post-install verification regression tests."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"
TOOLS = PACKAGE / "tools"

sys.path.insert(0, str(TOOLS))

import enhanced_update_inventory as inventory
import enhanced_update_journal as journal
import enhanced_update_verify as verify


def setup_root(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()

    ace = root / "home/lava/klipper/klippy/extras/ace.py"
    ace.parent.mkdir(parents=True)
    ace.write_bytes(b"original-ace")

    protected = root / "home/lava/printer_data/spoolman/spoolman.db"
    protected.parent.mkdir(parents=True)
    protected.write_bytes(b"user-spool-data")

    return root, protected


def test_release_plan_covers_direct_installs():
    plan = verify.build_release_plan(PACKAGE)
    targets = plan["targets"]

    assert plan["inventory_count"] == 87
    assert len(targets) >= 60

    assert (
        "home/lava/multiace_web/i18n/tr.json"
        in targets
    )
    assert (
        "home/lava/klipper/klippy/extras/ace.py"
        in targets
    )
    assert (
        "home/lava/multiace_web/frontend/app.js"
        in targets
    )

    assert not any(
        "/spoolman/" in name
        for name in targets
    )


def test_preflight_accepts_matching_armed_backup(tmp_path):
    root, protected = setup_root(tmp_path)
    storage = tmp_path / "journal"

    paths = inventory.build_inventory(PACKAGE)["files"]
    journal.begin_transaction(root, storage, paths)

    report = verify.verify_preflight(root, PACKAGE, storage)

    assert report["ok"] is True
    assert report["journal"] == "armed"
    assert report["backup_files"] == 87
    assert protected.read_bytes() == b"user-spool-data"


def test_preflight_rejects_file_changed_after_backup(tmp_path):
    root, _ = setup_root(tmp_path)
    storage = tmp_path / "journal"

    paths = inventory.build_inventory(PACKAGE)["files"]
    journal.begin_transaction(root, storage, paths)

    ace = root / "home/lava/klipper/klippy/extras/ace.py"
    ace.write_bytes(b"modified-after-backup")

    with pytest.raises(ValueError, match="changed after backup"):
        verify.verify_preflight(root, PACKAGE, storage)


def test_preflight_rejects_incomplete_inventory(tmp_path):
    root, _ = setup_root(tmp_path)
    storage = tmp_path / "journal"

    journal.begin_transaction(
        root, storage,
        ["home/lava/klipper/klippy/extras/ace.py"]
    )

    with pytest.raises(ValueError, match="inventory"):
        verify.verify_preflight(root, PACKAGE, storage)


def test_postflight_detects_corruption_and_missing_files(tmp_path):
    root, protected = setup_root(tmp_path)
    plan = verify.build_release_plan(PACKAGE)

    for target, entry in plan["targets"].items():
        destination = root / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(
            (PACKAGE / entry["source"]).read_bytes()
        )

    report = verify.verify_postflight(root, plan)
    assert report["ok"] is True
    assert report["checked"] == len(plan["targets"])

    ace = root / "home/lava/klipper/klippy/extras/ace.py"
    ace.write_bytes(b"corrupted")

    tr = root / "home/lava/multiace_web/i18n/tr.json"
    tr.unlink()

    report = verify.verify_postflight(root, plan)

    assert report["ok"] is False
    assert any("checksum mismatch" in e for e in report["errors"])
    assert any("missing" in e for e in report["errors"])
    assert protected.read_bytes() == b"user-spool-data"


def test_postflight_rejects_symlink_target(tmp_path):
    root, protected = setup_root(tmp_path)
    plan = verify.build_release_plan(PACKAGE)

    ace = root / "home/lava/klipper/klippy/extras/ace.py"
    ace.unlink()
    ace.symlink_to(protected)

    report = verify.verify_postflight(root, plan)

    assert not report["ok"]
    assert any(
        "unsafe" in error for error in report["errors"]
    )
    assert protected.read_bytes() == b"user-spool-data"
