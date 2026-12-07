#!/bin/sh
# Build the web release archive from a multiACE checkout.
#
#   packaging/build-web-release.sh --version 1.99-enhanced.1 [--repo /workspace/multiACE]
#
# Produces dist/multiace-enhanced-web-<version>.tar.gz and its .sha256.
# The archive unpacks straight over the printer's multiace_web folder, so the
# installer only has to extract it.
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
[ -d "$repo/multiace/web/backend" ] || { echo "not a multiACE checkout: $repo" >&2; exit 2; }

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

mkdir -p "$stage/multiace_web"
for part in backend frontend; do
  cp -a "$repo/multiace/web/$part" "$stage/multiace_web/$part"
done
cp -a "$repo/multiace/i18n" "$stage/multiace_web/i18n"
find "$stage" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$stage" -name '*.pyc' -delete
printf '%s\n' "$version" > "$stage/multiace_web/VERSION"
printf '%s\n' "$version" > "$stage/VERSION"

name="multiace-enhanced-web-$version"
mkdir -p "$out"
tar -czf "$out/$name.tar.gz" -C "$stage" VERSION multiace_web

# GitHub serves releases/latest/download/<asset>, so the release also carries
# a version-independent name for the installer to point at.
cp "$out/$name.tar.gz" "$out/multiace-enhanced-web.tar.gz"
( cd "$out" && sha256sum "$name.tar.gz" > "$name.tar.gz.sha256" )
( cd "$out" && sha256sum "multiace-enhanced-web.tar.gz" \
    > "multiace-enhanced-web.tar.gz.sha256" )

echo "built $out/$name.tar.gz"
echo "       $out/multiace-enhanced-web.tar.gz (stable name for releases/latest)"
cat "$out/$name.tar.gz.sha256"
