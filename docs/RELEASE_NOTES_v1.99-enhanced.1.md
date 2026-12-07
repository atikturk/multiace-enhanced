# MultiACE Enhanced — web arayüzü 1.99-enhanced.1

Taban: **multiACE 1.99** (upstream `main` `a0e9ddf`) · Doğrulanan ortam: **PAXX 2.1.2 rolling
`258e4ac`**, tek **ACE Pro Gen1**, Snapmaker U1.

Bu sürüm, web arayüzünün ilk paketlenmiş hâli. Kurulum tek komut, geri dönüş tek komut.

## Kurulum

Yazıcıda (SSH):

```
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh | sh
```

Kurulum sırası: paketi indirir → sha256 doğrular → mevcut `/home/lava/multiace_web` klasörünü
`multiace_web.bak-<tarih>` olarak yedekler → dosyaları kopyalar → servisi yeniden başlatır →
yanıt verdiğini kontrol eder. Sonra tarayıcıda **Ctrl+Shift+R**.

Sadece denemek için (hiçbir şeyi değiştirmez):

```
curl -fsSL https://raw.githubusercontent.com/atikturk/multiace-enhanced/main/packaging/install-web.sh | sh -s -- --dry-run
```

Geri dönmek:

```
cp -a /home/lava/multiace_web.bak-<tarih> /home/lava/multiace_web && /etc/init.d/S98multiace-web restart
```

## Yenilikler

**G-code görüntüleyici.** Yazıcıdaki g-code dosyalarını listeler, yolu tarayıcıda çizer.
Katman aralığı kaydırıcıları, takım renkleri, boşta hareket ve tabla açma/kapama. Sayfa
pencereye sabit; dosya açılır açılmaz tabla ve model ekranda — kaydırma yok.

**Hızlandırılmış çekim sekmesi.** Moonraker'ın `timelapse` klasörü. Yalnız videolar
listelenir; `_cover.jpg` görselleri satır resmi olarak kullanılır. Arama, çoklu seçim ve
silme, sayfa içinde oynatıcı (ileri-geri sarma 40 MB'lık dosyada da anında).

**Sürücü sıcaklıkları.** TMC2209/2240/5160 sürücüleri Moonraker'dan bulunur. Sensörü olan
her sürücü hem kutu hem grafik çizgisi alır; sensörsüz olan (bu makinede Z) kutu almaz.
Sürücü sıcaklığı yalnız motor enerjiliyken bildirildiği için baskı sırasında dolar.

**Sıcaklık geçmişi grafiği.** Tabla, nozul, kabin ve sürücüler; son 20 dakika, 5 saniyede
bir örnek.

**Kontrol sekmesi.** 1080p ekranda kaydırmadan sığar: kamera, baskı merkezi, konsol,
sıcaklık ve hareket kartları tek ızgarada.

## Düzeltmeler

- Sürücü kutuları iki kez çiziliyordu (durum sorgusu ile baskı kontrolü keşfi aynı anda
  tetikleyince liste ikileniyordu).
- G-code veya Timelapse sekmesi açıkken sayfa yenilenince liste boş kalıyordu.
- Upstream kataloğu yeniden düzenlediğinde `en.json` Enhanced sekme adlarını kaybediyordu;
  İngilizce ve Türkçe kataloglar upstream 1.99 ile anahtar anahtar birleştirildi.

## Sınırlar

- Bu resmî bir multiACE veya Snapmaker sürümü değildir. Sürüm adı, banner ve hata takibi
  bize aittir; sorunları bu depoda açın.
- Firmware tarafı (PAXX, boot, recovery) bu paketin dışında; bu paket yalnız web arayüzünü
  günceller.
- Türkçe katalog dışındaki her şey Enhanced'a özeldir; upstream'e gönderilmez.
