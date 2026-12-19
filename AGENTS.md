# multiACE Enhanced — çalışma notları

Snapmaker U1 (root@lava, 192.168.1.104) + ACE Pro V1 üzerinde decay71/multiACE tabanlı
"Enhanced" sürümün bakımı. Kullanıcı Linux bilmiyor: **tek seferde tek komut**, komutun
başında nerede çalışacağı yazar (`[U1-SSH]`, `[WSL]`, `[PC]`), kullanıcı çıktıyı yapıştırır.
İlk adım her zaman salt-okunur.

> ## ⚠ AKTİF KONU — 19.12.2026 (v2.01 yayını)
>
> **Konu:** Snapmaker U1 + 1 adet ACE Pro için multiACE **Enhanced** — web paneli, motor
> ve halka açık yayın. Başka yüzey yok.
>
> **Kaldığımız yer:** **v2.01 GitHub'da yayınlandı** (`atikturk/multiace-enhanced`,
> latest) ve cihazda tam kurulumla test edildi. Bekleyen tek iş: stok yazılım 2.2.0
> gelince yapılacak fiziksel test.
>
> **Yeni oturumda ilk `DEVIR_NOTU.md` dosyasını oku** — kısa, kesin gerçekler ve tuzaklar.
>
> **Konu dışı — açma, devam ettirme:** HelixScreen C++ GUI (`ui_ams_mini_status.cpp`,
> `/usr/bin/gui`, WSL ARM64 çapraz derleme, V2–V5 test ikilileri, DRM keepalive), yeni
> ürün/sürüm fikirleri, depodaki eski dalları veya arşivi tarayıp "burada bir iş var"
> diye yeni konu açmak. Arşivde bir konunun dosyası bulunması açık iş demek değildir.
>
> **Kural:** Kullanıcı konu adı vermezse kaldığımız yerden devam et. Konu değişecekse
> kullanıcı açıkça söyler; sormadan değiştirme. Yeni konu açmadan önce tek satır onay al:
> "Şu an X üzerindeyiz; Y'ye geçelim mi?" Tam metin:
> `hafiza/MultiACE_Enhanced_Teknik_Hafiza_20261206/00_AI_HAFIZA/00_AKTIF_KONU.md`

## HAFIZA — yeni oturumda ilk buraya bak

Kalıcı teknik hafıza: `/workspace/project/hafiza/MultiACE_Enhanced_Teknik_Hafiza_20261206/`
(yedeği: `/workspace/project/MultiACE_Enhanced_Teknik_Hafiza_20261206.zip`). Kullanıcının kendi kurduğu,
D1/D2/D3 kanıt seviyeli arşiv. Yeni bilgi eklerken bu yapıyı kullan; ayrı dosya düzeni icat etme.

Okuma sırası:

0. `00_AI_HAFIZA/00_AKTIF_KONU.md` — **aktif konu, kaldığımız yer, konu dışı listesi**
1. `00_AI_HAFIZA/00_ILK_OKU.md` — çalışma kuralları, sürüm adları, 13 ankraj
2. `00_AI_HAFIZA/01_GUNCEL_DURUM_20261207.md` — canlı durum (D1, en güncel)
3. `00_AI_HAFIZA/02_KONU_YONLENDIRICI.md` — belirti → belge tablosu
4. Konuya özel `01_TEKNIK_COZUMLER/*.md`

Oturum sonunda: yeni bulguyu ilgili klasöre yaz, `01_GUNCEL_DURUM_*.md`'yi güncelle,
`DOSYA_SHA256_*.txt`'yi yenile, zip'i tekrar üret.

## ACE SAHNESİ — marka · renk satırı (1.99-enhanced.9, 13.12.2026)

- Makara altında 2. satır: `marka · renk` (`sceneSlotSub()`), `Generic/Basic`
  gizli, 17 karakterde `…`. `ACE n` yazısı sol üste taşındı.
- Ayrıntı + sahne geometrisi: `01_TEKNIK_COZUMLER/ACE_SAHNE_MARKA_RENK.md`.
- Fork commit `127e6db`, ürün commit `0681953` + `726e19a` (yerel; GitHub'a
  push edilemedi — token salt-okunur).
- **1.99-enhanced.10:** etiket type alanı 20 bayt; `Filenta PLA Çikolata` (21)
  sığmadığı için marka p10'da kalır, pano markayı **bağlı makaranın vendor**'ından
  tamamlar. Kotlin yazıcı (`MainActivity.kt`) artık önce `malzeme+renk` yazıyor
  (19 bayt sınırı). Fork `0a5fc04`, ürün `886729d`.

## MOTOR 2.0 YAMASI — 13.12.2026 (uygulandı)

- Yazıcıdaki motor **bizim özel derleme**: `1.99-pre`, build `c81e4aba`,
  `_update_repo=atikturk/multiace-enhanced`. Resmi decay71 2.0 değil.
- 2.0'ın 3 düzeltmesi **yamalandı**: `ace.py` (etiket beklemesi, kurutucu dakika),
  `ace_swap.py` (`loadtemp` zinciri). Yedekler `.pre200-20261213-130450`.
- **Yeniden başlatma:** `/etc/init.d/S60klipper restart`. `systemctl` yok; Moonraker
  `printer/restart` sadece firmware restart (Python yenilenmez); Moonraker
  `machine/services/restart` 400 veriyor. Ayrıntı:
  `01_TEKNIK_COZUMLER/U1_MOTOR_GUNCELLEME_2.0.md`.
