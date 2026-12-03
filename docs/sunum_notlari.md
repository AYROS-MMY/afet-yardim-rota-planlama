# Sunum notları

Final kabul koşullarından biri, her ekip üyesinin kendi modülünü ve temel sınırlamaları anlatabilmesidir. Bu sayfa her üyenin anlatacağı kısmı, ilgili dosyaları ve sık sorulabilecek soruları toplar. Sayılar [rapor_sayilari.json](rapor_sayilari.json) ile uygulamadan doğrulanır.

## Kim neyi anlatır

### Muhammet Altınoluk — rota, atama ve simülasyon algoritmaları

- **Çizge ve maliyet** (`ayros/model.py`, `ayros/routing.py`): Düğümler merkez, kavşak ve afet noktasıdır. Kapalı yol aramaya hiç girmez; hasarlı yolun süresi hasar katsayısıyla (varsayılan 2) çarpılır.
- **Dijkstra ve A*** (`routing.py`, `benchmark.py`): A* sezgisi, hedefe düz çizgi mesafesi × ağdaki en düşük dakika/km oranıdır (geçilebilir yollar üzerinden). Bu tahmin kalan süreyi hiçbir zaman aşmaz ve tutarlıdır; bu yüzden A* de en kısa rotayı bulur. 36 sorguda iki algoritma aynı maliyeti verdi; A* %33,3 daha az düğüm inceledi, ama bu ağda daha hızlı değildi.
- **Araç atama** (`assignment.py`): Görev sırası aciliyet → bölge puanı → kimlik. Her görev için türü uygun, müsait, kapasitesi yeten ve ulaşabilen en kısa süreli araç seçilir. Açgözlüdür; global optimum değildir.
- **Simülasyon** (`simulation.py`): Bir adım sıradaki düğüme varıştır. Yol olayı olunca araç bulunduğu yoldan dönmez; sonraki düğümde yeniden rota alır. Yol yoksa bekler ve yükü araçta kalır.
- **Optimal eşleştirme** (9. hafta, `macar.py`): Aynı kurallarla görev–araç eşleştirmesi Macar yöntemiyle kesin çözülür; 455 yerine 565 koli. Açgözlü yöntem optimumun %80,5'inde kalır.
- **Kısmi teslimat** (8. hafta): Lojistik talep en yakın araçtan başlayarak araçlara bölünür; her araç tek sefer yapar. Koruma kuralı küçük kalan yük için büyük aracı saklar.

### Mert Aydın — senaryolar, öncelik ve deneyler

