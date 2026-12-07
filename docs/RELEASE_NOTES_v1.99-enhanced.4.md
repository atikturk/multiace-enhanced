# Release notes — 1.99-enhanced.4 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Fixed — spool turn

`1.99-enhanced.3` scrolled the winding vertically. The strands on this spool run
vertically, so sideways travel is the right motion; that is restored. Loading pulls the
surface one way, unloading the other.

On top of the strands a soft highlight band sweeps across the spool body in the same
direction. On a flat icon that band is what makes the cylinder read as turning rather
than as a texture sliding. It repeats every spool width, so it loops without a seam at
any size, and it is skipped when the system asks for reduced motion.

## Verification

- `1921 passed, 1 skipped`.
- Headless browser: strand offset advances right on load and left on unload, the band
  follows the same direction, both at 1.6 s per cycle.
