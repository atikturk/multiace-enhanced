"""Conditional installation and rollback in an isolated filesystem."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_conditions as conditions
import enhanced_update_conditional_simulator as sim
import enhanced_update_journal as journal
import enhanced_update_verify as verify


ACTIVE = (
    "home/lava/klipper/klippy/extras/filament_feed.py",
    "home/lava/klipper/klippy/extras/filament_switch_sensor.py",
    "home/lava/klipper/klippy/kinematics/extruder.py",
)

SERVICE = "etc/init.d/S98multiace-web"
PREWARM = "etc/init.d/S59multiace-prewarm"
NGINX = "etc/nginx/fluidd.d/multiace-web.conf"
CONFIG = "home/lava/printer_data/config/extended/ace.cfg"
SPOOL = "home/lava/printer_data/spoolman/spoolman.db"
TR = "home/lava/multiace_web/i18n/tr.json"


def fake_root(tmp_path):
    root = tmp_path / "isolated-printer"
    root.mkdir()

    (root / ".enhanced-update-sandbox").write_text(
        "ENHANCED_UPDATE_SANDBOX_V1"
    )

    originals = {
        ACTIVE[0]: b"old-filament-feed",
        ACTIVE[1]: b"old-filament-sensor",
        ACTIVE[2]: b"old-extruder",
        SERVICE: b"old-web-service",
        PREWARM: b"old-prewarm-service",
        NGINX: b"old-nginx-config",
        CONFIG: b"custom-user-config",
        SPOOL: b"user-spoolman-database",
    }

    for name, content in originals.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    return root, originals


def root_web_plan():
    return {
        "install_web": True,
        "is_root": True,
        "nginx_layout": "dropin",
        "udev_available": True,
        "sudoers_available": True,
        "merger_target": "usr/local/bin",
        "updater_fallback": True,
    }


def test_full_conditional_update_in_sandbox(tmp_path):
    root, originals = fake_root(tmp_path)
    storage = tmp_path / "journal"

    result = sim.run_conditional_simulation(
        root, PACKAGE, storage, **root_web_plan()
    )

    assert result["ok"] is True
    assert result["phase"] == "committed"
    assert result["backup_files"] == 87

    plan = conditions.build_conditional_plan(
        PACKAGE, **root_web_plan()
    )
    targets = sim.build_copy_targets(plan)

    assert result["verified_files"] == len(targets)

    for name in (*ACTIVE, SERVICE, PREWARM, NGINX, TR):
        assert name in targets
        assert (root / name).read_bytes() == (
            PACKAGE / targets[name]["source"]
        ).read_bytes()

    assert (root / CONFIG).read_bytes() == originals[CONFIG]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]
    assert journal._load(storage)[2]["phase"] == "committed"

    # System actions are planned, not performed.
    assert "klipper_restart_after_update" in (
        result["operations_not_executed"]
    )


def test_minimal_nonroot_install_avoids_system_and_web(tmp_path):
    root, originals = fake_root(tmp_path)

    result = sim.run_conditional_simulation(
        root, PACKAGE, tmp_path / "journal",
        install_web=False,
        is_root=False,
    )

    assert result["ok"] is True

    for name in (SERVICE, PREWARM, NGINX):
        assert (root / name).read_bytes() == originals[name]

    assert not (root / TR).exists()

    for name in ACTIVE:
        assert (root / name).read_bytes() != originals[name]

    assert (root / CONFIG).read_bytes() == originals[CONFIG]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]


def test_failed_update_restores_active_and_system_files(tmp_path):
    root, originals = fake_root(tmp_path)
    storage = tmp_path / "journal"

    plan = conditions.build_conditional_plan(
        PACKAGE, **root_web_plan()
    )
    targets = sim.build_copy_targets(plan)

    # Fail after the system files and active Klipper files
    # have already been replaced by the simulation.
    stop = "home/lava/multiace_web/frontend/index.html"

    assert stop in targets

    for name in (*ACTIVE, SERVICE, PREWARM, NGINX):
        assert name < stop

    with pytest.raises(
        RuntimeError,
        match="injected conditional installation failure",
    ):
        sim.run_conditional_simulation(
            root,
            PACKAGE,
            storage,
            fail_before=stop,
            **root_web_plan(),
        )

    for name, expected in originals.items():
        assert (root / name).read_bytes() == expected

    assert journal._load(storage)[2]["phase"] == "restored"


def test_failed_update_removes_newly_created_system_file(tmp_path):
    root, originals = fake_root(tmp_path)
    storage = tmp_path / "journal"

    new_system_file = (
        root / "etc/udev/rules.d/99-multiace-rs485.rules"
    )
    assert not new_system_file.exists()

    with pytest.raises(RuntimeError):
        sim.run_conditional_simulation(
            root,
            PACKAGE,
            storage,
            fail_before="home/lava/multiace_web/frontend/index.html",
            **root_web_plan(),
        )

    assert not new_system_file.exists()
    assert (root / SPOOL).read_bytes() == originals[SPOOL]


def test_root_without_web_preserves_web_service(tmp_path):
    root, originals = fake_root(tmp_path)

    result = sim.run_conditional_simulation(
        root,
        PACKAGE,
        tmp_path / "journal",
        install_web=False,
        is_root=True,
        udev_available=True,
    )

    assert result["ok"] is True
    assert (root / SERVICE).read_bytes() == originals[SERVICE]
    assert (root / PREWARM).read_bytes() != originals[PREWARM]
    assert (root / CONFIG).read_bytes() == originals[CONFIG]


def test_invalid_injection_target_rejected_before_backup(tmp_path):
    root, _ = fake_root(tmp_path)
    storage = tmp_path / "journal"

    with pytest.raises(ValueError, match="unknown"):
        sim.run_conditional_simulation(
            root,
            PACKAGE,
            storage,
            fail_before="etc/passwd",
        )

    assert not (storage / "active").exists()


def test_missing_sandbox_marker_is_rejected(tmp_path):
    root = tmp_path / "ordinary-directory"
    root.mkdir()

    with pytest.raises(ValueError, match="sandbox"):
        sim.run_conditional_simulation(
            root,
            PACKAGE,
            tmp_path / "journal",
        )


def test_conditional_plan_cannot_enable_real_apply():
    for is_root in (False, True):
        for install_web in (False, True):
            plan = conditions.build_conditional_plan(
                PACKAGE,
                is_root=is_root,
                install_web=install_web,
            )
            assert plan["apply_ready"] is False


def _prepare_integrated_config(root):
    ace = root / CONFIG
    default = (
        PACKAGE / "config/extended/ace.cfg"
    ).read_text(encoding="utf-8")

    assert "language: en" in default
    assert "# multiACE settings." in default

    ace.write_text(
        default.replace(
            "language: en", "language: tr", 1
        ).replace(
            "# multiACE settings.",
            "# Previous-version local template note.",
            1,
        ),
        encoding="utf-8",
    )

    printer = root / sim.config_sim.PRINTER_CFG
    printer.parent.mkdir(parents=True, exist_ok=True)
    printer.write_text(
        "[printer]\nmax_velocity: 200\n",
        encoding="utf-8",
    )

    variables = root / sim.config_sim.VARS_CFG
    assert not variables.exists()

    return ace, printer, variables


def test_integrated_update_commits_files_and_config(tmp_path):
    root, originals = fake_root(tmp_path)
    ace, printer, variables = _prepare_integrated_config(root)
    storage = tmp_path / "journal"

    result = sim.run_conditional_simulation(
        root, PACKAGE, storage,
        include_configuration=True,
        **root_web_plan(),
    )

    assert result["ok"]
    assert result["configuration_simulated"]
    assert result["backup_files"] == 87
    assert len(result["changed_config_files"]) == 3

    assert "language: tr" in ace.read_text()
    assert printer.read_text().count(
        sim.config_sim.INCLUDE
    ) == 1
    assert variables.is_file()

    for name in ACTIVE:
        assert (root / name).read_bytes() != originals[name]

    assert (root / SERVICE).read_bytes() != originals[SERVICE]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]
    assert journal._load(storage)[2]["phase"] == "committed"


def test_integrated_failure_restores_everything(tmp_path):
    root, originals = fake_root(tmp_path)
    ace, printer, variables = _prepare_integrated_config(root)
    storage = tmp_path / "journal"

    previous_ace = ace.read_bytes()
    previous_printer = printer.read_bytes()

    with pytest.raises(
        RuntimeError,
        match="injected integrated configuration failure",
    ):
        sim.run_conditional_simulation(
            root, PACKAGE, storage,
            include_configuration=True,
            fail_after_configuration=True,
            **root_web_plan(),
        )

    assert ace.read_bytes() == previous_ace
    assert printer.read_bytes() == previous_printer
    assert not variables.exists()

    for name, content in originals.items():
        if name != CONFIG:
            assert (root / name).read_bytes() == content

    assert journal._load(storage)[2]["phase"] == "restored"


def test_partial_config_write_failure_rolls_back(tmp_path, monkeypatch):
    root, originals = fake_root(tmp_path)
    ace, printer, variables = _prepare_integrated_config(root)
    storage = tmp_path / "journal"

    previous_ace = ace.read_bytes()
    previous_printer = printer.read_bytes()
    original_writer = sim.config_sim._atomic_write

    def fail_on_printer(root_path, name, content):
        if name == sim.config_sim.PRINTER_CFG:
            raise OSError("injected printer config write failure")
        return original_writer(root_path, name, content)

    monkeypatch.setattr(
        sim.config_sim, "_atomic_write", fail_on_printer
    )

    with pytest.raises(
        OSError, match="injected printer config write failure"
    ):
        sim.run_conditional_simulation(
            root, PACKAGE, storage,
            include_configuration=True,
            **root_web_plan(),
        )

    assert ace.read_bytes() == previous_ace
    assert printer.read_bytes() == previous_printer
    assert not variables.exists()
    assert (root / SERVICE).read_bytes() == originals[SERVICE]
    assert (root / ACTIVE[0]).read_bytes() == originals[ACTIVE[0]]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]
    assert journal._load(storage)[2]["phase"] == "restored"


def test_custom_macro_blocks_update_before_backup(tmp_path):
    root, originals = fake_root(tmp_path)
    ace, printer, variables = _prepare_integrated_config(root)
    storage = tmp_path / "journal"

    with ace.open("a", encoding="utf-8") as stream:
        stream.write(
            "\n[gcode_macro USER_CUSTOM_MACRO]\n"
            "gcode:\n"
            "  M117 Keep this macro\n"
        )

    previous_ace = ace.read_bytes()

    with pytest.raises(ValueError, match="custom section"):
        sim.run_conditional_simulation(
            root, PACKAGE, storage,
            include_configuration=True,
            **root_web_plan(),
        )

    assert ace.read_bytes() == previous_ace
    assert (root / ACTIVE[0]).read_bytes() == originals[ACTIVE[0]]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]
    assert not (storage / "active").exists()


def test_integrated_keep_config_preserves_user_file(tmp_path):
    root, originals = fake_root(tmp_path)
    ace, printer, variables = _prepare_integrated_config(root)

    previous = ace.read_bytes()

    result = sim.run_conditional_simulation(
        root, PACKAGE, tmp_path / "journal",
        include_configuration=True,
        keep_config=True,
    )

    assert result["ok"]
    assert ace.read_bytes() == previous
    assert sim.config_sim.ACE_CFG not in result["changed_config_files"]
    assert printer.read_text().count(
        sim.config_sim.INCLUDE
    ) == 1
    assert variables.is_file()
    assert (root / SPOOL).read_bytes() == originals[SPOOL]


def test_invalid_integrated_flags_rejected(tmp_path):
    root, originals = fake_root(tmp_path)
    storage = tmp_path / "journal"

    with pytest.raises(ValueError, match="booleans"):
        sim.run_conditional_simulation(
            root, PACKAGE, storage,
            include_configuration=1,
        )

    with pytest.raises(ValueError, match="requires"):
        sim.run_conditional_simulation(
            root, PACKAGE, storage,
            fail_after_configuration=True,
        )

    assert not (storage / "active").exists()
    assert (root / SPOOL).read_bytes() == originals[SPOOL]
