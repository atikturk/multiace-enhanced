# MultiACE Enhanced — Installation Guide

This guide covers the full package (engine + configuration + web panel) and the
web-only package. It is written for a Snapmaker U1 running PAXX extended firmware
with one ACE Pro (Gen1).

## Validation status

| Path | Status |
|---|---|
| Full package over an existing multiACE install (PAXX 2.1.2) | Tested on the development printer, v2.01 |
| Web-only package | Tested with `--dry-run` and a live install |
| Full package on stock firmware with no multiACE | Implemented, **not yet validated on hardware** |
| `uninstall_multiace.sh` | **Not yet rehearsed on hardware** |

The tested upgrade path is the one used for the v2.01 release. The clean-install
path uses the same script: it creates `extended/`, writes a fresh `ace.cfg`, adds
the include to `printer.cfg` and backs up the stock Klipper files. Treat it as
expected to work until it has been run on a stock U1.

## Requirements

- Snapmaker U1 with PAXX extended firmware (tested on 2.1.2)
- One ACE Pro (Gen1) on the RS485 link; four slots, four toolheads
- SSH access as `root` (the U1 ships without `sudo`)
- Internet access from the printer for the release download and Python packages
- A full recovery archive and a copy of `printer_data/config`
- The printer idle: do not install while a print is running

## Before you start

Take a backup first. If the recovery script is installed:

```sh
SPOOLMAN_APP=/userdata/apps/spoolman-restore/home/lava/spoolman \
  sh /oem/multiace_persist/recovery/make_full_recovery.sh --run
```

If it is not, at minimum archive the configuration:

```sh
mkdir -p /userdata/backups
tar czf /userdata/backups/printer_data-config-$(date +%Y%m%d-%H%M%S).tar.gz \
  /home/lava/printer_data/config
```

Check that nothing is printing:

```sh
curl -s http://127.0.0.1:7125/printer/print_stats
```

The install is safe while the panel runs, but do not restart Klipper during a
print.

## Install — full package (tested upgrade path)

On the printer, as `root`:

```sh
cd /tmp
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz.sha256
sha256sum -c multiACE-Enhanced-2.01.tar.gz.sha256
tar xzf multiACE-Enhanced-2.01.tar.gz
bash multiACE-Enhanced-2.01/install.sh
```

The installer:

- copies the Klipper extras and the `extruder_ace.py` kinematics module;
- merges `extended/ace.cfg` so existing values win, keeping a timestamped backup;
- adds exactly one `[include extended/ace.cfg]` at the end of the regular config,
  before Klipper's `SAVE_CONFIG` block;
- swaps the stock `filament_feed.py`, `filament_switch_sensor.py` and
  `extruder.py` for the ACE versions, keeping `_pre_multiace.py` backups;
- installs the web panel and its init script;
- creates `/oem/.debug` if it is missing, so the Klipper files survive a reboot.

It does not flash firmware and does not reboot the printer.

Reboot when the script finishes:

```sh
reboot
```

A U1 boot takes about 13 seconds. After `/etc/init.d/S60klipper restart`, wait at
least 20 seconds before checking state; at 12 seconds Klipper can still report
`startup`.

## Install — clean stock printer (not yet hardware-validated)

Use the same commands as the full package. On a printer without multiACE the
script additionally:

- creates `/home/lava/printer_data/config/extended/` if it is missing;
- writes a fresh `ace.cfg` from the shipped defaults;
- backs up the stock `filament_feed.py`, `filament_switch_sensor.py` and
  `extruder.py` before swapping them.

Verify the two critical results:

```sh
grep -n '^\[include extended/ace.cfg\]' /home/lava/printer_data/config/printer.cfg
ls -l /home/lava/printer_data/config/extended/ace.cfg /oem/.debug
```

Known gap: if `printer.cfg` is missing or the include cannot be written, the
installer logs a warning and continues. Klipper will then not load `[ace]`.
Check the lines above and add the include manually before rebooting.

Known gap: if `/oem/.debug` is missing and cannot be created, the install looks
correct but the Klipper-side files are wiped on the next boot. The installer
repeats this warning at the end; do not ignore it.

