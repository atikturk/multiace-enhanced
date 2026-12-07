# Release notes — 1.99-enhanced.6 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Changed — the coil shrinks as the spool empties

The winding radius in the ACE scene now follows the bound spool's remaining weight. A
full spool fills the flange; a nearly empty one is a thin ring on a wide hub. The shade
and the highlight arc scale with it, so the turning stays believable at any level.

- unknown weight (no spool bound): drawn full, as before;
- empty slot: bare hub, dimmed;
- the change only touches the drawing, not the weight maths the tiles already use.

## Verification

- `1921 passed, 1 skipped`.
- Headless browser: the four spools rendered at radius 31 / 24 / 17 / 12 for 100 / 62 /
  26 / 0 percent, with the hub and flange unchanged.
