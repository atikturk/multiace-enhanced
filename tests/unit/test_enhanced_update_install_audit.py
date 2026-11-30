"""Fail-closed installer side-effect audit regression tests."""
from pathlib import Path
import sys

PACKAGE = Path(__file__).resolve().parents[2] / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_install_audit as audit
import enhanced_update_service_gates as gates


def test_current_installer_matches_reviewed_baseline():
    result = audit.audit_installer(PACKAGE)

    assert not result["source_changed"]
    assert not result["missing_markers"]
    assert all(result["recognized"].values())
    assert len(result["recognized"]) >= 18
    assert result["apply_ready"] is False


def test_changed_installer_requires_new_review(tmp_path):
    original = (PACKAGE / "install_multiace.sh").read_text()
    modified = tmp_path / "install_multiace.sh"
    modified.write_text(
        original + "\n# simulated installer change\n"
    )

    result = audit.audit_installer(tmp_path)

    assert result["source_changed"]
    assert "installer_changed_since_audit" in result["unresolved"]
    assert not result["apply_ready"]


def test_removed_side_effect_marker_is_detected(tmp_path):
    original = (PACKAGE / "install_multiace.sh").read_text()
    marker = audit.MARKERS["python_dependency_upgrade"]

    assert marker in original

    modified = tmp_path / "install_multiace.sh"
    modified.write_text(
        original.replace(marker, "simulated-pip-change", 1)
    )

    result = audit.audit_installer(tmp_path)

    assert "python_dependency_upgrade" in result["missing_markers"]
    assert "installer_audit_markers_missing" in result["unresolved"]
    assert not result["apply_ready"]


def test_existing_service_gates_stay_locked():
    assert (
        "installer_side_effect_inventory_incomplete"
        in gates.UNRESOLVED
    )


def test_audit_cannot_authorize_installation():
    result = audit.audit_installer(PACKAGE)

    assert result["read_only"] is True
    assert result["unresolved"]
    assert result["apply_ready"] is False
