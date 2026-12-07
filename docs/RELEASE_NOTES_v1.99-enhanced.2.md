# Release notes — 1.99-enhanced.2 (2026-12-07)

Base: multiACE 1.99 (upstream `main` at `a0e9ddf`), verified on PAXX 2.1.2 rolling
`258e4ac` with one ACE Pro Gen1.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Added — Machine tab

The last Fluidd page the enhanced web was missing, so the printer can be run without
opening Mainsail or Fluidd at all.

- **Configuration files** — browse `printer_data/config` with sizes and dates, breadcrumb
  navigation, in-page editor with an unsaved-changes badge, upload, download and delete.
- **Write safety** — `<name>.bak-<timestamp>` before every write or delete, temp file +
  `fsync` + atomic rename, paths confined to the config directory, no automatic Klipper
  restart (the page asks for a reload).
- **Endstops** — X/Y/Z triggered/open plus the homed-axes line.
- **MCU links** — every `mcu*` object with firmware version, awake load, clock frequency,
  invalid bytes and retransmits.

## Unchanged

Logs (Klipper, Moonraker, Spoolman, web) stay in the diagnostics tab; host load and
service states are unchanged.

## Upgrade notes

The installer replaces `/home/lava/multiace_web` after copying it to
`/home/lava/multiace_web.bak-<stamp>` and restarts `S98multiace-web`. No configuration
file is touched.

## Verification

- `1914 passed, 1 skipped` (18 new tests for the machine endpoints).
- Installed and checked on the development printer: file list, endstop card, five MCU
  rows, upload and download.
