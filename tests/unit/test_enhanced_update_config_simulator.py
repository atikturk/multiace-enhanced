"""Offline configuration-preservation regression tests."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_config_simulator as config
import enhanced_update_journal as journal


def fake_root(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()
    (root / ".enhanced-update-sandbox").write_text(
        "ENHANCED_UPDATE_SANDBOX_V1"
    )

    active = root / config.ACE_CFG
    active.parent.mkdir(parents=True, exist_ok=True)

    default = (
        PACKAGE / "config/extended/ace.cfg"
    ).read_text(encoding="utf-8")

    assert "language: en" in default

    active.write_text(
        default.replace(
            "language: en", "language: tr", 1
        ),
        encoding="utf-8"
    )

    printer = root / config.PRINTER_CFG
    printer.parent.mkdir(parents=True, exist_ok=True)
    printer.write_text(
        "[printer]\nmax_velocity: 200\n",
        encoding="utf-8"
    )

    vars_file = root / config.VARS_CFG
    vars_file.parent.mkdir(parents=True, exist_ok=True)
    vars_file.write_bytes(b"existing-saved-variables")

    spoolman = (
        root / "home/lava/printer_data/spoolman/spoolman.db"
    )
    spoolman.parent.mkdir(parents=True, exist_ok=True)
    spoolman.write_bytes(b"private-spoolman-data")

    return root, active, printer, vars_file, spoolman


def test_user_ace_settings_survive_merge(tmp_path):
    root, active, printer, vars_file, spoolman = fake_root(tmp_path)

    result = config.run_config_simulation(
        root, PACKAGE, tmp_path / "journal"
    )

    assert result["ok"]
    assert "language: tr" in active.read_text()
    assert printer.read_text().count(config.INCLUDE) == 1
    assert vars_file.read_bytes() == b"existing-saved-variables"
    assert spoolman.read_bytes() == b"private-spoolman-data"


def test_existing_printer_include_is_not_duplicated(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)
    printer.write_text(
        config.INCLUDE + "\n\n[printer]\nmax_velocity: 200\n"
    )

    config.run_config_simulation(
        root, PACKAGE, tmp_path / "journal"
    )

    assert printer.read_text().count(config.INCLUDE) == 1


def test_keep_config_preserves_existing_cfg_bytes(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)
    original = active.read_bytes()

    config.run_config_simulation(
        root, PACKAGE, tmp_path / "journal",
        keep_config=True
    )

    assert active.read_bytes() == original


def test_unknown_user_macro_is_not_discarded(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)

    with active.open("a") as stream:
        stream.write(
            "\n[gcode_macro CUSTOM_USER_MACRO]\n"
            "gcode:\n"
            "  M117 User macro\n"
        )

    with pytest.raises(ValueError, match="custom section"):
        config.prepare_config_plan(root, PACKAGE)

    assert "CUSTOM_USER_MACRO" in active.read_text()


def test_modified_nonace_section_requires_review(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)

    text = active.read_text()
    text = text.replace(
        "filename: /home/lava/printer_data/config/"
        "extended/multiace/ace_vars.cfg",
        "filename: /tmp/custom-user-variables.cfg",
        1
    )
    active.write_text(text)

    with pytest.raises(ValueError, match="non-ACE"):
        config.prepare_config_plan(root, PACKAGE)


def test_failure_restores_original_config(tmp_path):
    root, active, printer, vars_file, spoolman = fake_root(tmp_path)

    # Simulate an older template with a changed comment.
    # Preserve user settings, but require a real ace.cfg migration.
    text = active.read_text(encoding="utf-8")
    assert text.count("# multiACE settings.") == 1
    active.write_text(
        text.replace(
            "# multiACE settings.",
            "# Previous-version local template note.",
            1,
        ),
        encoding="utf-8",
    )

    before = active.read_bytes()
    printer_before = printer.read_bytes()

    plan = config.prepare_config_plan(root, PACKAGE)

    # ACE config must be changed before the injected printer.cfg failure.
    assert config.ACE_CFG in plan
    assert config.PRINTER_CFG in plan

    with pytest.raises(
        RuntimeError, match="injected config write failure"
    ):
        config.run_config_simulation(
            root, PACKAGE, tmp_path / "journal",
            fail_before=config.PRINTER_CFG
        )

    assert active.read_bytes() == before
    assert printer.read_bytes() == printer_before
    assert vars_file.read_bytes() == b"existing-saved-variables"
    assert spoolman.read_bytes() == b"private-spoolman-data"
    assert journal._load(
        tmp_path / "journal"
    )[2]["phase"] == "restored"


def test_missing_vars_file_is_seeded(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)
    vars_file.unlink()

    config.run_config_simulation(
        root, PACKAGE, tmp_path / "journal"
    )

    assert vars_file.read_bytes() == (
        PACKAGE / "config/extended/multiace/ace_vars.cfg"
    ).read_bytes()


def test_no_existing_printer_cfg_is_not_created(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)
    printer.unlink()

    config.run_config_simulation(
        root, PACKAGE, tmp_path / "journal"
    )

    assert not printer.exists()


def test_unchanged_ace_config_is_not_rewritten(tmp_path):
    root, active, printer, vars_file, _ = fake_root(tmp_path)

    plan = config.prepare_config_plan(root, PACKAGE)

    assert config.ACE_CFG not in plan
    assert config.PRINTER_CFG in plan
