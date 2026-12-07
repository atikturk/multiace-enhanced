# Release notes — 1.99-enhanced.5 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Added — the ACE as a box with round spools

The unit is now drawn the way the machine looks: four round spools under a translucent
lid, slot numbers above, material underneath, vents and the unit name on the body.

Round spools turn about their own axis, so this finally reads as a spool turning rather
than a texture sliding: loading spins them forward, unloading backward, and a ring
pulses around the spool that is moving. Click any spool to open the picker.

The slot tiles stay underneath with the weight, the source badge and the Load/Eject
buttons; their own spool art is hidden while the scene is on, so the card does not grow
taller than before.

Toggle: the ▣ button in the MMU header. The choice is remembered per browser and is on
by default.

## Verification

- `1921 passed, 1 skipped`.
- Headless browser: the scene renders once per unit, a spool group rotates 0° to 360°
  over 1.6 s when its slot is loading and back the other way when unloading.