- Klipper PID 22719 ile ready. Fonksiyonel test bekliyor (sonraki yüklemede 3 s kazanç).

## MOTOR 2.01 YAMASI — 19.12.2026 (uygulandı)

- Upstream `v2.00 → v2.01`: işlevsel tek dosya `kinematics/extruder_ace.py` (+85);
  web değişiklikleri yalnız **ACE2 firmware yükleme** ekranı. `v2.01 → v2.01.1`
  sadece `ace_protocol_ace2k.py` (ACE 2 daisy-chain) → **bilerek atlandı**.
- 6 yama: flow-K sıfırlama ×2, PARK sessizliği, WRAPHEAD komut kaydı,
  `_reset_flow_k()` yardımcısı, `cmd_MOVE_TO_MANUAL_CLEAN_NOZZLE_POSITION` gövdesi.
  Yedek `extruder_ace.py.pre201-20261219-160708`; araç `dl2/apply_2_01_fix.py`.
- `MOVE_TO_MANUAL_CLEAN_NOZZLE_POSITION_*` bu makinede **kaydolmaz**: blok
  `xy_park_position` tanımlıysa çalışıyor, burada tanımlı değil (upstream'de de aynı).
  Etkili olanlar: flow-K sıfırlama (stok 2.2.0'da) ve PARK'ta satır basılmaması.
- `MULTIACE_VERSION` **"2.01"** yapıldı (yedek `ace.py.pre201v-20261219-162204`); kodda sürüm
  karşılaştırması yok, yalnız log/panel etiketi. Banner: `Version 2.01 build=c81e4aba core=5b53b97`.
  Panel başlığı canlı `ace.py`'den okunur ve modül düzeyinde önbelleklenir →
  `ace.py` değişince **`/etc/init.d/S98multiace-web restart` şart** (`/api/version` = `2.01+c81e4aba`).
  `/home/lava/multiace_web/VERSION` (`1.99-enhanced.9`) web paketinin yayın damgasıdır, çalışma
  anında okunmaz; motor sürümüyle karıştırılmaz.
  Web i18n anahtarı `ui.config.acefw_open_restore_hint` depo (commit `4cdc2a7`) ve cihaz
  (`/home/lava/multiace_web/i18n/{en,tr}.json`) kataloglarına eklendi.
- Klipper `S60klipper restart` → PID 9148, state ready. Ayrıntı:
  `01_TEKNIK_COZUMLER/U1_MOTOR_GUNCELLEME_2.0.md` § "2.01 geçişi".
- **U1 açılışı ~13 saniye.** `S60klipper restart` sonrası en az **20 s** bekle, sonra
  `printer/info` ve `klippy.log` kontrol et; 12 s'de hâlâ `startup` görünür.

## ÜRÜN YAYINI — v2.01 (19.12.2026)

- **Kaynak ağacı:** `/workspace/multiACE`, dal `enhanced-1.99`, commit `70a49ca`.
  Cihazdaki kod bu ağaçla birebir (app.js/index.html/main.py md5 eşleşti).
  WSL `~/multiace-web-tr` / `enhanced-2.0-web-tr` **başka bir hat** — cihazla uyuşmuyor,
  yayın kaynağı değil.
- **Release:** `atikturk/multiace-enhanced` **v2.01** (latest). Varlıklar:
  `multiACE-Enhanced-2.01.tar.gz` (1.7 MB, sha256 `e280f2cd…`) + web-only paket
  `multiace-enhanced-web.tar.gz` (906 KB).
- **Kurulum:** `tar xzf` → `bash multiACE-Enhanced-2.01/install.sh` (motor + ace.cfg merge
  + web) → `/etc/init.d/S60klipper restart` → 20 s bekle (U1 toplanması 13 s).
- **Cihaz testi:** bu arşivle tam kurulum yapıldı → `Version 2.01 build=1541df8a core=6bbd4ca`,
  ready, 4 extruder raporluyor. Cihaz artık depo derlemesinde (eski `c81e4aba` değil).
- **Kural:** her release'e `multiace-enhanced-web.tar.gz` **eklenmeli** —
  `packaging/install-web.sh` `releases/latest/download/` üzerinden çekiyor.
- **Build:**
  `packaging/build-full-release.sh --version X --repo /workspace/multiACE` ve
  `packaging/build-web-release.sh --version X --repo /workspace/multiACE`.
- Depo açıklaması + 9 topic ayarlandı (PAT'e Administration izni eklendi, 19.12).
  Açıklama: "multiACE Enhanced for Snapmaker U1 + ACE Pro: engine, configuration and web
  panel in one installable package (PAXX extended firmware)."
- **Yayın sonrası yedek (19.12 17:57):**
  `/userdata/recovery_packages/MultiACE_Enhanced_v2.01_1541df8a_20261219_175748_FULL_RECOVERY.tar.gz`
  — 59 MB, sha256 `7b57fdde…`, manifest PASS (5780 dosya), 11 kritik Klipper dosyası +
  Spoolman + RFID 4/4 doğrulandı. Bu, **v2.01 yayın sürümünün** yedeği.

## SÜRÜM STRATEJİSİ — kullanıcı kararı (19.12.2026)

- Bizim derleme decay71'in **birebir aynısı hiçbir zaman olmayacak**; kendimize özgü özel
  derlemelerimiz var (ör. ACE 2 daisy-chain çıkarılmış).
- multiACE güncellemelerinde yalnızca **sürüm farklarını** mevcut çalışan motorumuza
  **yama** olarak uygularız. Tam merge yapılmaz (çıkarılan kodu geri getirir).
  - 2.0 → 3 yama (`ace.py`, `ace_swap.py`), 13.12.2026
  - 2.01 → 6 yama (`kinematics/extruder_ace.py`), 19.12.2026
  - 2.01.1 → yalnız ACE 2 protokolü, **atlandı**
- **Kökten değişim PAXX tarafında olur.** PAXX stabil sürüm yayınlandığında her şey
  sıfırlanır; o an **mevcut hâlin kopyasından geri dönüş** yapılır, sıfırdan kurulum değil.
- Bu yüzden: her motor değişikliğinden önce yedek + sha256 manifest alınır; yama betikleri
  tekrar uygulanabilir hâlde saklanır (`dl2/apply_2_0_fix.py`, `dl2/apply_2_01_fix.py`).
- Sürüm etiketi motorda `MULTIACE_VERSION`, panelde canlı `ace.py`'den okunur; web paket
  damgası (`/home/lava/multiace_web/VERSION`) ayrıdır.
- **19.12.2026 yedekleri (2.01 hâli):**
  - Tam kurtarma: `/userdata/recovery_packages/MultiACE_Enhanced_v2.01_c81e4aba_20261219_171408_FULL_RECOVERY.tar.gz`
    (59 MB, sha256 `d98c3550…`, V3.2 betiği `--run`, tüm doğrulamalar PASS).
  - Hızlı motor+web tar'ı: `/userdata/backups/multiace-2.01-20261219-171052.tar.gz`
    (7.1 MB, sha256 `6ad980ae…`, manifest `.manifest.txt`).
  - Betik: `SPOOLMAN_APP=/userdata/apps/spoolman-restore/home/lava/spoolman sh /oem/multiace_persist/recovery/make_full_recovery.sh --check|--run`

## BEKLEYEN İŞ — kullanıcı onaylı, "sırası gelince" (07.12.2026)

- **DIY kapak + LED + step driver fanı.** Plan hazır, uygulanmadı. Ayrıntı:
  `01_TEKNIK_COZUMLAR/U1_KAPAK_LED_VE_FAN_MODU.md`. Özet: kapak algılama **10k FLAG2↔GND**,
  12 V LED + LM2596 (giriş 1000 µF), egzoz kanalı %100 on/off (LM2596 için en temiz),
  step driver fanı cavity LED hattına paralel + `fan_mod.cfg`.
- Kullanıcı "zamanı geldiğinde adım adım" dedi. **Kendiliğinden başlatma**; kullanıcı söyleyince
  o dosyadaki 6 adımı sırayla uygula.

## SON OTURUM — 07.12.2026 (yeni konuşma buradan devam eder)

### Sürüm 1.99-enhanced.8 — etiket, yazıcının uydurduğu değerin önüne geçer
- **Belirti:** Panelde yuva 0/1/3 "Üretici: Snapmaker/Generic, Alt tür: Basic" gösteriyordu;
  canlı etiket ise Siyah / Beyaz / Ten diyordu. Yuva 2 (Cikolat) doğruydu.
- **Kök neden:** `slot_overrides.json` içindeki yuvaya kaydedilmiş kimlik, yazıcının
  bilmediği marka/alt tür için uydurduğu `Generic`/`Basic` değerlerini taşıyordu
  (`/api/state` → `source: override`). Etiket okuması (`rfid_data`) doğruydu ama panel
  override'ı gösteriyordu.
- **Düzeltme:** `multiace_web/backend/main.py` `_parse_state` içinde `_override_hides_tag()`.
  Kayıt yalnızca fallback değer taşıyorsa (`""`, `basic`, `generic`) ve canlı etiket gerçek
  bir değer veriyorsa kayıt yok sayılır. Gerçek düzeltmeler (Matte gibi alt tür, gerçek
  marka) korunur. Etiket yoksa kayıt eskisi gibi geçerli.
- **Test:** `1918 passed, 1 skipped` + 4 yeni test `tests/unit/test_tag_beats_fallback_label.py`.
- **Yayın:** commit `8c1b342`, GitHub Release `v1.99-enhanced.8` (sürümlü + sabit adlı arşiv).
- **Canlı doğrulama (07.12.2026):** Kullanıcı kurdu, yuvalar artık etiketten okuyor
  (Siyah / Filenta-Beyaz / Cikolat / Filenta-Ten). Onaylandı.
- **Not:** Etiket alanı 20 bayt ASCII; "Çikolata" etikete `Cikolat` olarak yazılır. Normal.


### Telefon uygulaması — zorunlu alanlar + SKU koruması (07.12.2026)
- `MainActivity.kt`: Marka, Filament Türü, Renk ve Renk HEX zorunlu. Profil kaydında
  `profileDialogError` kırmızı uyarı olarak pencerede çıkar, kayıt yapılmaz. OpenRFID YAZ,
  Anycubic YAZ ve toolhead gönderiminde `requireFilamentFields()` eksik alanı söyleyip
  işlemi başlatmaz.
- **SKU:** `writeAceTag(..., keepSku)`; UID Spoolman'da kayıtlıysa (`owners` dolu) etiketin
  p5..p9 SKU alanına dokunulmaz, yalnız kimlik doğrulanır. Kayıtsız UID'de eski davranış.
- **Makara adı:** `buildFilamentName` artık "Basic" sınıfını ada koymuyor; teknik sınıf
  (Matte, Silk…) varsa korunuyor.
- Dosya: `dl2/MainActivity.kt` (port 12000 http.server ile servis edildi).

### Bitti ve canlıda
- **Makine sekmesi** yazıldı, test edildi, yazıcıya kuruldu: `/home/lava/multiace_web`,
  sürüm **1.99-enhanced.2**, servis `/etc/init.d/S98multiace-web` (port 7126).
- Kullanıcı canlıda doğruladı: dosya listesi, endstop kartı, 5 MCU satırı, yükleme + indirme.
- Commit **`84fddf8`** (`enhanced-1.99`), test **1914 passed, 1 skipped**.
- Release arşivi: `enhanced-release/dist/multiace-enhanced-web-1.99-enhanced.2.tar.gz`
  (sha256 `ceb5ab5d6d02dfbd31599b428731aef1a6cf6349ed9bc094417ed2b8dc5a9c76`).
- Depo yedeği: `/workspace/project/dl2/enhanced-1.99-20261207.bundle` (10 MB, `84fddf8` dahil).
- Hafıza arşivi güncellendi: `00_AI_HAFIZA/01_GUNCEL_DURUM_20261207.md`,
  `01_TEKNIK_COZUMLAR/MAKINE_SEKMESI_VE_DOSYA_YONETICISI.md`,
  `02_KONTROL_VE_KARARLAR/2026_12_07_OTURUM_KAYDI.md`; zip:
  `MultiACE_Enhanced_Teknik_Hafiza_20261207.zip`.

### Yayın durumu (07.12.2026 akşamı — TAMAM)
- Push yapıldı: `atikturk/multiACE` `enhanced-1.99` = **`84fddf8`**.
- `atikturk/multiace-enhanced` `main` = **`caf25d9`**: `multiace_web/` enhanced ağacıyla
  değiştirildi (VERSION `1.99-enhanced.2`), `packaging/` eklendi, README ürün sayfası oldu,
  `CHANGELOG.md` + `docs/RELEASE_NOTES_v1.99-enhanced.2.md` eklendi.
- GitHub Release **`v1.99-enhanced.2`** yayınlandı; varlıklar: sürümlü arşiv + `.sha256`,
  sabit adlı `multiace-enhanced-web.tar.gz` + `.sha256` (latest).
- Genel kurulum yolu doğrulandı (200 + `--dry-run` sha256 eşleşti):
  `curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh -o /tmp/install-web.sh && sh /tmp/install-web.sh`

### ACE sahnesi (07.12.2026 — sürüm 1.99-enhanced.5)

- Kullanıcı HelixScreen benzeri çizim istedi: ACE, yuvarlak makaralarla **kutu** olarak.
- Yuvarlak makara kendi ekseninde **gerçekten dönebildiği** için dönme sorunu çözüldü.
- Uygulama: `index.html` içinde `.e2-ace-scene` SVG (kutu + kapak + 4 makara + etiketler),
  `style-new.css` sonunda `ENHANCED_2_ACE_SCENE_V1` bloğu, `app.js` içinde `aceScene`
  ref + `toggleAceScene()` (localStorage `multiace.aceScene`, varsayılan AÇIK).
- Döndürme: `.e2-scene-rot` üzerinde `transform-box: fill-box; transform-origin: center;`
  ve `e2-scene-spin` / `e2-scene-spin-back` 1.6 s. Bu iki özellik olmadan grup SVG
  köşesi etrafında döner.
- Sahne açıkken karo görselleri gizlenir (`.ace-card.e2-scene-on .nt-slot-img`) ve
  karolar 132 px'e iner; böylece kart eskisinden uzun olmaz.
- i18n anahtarı: `ui.dashboard.ace_scene` (tr/en/de/zh eklendi).
- **Kullanıcı geri bildirimi (07.12.2026):** "tam beklediğim gibi değil ama güzel,
  kopya değil özgün bir tasarım oldu". Yani yön onaylandı, ince ayar bekliyor.
  Kullanıcı perspektifli gövdeyi **istemedi** ("görünüm mevcut hali kalsın"),
  kalan filament oranını istedi: 1.99-enhanced.6'da sarım yarıçapı doluluğa bağlı
  (`sceneWindingR` = 12 + 19 * pct/100; kapsül ölçekli grup).
  Perspektif önizlemesi `docs/preview/ace-perspective.png`, doluluk önizlemesi
  `docs/preview/ace-fill.png` ürün deposunda duruyor.

### Makara dönüş animasyonu (07.12.2026 — sürüm 1.99-enhanced.4)

- Kullanıcı geri bildirimi: makara ikonundaki **sarım çizgileri dikey**; doğru hareket
  **yatay** kayma (V2 davranışı). V3'te dikey kaydırma denendi, kullanıcı reddetti.
- İkon düz (2B) olduğu için **gerçek dönme mümkün değil**; dönme hissi dokuyla verilir.
- Çözüm: yatay kayma (yüklemede sağa, boşaltmada sola) + gövde üzerinde **aynı yönde
  kayan açık renk bant** (`::after`, `repeating-linear-gradient`, periyot = bir makara
  genişliği, `translateX(-50%)` ile dikişsiz döngü, her boyutta çalışır).
- 1.6 s döngü; `prefers-reduced-motion` açıksa animasyon kapalı.
- Dosya: `multiace/web/frontend/style-new.css` → `ENHANCED_2_SPOOL_ROTATION_V4`.
- Sınıflar `index.html` içinde bağlı: `slot.state === 'loading'|'unloading'` veya
  `panelSlotOp(...)`; ACE durum kodları 0 empty, 1 ready, 2 loading, 3 unloading.
- Doğrulama: headless Chromium'da `background-position` ve `::after transform` ölçüldü.

### Ekran görüntüleri (TAMAM — 07.12.2026)
- Kullanıcı 12 PNG'yi Türkçe adlarla `docs/screenshots/` içine yükledi; ASCII adlara çevrildi:
  `01-panel, 02-control, 03-macros, 04-history, 05-gcode, 06-timelapse,
  07-spoolman-dashboard, 08-spoolman-manager, 09-settings, 10-diagnostics,
  11-calibration, 12-machine`.
- README'ye iki sütunlu galeri + hero görsel eklendi (commit `bd30651`), 12 görselin hepsi
  GitHub'da render oluyor (HTML `img src` ile doğrulandı).
- Release gövdesine mutlak `raw.githubusercontent.com` adresleriyle mini galeri eklendi.
- NOT: sohbete eklenen görüntüler sandbox diskine **düşmüyor**; yalnız GitHub üzerinden
  yüklenebiliyor. `docs/screenshots` ilk yüklemede Türkçe adlarla geldi (git mv ile çevrildi).

### Kurulum yöntemi (PAT gerektirmez, tekrar kullanılabilir)
`dist/` içinde `python3 -m http.server 12000 --bind 0.0.0.0` → yazıcı
`https://work-1-enocnutcahqmsddc.prod-runtime.all-hands.dev/<dosya>` adresinden indirir.
Önce `--base /tmp/web-dry --dry-run`, sonra gerçek kurulum; iş bitince sunucuyu öldür.

### Protokol düzeltmesi
`[U1-SSH]` gibi etiket **kod bloğunun dışında** yazılır; kullanıcı bloğu olduğu gibi
kopyalıyor, etiket içeride olursa `command not found`.

### Ortam notu (her yeni sandbox)
- `pytest` yok: `pip install -r multiace/web/backend/requirements.txt pytest`
- `zip` yok: arşivi `python3 -c "import zipfile..."` ile üret.
- `gh` login yok; sandbox GitHub token'ı **salt-okunur** (403).

## UPSTREAM POLİTİKASI — decay71'e PR açılmaz (2026-12-06)

decay71 (Dirk) ile yazışma sonucu netleşti; ayrıntı: `/workspace/project/yazısmalar.txt`.

- Upstream'e giden **tek** katkı `multiace/i18n/tr.json` oldu (PR #298, birleşti, MMU düzeltmeleriyle).
- Dirk'in gerekçesi: kontrol paneli, kamera, konsol, geçmiş/Print Hub 1.90+ main'de zaten var;
  geri kalanı (recovery, boot, TTC, Android uygulaması) firmware tarafı.
- **Bundan sonra `decay71/multiACE`'e PR açılmaz.** Web geliştirmeleri bize ait kalır:
  fork `atikturk/multiACE` dal `enhanced-1.99`, ürün deposu `atikturk/multiace-enhanced`.
- Fork'u ara ara `git fetch origin main && git merge origin/main` ile 1.99 hattına hizala;
  `tr.json` çakışırsa upstream metni korunur, yalnız bize ait anahtarlar eklenir.
- Push kimliği: bu sandbox'taki OpenHands token'ı **salt-okunur** (403). Push için kullanıcının
  `Contents: write` PAT'i gerekir; PR açmak için ayrıca `Pull requests: write` gerekir.
- `yazısmalar.txt` kişisel e-posta içerir: depoya **komit edilmez**.

## YAYIN PLANI — 1.99-enhanced.1 (2026-12-06)

Hazır dosyalar: `/workspace/project/enhanced-release/` (indirilebilir kopya: `dl2/`).

- `packaging/build-web-release.sh` — fork'tan `multiace-enhanced-web.tar.gz` + `.sha256` üretir
  (sürümlü + sabit ad; sabit ad `releases/latest/download/` için).
- `packaging/install-web.sh` — yazıcıda tek komut: indir → sha256 → yedek → kopyala → servis
  yeniden başlat → yanıt kontrolü. `--dry-run`, `--base`, `--no-restart` seçenekleri var.
  Sandbox'ta uçtan uca test edildi (sahte `/home/lava` ile), sha256 ve geri dönüş çalışıyor.
- `README-ENHANCED.md` — ürün deposunun README'si (kurulum, özellikler, "resmî değil" ibaresi,
  atıflar, TR hızlı başlangıç).
- `CHANGELOG.md`, `docs/RELEASE_NOTES_v1.99-enhanced.1.md`.

Ürün deposu: `atikturk/multiace-enhanced` (README, docs, firmware, `multiace_web/` kopyası).
Kod deposu: `atikturk/multiACE` dal `enhanced-1.99` (tek doğru kaynak).

Yayın adımları (yazma yetkili token gerekir; bu sandbox'taki token salt-okunur):

1. Ürün deposunu klonla; `enhanced-release/packaging` + dokümanları içine kopyala.
2. `packaging/build-web-release.sh --version 1.99-enhanced.1 --repo <fork-yolu>`
3. `tar -xzf dist/multiace-enhanced-web.tar.gz -C <urun-deposu>` → `multiace_web/` tazelenir.
4. `README.md` ← `README-ENHANCED.md`; `CHANGELOG.md` ve `docs/` notları ekle.
5. Commit, `git tag v1.99-enhanced.1`, push, GitHub Release; assetler:
   `multiace-enhanced-web.tar.gz`, `.sha256`, sürümlü arşiv. Not: release notes dosyası.
6. Doğrula: `curl -fsSL .../packaging/install-web.sh | sh -s -- --dry-run`

Ekran görüntüleri: kullanıcı 2026-12-06'da 9 görüntüyü sohbete yapıştırdı (diske düşmedi).
README için planlanan adlar: `01-panel.png`, `02-control.png`, `03-macros.png`,
`04-history.png`, `05-gcode.png`, `06-timelapse.png`, `07-spoolman-dashboard.png`,
`08-spoolman-manager.png`, `09-settings.png`, `10-diagnostics.png`, `11-calibration.png`
→ `docs/screenshots/`. Dosya olarak yüklenmesi ya da doğrudan GitHub'a konması gerekiyor.

## "Makine" sekmesi — KOD TAMAM (2026-12-07, commit `84fddf8`)

Hedef: kullanıcı Mainsail/Fluidd açmadan her şeyi MultiACE Enhanced Web'den yürütmek.
Eksik olan Fluidd "Makine" sayfasının karşılığı. Ekran görüntüsü referansı: `12-machine.png`.

Mevcut olanlar (yeniden yazma):
- Günlükler: `klippy.log`, `moonraker.log`, web logu → `/api/enhanced/diagnostics/logs` (kaynak seçmeli).
- Host CPU/RAM/disk, MCU sürümleri, servis durumları → Tanılama sekmesi.

Yapılacaklar:
1. **Yapılandırma dosyası yöneticisi**: `MULTIACE_CONFIG_DIR` (=`printer_data/config`) altında
   listeleme, okuma, indirme, yükleme, silme. Gereken uçlar: `GET /api/machine/files`,
   `GET /api/machine/file`, `PUT/POST /api/machine/file`, `DELETE /api/machine/file`.
2. **Endstop durumu**: `printer.query_endstops.status` (X/Y/Z tetikli mi) → küçük kart.
3. **MCU yük/frekans**: `printer.mcu.*` alanları → Tanılama'ya satır ekle.

Güvenlik kuralları (zorunlu):
- Yol çözümlemesi `config` dizini dışına çıkamaz (resolve + relative_to kontrolü); `..` reddedilir.
- Her yazma/silme öncesi otomatik yedek: `<ad>.bak-<zaman>`; silme onay ister.
- Yükleme boyutu sınırlı (örn. 2 MB), içerik tipi kontrol edilir; `sync` sonrası Klipper'a
  "yeniden yükleme gerekli" uyarısı gösterilir (otomatik restart YOK).

Durum: uygulandı ve test edildi.
- Uçlar: `GET /api/machine/files|file|download`, `PUT/POST/DELETE /api/machine/file`,
  `GET /api/machine/state` (endstop + `printer.objects.list` ile bulunan tüm `mcu*` nesneleri).
- Frontend: Config grubunda "Makine" sekmesi; dosya tablosu + breadcrumb + editör (modal),
  endstop kartı, MCU bağlantı tablosu; `en.json`/`tr.json` `ui.machine.*` (29 anahtar).
- Test: `tests/unit/test_machine.py` 18 test; tüm suite 1914 passed, 1 skipped.
- Mock modda görsel doğrulandı (masaüstü 1600x1000): tablo, editör, kartlar doğru.
- Release arşivi yeniden derlendi: `1.99-enhanced.2`, sha256 `ceb5ab5d6d02dfbd31599b428731aef1a6cf6349ed9bc094417ed2b8dc5a9c76`.
- TAMAM: yazıcıya kuruldu (1.99-enhanced.2) ve canlı doğrulandı. BEKLEYEN: push (PAT).


## EN ÖNEMLİ KURAL — yazdıktan sonra fsync + sync

Cihaz, yazma önbelleği boşalmadan güç kesilirse veriyi kaybediyor. 2026-12-06'da kanıtlandı:

- `ace.py` sonuna 81 bayt eklendi → dosya boyutu arttı ama içerik **81 adet `\x00`** oldu.
- Aynı anda alınan yedek kopya **0 bayt** kaldı.
- Sonuç: Klipper `source code string cannot contain null bytes` ile halt oldu.

Kullanıcının "yama atıyorum, cold boot'ta gidiyor" şikâyetinin nedeni bu — **boot kodu ezmiyor.**
2026-12-06 kontrollü testi: `fsync` + 2× `sync` ile yazılan işaret cold boot'tan sağ çıktı
(md5 aynı, Klipper `ready`); `fsync`'siz yazılan aynı işaret `\x00` oldu ve Klipper'ı halt etti.

Kural: her dosya yazımından sonra `f.flush(); os.fsync(f.fileno())`, komut sonunda `sync`.
`sync` çalışmadan kullanıcıya "gücü kes" dedirtme; güç kesmeden önce birkaç saniye beklet.

## Yollar

| Ne | Yer |
|---|---|
| Web backend | `/home/lava/multiace_web/backend/main.py` |
| Web frontend | `/home/lava/multiace_web/frontend/{app.js,index.html,style.css,style-new.css}` |
| Klipper modülü | `/home/lava/klipper/klippy/extras/ace.py` |
| Ayar | `/home/lava/printer_data/config/extended/ace.cfg` (+ `ace.cfg.default`, `ace.cfg.default.applied`) |
| Makara tablosu | `/home/lava/printer_data/config/persistent/multiace_spools.json` |
| Klipper log | `/oem/klippylogs/klippy.log` |
| Web log | `/home/lava/printer_data/logs/multiace_web.log` |
| Kalıcı alan | `/oem/multiace_persist/{web-backups,web-staging,i18n,recovery,ttc,bed_preheat_zero}` |
| Spoolman uygulaması | `/userdata/apps/spoolman-restore/home/lava/spoolman` (`S99spoolman` içinde `APP=`) |
| Spoolman verisi | `/oem/printer_data/spoolman/spoolman.db` |
| Recovery betiği | `/oem/multiace_persist/recovery/make_full_recovery.sh` (V3.2) |
| Recovery arşivleri | `/userdata/recovery_packages/` (28 GB bölüm, ~16 GB boş) |

`/oem` = `mmcblk0p8`, 1 GB, ~%85 dolu (156 MB boş). `/` overlayfs, upperdir `/oem/overlay/upper`.

## i18n — canlı dosyalar (06.12.2026 doğrulandı)

- Uygulama **yalnız** `/home/lava/multiace_web/i18n/` dizinini okur (`MULTIACE_I18N_DIR` / `MULTIACE_APP_DIR`
  tanımlı değil; `/home/lava/i18n` yok).
- `web/i18n/tr.json` → `/oem/multiace_persist/i18n/tr.json` sembolik link. **Canlı Türkçe orada.**
- `web/i18n/en.json` yedek katalogdur; `tr.json`'da eksik anahtar buradan tamamlanır, güncel tutulmalı.
- `config/extended/multiace/i18n/` **canlı değil** (kurulum artığı). Oraya yapılan düzeltme arayüzde görünmez.
- Tam sürüm ölçüsü: `grep -c '":'` → `tr` 2088, `en` 1711 satır. Katalog her istekte diskten okunur, restart gerekmez.

## Recovery (full recovery V3.2)

Çalıştırma (SPOOLMAN_APP zorunlu, yoksa `--check` FATAL verir):

```
SPOOLMAN_APP=/userdata/apps/spoolman-restore/home/lava/spoolman \
  sh /oem/multiace_persist/recovery/make_full_recovery.sh --check   # salt-okunur
SPOOLMAN_APP=/userdata/apps/spoolman-restore/home/lava/spoolman \
  sh /oem/multiace_persist/recovery/make_full_recovery.sh --run     # ~1 dk, 55 MB
```

- 2026-12-06 18:05 itibarıyla geçerli arşiv:
  `MultiACE_Enhanced_v1.99-pre_c81e4aba_20261206_180500_FULL_RECOVERY.tar.gz`
  (55 MB, SHA256 `79c44bedbdf0980c68103f4add743326273d2aacd8fe42e2890945f95da27d1e`,
  5733 dosya, 4/4 binding, 38 Spoolman makarası).
- Betiğe 2026-12-06'da yama: sürüm `$MULTIACE_REPO/multiace/VERSION` yolundan ve
  `/api/health`'ten okunuyor (eskiden `vunknown` çıkıyordu).
  Yedek: `make_full_recovery.sh.bak-version-20261206-180432`.

## Servisler

- `S98multiace-web` — uvicorn :7126. `restart` **güvenli**, dosya kopyalamıyor; port sahibini
  PID üzerinden bulup eski süreci öldürüyor. Değişiklik sonrası `restart` gerekir.
- `S55multiace-cfg-refresh` — boot'ta `ace.cfg.default` hash'i marker'dan farklıysa
  `/usr/local/bin/multiace_merge_cfg.py` ile **birleştirir** (yedek alır). Merge başarısız olursa
  varsayılana döner. 2026-12-06'da test edildi: `language`, `spoolman_url`, `spoolman_auto_sync`,
  `resistance_pause` korunuyor; sadece `ACEH__Update_Apply` açıklaması varsayılana dönüyor.
- `S54multiace-enable` — yalnızca bir klipper tweak sembolik linki yönetir.
- `S49extended-config` — `cp -rn` (no-clobber), var olan dosyayı ezmez.
- `S99firmware-config` — multiACE'e dokunmuyor.

Boot zincirinde kod dosyalarını ezen bir betik bulunamadı; "kod gidiyor" kayıpları
muhtemelen yukarıdaki flush sorunu veya firmware güncellemesi.

## Spoolman / makara kimliği akışı (1.99)

- Spoolman modunda yerel makara tablosu bir **önbellek**: yuva boşalınca satır silinir
  (`slot released: slot went empty`), makara takılınca yeniden içe alınır.
- Etiket okunduğunda tabloda yoksa: `tag '...' matches no table entry` → web sweep devreye girer,
  Spoolman'da `extra.card_uids` içinde arar → bulursa adopt eder ve bağlar.
- **`card_uids` eksikse adopt olmaz → bağlanma olmaz → baskıda tüketim yazılmaz.** 2026-12-05
  gramaj sorununun nedeni buydu; kullanıcının APK düzeltmesi (iki UID'yi `card_uids`'e yazmak) çözdü.
- Adopt, `used_mm`/`spoolman_synced_mm` değerlerini **0'a çeker** (Spoolman yetkili; çift sayım olmasın).
- `_sku_codes` virgülle ayrılmış **çoklu kodu** destekler (tek makarada iki etiket durumu).
  Denendi ama gerekli değildi: satır zaten her çıkışta siliniyor. Yama geri alındı.
- `ace.py`'de `update_repo` → `atikturk/multiace-enhanced`; o repoda sadece Android APK release'i var,
  `ACE_UPDATE_CHECK` yanıltıcı mesaj verebilir. `ACE_UPDATE_APPLY` kapatılmış.

## Testler

```
pip install -r multiace/web/backend/requirements.txt pytest
python3 -m pytest tests -q      # ~2 dk, beklenen: 1816 passed, 1 skipped
```

- `tests/units/harness.py` **paketlenen `multiace/config/extended/ace.cfg`'yi** her test
  konfigürasyonuna kopyalıyor. Bu dosyaya kişisel ayar yazmak (language: tr, Spoolman URL)
  89 golden'ı bozuyor. Paketlenen dosya upstream varsayılanı kalmalı; kişisel değerler
  yazıcının kendi `ace.cfg`'sinde durur (boot merge koruyor).
- Enhanced'in bilerek değiştirdiği iki sözleşme testlere işlendi:
  `POST /api/console` (tek satır komut iletir, çok satırı 400 ile reddeder) ve
  `/api/print-control` yanıtındaki `elapsed_s` + `temperatures` alanları.

## Sürüm / kaynak

- Upstream: `decay71/multiACE`, 1.99-pre, HEAD `5cb5e4e`. Çalışan sürüm: `1.99-pre+c81e4aba`.
- **Enhanced dalı:** `atikturk/multiACE` → `enhanced-1.99` (push edildi 2026-12-06,
  HEAD `1053127`, 9 commit, 12 dosya, +6939/−105). Yerel klon: `/workspace/multiACE`
  (tam geçmiş, 449 commit). Yamalar: `/workspace/out/patches/`.
- Push yetkisi: `GITHUB_TOKEN` **yazamaz** (entegrasyon token'ı). `GH_PUSH_TOKEN` (fine-grained,
  2 repo, Contents RW, 90 gün) OpenHands secret'ı. Kullanım:
  `git push https://${GH_PUSH_TOKEN}@github.com/atikturk/multiACE.git enhanced-1.99`
- Not: kullanıcının `atikturk/multiACE` fork'unun `main`'i upstream'in 34 commit gerisinde;
  `enhanced-1.99` bu yüzden `main`'e göre 43 commit ileride görünür. Normaldir.
- Kullanıcının özelleştirmeleri upstream'e göre: `ace.py` +12/−15, `ace.cfg` tek satır
  (`Update_Apply` açıklaması; diğer ayarlar yazıcıda), `main.py` +932/−28 (17 endpoint),
  `app.js` +1088/−25, `index.html` +874/−21,
  `style.css` +1133, `style-new.css` +1262, `tr.json` 2048 anahtar (upstream 1564, eksik 0).
- Değişiklikler ağırlıklı **ekleme**; rebase ucuz. `index.html`/CSS'te `ENHANCED_2_*` sürümlü
  işaretler var — yama ayrıştırmada kullanılabilir.
- TTC çözümü Klipper tarafında: `toolhead.py` içinde `DRIP_SEGMENT_TIME=0.100`, `DRIP_TIME=0.350`.

## Çalışma kuralları

1. Tek komut, salt-okunur başla, çıktıyı bekle.
2. Yazma öncesi yedek; geçici dosyaya yaz, `py_compile`/doğrula, atomik `os.replace`, `fsync`, `sync`.
3. Kanıt görmeden "düzeldi" deme; hipotez yanlışsa açıkça söyle ve geri al.
4. Baskı sürerken servis/Klipper restart etme; önce `print_stats.state` kontrol et.

## Baskı Durumu kartı (06.12.2026, canlı doğrulandı)

- `print_stats.print_duration` = **gerçek baskı** süresi; `total_duration` = başlangıçtan duvar saati.
  Slicer `estimated_time` **print_duration ile aynı ölçekte** (hazırlığı içermez).
- `print_stats.info.current_layer` hazırlık boyunca **0** gelir: 0 "bilinmiyor" değil, "henüz katman yok".
  Tahmin (dosya ilerlemesi/Z) yalnız bilgi hiç yoksa kullanılır; 0 gelirse ekranda 0 görünür.
- `/api/print-control` artık `active_toolhead` verir. **API 0 tabanlı (`idx 0..3`), arayüz 1 tabanlı (`T1..T4`)**:
  `idx 1` = **T2**. Kullanıcının "yuva 2" dediği = `slot 1` = `idx 1`.
- Kart hesabı: `elapsed = total_duration`, `remaining = estimated_time − print_duration`,
  `total = estimated_time + prep` (prep ilk katmanda `total_duration − print_duration` olarak ölçülür).
- `S98multiace-web restart` baskı sürerken güvenli (uvicorn döner, Klipper baskıya devam eder);
  06.12'de iki kez ölçüldü. Klipper/Moonraker restart yine de baskı sürerken yapılmaz.
- Deploy: yazıcı **internete çıkabiliyor** → `curl` + md5 + `py_compile` + `.bak` + `sync` + restart.


## DONDURULMUŞ SÜRÜM (07.12.2026)

- **`1.99-enhanced.7` donduruldu.** Kullanıcı: "yeni bir şey aklıma gelene kadar bu
  sürümü burada kilitleyelim". PAXX 2.1.2 çıkınca güncelleme konusunu birlikte ele alacağız.
- Sahne: kutu + yuvarlak makara + doluluğa bağlı sarım + kenar çizgisi + `PLA · %26` etiketi.

## Çalışma tarzı

- Kullanıcı **verdiğim her kurulum komutunu canlıya uygulayıp test ediyor**;
  ekran görüntüsünü kendisi gönderiyor. Kurulum gerektiren değişiklikleri
  bitirip komutu tek seferde vermek doğru akış.