## Install — web panel only

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run      # downloads, verifies sha256, changes nothing
sh /tmp/install-web.sh                # backs up the current web folder, installs, restarts
```

Options: `--url URL`, `--base DIR` (default `/home/lava/multiace_web`),
`--no-restart`, `--dry-run`. Every run keeps a timestamped copy of the previous
installation.

## Verify

```sh
grep '\[multiACE\] Version' /oem/klippylogs/klippy.log | tail -1
curl -s http://127.0.0.1:7126/api/version
curl -s http://127.0.0.1:7125/printer/info
```

Expected on v2.01:

- `klippy.log` reports `Version 2.01`;
- `/api/version` reports `2.01+<build>`;
- Klipper reports `"state": "ready"`;
- four extruders are reported;
- the panel opens at `http://<printer-ip>:7126/` (and `/multiace/`).

If `ace.py` changed but the panel still shows the old version, restart the web
service; the backend caches the version at startup:

```sh
/etc/init.d/S98multiace-web restart
```

## Uninstall

```sh
bash multiACE-Enhanced-2.01/multiace/uninstall_multiace.sh
```

The script restores the stock Klipper files from the `_pre_multiace.py` backups,
removes the multiACE modules, `ace.cfg`, the web folder, the init scripts, the
udev rule and the `[include extended/ace.cfg]` line, then stops the services.
Reboot afterwards.

Before uninstalling:

- unload filament from the toolheads; the script warns if heads are registered
  as loaded and asks for confirmation (or accepts `--force`);
- note that it removes `/home/lava/multiace_web` entirely;
- note that it deletes `ace_pre_multiace.cfg`, so a pre-existing `ace.cfg` is
  not restored;
- note that it leaves `/oem/.debug` in place;
- if the `_pre_multiace.py` backups are missing (partial install), the script
  warns and may leave ACE versions of `filament_feed.py` etc. in place. Check
  the result and restore from the recovery archive if needed.

This path has not yet been rehearsed on hardware.

## Rollback

- Web only: `cp -a /home/lava/multiace_web.bak-<stamp> /home/lava/multiace_web && /etc/init.d/S98multiace-web restart`
- Configuration: use `ace.cfg.bak-<stamp>` or `ace_pre_multiace.cfg` next to the
  active file.
- Full recovery: follow `docs/RECOVERY.md`. Archive integrity checks have passed,
  but a real restore/rollback rehearsal is still outstanding.
- Firmware: the installer never flashes firmware. Do not flash firmware as part
  of an install or uninstall.

## Troubleshooting

| Symptom | Check |
|---|---|
| Klipper halts with `Section 'ace' is not a valid config section` | `/oem/.debug` missing or the overlay was wiped; create it, reboot, check `klippy.log` |
| Panel blank or 502 | `/etc/init.d/S98multiace-web status`, `/home/lava/printer_data/logs/multiace_web.log` |
| Include not loaded | `grep -n 'extended/ace.cfg' printer.cfg`; the include must be before `SAVE_CONFIG` |
| Old panel version after an engine change | `/etc/init.d/S98multiace-web restart` |
| `pip3` dependencies missing | run the requirements install as `lava`; see `multiace_web/backend/requirements.txt` |
| Install aborted with "Target directory not found" | stock Klipper layout differs; check `/home/lava/klipper/klippy/{extras,kinematics}` |

## Known limitations

- One ACE Pro only. ACE 2 daisy-chain code is intentionally absent.
- PAXX 2.2.0 flow-K reset and `MOVE_TO_MANUAL_CLEAN` still need a physical test.
- Clean-install and uninstall paths still need a hardware rehearsal.

## Türkçe özet

```sh
cd /tmp
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz.sha256
sha256sum -c multiACE-Enhanced-2.01.tar.gz.sha256
tar xzf multiACE-Enhanced-2.01.tar.gz
bash multiACE-Enhanced-2.01/install.sh
reboot
```

Kurulum motoru, `ace.cfg` ayarlarını (mevcut değerler korunur) ve web panelini
kurar; firmware yazmaz. Panel: `http://<yazici-ip>:7126/`.

Önemli: temiz (multiACE kurulu olmayan) yazıcıda kurulum henüz gerçek cihazda
denenmedi. Kurulumdan sonra `printer.cfg` içinde `[include extended/ace.cfg]`
satırını ve `/oem/.debug` dosyasını kontrol edin. Kaldırma betiği de henüz cihazda
prova edilmedi; kaldırmadan önce filamenti boşaltın ve yedek alın.
