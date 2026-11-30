"""Validate update targets against the real package source."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"

spec = importlib.util.spec_from_file_location(
    "enhanced_update_inventory",
    PACKAGE / "tools/enhanced_update_inventory.py"
)
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)


def test_inventory_is_unique_and_nonempty():
    result = inv.build_inventory(PACKAGE)

    assert result["schema"] == 1
    assert len(result["files"]) == len(set(result["files"]))
    assert len(result["files"]) >= 65


def test_klipper_installer_coverage():
    result = inv.build_inventory(PACKAGE)
    installed = {
        Path(p).name
        for p in result["groups"]["installed_klipper"]
        if "/extras/" in p
    }
    source = {
        p.name for p in (PACKAGE / "klipper/extras").glob("*.py")
    }

    assert source - installed == {"bg_concurrency_probe.py"}
    assert len(installed) == 20


def test_active_mode_targets_are_included():
    files = set(inv.build_inventory(PACKAGE)["files"])

    for name in (
        "filament_feed.py",
        "filament_switch_sensor.py",
    ):
        assert "home/lava/klipper/klippy/extras/" + name in files

    assert (
        "home/lava/klipper/klippy/kinematics/extruder.py"
        in files
    )


def test_web_and_turkish_catalogs_included():
    files = set(inv.build_inventory(PACKAGE)["files"])

    for path in (
        "home/lava/multiace_web/frontend/app.js",
        "home/lava/multiace_web/frontend/index.html",
        "home/lava/multiace_web/backend/main.py",
        "home/lava/multiace_web/i18n/tr.json",
        "home/lava/printer_data/config/extended/multiace/i18n/tr.json",
        "home/lava/multiace_web/backend/job_history.py",
    ):
        assert path in files


def test_configuration_and_services_included():
    files = set(inv.build_inventory(PACKAGE)["files"])

    for path in (
        "home/lava/printer_data/config/printer.cfg",
        "home/lava/printer_data/config/extended/ace.cfg",
        "etc/init.d/S98multiace-web",
        "etc/nginx/fluidd.d/multiace-web.conf",
        "etc/udev/rules.d/99-multiace-rs485.rules",
    ):
        assert path in files


def test_private_data_is_not_targeted():
    files = inv.build_inventory(PACKAGE)["files"]

    for path in files:
        assert not any(
            path.startswith(prefix)
            for prefix in inv.PROTECTED_PREFIXES
        )


def test_inventory_with_isolated_snapshot(tmp_path):
    recovery_spec = importlib.util.spec_from_file_location(
        "enhanced_update_recovery",
        PACKAGE / "tools/enhanced_update_recovery.py"
    )
    recovery = importlib.util.module_from_spec(recovery_spec)
    recovery_spec.loader.exec_module(recovery)

    root = tmp_path / "fake-printer"
    root.mkdir()

    inventory = inv.build_inventory(PACKAGE)["files"]

    ace_path = root / "home/lava/klipper/klippy/extras/ace.py"
    ace_path.parent.mkdir(parents=True)
    ace_path.write_bytes(b"original-ace")

    user_data = root / "home/lava/printer_data/spoolman/spoolman.db"
    user_data.parent.mkdir(parents=True)
    user_data.write_bytes(b"user-data")

    snapshot = recovery.create_snapshot(
        root, tmp_path / "backup", inventory
    )

    ace_path.write_bytes(b"changed-ace")
    recovery.restore_snapshot(root, snapshot, inventory)

    assert ace_path.read_bytes() == b"original-ace"
    assert user_data.read_bytes() == b"user-data"
