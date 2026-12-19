# AGENTS.md — multiACE Enhanced (bakımcı notları)

Bu depo: Snapmaker U1 + ACE Pro için multiACE Enhanced. Motor, yapılandırma ve web
paneli tek pakette yayınlanır. Bu dosya, yeni bir ajan oturumunun **ilk okuması** içindir.

## Durum (19.12.2026)

- Son yayın: **v2.01** (latest) — `multiACE-Enhanced-2.01.tar.gz` (tam kurulum) ve
  `multiace-enhanced-web.tar.gz` (web-only).
- Kaynak kod: `atikturk/multiACE`, dal `enhanced-1.99`, commit `70a49ca`.
  Geliştirme yazıcısındaki kod bu ağaçla birebir (app.js/index.html/main.py md5 doğrulandı).
- Geliştirme yazıcısı: `root@lava` (192.168.1.104), PAXX 2.1.2 rolling, bir ACE Pro (Gen1).
  Klipper: `Version 2.01 build=1541df8a`, panel `v2.01+1541df8a`, state ready.
- Yedek: `/userdata/recovery_packages/MultiACE_Enhanced_v2.01_1541df8a_20261219_175748_FULL_RECOVERY.tar.gz`
  (59 MB, sha256 `7b57fdde…`, manifest PASS).

## Kesin gerçekler — yeniden tartışma, yeniden analiz etme

1. Bizim derleme decay71'in birebir aynısı değil ve olmayacak. Upstream'den yalnız **sürüm
   farkları yama olarak** taşınır. ACE 2 daisy-chain kodu bilinçli olarak yok (tek ACE Pro).
2. `MULTIACE_VERSION` işlevsel değil (yalnız banner/panel etiketi). Web backend sürümü
   açılışta bir kez okur → `ace.py` değişince `S98multiace-web restart` şart.
3. U1 açılışı ~13 saniye; `S60klipper restart` sonrası en az **20 s** bekle.
4. Her release'e `multiace-enhanced-web.tar.gz` **eklenmeli** — `packaging/install-web.sh`
   adresi `releases/latest/download/` üzerinden çeker.

## Build / yayın

```sh
packaging/build-full-release.sh --version X --repo /path/to/multiACE
packaging/build-web-release.sh  --version X --repo /path/to/multiACE
```

Sonra release'e iki arşivi ve `.sha256` dosyalarını yükle. Tam kurulum paketi
`install.sh` içerir: motor + `ace.cfg` birleştirme + web + servis yeniden başlatma.

## Bekleyen iş

- Stok yazılım **2.2.0** gelince: flow-K sıfırlama ve `MOVE_TO_MANUAL_CLEAN` fiziksel testi.
- PAXX stabil sürümü çıkınca: yedekten dönüş, yeni upstream farklarını yama olarak taşıma.

## Çalışma kuralları

- Kullanıcı deneyimli; kanıt ister, tahmin değil.
- Yayın, sürüm değişikliği ve cihaza kurulum gibi geri dönüşü zor işlerden önce onay al.
- Token'ları sohbete yazdırma; secret kullan (`GH_PUSH_TOKEN`).
