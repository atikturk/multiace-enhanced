# Release notes — 1.99-enhanced.3 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Changed — the spool turns

While filament travels, the spool in the panel now turns with it: forward during a
load, backward during an unload. The spool icon is a side view (flanges left and right),
so rotation is drawn as horizontal winding lines travelling vertically. The previous
effect moved the texture sideways, which read as a pattern sliding rather than a spool
turning.

- 1.1 s loop, opposite directions for load and unload.
- Skipped when the system asks for reduced motion.
- Works for every spool in the panel, the ACE slot tiles and the dialogs.

## Verification

- `1921 passed, 1 skipped`.
- Animation checked in a headless browser: background offset advances downward on load
  and upward on unload, both at 1.1 s per cycle.
