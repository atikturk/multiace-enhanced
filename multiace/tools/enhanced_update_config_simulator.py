"""Safe configuration-change simulation. Never a production installer."""
import importlib.util
import os
from pathlib import Path
import re
import stat
import tempfile

import enhanced_update_inventory as inventory
import enhanced_update_journal as journal
import enhanced_update_recovery as recovery
import enhanced_update_simulator as simulator
import enhanced_update_verify as verify

ACE_CFG = "home/lava/printer_data/config/extended/ace.cfg"
PRINTER_CFG = "home/lava/printer_data/config/printer.cfg"
VARS_CFG = (
    "home/lava/printer_data/config/extended/multiace/ace_vars.cfg"
)
INCLUDE = "[include extended/ace.cfg]"
INCLUDE_RE = re.compile(
    r"(?im)^[ \t]*\[\s*include\s+extended/ace\.cfg\s*\]"
    r"[ \t]*(?:#.*)?$"
)
SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$", re.M)


def _sections(text):
    result = {}
    current = None

    for line in text.splitlines(keepends=True):
        match = SECTION_RE.match(line.strip())
        if match:
            current = match.group(1).strip()
            if current in result:
                raise ValueError("duplicate section: " + current)
            result[current] = []
        elif current is not None:
            result[current].append(line)

    return {name: "".join(body) for name, body in result.items()}


def _merge_config(old_file, new_file):
    """Use the shipped upstream merger; reject silent non-ACE losses."""
    old = old_file.read_text(encoding="utf-8")
    new = new_file.read_text(encoding="utf-8")
    old_sections = _sections(old)
    new_sections = _sections(new)

    spec = importlib.util.spec_from_file_location(
        "enhanced_shipped_cfg_merger",
        new_file.parents[2] / "tools/merge_ace_cfg.py"
    )

    if spec is None or spec.loader is None:
        raise ValueError("configuration merger unavailable")

    merger = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merger)

    # First identify entire user-defined sections that the shipped
    # template does not contain. Do not let earlier formatting
    # differences mask this more important preservation requirement.
    for section in old_sections:
        if (merger.section_name("[" + section + "]") is None
                and section not in new_sections):
            raise ValueError(
                "custom section needs manual review: " + section
            )

    # Existing non-ACE sections must retain their contents.
    for section, body in old_sections.items():
        if merger.section_name("[" + section + "]") is not None:
            continue

        if body != new_sections[section]:
            raise ValueError(
                "non-ACE section changed; manual review: " + section
            )

    with tempfile.TemporaryDirectory(
        prefix="enhanced-config-merge-"
    ) as folder:
        output = Path(folder) / "merged.cfg"
        _, orphans = merger.merge(
            str(old_file), str(new_file), str(output)
        )

        if orphans:
            raise ValueError(
                "unsupported user settings: " + "; ".join(orphans)
            )

        merged = output.read_bytes()
        old_values = merger.parse_user_values(str(old_file))
        merged_values = merger.parse_user_values(str(output))

        for section, values in old_values.items():
            for key, value in values.items():
                if merged_values.get(section, {}).get(key) != value:
                    raise ValueError(
                        "user setting lost: " + section + "." + key
                    )

        return merged


def prepare_config_plan(root, package, *, keep_config=False):
    """Plan changes only. Does not write anything."""
    root = simulator._sandbox(root)
    package = Path(package).resolve()

    if type(keep_config) is not bool:
        raise ValueError("keep_config must be boolean")

    default_cfg = verify._source(
        package, "config/extended/ace.cfg"
    )
    default_vars = verify._source(
        package, "config/extended/multiace/ace_vars.cfg"
    )

    active_cfg = recovery._target(root, ACE_CFG)
    printer_cfg = recovery._target(root, PRINTER_CFG)
    active_vars = recovery._target(root, VARS_CFG)

    changes = {}

    if active_cfg.exists():
        if not keep_config:
            merged = _merge_config(active_cfg, default_cfg)
            if merged != active_cfg.read_bytes():
                changes[ACE_CFG] = merged
    else:
        changes[ACE_CFG] = default_cfg.read_bytes()

    if not active_vars.exists():
        changes[VARS_CFG] = default_vars.read_bytes()

    if printer_cfg.exists():
        original = printer_cfg.read_text(encoding="utf-8")
        matches = INCLUDE_RE.findall(original)

        if len(matches) > 1:
            raise ValueError("duplicate ACE includes in printer.cfg")

        if not matches:
            newline = "\r\n" if "\r\n" in original else "\n"
            changed = (
                INCLUDE + newline + newline + original
            )
            changes[PRINTER_CFG] = changed.encode("utf-8")

    return changes


def _atomic_write(root, name, content):
    target = recovery._target(root, name)
    target.parent.mkdir(parents=True, exist_ok=True)

    old_mode = (
        stat.S_IMODE(target.stat().st_mode)
        if target.exists() else 0o644
    )

    fd, temporary = tempfile.mkstemp(
        prefix=".enhanced-config-",
        dir=str(target.parent)
    )

    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

        os.chmod(temporary, old_mode)
        os.replace(temporary, target)

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run_config_simulation(
    root, package, storage, *,
    keep_config=False,
    fail_before=None,
):
    """Test transactional config changes in a marked fake filesystem."""
    root = simulator._sandbox(root)
    package = Path(package).resolve()

    changes = prepare_config_plan(
        root, package, keep_config=keep_config
    )

    if fail_before is not None and fail_before not in changes:
        raise ValueError("unknown config failure injection target")

    paths = inventory.build_inventory(package)["files"]
    journal.begin_transaction(root, storage, paths)

    try:
        verify.verify_preflight(root, package, storage)

        for name, content in sorted(changes.items()):
            if name == fail_before:
                raise RuntimeError("injected config write failure")

            _atomic_write(root, name, content)

        for name, content in changes.items():
            target = recovery._target(root, name)
            if not target.is_file() or target.read_bytes() != content:
                raise ValueError(
                    "configuration postflight mismatch: " + name
                )

        journal.commit_transaction(storage, verified=True)

        return {
            "ok": True,
            "phase": "committed",
            "changed_files": sorted(changes),
        }

    except Exception:
        journal.recover_interrupted(root, storage)
        raise
