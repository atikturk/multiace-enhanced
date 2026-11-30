"""Read-only installer side-effect inventory.

This audit does not execute installation commands.
Its baseline must be explicitly reviewed whenever the installer changes.
"""
import hashlib
from pathlib import Path

INSTALLER_SHA256 = '13e2900ec1cd05a0c0f2e3191ef79308a3c540c1153bb0e256b8b7ad336e8f7b'
MARKERS = {'active_mode_switch': 'bash "$MULTIACE_DIR/ace_mode_switch.sh" ace',
 'config_backup_pruning': 'rm -f "$old_bak"',
 'config_recursive_ownership': 'chown -R "$DATA_OWNER" "$CONFIG_DIR"',
 'klipper_file_replacement': 'cp "$INSTALL_DIR/klipper/extras/ace.py" '
                             '"$EXTRAS_DIR/ace.py"',
 'legacy_daemon_removal': 'rm -f /usr/local/bin/multiace_v2d.py',
 'legacy_daemon_termination': 'pkill -TERM -f multiace_v2d.py',
 'multiace_recursive_ownership': 'chown -R lava:lava "$MULTIACE_DIR"',
 'nginx_reload': 'nginx -s reload',
 'nginx_site_injection': "open(p, 'w').write(",
 'overlay_persistence': 'touch /oem/.debug',
 'printer_config_edit': "sed -i '1i [include extended/ace.cfg]",
 'python_cache_removal': 'rm -rf "$EXTRAS_DIR/__pycache__"',
 'python_dependency_upgrade': 'pip3 install --user --upgrade',
 'sudoers_install': 'install -m 0440 -o root -g root',
 'udev_reload': 'udevadm control --reload-rules',
 'web_recursive_ownership': 'chown -R lava:lava "$WEB_DEST"',
 'web_service_start': '"$INITD_SCRIPT" start',
 'web_service_stop': '"$INITD_SCRIPT" stop'}


def audit_installer(package):
    path = Path(package) / "install_multiace.sh"
    content = path.read_bytes()
    source = content.decode("utf-8")

    actual_sha256 = hashlib.sha256(content).hexdigest()
    changed = actual_sha256 != INSTALLER_SHA256

    found = {
        name: marker in source
        for name, marker in MARKERS.items()
    }

    missing = sorted(
        name for name, present in found.items()
        if not present
    )

    unresolved = [
        "installer_side_effects_not_transactional",
        "python_dependency_changes_not_transactional",
        "recursive_ownership_not_fully_restorable",
        "nginx_site_injection_not_transactional",
        "service_actions_not_transactional",
    ]

    if changed:
        unresolved.append("installer_changed_since_audit")

    if missing:
        unresolved.append("installer_audit_markers_missing")

    return {
        "schema": 1,
        "read_only": True,
        "source_sha256": actual_sha256,
        "baseline_sha256": INSTALLER_SHA256,
        "source_changed": changed,
        "recognized": found,
        "missing_markers": missing,
        "unresolved": sorted(unresolved),
        "apply_ready": False,
    }
