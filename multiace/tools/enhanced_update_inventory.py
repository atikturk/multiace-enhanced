"""Allowlisted Enhanced update targets, relative to a filesystem root.

Offline inventory only. Does not install, back up or touch device files.
"""
from pathlib import Path
import re

SCHEMA = 1

PROTECTED_PREFIXES = (
    "oem/",
    "home/lava/printer_data/spoolman/",
    "home/lava/printer_data/logs/",
    "home/lava/printer_data/config/extended/multiace/state/",
    "home/lava/printer_data/config/extended/multiace/filament_snapshots/",
    "home/lava/printer_data/config/extended/multiace/slot_overrides.json",
)

FIXED = {
    "active_klipper": (
        "home/lava/klipper/klippy/extras/filament_feed.py",
        "home/lava/klipper/klippy/extras/filament_switch_sensor.py",
        "home/lava/klipper/klippy/kinematics/extruder.py",
        "home/lava/klipper/klippy/mcu.py",
    ),
    "factory_backups": (
        "home/lava/klipper/klippy/extras/filament_feed_pre_multiace.py",
        "home/lava/klipper/klippy/extras/filament_switch_sensor_pre_multiace.py",
        "home/lava/klipper/klippy/kinematics/extruder_pre_multiace.py",
        "home/lava/printer_data/config/extended/ace_pre_multiace.cfg",
    ),
    "configuration": (
        "home/lava/printer_data/config/printer.cfg",
        "home/lava/printer_data/config/extended/ace.cfg",
        "home/lava/printer_data/config/extended/multiace/ace_mode_switch.sh",
        "home/lava/printer_data/config/extended/multiace/ace_vars.cfg",
        "home/lava/printer_data/config/extended/multiace/uninstall_multiace.sh",
    ),
    "tools": (
        "home/lava/multiace_update.sh",
        "home/lava/multiace/tools/multiace_update.sh",
        "usr/local/bin/multiace_merge_cfg.py",
        "home/lava/bin/multiace_merge_cfg.py",
        "home/lava/printer_data/config/tools/post_process_virtual_toolheads.py",
        "home/lava/printer_data/config/tools/post_process_virtual_toolheads.py.bak",
        "home/lava/printer_data/config/tools/merge_ace_cfg.py",
        "home/lava/printer_data/config/tools/merge_ace_cfg.py.bak",
    ),
    "system": (
        "etc/init.d/S59multiace-prewarm",
        "etc/init.d/S98multiace-web",
        "etc/init.d/S55multiace_v2d",
        "etc/init.d/multiace_v2d",
        "etc/udev/rules.d/99-multiace-rs485.rules",
        "etc/nginx/fluidd.d/multiace-web.conf",
        "etc/nginx/sites-available/fluidd",
        "etc/sudoers.d/multiace-debug",
        "usr/local/bin/multiace_v2d.py",
    ),
}


def _source_files(package, source_dir, destination_dir):
    root = package / source_dir
    if not root.is_dir():
        raise ValueError("missing package directory: " + source_dir)

    output = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("symlink in package: " + str(path))

        if not path.is_file():
            continue

        rel = path.relative_to(root)
        if any(p in ("__pycache__", ".pytest_cache") for p in rel.parts):
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue

        output.append(destination_dir + "/" + rel.as_posix())

    return output


def _installed_klipper_files(package):
    installer = (package / "install_multiace.sh").read_text(
        encoding="utf-8"
    )

    pattern = re.compile(
        r'^\s*cp\s+"\$INSTALL_DIR/klipper/'
        r'(extras|kinematics)/([A-Za-z0-9_.-]+\.py)"'
        r'\s+"\$(EXTRAS_DIR|KINEMATICS_DIR)/'
        r'([A-Za-z0-9_.-]+\.py)"',
        re.MULTILINE,
    )

    matches = pattern.findall(installer)
    total = installer.count('cp "$INSTALL_DIR/klipper/')

    if len(matches) != total or len(matches) < 21:
        raise ValueError("installer copy inventory is incomplete")

    output = []
    for group, source, variable, target in matches:
        expected = (
            "EXTRAS_DIR" if group == "extras"
            else "KINEMATICS_DIR"
        )
        if variable != expected or source != target:
            raise ValueError("unexpected Klipper install mapping")

        if not (package / "klipper" / group / source).is_file():
            raise ValueError("missing Klipper package source: " + source)

        output.append(
            "home/lava/klipper/klippy/" + group + "/" + target
        )

    return output


def build_inventory(package):
    """Return a complete file-level inventory for this installer version."""
    package = Path(package)

    groups = {
        name: list(paths)
        for name, paths in FIXED.items()
    }

    groups["installed_klipper"] = _installed_klipper_files(package)

    groups["web_backend"] = _source_files(
        package, "web/backend", "home/lava/multiace_web/backend"
    )
    groups["web_frontend"] = _source_files(
        package, "web/frontend", "home/lava/multiace_web/frontend"
    )

    for name in (
        "swap_cost.py",
        "job_history.py",
        "post_process_virtual_toolheads.py",
    ):
        if not (package / "tools" / name).is_file():
            raise ValueError("missing Web helper source: " + name)
        groups["web_backend"].append(
            "home/lava/multiace_web/backend/" + name
        )

    for folder, destination in (
        ("config_i18n",
         "home/lava/printer_data/config/extended/multiace/i18n"),
        ("web_i18n", "home/lava/multiace_web/i18n"),
    ):
        groups[folder] = _source_files(
            package, "i18n", destination
        )

    seen = set()

    for name, paths in groups.items():
        if not paths:
            raise ValueError("empty inventory group: " + name)

        for path in paths:
            if (path.startswith("/")
                    or "\\" in path
                    or any(
                        p in ("", ".", "..")
                        for p in path.split("/")
                    )):
                raise ValueError("unsafe inventory path: " + path)

            if path in seen:
                raise ValueError("duplicate inventory path: " + path)

            if any(
                path.startswith(prefix)
                for prefix in PROTECTED_PREFIXES
            ):
                raise ValueError("protected data included: " + path)

            seen.add(path)

    return {
        "schema": SCHEMA,
        "groups": {
            name: sorted(paths)
            for name, paths in sorted(groups.items())
        },
        "files": sorted(seen),
    }
