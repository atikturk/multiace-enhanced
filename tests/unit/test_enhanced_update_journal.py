"""Power-interruption recovery journal tests: isolated filesystem only."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

TOOLS = (
    Path(__file__).resolve().parents[2]
    / "multiace" / "tools"
)
sys.path.insert(0, str(TOOLS))

import enhanced_update_journal as journal

PATHS = [
    "klipper/extras/ace.py",
    "config/ace.cfg",
    "web/i18n/tr.json",
]


def setup_files(tmp_path):
    root = tmp_path / "fake-printer"
    root.mkdir()

    for name, value in (
        (PATHS[0], b"original-ace"),
        (PATHS[1], b"original-config"),
    ):
        target = root / name
        target.parent.mkdir(parents=True)
        target.write_bytes(value)

    return root, tmp_path / "journal"


def test_interrupted_update_restores_originals(tmp_path):
    root, home = setup_files(tmp_path)

    journal.begin_transaction(root, home, PATHS)

    (root / PATHS[0]).write_bytes(b"broken-ace")
    (root / PATHS[1]).write_bytes(b"broken-config")

    added = root / PATHS[2]
    added.parent.mkdir(parents=True)
    added.write_bytes(b"new-language-file")

    assert journal.recover_interrupted(root, home) == "restored"
    assert (root / PATHS[0]).read_bytes() == b"original-ace"
    assert (root / PATHS[1]).read_bytes() == b"original-config"
    assert not added.exists()


def test_successful_commit_keeps_new_files(tmp_path):
    root, home = setup_files(tmp_path)

    journal.begin_transaction(root, home, PATHS)
    (root / PATHS[0]).write_bytes(b"verified-new-ace")

    assert journal.commit_transaction(
        home, verified=True
    ) == "committed"

    assert journal.recover_interrupted(root, home) == "committed"
    assert (root / PATHS[0]).read_bytes() == b"verified-new-ace"


def test_commit_without_verification_rejected(tmp_path):
    root, home = setup_files(tmp_path)

    journal.begin_transaction(root, home, PATHS)

    with pytest.raises(ValueError, match="not verified"):
        journal.commit_transaction(home)

    assert json.loads(
        (home / "active/state.json").read_text()
    )["phase"] == "armed"


def test_second_transaction_blocked(tmp_path):
    root, home = setup_files(tmp_path)
    journal.begin_transaction(root, home, PATHS)

    with pytest.raises(FileExistsError):
        journal.begin_transaction(root, home, PATHS)


def test_corrupted_backup_rejected(tmp_path):
    root, home = setup_files(tmp_path)

    journal.begin_transaction(root, home, PATHS)
    (root / PATHS[0]).write_bytes(b"current")
    (
        home / "active/snapshot/files" / PATHS[0]
    ).write_bytes(b"tampered")

    with pytest.raises(ValueError, match="checksum"):
        journal.recover_interrupted(root, home)

    assert (root / PATHS[0]).read_bytes() == b"current"


def test_armed_journal_cannot_be_deleted(tmp_path):
    root, home = setup_files(tmp_path)
    journal.begin_transaction(root, home, PATHS)

    with pytest.raises(ValueError, match="armed"):
        journal.cleanup_completed(home)

    assert (home / "active").is_dir()


def test_restored_journal_can_be_cleaned(tmp_path):
    root, home = setup_files(tmp_path)
    journal.begin_transaction(root, home, PATHS)

    journal.recover_interrupted(root, home)
    assert journal.cleanup_completed(home)
    assert not (home / "active").exists()


def test_abrupt_process_exit_is_recoverable(tmp_path):
    root, home = setup_files(tmp_path)

    program = """
import os
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from enhanced_update_journal import begin_transaction

root = Path(sys.argv[2])
home = Path(sys.argv[3])

begin_transaction(
    root, home,
    ["klipper/extras/ace.py",
     "config/ace.cfg",
     "web/i18n/tr.json"]
)

(root / "klipper/extras/ace.py").write_bytes(b"interrupted")
os._exit(77)
"""

    result = subprocess.run(
        [
            sys.executable, "-c", program,
            str(TOOLS), str(root), str(home)
        ],
        capture_output=True, text=True,
        timeout=15,
    )

    assert result.returncode == 77
    assert (root / PATHS[0]).read_bytes() == b"interrupted"

    assert journal.recover_interrupted(root, home) == "restored"
    assert (root / PATHS[0]).read_bytes() == b"original-ace"
