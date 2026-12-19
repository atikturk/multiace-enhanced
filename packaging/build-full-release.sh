#!/bin/sh
# Build the full installable release: engine + configuration + Enhanced web.
#
#   packaging/build-full-release.sh --version 2.01 [--repo /workspace/multiACE] [--out dist]
#
# Produces dist/multiACE-Enhanced-<version>.tar.gz and its .sha256. The archive
# unpacks to multiACE-Enhanced-<version>/ with the complete multiACE tree and an
# install.sh wrapper, so the user runs one command after extracting it.
set -eu

version=""
repo="$(cd "$(dirname "$0")/.." && pwd)"
out="dist"

while [ $# -gt 0 ]; do
  case "$1" in
    --version) version="$2"; shift 2 ;;
    --repo)    repo="$2";    shift 2 ;;
    --out)     out="$2";     shift 2 ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

[ -n "$version" ] || { echo "--version is required" >&2; exit 2; }
[ -f "$repo/multiace/install_multiace.sh" ] || { echo "not a multiACE checkout: $repo" >&2; exit 2; }

name="multiACE-Enhanced-$version"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

root="$stage/$name"
mkdir -p "$root"
cp -a "$repo/multiace" "$root/multiace"
find "$root" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$root" -name '*.pyc' -delete
find "$root" -name '*.pre20*' -delete

cat > "$root/install.sh" <<'EOS'
#!/bin/sh
# Install multiACE Enhanced on this printer: engine, configuration and web panel.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
exec bash "$here/multiace/install_multiace.sh" --install-web "$@"
EOS
chmod +x "$root/install.sh"

cat > "$root/README.md" <<EOS
# multiACE Enhanced $version — Snapmaker U1 + ACE Pro

Engine, configuration and the Enhanced web panel in one package, built on
decay71/multiACE. Installs over the PAXX extended firmware; no firmware flash.

## Requirements

- Snapmaker U1 running PAXX extended firmware (tested on 2.1.2)
- one ACE Pro (Gen1) on the RS485 link
- SSH access as root (the U1 has no sudo)

## Install

\`\`\`sh
cd /tmp
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v$version/$name.tar.gz
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v$version/$name.tar.gz.sha256
sha256sum -c $name.tar.gz.sha256
tar xzf $name.tar.gz
bash $name/install.sh
\`\`\`

The installer copies the Klipper modules, merges \`extended/ace.cfg\` (your
values win), adds the include to \`printer.cfg\`, installs the web panel and
restarts both services. Every replaced file is kept next to the original with
a \`.bak-<stamp>\` suffix.

Open the panel at \`http://<printer-ip>:7126\`.

## Verify

\`\`\`sh
grep "Version" /oem/klippylogs/klippy.log | tail -1     # [multiACE] Version $version
curl -s http://127.0.0.1:7126/api/version               # {"web":"$version...
\`\`\`

## Uninstall

\`\`\`sh
bash $name/multiace/uninstall_multiace.sh
\`\`\`

## Notes

- One ACE Pro, four slots, four toolheads. Multiple ACE units are not validated.
- The panel ships Turkish, English, German and Chinese; it follows the printer
  language setting.
- Spoolman integration expects the Spoolman service PAXX installs (port 7912);
  without it the panel still runs, the inventory pages stay empty.

## Türkçe

\`\`\`sh
cd /tmp
curl -fsSLO https://github.com/atikturk/multiace-enhanced/releases/download/v$version/$name.tar.gz
tar xzf $name.tar.gz
bash $name/install.sh
\`\`\`

Kurulum motoru, \`ace.cfg\` ayarlarını (mevcut değerler korunur) ve web panelini
kurar; iki servisi yeniden başlatır. Panel: \`http://<yazici-ip>:7126\`.
Eski dosyalar \`.bak-<zaman>\` uzantısıyla saklanır.
EOS

( cd "$stage" && find "$name" -type f -print0 | sort -z | xargs -0 sha256sum > "$name/SHA256SUMS" )

mkdir -p "$out"
( cd "$stage" && tar czf "$OLDPWD/$out/$name.tar.gz" "$name" )
( cd "$out" && sha256sum "$name.tar.gz" > "$name.tar.gz.sha256" )

echo "package: $out/$name.tar.gz"
cat "$out/$name.tar.gz.sha256"
