"""Installer audit integration and fail-closed preflight tests."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"

sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_conditional_simulator as simulator
import enhanced_update_install_audit as audit
import enhanced_update_journal as journal


TARGET = "home/lava/klipper/klippy/extras/ace.py"


def environment(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()

    (root / ".enhanced-update-sandbox").write_text(
        "ENHANCED_UPDATE_SANDBOX_V1"
    )

    target = root / TARGET
    target.parent.mkdir(parents=True)
    target.write_bytes(b"original-ace-file")

    storage = tmp_path / "journal"

    return root, storage, target


def execute(root, storage, package=PACKAGE):
    return simulator.run_conditional_simulation(
        root,
        package,
        storage,
        install_web=False,
        is_root=False,
    )


def altered_package(tmp_path, method):
    package = tmp_path / "altered-package"
    package.mkdir()

    source = (PACKAGE / "install_multiace.sh").read_text(
        encoding="utf-8"
    )

    if method == "append":
        source += "\n# simulated unreviewed installer change\n"
    elif method == "remove_marker":
        marker = audit.MARKERS["python_dependency_upgrade"]
        assert marker in source
        source = source.replace(
            marker,
            "simulated-dependency-command",
            1,
        )
    else:
        raise ValueError(method)

    (package / "install_multiace.sh").write_text(
        source,
        encoding="utf-8"
    )

    return package


def test_reviewed_installer_allows_simulation(tmp_path):
    root, storage, target = environment(tmp_path)

    result = execute(root, storage)

    assert result["ok"] is True
    assert result["phase"] == "committed"
    assert target.read_bytes() != b"original-ace-file"
    assert journal._load(storage)[2]["phase"] == "committed"


@pytest.mark.parametrize(
    "method", ["append", "remove_marker"]
)
def test_unreviewed_installer_rejected_before_transaction(
    tmp_path, method
):
    root, storage, target = environment(tmp_path)
    package = altered_package(tmp_path, method)

    with pytest.raises(
        ValueError,
        match="installer audit mismatch",
    ):
        execute(root, storage, package)

    assert not storage.exists()
    assert target.read_bytes() == b"original-ace-file"


@pytest.mark.parametrize(
    "field,value", [
        ("read_only", False),
        ("source_changed", True),
        ("missing_markers", ["unreviewed_action"]),
        ("apply_ready", True),
    ],
)
def test_invalid_audit_report_fails_closed(
    tmp_path, monkeypatch, field, value
):
    root, storage, target = environment(tmp_path)

    def fake_audit(package):
        report = {
            "read_only": True,
            "source_changed": False,
            "missing_markers": [],
            "apply_ready": False,
        }
        report[field] = value
        return report

    monkeypatch.setattr(
        simulator.install_audit,
        "audit_installer",
        fake_audit,
    )

    with pytest.raises(
        ValueError,
        match="installer audit mismatch",
    ):
        execute(root, storage)

    assert not storage.exists()
    assert target.read_bytes() == b"original-ace-file"


def test_audit_never_enables_production_apply():
    report = audit.audit_installer(PACKAGE)

    assert report["read_only"] is True
    assert report["source_changed"] is False
    assert report["missing_markers"] == []
    assert report["apply_ready"] is False
