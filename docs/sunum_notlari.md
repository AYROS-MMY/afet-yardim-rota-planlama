# Sunum notları

Final kabul koşullarından biri, her ekip üyesinin kendi modülünü ve temel sınırlamaları anlatabilmesidir. Bu sayfa her üyenin anlatacağı kısmı, ilgili dosyaları ve sık sorulabilecek soruları toplar. Sayılar [rapor_sayilari.json](rapor_sayilari.json) ile uygulamadan doğrulanır.

## Kim neyi anlatır

### Muhammet Altınoluk — rota, atama ve simülasyon algoritmaları

- **Çizge ve maliyet** (`ayros/model.py`, `ayros/routing.py`): Düğümler merkez, kavşak ve afet noktasıdır. Kapalı yol aramaya hiç girmez; hasarlı yolun süresi hasar katsayısıyla (varsayılan 2) çarpılır.
- **Dijkstra ve A*** (`routing.py`, `benchmark.py`): A* sezgisi, hedefe düz çizgi mesafesi × ağdaki en düşük dakika/km oranıdır (geçilebilir yollar üzerinden). Bu tahmin kalan süreyi hiçbir zaman aşmaz ve tutarlıdır; bu yüzden A* de en kısa rotayı bulur. 36 sorguda iki algoritma aynı maliyeti verdi; A* %33,3 daha az düğüm inceledi, ama bu ağda daha hızlı değildi.
- **Araç atama** (`assignment.py`): Görev sırası aciliyet → bölge puanı → kimlik. Her görev için türü uygun, müsait, kapasitesi yeten ve ulaşabilen en kısa süreli araç seçilir. Açgözlüdür; global optimum değildir.
- **Simülasyon** (`simulation.py`): Bir adım sıradaki düğüme varıştır. Yol olayı olunca araç bulunduğu yoldan dönmez; sonraki düğümde yeniden rota alır. Yol yoksa bekler ve yükü araçta kalır.
- **Kısmi teslimat** (8. hafta): Lojistik talep en yakın araçtan başlayarak araçlara bölünür; her araç tek sefer yapar. Koruma kuralı küçük kalan yük için büyük aracı saklar.

### Mert Aydın — senaryolar, öncelik ve deneyler

- **Senaryo verileri** (`data/`): 180 düğüm ve 348 yollu bölgesel ağ, 3 merkez, 12 afet noktası, 9 ve 12 araçlı filolar, yol olayı dosyaları ve 8. hafta mikro deney ağı. Hepsi sentetiktir.
- **İhtiyaç puanı** (`priority.py`, `data/oncelik_politikasi.json`): Aciliyet, yaralı ve afetzede sayısının ağırlıklı ve doygunluklu toplamıdır. Ağırlıklar bir politika dosyasındadır; puan erişimden bağımsızdır.
- **Deney tasarımı** (`scripts/run_week8_experiments.py`): Aynı senaryo ve kurallar, yalnız politika değişir. D1–D5 sonuçları: tek bölgede ilk yardım 10 → 2 dk; iki bölgede koruma 100 → 190 koli; bölgesel ağda 455 / 440 / 520 koli.
- **Koruma eşiği duyarlılığı:** 0 → 440, 0,25 → 485, 0,5 ve 0,75 → 520 koli. Eşik bir deney parametresidir, saha standardı değildir.

### Yusuf Öksüz — arayüz, görselleştirme, test ve doğrulama

- **Yerel arayüz** (`ayros/arayuz.py`, `arayuz.html`, `oturum.py`): Sunucu yalnız bu bilgisayarda çalışır; sayfa hesap yapmaz, motorun durumunu çizer. Arayüzün son durumu komut satırı simülasyonuyla aynı olduğu testle doğrulanır.
- **Görseller** (`visualize.py`, `assignment_output.py`, `docs/*.svg`): Harita koordinatları km cinsindendir; nehir ve köprüler senaryo dosyasından gelir.
- **Testler ve doğrulama** (`tests/`, `ayros/dogrula.py`): 185 test; `dogrula` komutu veri dosyalarını, raporlardaki sayıları, arayüzü ve testleri tek seferde kontrol eder. GitHub Actions her gönderimde testleri çalıştırır.

## Sık sorulabilecek sorular

**Neden açgözlü atama, neden optimal değil?** Açıklanabilirlik ve aciliyet sırasını korumak için. Her kararın gerekçesi (seçilen araç, süre, atanmama nedeni) çıktıda yazar. Optimal eşleştirme (ör. Macar yöntemi) tek bir toplam maliyete bakar ve acil görevi önce ele almayı garanti etmez. Sınırlaması testlerde karşı örnekle korunur.

**A* daha az düğüm incelediği hâlde neden daha hızlı değil?** Ağ küçük (180 düğüm); sezgi hesabı ve öncelik kuyruğu işlemleri, kazanılan düğüm farkından daha pahalı. Düğüm sayısı kesin, süre makineye bağlıdır.

**Kısmi teslimat neden bölgesel ağda daha az koli teslim ediyor (455 → 440)?** Öndeki görevler birden fazla araç alır; filo erken tükenir ve dört görev araçsız kalır. İlk yardım ise hızlanır (32,6 → 20,0 dk). Koruma kuralı bu kaybı 520 koliye çevirir.

**A12'ye neden hiç ulaşılamıyor?** Senaryoda A12'ye giden iki yol (R181, R182) kapalıdır. Bu, ulaşılamayan hedefin doğru raporlandığını göstermek için bilerek konmuştur.

**Hasarlı yol neden 2 kat?** Bir modelleme varsayımıdır; komut satırında `--damage-factor` ile değiştirilebilir. Gerçek bir hasar ölçümüne dayanmaz.

**Ekrandaki sayılar ile rapordakiler aynı mı?** Evet. `py -3 -m ayros.dogrula` raporlardaki sayıları uygulamadan yeniden hesaplar; arayüz oturumu da testlerde komut satırı motoruyla karşılaştırılır.

**Gerçek bir şehirde çalışır mı?** Model buna uygundur ama veri sentetiktir. Gerçek harita (OSM), canlı saha verisi, stok ve çok duraklı tur kapsam dışıdır.

## Söylenmemesi gerekenler

- "Teslimat yapıldı" demek için planlanan yük yetmez; simülasyonda araç hedefe varmalıdır.
- Kısmi teslimat veya koruma kuralı "daha iyi" diye sunulmamalı; kazanç ve kayıp birlikte söylenmeli.
- Sağlık ve kurtarma için yalnız ekibin hedefe varışı modellenir; tedavi veya kurtarma başarısı hesaplanmaz.
