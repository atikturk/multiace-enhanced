"""End-to-end isolated direct-copy update simulations."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_simulator as simulator
import enhanced_update_journal as journal
import enhanced_update_verify as verify


def fake_printer(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()

    (root / simulator.MARKER).write_text(
        simulator.TOKEN
    )

    ace = (
        root / "home/lava/klipper/klippy/extras/ace.py"
    )
    ace.parent.mkdir(parents=True)
    ace.write_bytes(b"original-enhanced-ace")

    cfg = (
        root / "home/lava/printer_data/"
        "config/extended/ace.cfg"
    )
    cfg.parent.mkdir(parents=True)
    cfg.write_bytes(b"personal-config")

    spoolman = (
        root / "home/lava/printer_data/"
        "spoolman/spoolman.db"
    )
    spoolman.parent.mkdir(parents=True)
    spoolman.write_bytes(b"valuable-user-data")

    return root, ace, cfg, spoolman


def test_successful_simulated_update_with_web(tmp_path):
    root, ace, cfg, spoolman = fake_printer(tmp_path)
    storage = tmp_path / "journal"

    result = simulator.run_simulation(
        root, PACKAGE, storage, install_web=True
    )

    assert result["ok"] is True
    assert result["phase"] == "committed"
    assert result["backup_files"] == 87
    assert result["verified_files"] >= 60

    plan = verify.build_release_plan(PACKAGE)
    assert verify.verify_postflight(
        root, plan
    )["ok"] is True

    assert cfg.read_bytes() == b"personal-config"
    assert spoolman.read_bytes() == b"valuable-user-data"

    assert (
        root / "home/lava/multiace_web/i18n/tr.json"
    ).read_bytes() == (
        PACKAGE / "i18n/tr.json"
    ).read_bytes()

    assert journal.recover_interrupted(
        root, storage
    ) == "committed"


def test_without_web_leaves_web_untouched(tmp_path):
    root, ace, cfg, spoolman = fake_printer(tmp_path)

    result = simulator.run_simulation(
        root, PACKAGE, tmp_path / "journal",
        install_web=False
    )

    assert result["ok"] is True
    assert result["web_installed"] is False
    assert not (
        root / "home/lava/multiace_web/frontend/app.js"
    ).exists()
    assert cfg.read_bytes() == b"personal-config"
    assert spoolman.read_bytes() == b"valuable-user-data"


@pytest.mark.parametrize("fail_after", [1, 20, 60])
def test_failure_restores_old_files(tmp_path, fail_after):
    root, ace, cfg, spoolman = fake_printer(tmp_path)
    storage = tmp_path / "journal"

    with pytest.raises(
        RuntimeError, match="injected installation failure"
    ):
        simulator.run_simulation(
            root, PACKAGE, storage,
            install_web=True,
            fail_after=fail_after
        )

    assert ace.read_bytes() == b"original-enhanced-ace"
    assert cfg.read_bytes() == b"personal-config"
    assert spoolman.read_bytes() == b"valuable-user-data"

    active, snapshot, state, paths = journal._load(
        storage
    )
    assert state["phase"] == "restored"
    assert len(paths) == 87

    assert journal.cleanup_completed(storage)


def test_failure_after_all_copies_rolls_back(tmp_path):
    root, ace, cfg, spoolman = fake_printer(tmp_path)
    storage = tmp_path / "journal"

    count = len(
        verify.build_release_plan(PACKAGE)["targets"]
    )

    with pytest.raises(RuntimeError):
        simulator.run_simulation(
            root, PACKAGE, storage,
            install_web=True,
            fail_after=count
        )

    assert ace.read_bytes() == b"original-enhanced-ace"
    assert cfg.read_bytes() == b"personal-config"
    assert spoolman.read_bytes() == b"valuable-user-data"

    assert journal._load(storage)[2]["phase"] == "restored"


def test_real_root_without_marker_is_rejected(tmp_path):
    root = tmp_path / "unmarked"
    root.mkdir()

    with pytest.raises(ValueError, match="sandbox marker"):
        simulator.run_simulation(
            root, PACKAGE, tmp_path / "journal"
        )

    assert not (tmp_path / "journal").exists()


def test_successful_transaction_cleanup(tmp_path):
    root, ace, cfg, spoolman = fake_printer(tmp_path)
    storage = tmp_path / "journal"

    simulator.run_simulation(
        root, PACKAGE, storage,
        install_web=True
    )

    assert journal.cleanup_completed(storage)
    assert not (storage / "active").exists()
    assert spoolman.read_bytes() == b"valuable-user-data"
