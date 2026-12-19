# MultiACE Enhanced — Snapmaker U1 + ACE Pro

An enhanced web interface and engine tuning for **Snapmaker U1** printers running the
**PAXX Extended Firmware** with a **decay71/multiACE** engine. The things you normally
open Mainsail or Fluidd for — file manager, machine configuration, logs, timelapse,
G-code preview — are served by the printer itself, in one page.

**Current release: `2.01`** — tested on PAXX 2.1.2 rolling `258e4ac` with a single ACE Pro
(Gen1). One ACE, four slots, four toolheads.

Two ways to install: the **full package** (engine, configuration and panel) or the **web
panel only**. Use the full package on a printer where multiACE is not installed yet.

## Install — full package (engine + panel)

On the printer, as `root` (the U1 ships without sudo):

```sh
cd /tmp
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v2.01/multiACE-Enhanced-2.01.tar.gz.sha256
sha256sum -c multiACE-Enhanced-2.01.tar.gz.sha256
tar xzf multiACE-Enhanced-2.01.tar.gz
bash multiACE-Enhanced-2.01/install.sh
```

The installer copies the Klipper modules, merges `extended/ace.cfg` (your values win),
adds the include to `printer.cfg`, installs the web panel and restarts the web service.
Reboot the printer, or run `/etc/init.d/S60klipper restart`, to load the new engine.

## Install — web panel only

