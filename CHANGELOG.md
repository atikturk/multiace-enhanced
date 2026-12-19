# Changelog

All notable changes to the MultiACE Enhanced web interface.
The base engine is [decay71/multiACE](https://github.com/decay71/multiACE); this file
covers only what Enhanced adds on top of it.

## 2.01 — 2026-12-19

First full-install release: engine, configuration and web panel in one package.

### Added

- **`multiACE-Enhanced-2.01.tar.gz`** — the complete installable package. One command
  (`bash install.sh`) copies the Klipper modules, merges `extended/ace.cfg` (existing
  values win), adds the include to `printer.cfg`, installs the web panel and restarts
  the web service. Verified on the development printer before publishing.

### Changed

- Engine version **2.01**. Carries the 2.0 backport (tag wait in `LOAD_HEAD`, tipform
  `loadtemp` ahead of the DB temperature, dryer minutes in the log) and the upstream
  `#299` sync (`unload_probe_speed`, quieter eject messages at the inlet).
- Turkish catalog synced from the validated live panel: 50 wording fixes (dashes,
  two retranslated labels) plus the 2.01 ACE2-Open restore hint.

### Fixed

- `MOVE_TO_MANUAL_CLEAN_NOZZLE_POSITION_<extruder>` is registered for stock 2.2.0
  `INNER_PAUSE WRAPHEAD=1` (only where the park block exists, as upstream).
- Flow K resets after a nozzle change when stock 2.2.0 provides
  `flow_calibrator.reset_calibrate_k`; older stock skips it silently.
- PARK no longer prints an `extruder -> extruder` switch line.

## 1.99-enhanced.10 — 2026-12-13

### Fixed

- **Brand disappeared for tags whose type field carries no brand prefix.**
  A 20-byte type field cannot hold `Filenta PLA Çikolata` (21 bytes), so the
  tag now keeps the full colour name (`PLA Çikolata`) and the brand in its own
  p10 field - which the printer firmware never reports. The scene line and the
  picker fall back to the bound spool's vendor, so `Filenta · Çikolata` shows
  again.
- The scene sub-line truncates at 20 characters instead of 17, so a normal
  `brand · colour` pair is no longer cut with an ellipsis.

## 1.99-enhanced.9 — 2026-12-13

### Added

- **Brand and colour under every spool in the ACE scene.** A second row now
  carries the tag's vendor and colour name (`Snapmaker · Siyah`, `Filenta ·
  Beyaz`). `Generic` and `Basic` placeholders are dropped, so the row appears
  only when it says something, and values longer than 17 characters are cut
  with an ellipsis.

### Changed

- The scene's `ACE n` caption moved from the bottom-right corner to the
  top-left, where it no longer collides with the fourth slot's new row.

## 1.99-enhanced.8 — 2026-12-07

### Fixed

- **A saved slot label no longer hides the tag.** When the printer did not know a
  brand or a sub-type it filled in `Generic` / `Basic`. Saving that dialog wrote the
  guess back as a slot label, and the label then sat in front of a readable chip: the
  dialog showed `Basic` while the tag said `Siyah`. A label that only repeats the
  printer's fallback is now ignored when a live tag read carries a real value. A
  deliberate correction (a real brand, a real sub-type such as `Matte`) still wins.

## 1.99-enhanced.7 — 2026-12-07

### Changed

- **Coil rim.** A thin light line traces the coil edge, so the level stays readable on
  black and grey filament, where the shade used to swallow it.
- **Fill percentage under each spool.** The material line now reads `PLA · 26 %`, taken
  from the same bound spool weight the tiles show in grams.

## 1.99-enhanced.6 — 2026-12-07

### Changed

- **The coil shrinks as the spool empties.** The winding radius in the ACE scene now
  follows the bound spool's remaining weight: a full spool reaches the flange, a nearly
  empty one is a thin ring on a wide hub. Unknown weight draws full; an empty slot shows
  the bare hub. The box stops being decoration and reads as a level gauge.

## 1.99-enhanced.5 — 2026-12-07

### Added

- **The ACE is drawn as a box with round spools.** Four round spools sit under a
  translucent lid, with slot numbers above and the material underneath. Round spools
  can turn about their own axis, so loading spins them forward and unloading spins them
  backward for real; a ring pulses around the spool while it moves. Click a spool to
  open the picker, exactly like a tile.
- The scene sits above the slot tiles, which keep the weight, badge and Load/Eject
  detail; their spool art is hidden while the scene is on so the card does not grow.
- Toggle is the ▣ button in the MMU header and is remembered per browser. Default on.

## 1.99-enhanced.4 — 2026-12-07

### Fixed

- **Spool turn direction restored.** The strands on this spool run vertically, so the
  sideways travel is the correct motion; `1.99-enhanced.3` had switched it to a vertical
  scroll and read as the texture jumping. Sideways travel is back, forward on load and
  backward on unload.
- **A highlight band now sweeps across the spool body** in the same direction as the
  strands. On a flat icon this is what sells a turning cylinder rather than a sliding
  texture; it loops seamlessly at any spool size and is skipped under reduced motion.

## 1.99-enhanced.3 — 2026-12-07

### Changed

- **The spool now turns while filament moves.** During a load the winding travels one
  way, during an unload the other way, so the panel reads like the ACE is actually
  pulling filament off a turning spool instead of sliding a pattern sideways. The
  spool icon is a side view (flanges left and right), so rotation is drawn as
  horizontal winding lines travelling vertically; the previous effect moved the
  texture horizontally and looked like a sliding texture.
- Loop is 1.1 s, opposite directions for load and unload, and the animation is skipped
  when the system asks for reduced motion.

## 1.99-enhanced.2 — 2026-12-07

### Added

- **Machine tab** — the last Fluidd page the enhanced web was missing, so the printer can
  be run without opening Mainsail or Fluidd at all:
  - Config file browser for `printer_data/config`: folders, sizes, modification dates,
    breadcrumb navigation, in-page editor with an unsaved-changes marker.
  - Upload, download and delete for single files. Every write or delete keeps a
    `<name>.bak-<timestamp>` copy beside the original first, writes go through a temp
    file + fsync (no NUL-filled files after a power cut), and Klipper is never restarted
    automatically - the banner asks for a reload instead.
  - Path safety: requests are confined to the config directory; `..` segments and
    symlinks that point outside are refused.
  - Endstop card (X/Y/Z triggered/open) and the homed-axes line.
  - MCU link table: name, firmware version, awake load, clock frequency, invalid bytes
    and retransmits per MCU (`mcu`, `mcu e0`..`e3`).
- Logs for Klipper, Moonraker, Spoolman and the web service were already in the
  diagnostics tab and are unchanged.

## 1.99-enhanced.1 — 2026-12-06

First packaged release. Base: multiACE 1.99 (upstream `main` at `a0e9ddf`), verified on
PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

### Added

- **G-code viewer tab** — lists the printer's g-code files, renders the toolpath in the
  browser (no server-side slicer), layer range sliders, tool colours, travel and plate
  toggles. The page is pinned to the window and the camera frames the plate against the
  real canvas size, so the model is on screen the moment a file opens.
- **Timelapse tab** — Moonraker's `timelapse` folder, videos only (the stills
  moonraker-timelapse writes become row thumbnails), search, multi-select delete and an
  in-page player that seeks through the file with HTTP Range.
- **Driver temperatures** — TMC2209/2240/5160 objects are discovered from Moonraker; each
  driver that reports a sensor gets a tile and a line on the temperature chart. Drivers
  without a sensor (Z on this machine) get no tile.
- **Temperature history chart** — bed, nozzle, chamber and driver lines over the last
  20 minutes, sampled every 5 s.

### Changed

- Temperature tiles pack four across, one tile per heater/driver.
- The control tab fits a 1080p window without scrolling: camera, print centre, console,
  temperature and motion cards share a three-column grid.

### Fixed

- Driver tiles were drawn twice when the state poll and the print-control call both
  reached the discovery before Moonraker answered.
- A reload while the G-code or Timelapse tab was open left the list empty.
- `en.json` lost the Enhanced tab names when upstream restructured its catalogue; the
  English and Turkish catalogues are now merged key by key against upstream 1.99.

## Notes

- The Turkish catalogue (`multiace/i18n/tr.json`) is the one part of this work that was
  sent upstream and merged ([PR #298](https://github.com/decay71/multiACE/pull/298)).
  Everything else in this repository is Enhanced-only.
- This is not an official multiACE or Snapmaker build. Version strings, the banner and
  the issue tracker are ours, so problems land here and not with the upstream authors.
