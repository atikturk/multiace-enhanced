# Release notes — 1.99-enhanced.8 (2026-12-07)

Base: multiACE 1.99, verified on PAXX 2.1.2 rolling `258e4ac` with one ACE Pro Gen1.

## Install or upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh
sh /tmp/install-web.sh --dry-run
sh /tmp/install-web.sh
```

## Fixed

- **The tag wins over the printer's guess.** The printer fills in `Generic` when it
  does not know a brand and `Basic` when it does not know a sub-type. Saving the slot
  dialog wrote those guesses back as a slot label, and the label then covered a
  readable chip: the dialog showed `Basic` while the tag said `Siyah`, `Beyaz` or `Ten`.
  A label that only repeats the printer's fallback is now ignored when a live tag read
  carries a real value, so the panel shows what the chip says. A deliberate correction
  (a real brand, or a real sub-type such as `Matte`) still wins.

## Verification

- `1918 passed, 1 skipped` in the full suite, plus 4 new tests in
  `tests/unit/test_tag_beats_fallback_label.py`.
- Checked against the live slot dump from the printer: slots with a `Snapmaker/Generic`
  + `Basic` label over a `Filenta` tag now report the tag's brand and sub-type.