- **Senaryo verileri** (`data/`): 180 düğüm ve 348 yollu bölgesel ağ, 3 merkez, 12 afet noktası, 9 ve 12 araçlı filolar, yol olayı dosyaları ve 8. hafta mikro deney ağı. Hepsi sentetiktir.
- **İhtiyaç puanı** (`priority.py`, `data/oncelik_politikasi.json`): Aciliyet, yaralı ve afetzede sayısının ağırlıklı ve doygunluklu toplamıdır. Ağırlıklar bir politika dosyasındadır; puan erişimden bağımsızdır.
- **Deney tasarımı** (`scripts/run_week8_experiments.py`): Aynı senaryo ve kurallar, yalnız politika değişir. D1–D5 sonuçları: tek bölgede ilk yardım 10 → 2 dk; iki bölgede koruma 100 → 190 koli; bölgesel ağda 455 / 440 / 520 koli.
- **Dayanıklılık deneyi** (9. hafta, `scripts/run_robustness.py`): 10/30/60 rastgele yol kapanması, her biri 100 tohum; aynı kapanmalar üç politikaya uygulanır (eşleştirilmiş tasarım). Ortalama, %95 güven aralığı ve işaret testi raporlanır.
- **Deprem modeli ve deneyi** (9. hafta, `ayros/deprem.py`, `scripts/run_earthquake.py`): Hasar merkezden uzaklıkla azalır; iki şiddet × 100 deprem. Bulgu: şiddetli depremlerin %16'sında bir afet noktası tamamen kopar; en kırılgan noktalar A10, A01, A05.
- **Yeni haritalar ve afetler** (`scripts/harita_uret.py`, `ayros/afet.py`): Yeşilköy kasabası (adlandırılmış yerler), ızgara şehir, dağ köyleri, nehir deltası; yangın (büyür), sel (nehre uzaklık ve su seviyesi), heyelan. Bulgu: optimal hiçbir haritada açgözlüden kötü değil (dağda +90 koli); ızgara şehirde yangın teslimatı değiştirmez, kasabada araç mahsur bırakır; aynı yangında yükü bölmek açgözlüden az taşır (120'ye karşı 300 koli), çünkü daha çok aracı riske atar; yangın, yükü bölmenin kendi teslimini 220'den 120'ye düşürür.
- **Koruma eşiği duyarlılığı:** 0 → 440, 0,25 → 485, 0,5 ve 0,75 → 520 koli. Eşik bir deney parametresidir, saha standardı değildir.

### Yusuf Öksüz — arayüz, görselleştirme, test ve doğrulama

- **Yerel arayüz** (`ayros/arayuz.py`, `arayuz.html`, `oturum.py`): Sunucu yalnız bu bilgisayarda çalışır; sayfa hesap yapmaz, motorun durumunu çizer ve iki adım arasındaki hareketi canlandırır. Gruplanmış senaryolar, kullanım rehberi, terimleri örnekle açıklayan sözlük ve **?** düğmeleri, son olayı düz cümleyle anlatan “şu an ne oluyor” kutusu, yer adları, dört harita stili, deprem/yangın/sel/heyelan araçları grafikli karşılaştırma, tam ekran izleme modu (F) ve kullanıcının boş haritaya kendi senaryosunu çizdiği editör (`ayros/ozel.py` taslağı hazır senaryolarla aynı doğrulamadan geçirir) vardır. Arayüzün son durumu komut satırı simülasyonuyla aynıdır (test) ve `scripts/arayuz_tarayici_testi.py` gerçek tarayıcıda 60 kontrol yapar; hızlı tıklamada donma hatası bu testle bulunup düzeltildi.
- **Görseller** (`visualize.py`, `assignment_output.py`, `docs/*.svg`): Harita koordinatları km cinsindendir; nehir ve köprüler senaryo dosyasından gelir.
- **Bağımsız denetim** (`tests/test_denetim.py`): Rastgele yol olaylarıyla her adımda ayrı bir Dijkstra ile kontrol. Bir hata buldu ve düzeltildi: açılan yol, onu kullanmayan araçlara da kısa rota verebilir.
- **Testler ve doğrulama** (`tests/`, `ayros/dogrula.py`): 234 test; `dogrula` komutu veri dosyalarını, raporlardaki sayıları, arayüzü ve testleri tek seferde kontrol eder. GitHub Actions her gönderimde testleri çalıştırır.

## Sık sorulabilecek sorular

**Neden açgözlü atama, neden optimal değil?** Açıklanabilirlik ve aciliyet sırasını korumak için. Her kararın gerekçesi (seçilen araç, süre, atanmama nedeni) çıktıda yazar. Optimal eşleştirme (ör. Macar yöntemi) tek bir toplam maliyete bakar ve acil görevi önce ele almayı garanti etmez. Sınırlaması testlerde karşı örnekle korunur.

**Optimal yöntem daha iyiyse neden varsayılan değil?** Toplam taşınan koli için daha iyidir (565 / 455) ama bedeli vardır: küçük talepli A01, A04 ve A06 hiç araç almaz (hakkaniyet ödünleşimi) ve bir aracın neden başka göreve verildiği tek görevin içinden açıklanamaz. Açgözlü yöntem her kararı tek cümleyle açıklar. İkisi de seçilebilir; karar kullanıcıya bırakılır.

**Rastgele yol kapanmalarında ne oldu?** Ağ yedekli: 30 yol kapansa bile hiçbir araç mahsur kalmadı, yalnız rotalar uzadı. 60 yolda koşuların %4–5'inde bir araç bekledi. Optimal eşleştirme her kapanma düzeyinde en çok koliyi, kısmi teslimat + koruma en erken teslimatı sağladı.

**Yangın ve sel modeli gerçekçi mi?** Hayır, fiziksel yayılma veya hidroloji modeli değildir. Yangın yarıçapı sabit hızla büyür; sel nehre uzaklığa göre bir şerit kapatır. Amaç, farklı mekânsal hasar biçimlerinde (büyüyen alan, nehir boyu şerit, küçük nokta) yöntemlerin nasıl davrandığını göstermektir.

**Deprem modeli gerçekçi mi?** Uzaklıkla azalan hasar ve köprülerin daha kırılgan olması gerçekçi varsayımlardır, ama katsayılar sismik verilerden gelmez. Amaç mutlak sayı değil, rastgele hasarla kümelenmiş hasarın farkını göstermektir: 21 kümelenmiş kapanma, 60 rastgele kapanmadan daha çok aksama yaratır.

**A* daha az düğüm incelediği hâlde neden daha hızlı değil?** Ağ küçük (180 düğüm); sezgi hesabı ve öncelik kuyruğu işlemleri, kazanılan düğüm farkından daha pahalı. Düğüm sayısı kesin, süre makineye bağlıdır.

**Kısmi teslimat neden bölgesel ağda daha az koli teslim ediyor (455 → 440)?** Öndeki görevler birden fazla araç alır; filo erken tükenir ve dört görev araçsız kalır. İlk yardım ise hızlanır (32,6 → 20,0 dk). Koruma kuralı bu kaybı 520 koliye çevirir.

**A12'ye neden hiç ulaşılamıyor?** Senaryoda A12'ye giden iki yol (R181, R182) kapalıdır. Bu, ulaşılamayan hedefin doğru raporlandığını göstermek için bilerek konmuştur.

**Hasarlı yol neden 2 kat?** Bir modelleme varsayımıdır; komut satırında `--damage-factor` ile değiştirilebilir. Gerçek bir hasar ölçümüne dayanmaz.

**Testleriniz hiç hata buldu mu?** Evet. Bağımsız denetim, bir yol yeniden açıldığında o yolu kullanmayan araçların eski (daha uzun) rotada kaldığını gösterdi. Düzeltildi; regresyon testi eklendi; kapanma/hasar sonuçları değişmediği için yayımlanmış sayılar aynı kaldı.

**Ekrandaki sayılar ile rapordakiler aynı mı?** Evet. `py -3 -m ayros.dogrula` raporlardaki sayıları uygulamadan yeniden hesaplar; arayüz oturumu da testlerde komut satırı motoruyla karşılaştırılır.

**Gerçek bir şehirde çalışır mı?** Model buna uygundur ama veri sentetiktir. Gerçek harita (OSM), canlı saha verisi, stok ve çok duraklı tur kapsam dışıdır.

## Söylenmemesi gerekenler

- "Teslimat yapıldı" demek için planlanan yük yetmez; simülasyonda araç hedefe varmalıdır.
- Kısmi teslimat veya koruma kuralı "daha iyi" diye sunulmamalı; kazanç ve kayıp birlikte söylenmeli.
- Sağlık ve kurtarma için yalnız ekibin hedefe varışı modellenir; tedavi veya kurtarma başarısı hesaplanmaz.
