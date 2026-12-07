#!/bin/sh
# MultiACE Enhanced web installer, run on the Snapmaker U1.
#
#   curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh | sh
#
# Options (also work with `sh install-web.sh <option>`):
#   --url URL      archive to install (default: the latest GitHub release)
#   --base DIR     web folder to update (default: /home/lava/multiace_web)
#   --no-restart   copy the files but leave the service alone
#   --dry-run      download and verify, change nothing
#
# Every run keeps a timestamped copy of the old folder, so going back is
#   cp -a /home/lava/multiace_web.bak-<stamp> /home/lava/multiace_web
set -eu

url="https://github.com/atikturk/multiace-enhanced/releases/latest/download/multiace-enhanced-web.tar.gz"
base="/home/lava/multiace_web"
restart=1
dry=0

while [ $# -gt 0 ]; do
  case "$1" in
    --url)  url="$2";  shift 2 ;;
    --base) base="$2"; shift 2 ;;
    --no-restart) restart=0; shift ;;
    --dry-run) dry=1; shift ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

say() { printf '%s\n' "$*"; }
die() { printf 'HATA: %s\n' "$*" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

say "1/5  paket indiriliyor"
curl -fsSL "$url" -o "$tmp/web.tar.gz" || die "indirilemedi: $url"
if curl -fsSL "$url.sha256" -o "$tmp/web.tar.gz.sha256" 2>/dev/null; then
  expected="$(cut -d' ' -f1 "$tmp/web.tar.gz.sha256")"
  actual="$(sha256sum "$tmp/web.tar.gz" | cut -d' ' -f1)"
  [ "$expected" = "$actual" ] || die "sha256 uyuşmuyor (indirme bozuk)"
  say "     sha256 doğru: $actual"
else
  say "     uyarı: .sha256 bulunamadı, bütünlük doğrulanamadı"
fi

say "2/5  arşiv açılıyor"
tar -xzf "$tmp/web.tar.gz" -C "$tmp" || die "arşiv bozuk"
[ -d "$tmp/multiace_web/backend" ] || die "arşivde multiace_web/backend yok"
new_version="$(cat "$tmp/multiace_web/VERSION" 2>/dev/null || echo "?")"
say "     sürüm: $new_version"

say "3/5  mevcut kurulum yedekleniyor"
stamp="$(date +%Y%m%d-%H%M%S)"
if [ -d "$base" ]; then
  cp -a "$base" "$base.bak-$stamp" || die "yedek alınamadı: $base"
  say "     yedek: $base.bak-$stamp"
else
  say "     $base yok, sıfırdan kurulacak"
  mkdir -p "$base"
fi

if [ "$dry" = 1 ]; then
  say "4/5  --dry-run: dosyalar kopyalanmadı"
  exit 0
fi

say "4/5  dosyalar kopyalanıyor"
cp -a "$tmp/multiace_web/." "$base/" || die "kopyalama başarısız"
find "$base" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
sync

if [ "$restart" = 1 ] && [ -x /etc/init.d/S98multiace-web ]; then
  say "5/5  servis yeniden başlatılıyor"
  /etc/init.d/S98multiace-web restart || die "servis başlatılamadı; geri dön: cp -a $base.bak-$stamp $base"
  sleep 4
  if curl -fsS -o /dev/null "http://127.0.0.1:7126/"; then
    say "     servis yanıt veriyor"
  else
    say "     uyarı: servis yanıt vermedi, geri dönmek için:"
    say "       cp -a $base.bak-$stamp $base && /etc/init.d/S98multiace-web restart"
  fi
else
  say "5/5  servis yeniden başlatılmadı"
fi

say ""
say "Kurulum tamam: $new_version"
say "Tarayıcıda Ctrl+Shift+R ile sayfayı yenile."
say "Geri dönmek için: cp -a $base.bak-$stamp $base && /etc/init.d/S98multiace-web restart"
