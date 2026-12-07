# Release notes — 1.99-enhanced.7 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

This is the frozen version until PAXX 2.1.2 lands.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Changed

- **Coil rim.** A thin light line traces the coil edge, so the level stays readable on
  black and grey filament, where the shade used to swallow it.
- **Fill percentage under each spool.** The material line now reads `PLA · 26 %`, taken
  from the same bound spool weight the tiles show in grams.

## Verification

- `1921 passed, 1 skipped`.
- Headless browser against a mock with 264 / 584 / 912 / 778 g bound spools: radii
  16.9 / 23.0 / 29.3 / 26.8 and labels `PLA · 26 %`, `PLA · 58 %`, `PLA · 91 %`,
  `PLA · 78 %`.