On the printer, as `root` (the U1 ships without sudo):

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run      # downloads, verifies sha256, changes nothing
sh /tmp/install-web.sh                # backs up the current web folder, installs, restarts
```

Options: `--url URL` (install a specific archive), `--base DIR` (default
`/home/lava/multiace_web`), `--no-restart`, `--dry-run`.

Every run keeps a timestamped copy of the previous installation, so going back is one
command:

```sh
cp -a /home/lava/multiace_web.bak-<stamp> /home/lava/multiace_web
/etc/init.d/S98multiace-web restart
```

The installer never touches `printer_data/config`, never flashes firmware and never
changes Klipper sources. It replaces the web folder only.

## What you get

| Page | What it does |
|---|---|
| **Panel** | ACE slots, toolheads, filament colours, load/unload, RFID and Spoolman state |
| **Control centre** | Camera, console, temperature tiles and a 20-minute temperature chart |
| **Macros** | Every macro on the printer, grouped and searchable |
| **History** | Print history with filament and duration details |
| **G-code viewer** | Toolpath rendered in the browser, layer range, tool colours, travel and plate toggles |
| **Timelapse** | Recordings with cover thumbnails, search, multi-select delete, in-page player |
| **Spoolman** | Inventory manager and slot mapping against Spoolman |
| **Calibration** | Bowden-path calibration per MMU slot, with saved per-route values |
| **Settings** | Mode, Quad Replenish, Orca profile helper |
| **Diagnostics & logs** | Host load, MCU versions, service states, `klippy.log` / `moonraker.log` / web log viewer |
| **Machine** | Configuration files (browse, edit, upload, download, delete), endstop states, MCU link health |

Turkish, English, German and Chinese are bundled; the interface follows the printer's
language setting.

## Screenshots

![Panel — ACE slots, toolheads and filament state](docs/screenshots/01-panel.png)

*Panel: ACE slots, toolheads, filament colours and load/unload.*

| | |
|---|---|
| **Control centre** — camera, console, temperatures and a 20-minute chart<br>![](docs/screenshots/02-control.png) | **Macros** — every macro on the printer, grouped and searchable<br>![](docs/screenshots/03-macros.png) |
| **History** — past prints with filament and duration<br>![](docs/screenshots/04-history.png) | **G-code viewer** — toolpath, layers, tool colours, travel and plate<br>![](docs/screenshots/05-gcode.png) |
| **Timelapse** — recordings with covers, search and an in-page player<br>![](docs/screenshots/06-timelapse.png) | **Spoolman** — loaded spools and their slot mapping<br>![](docs/screenshots/07-spoolman-dashboard.png) |
| **Spoolman inventory** — full spool list, search and sync<br>![](docs/screenshots/08-spoolman-manager.png) | **Settings** — mode, Quad Replenish, Orca profile helper<br>![](docs/screenshots/09-settings.png) |
| **Diagnostics & logs** — host load, MCU versions, services, log viewer<br>![](docs/screenshots/10-diagnostics.png) | **Calibration** — bowden path per MMU slot<br>![](docs/screenshots/11-calibration.png) |
| **Machine** — config files, endstops and MCU link health<br>![](docs/screenshots/12-machine.png) | |

*All screenshots from the development printer (one ACE Pro Gen1, Turkish UI).*

## Compatibility

- **Tested:** PAXX 2.1.2 rolling `258e4ac`, one ACE Pro (Gen1), four toolheads.
- **Full package:** installs the Klipper modules (`extras/ace*.py`,
  `kinematics/extruder_ace.py`), merges `extended/ace.cfg`, adds the include to
  `printer.cfg` and installs the web panel. It does not flash firmware. A printer that
  already has a platform-managed multiACE (a `.multiace-managed` marker) is left alone;
  the installer refuses to overwrite it.
- **Web only:** the installer replaces `/home/lava/multiace_web` and restarts
  `S98multiace-web`. It does not change the ACE engine, Klipper or the firmware.
- Other firmware builds, multiple ACE units and PAXX 2.0 profiles are **not** validated
  with this release. See [migration notes](docs/PAXX21_MIGRATION_READINESS.md) before
  changing firmware.

## Machine tab and file safety

The Machine tab edits files under `printer_data/config`:

- every write and delete keeps `<name>.bak-<timestamp>` beside the original first;
- writes go through a temp file, `fsync` and an atomic rename, so a power cut cannot
  leave a half-written config;
- requests are confined to the config directory — `..` segments and symlinks pointing
  outside are refused;
- Klipper is **never** restarted automatically; the page asks you to reload instead.

## Version history

See [CHANGELOG.md](CHANGELOG.md). Highlights:

- `2.01` — first full-install package: engine, configuration and panel in one archive;
  engine hotfix for stock 2.2.0, Turkish catalog synced from the live panel.
- `1.99-enhanced.10` — brand line survives tags whose type field has no brand prefix.
- `1.99-enhanced.9` — brand and colour under every spool in the ACE scene.
- `1.99-enhanced.7` — coil rim and fill percentage under each spool.
- `1.99-enhanced.6` — the coil shrinks as the spool empties.
- `1.99-enhanced.5` — the ACE is drawn as a box with round spools that really turn.
- `1.99-enhanced.4` — spool strands travel with a highlight band, forward on load and back on unload.
- `1.99-enhanced.3` — the spool turns while filament loads or unloads.
- `1.99-enhanced.2` — Machine tab (config files, endstops, MCU links).
- `1.99-enhanced.1` — G-code viewer, timelapse, driver temperatures, temperature chart,
  first packaged release.

## Source of truth

The code lives in **[atikturk/multiACE](https://github.com/atikturk/multiACE)**, branch
`enhanced-1.99`. This repository carries the packaged release, the installer and the
documentation; `multiace_web/` here is the exact tree that goes into the archive.

Upstream: [decay71/multiACE](https://github.com/decay71/multiACE). Enhanced changes are
kept as a reviewable layer on top of it — see
[upstream provenance](docs/UPSTREAM_PROVENANCE.md).

## Field notes

Earlier work on the development printer, kept for reference:

- [Time To Close (TTC) during Z homing](docs/TTC_TIME_TO_CLOSE.md) and the
  [two-line toolhead patch](docs/patches/TTC_PAXX20_toolhead.patch)
- [Validation 2026-11-12](docs/VALIDATION_20261112.md) — cold-boot persistence and
  recovery archive verification
- [Persistence and recovery](docs/RECOVERY.md), [installation notes](docs/INSTALLATION.md)
- [PAXX technical brief](docs/PAXX_TECHNICAL_BRIEF.md)

## Android RFID NFC writer

A companion NFC writer for ACE Pro Gen1 tags is available as a separate pre-release:
[Android RFID NFC Writer v1.1.0-beta](../../releases/tag/android-rfid-20261106-preview)
(`app-debug.apk`, debug build, Turkish/English). Source is not in this repository yet.

## Credits

Built on the work of **PAXX**, **decay71** and **donkie**:

- [PAXX Extended Firmware](https://github.com/paxx12-snapmaker-u1/SnapmakerU1-Extended-Firmware)
- [decay71/multiACE](https://github.com/decay71/multiACE)
- [Spoolman](https://github.com/Donkie/Spoolman)

See [CREDITS.md](CREDITS.md). This is an independent community effort, not an official or
endorsed PAXX/decay71 release.

## License

GNU General Public License v3.0 — see [LICENSE](LICENSE). Preserve upstream copyright
notices and component-specific terms when redistributing.
