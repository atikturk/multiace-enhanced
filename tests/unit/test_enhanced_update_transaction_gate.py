"""Transactional synthetic postflight gate regression tests."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "multiace"
sys.path.insert(0, str(PACKAGE / "tools"))

import enhanced_update_conditional_simulator as sim
import enhanced_update_journal as journal
import enhanced_update_service_gates as service_gates

ACTIVE = "home/lava/klipper/klippy/extras/filament_feed.py"
SPOOL = "home/lava/printer_data/spoolman/spoolman.db"


def environment(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()
    (root / ".enhanced-update-sandbox").write_text(
        "ENHANCED_UPDATE_SANDBOX_V1"
    )

    originals = {
        ACTIVE: b"original-filament-feed",
        SPOOL: b"original-spoolman-db",
    }

    for name, content in originals.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)

    return root, tmp_path / "journal", originals


def execute(root, storage, gate):
    return sim.run_conditional_simulation(
        root,
        PACKAGE,
        storage,
        install_web=False,
        is_root=False,
        synthetic_postflight_gate=gate,
    )


def assert_restored(root, storage, originals):
    for name, content in originals.items():
        assert (root / name).read_bytes() == content
    assert journal._load(storage)[2]["phase"] == "restored"


def test_approved_synthetic_gate_commits(tmp_path):
    root, storage, originals = environment(tmp_path)
    calls = []

    def approve(plan, result):
        calls.append((plan, result))
        return True

    outcome = execute(root, storage, approve)

    assert outcome["phase"] == "committed"
    assert len(calls) == 1
    assert calls[0][0]["apply_ready"] is False
    assert calls[0][1]["ok"] is True
    assert (root / ACTIVE).read_bytes() != originals[ACTIVE]
    assert (root / SPOOL).read_bytes() == originals[SPOOL]


@pytest.mark.parametrize("decision", [False, None, 0, "yes"])
def test_gate_veto_restores_everything(tmp_path, decision):
    root, storage, originals = environment(tmp_path)

    with pytest.raises(
        RuntimeError,
        match="synthetic postflight gate denied commit",
    ):
        execute(root, storage, lambda plan, result: decision)

    assert_restored(root, storage, originals)


def test_gate_exception_restores_everything(tmp_path):
    root, storage, originals = environment(tmp_path)

    def fail(plan, result):
        raise RuntimeError("injected service failure")

    with pytest.raises(
        RuntimeError,
        match="injected service failure",
    ):
        execute(root, storage, fail)

    assert_restored(root, storage, originals)


def test_invalid_gate_rejected_before_journal(tmp_path):
    root, storage, originals = environment(tmp_path)

    with pytest.raises(TypeError):
        execute(root, storage, "unsafe")

    assert not storage.exists()
    for name, content in originals.items():
        assert (root / name).read_bytes() == content


def test_real_service_contract_never_unlocks_apply(tmp_path):
    root, storage, originals = environment(tmp_path)

    def service_contract(plan, result):
        observation = service_gates.evaluate_service_gates(
            plan, {}, {}
        )
        assert observation["apply_ready"] is False
        return observation["apply_ready"]

    with pytest.raises(
        RuntimeError,
        match="synthetic postflight gate denied commit",
    ):
        execute(root, storage, service_contract)

    assert_restored(root, storage, originals)
