<h1 align="center">AYROS MMY</h1>
<p align="center"><strong>Afet Yardım Rota Optimizasyon Sistemi</strong></p>
<p align="center">Python ile çizge modelleme, yol koşullarına duyarlı rota hesabı ve SVG görselleştirme.</p>
<p align="center"><a href="https://github.com/AYROS-MMY/afet-yardim-rota-planlama/actions/workflows/testler.yml"><img src="https://github.com/AYROS-MMY/afet-yardim-rota-planlama/actions/workflows/testler.yml/badge.svg" alt="Testler"></a></p>

AYROS MMY, simüle edilmiş bir afet bölgesinde yardım merkezlerinden afet noktalarına ulaşım rotaları hesaplayan bir akademik projedir. Dijkstra ve A* algoritmaları, açık ve hasarlı yolların tahmini geçiş sürelerini değerlendirerek en düşük süre maliyetli rotayı bulur; kapalı yolları aramaya dahil etmez.

Afet noktaları ayrıca aciliyet, yaralı ve etkilenen kişi sayısına göre açıklanabilir bir ihtiyaç puanıyla sıralanır. Merkezden erişilebilirlik ve rota süresi bu puandan ayrı gösterilir.

6. haftanın kapasite ve hizmet türü kısıtlı araç ataması, 7. haftada zaman içinde yürütülür. Araçların konumu ve görev durumu izlenir; yol kapanınca mevcut düğümden alternatif rota hesaplanır. Teslim edilen, araçta ayrılmış ve henüz atanmamış yardım miktarları ayrı tutulur. 8. haftada simülasyon yerel bir tarayıcı arayüzüne bağlandı; lojistikte kontrollü kısmi teslimat ve büyük araç koruma kuralı eklendi. Haftalık sürümlere ayrı dallardan erişilebilir.

**Mevcut sürüm:** Komut satırı ve yerel tarayıcı arayüzü · Python 3.11+ · Yalnızca standart kütüphane

[Hızlı başlangıç](#hızlı-başlangıç) · [Kullanım](#kullanım) · [Algoritmalar](#algoritmalar-ve-karşılaştırma) · [Yol modeli](#yol-modeli) · [Testler](#testler) · [Yol haritası](#yol-haritası)

Güncel sürüm: [8. hafta](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-8-kismi-teslimat) · [8. hafta belgesi](docs/hafta8.md) · [7. hafta](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-7-dinamik-simulasyon) · [Simülasyon ve deney kılavuzu](docs/simulasyon.md) · [6. hafta araç atama sürümü](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-6-arac-atama).

## Projenin amacı ve işleyişi

Afet sonrası yol hasarları, yardım merkezleri ile ihtiyaç noktaları arasındaki ulaşımı değiştirir. AYROS MMY, bu koşullarda kaynak ve rota kararlarını sentetik bir ağ üzerinde inceleyen bir karar destek prototipidir. Lojistik, sağlık ve kurtarma ihtiyaçları ayrı görevler olarak ele alınır.

1. JSON senaryosundan yol ağını, araçları ve görevleri yükle, girdileri doğrula.
2. Aciliyet, yaralı ve afetzede sayılarını kullanarak bölge ihtiyaç puanını hesapla.
3. Görev sırasına göre hizmet türü, kapasite, müsaitlik ve erişim koşullarını sağlayan aracı ata.
4. Dijkstra veya A* ile tahmini süre maliyeti en düşük rotayı hesapla.
5. Araçları yol sürelerine göre ilerlet, yol olayından etkilenen rotaları yeniden hesapla.
6. Araç konumunu, olayları, koli teslimlerini ve ekip varışlarını çıktılarda incele.

Bölge ihtiyaç puanı ile ulaşım süresi ayrı karar bilgileridir. İhtiyacı yüksek bir bölgenin erişimi kapandığında ihtiyaç kaydı korunur. Sağlık ve kurtarma görevlerinde ekibin hedefe varışı izlenir. Modelin kapsamı ve deney kuralları [simülasyon kılavuzunda](docs/simulasyon.md) açıklanır.

## Önizleme

![Düzensiz yerleşim ağında A* ile H0 merkezinden A5 afet noktasına hesaplanan rota](docs/astar_rota.svg)

Mavi çerçeve seçilen rotayı gösterir. Yeşil yollar açık, turuncu kesikli yollar hasarlı, kırmızı noktalı yollar kapalıdır. SVG dosyasını tarayıcıda açarak yolların üzerine geldiğinizde tür, mesafe ve süre ayrıntılarını görebilirsiniz.

## Özellikler

- **Dijkstra ve A* ile rota hesabı:** Başlangıç ve hedef seçimi; rota, toplam maliyet, temel süre ve mesafe çıktısı.
- **Tekrarlı karşılaştırma:** Aynı sorguda eşit maliyet kontrolü, incelenen düğümler ve medyan hesaplama süresi.
- **Yol koşullarının modellenmesi:** Değiştirilebilir hasar katsayısı ve kapalı yolların elenmesi.
- **Toplu erişilebilirlik sorgusu:** Bir merkezden bütün afet noktalarına bağımsız rota hesabı.
- **Geometri içeren senaryolar:** Düzensiz mahalleler, ana yollar, ara sokaklar, çıkmazlar ve köprüler.
- **SVG çıktısı:** Yol durumları, yol sınıfları, seçilen rota ve maliyet açıklamaları.
- **Veri doğrulama:** Geçersiz kimlikler, ölçümler, bağlantılar ve yol geometrileri için açıklayıcı hatalar.
- **Arama ölçümleri:** Maliyeti kesinleştirilen düğüm sayısı ve rota hesaplama süresi.
- **Arama görselleri:** İki algoritmanın kesinleştirdiği düğümler aynı ölçekte yan yana gösterilir.
- **İhtiyaç önceliklendirme:** Değiştirilebilir ağırlıklar, sabit referanslar ve kararlı eşitlik kurallarıyla 0–100 puan.
- **Açıklanabilir çıktılar:** Her ölçütün puan katkısı, erişilemeyen noktalar, JSON dışa aktarım ve SVG karşılaştırması.
- **Hizmet türüne uygun araç atama:** Lojistik, sağlık ve kurtarma için bağımsız görevler; kapasite, müsaitlik ve erişim kontrolleri.
- **Düğüm adımlı simülasyon:** Yol sürelerine göre araç hareketi, mevcut düğümden yeniden rota, bekleme ve tek seferlik varış kaydı.
- **Teslimat hesabı ve olay günlüğü:** Koli/ekip ayrımı, girdi özetleriyle tekrarlanabilir JSON ve açıklayıcı durum görselleri.
- **Yerel simülasyon arayüzü:** Adım adım ilerletme, yola tıklayarak kapatma, araç konumu, eski/yeni rota, olay kaydı ve görev tablosu.
- **Kontrollü kısmi teslimat:** Lojistik talebin birden fazla araca bölünmesi, büyük araç koruma eşiği ve açık/kapalı karşılaştırma deneyleri.

## Hızlı başlangıç

Git ve Python **3.11 veya üzeri** kurulu olmalıdır. Ek Python paketi kurulumu gerekmez.

```bash
git clone https://github.com/AYROS-MMY/afet-yardim-rota-planlama.git
cd afet-yardim-rota-planlama
```

Klonlama sonrası `main` üzerinde bütün uygulama, senaryolar, testler ve teknik belgeler hazırdır.

**En kolay yol (Windows):** proje klasöründeki **`baslat.bat`** dosyasına çift tıklayın. Uygun Python sürümünü kendisi bulur ve simülasyon arayüzünü tarayıcıda açar. Her şeyin çalıştığını tek seferde kontrol etmek için **`dogrula.bat`** dosyasına çift tıklayın; veri dosyalarını, raporlardaki sayıları, arayüzü ve bütün testleri denetler.

Komut satırından aynı işler:

```powershell
py -3 -m ayros.arayuz        # simülasyon arayüzü
py -3 -m ayros.dogrula --tam # uçtan uca doğrulama
```

`py` komutu yoksa `python` yazın. "No suitable Python runtime found" hatası, istenen sürümün kurulu olmadığını gösterir; `py -0` ile kurulu sürümleri görebilirsiniz. Python 3.11'den eski bir sürümle çalıştırılırsa program Türkçe bir uyarı verip durur.

Tek bir rotayı komut satırında hesaplamak için:

```powershell
py -3 -m ayros --start H0 --target A5 --algorithm astar --svg output/rota.svg
```

macOS/Linux üzerinde aynı komutta `py -3` yerine Python 3.11+ yorumlayıcınızın `python3` komutunu kullanın. Oluşan `output/rota.svg` dosyasını tarayıcıda açın. `output/` klasörü gerektiğinde oluşturulur ve Git takibine alınmaz.

### Fork üzerinden geliştirme

GitHub'da **Fork** düğmesiyle kendi kopyanızı oluşturun. Fork'un `main` dalı güncel uygulamayı içerir. Aşağıdaki `KULLANICI_ADINIZ` alanını kendi GitHub adınızla değiştirin:

```powershell
git clone https://github.com/KULLANICI_ADINIZ/afet-yardim-rota-planlama.git
cd afet-yardim-rota-planlama
git remote add upstream https://github.com/AYROS-MMY/afet-yardim-rota-planlama.git
git switch -c gelistirme/ozellik-adi
py -3 -m unittest discover -s tests -v
py -3 scripts/run_simulation_examples.py
```

Yeni geliştirmeyi kendi dalınıza commit edip fork'unuza gönderin, ardından bu depoya pull request açın. Ana depodan güncelleme almak için `git fetch upstream` kullanabilirsiniz. Uygulamanın çalışması için `ayros/`, `data/` ve `scripts/` klasörleri gereklidir. Testler `tests/`, teknik notlar ve sabit deney kayıtları `docs/` altındadır. Akademik raporlar ile çalıştırma sırasında oluşan `output/` dosyaları yerelde tutulur.

Varsayılan senaryoda beklenen sonuç:

```text
Rota: H0 -> K09 -> K10 -> K11 -> K25 -> K26 -> K30 -> K31 -> K28 -> A5
Maliyet / hasar dahil tahmini süre: 38.08 dk
Temel süre (hasar etkisi hariç): 34.84 dk
Toplam mesafe: 17.60 km
```

## Kullanım

### Optimal eşleştirme ve dayanıklılık (9. hafta)

```powershell
py -3 -m ayros.simulate --method optimal   # ikinci atama yöntemi
py -3 scripts/compare_optimal.py           # açgözlü ↔ optimal karşılaştırması
py -3 scripts/run_robustness.py            # 900 simülasyonluk rastgele yol kapanması deneyi
py -3 scripts/run_earthquake.py            # 600 simülasyonluk deprem deneyi
```

Aynı kurallar altında (araç başına tek görev, tür, kapasite, müsaitlik, erişim, bölünmez talep) Macar yöntemiyle kesin en iyi eşleştirme: 12 araçla **455 yerine 565 koli** taşınır; açgözlü yöntem optimumun **%80,5**'inde kalır. Rastgele 10/30/60 yol kapanmasında (her biri 100 tohum, eşleştirilmiş tasarım) optimal eşleştirme açgözlüden ortalama +110 koli fazla taşır (p < 0,001); kısmi teslimat + koruma ise yardımı en erken ulaştırır. Deprem modelinde hasar bir merkez etrafında kümelenir: ortalama 21 yol kapatan şiddetli bir deprem, depremlerin %16'sında en az bir afet noktasını tamamen koparır (rastgele kapanmada bunun için 60 yol gerekir). Arayüzde haritaya tıklayarak **deprem, yangın, sel veya heyelan** oluşturabilir, **Yöntemleri karşılaştır** ile aynı olaylarda dört politikayı yan yana görebilirsiniz. Ayrıntılar, güven aralıkları ve sınırlar: [değerlendirme belgesi](docs/degerlendirme.md).

![Rastgele yol kapanmalarında teslim süresi](docs/dayaniklilik.svg)

### Uçtan uca doğrulama (9. hafta)

```powershell
py -3 -m ayros.dogrula        # ortam, veri dosyaları, rapor sayıları, arayüz
py -3 -m ayros.dogrula --tam  # + bütün birim testleri
```

Komut her kontrol için `[TAMAM]` veya `[HATA]` yazar ve sonunda kaç kontrolün geçtiğini özetler. Raporlarda geçen sayılar (örneğin 12 araçla 455 koli, köprü kapanınca S02'nin 67,79. dakikada varması, 8. haftadaki 455/440/520 koli) [docs/rapor_sayilari.json](docs/rapor_sayilari.json) dosyasında kaynaklarıyla birlikte tutulur ve uygulamadan yeniden hesaplanarak karşılaştırılır. Bir sayı bilerek değişirse hem raporu hem bu dosyayı güncelleyin. Sunum öncesi akış için [demo rehberi](docs/demo.md), ekip için [sunum notları](docs/sunum_notlari.md) hazırdır.

### Simülasyon arayüzü

`baslat.bat` dosyasına çift tıklayın ya da:

```powershell
py -3 -m ayros.arayuz
```

Tarayıcıda `http://127.0.0.1:8765/` açılır (port doluysa sıradaki boş port kullanılır). İlk açılışta beş adımlık bir kullanım rehberi gösterilir ve **Yeşilköy** adlı küçük, yer adları yazılı bir eğitim kasabası yüklenir. Ekran üç bölümdür:

- **Sol:** (1) gruplanmış senaryolar: *Başlangıç* (Yeşilköy, köprü yıkılması, çarşıda yangın), *Farklı haritalar ve afetler* (ızgara şehir, dağ köyleri, nehir deltası; yangın, heyelan, taşkın), *Bölgesel ağ* (rapor senaryoları) ve *Deney ağları*; (2) araçların nasıl dağıtılacağı, düz dille: **Önce en acil (açgözlü)** / **En çok yardım (optimal)**, **Yükü böl (kısmi teslimat)** ve **Büyük aracı sakla** (seçilen eşik bir örnekle açıklanır: “%50: 100 koliluk araç, 50 koliden az kalan yük için yola çıkmaz”); (3) afet araçları: **deprem**, **yangın** (her adımda büyür), **sel** (su seviyesine göre, yalnız nehirli haritalarda) ve **heyelan**.
- **Orta:** teslim edilen, yolda, atanamayan yardım ve mahsur araç kartları; **“şu an ne oluyor”** kutusu (son olayı düz bir cümleyle anlatır: hangi araç nerede yolunu değiştirdi, hangi afet kaç yolu kapattı); araçların animasyonla hareket ettiği harita (yakınlaştırma, kaydırma, ipucu, yer adları, dört harita stili: **Açık, Arazi, Gece, Yüksek kontrast**); oynat, adım, sona git ve hız düğmeleri.
- **Sağ:** Araçlar, Görevler (atanmama nedeniyle), Olaylar ve Karşılaştır (aynı olaylar ve afetlerle dört yöntemin grafikli karşılaştırması; henüz gerçekleşmemiş zamanlanmış afetler de dahil).

Her ayarın yanındaki **?** düğmesi ve üstteki **📖 Sözlük**, terimleri (aciliyet, koli, hasarlı yol, yeni rota, koruma eşiği…) örnekle açıklar. Bir yola tıklayınca açık/hasarlı/kapalı seçilir; üzerinde araç bulunan yol kilitlidir. Hesaplar Python motorunda yapılır, sayfa yalnız durumu çizer. Kısayollar: **Boşluk/→** adım, **P** oynat/duraklat, **S** baştan, **D** deprem, **Y** yangın, **N** yer adları, **M** harita stili, **F** tam ekran, **0** tümünü göster, **+/−** yakınlaştır, **Esc** iptal.

**Tam ekran (F):** sol ayar paneli gizlenir, harita ekranın büyük kısmını kaplar; üstte göstergeler ve anlatım kutusu, altta oynatma, sağda araç/görev paneli kalır. Simülasyonu sunumda izlemek için idealdir; **F** veya **Esc** ile çıkılır.

**Kendi senaryonu kur:** Senaryo listesinin üstündeki düğmeyle boş, 12 × 8 km'lik ızgaralı bir harita açılır. Tıklayarak **depo** (araçların çıktığı yer), **afet noktası** (aciliyet 1–5, afetzede/yaralı sayısı, koli ihtiyacı, sağlık ve kurtarma ekibi), **kavşak** ve **yol** (ana yol, ara yol, sokak, köprü; açık/hasarlı/kapalı) eklenir; seçilen depoya lojistik/sağlık/kurtarma aracı konur, noktalar sürüklenerek taşınır. Sol paneldeki kontrol listesi eksikleri ve uyarıları (depodan yolu olmayan nokta, kapasiteden büyük talep, sağlık aracı olmadan sağlık ihtiyacı) anlık gösterir. **Simülasyonu başlat** ile hazır senaryolarla aynı motor çalışır: yöntem seçimi, afetler ve karşılaştırma kullanılabilir. Çizim tarayıcıda saklanır, JSON olarak kaydedilip yüklenebilir. Taslak sunucuda `ayros/ozel.py` ile hazır senaryolarla aynı doğrulamadan geçirilir (yol süresi düz mesafe ve yol türü hızından hesaplanır: 60/40/25/30 km/sa).

Arayüz, isteğe bağlı bir tarayıcı testiyle uçtan uca denetlenir (60 kontrol: bütün düğmeler ve senaryolar, hızlı tıklama stres testi, tam ekran, senaryo editörü, yol kapatma, dört afet aracı, yangının büyümesi, selde köprülerin kapanması, sözlük, yer adları, harita stilleri, karşılaştırma, klavye, 1366×768 ekran ve konsol hatası olmaması):

```powershell
pip install playwright && py -3 -m playwright install chromium
py -3 scripts/arayuz_tarayici_testi.py
```

![Yeşilköy: çarşıda büyüyen yangın ve “şu an ne oluyor” kutusu](docs/arayuz_yangin.png)

![Nehir deltasında taşkın ve dört yöntemin karşılaştırması](docs/arayuz_sel.png)

![Kendi senaryonu kur: boş haritaya depo, afet noktası ve yol çizimi](docs/arayuz_editor.png)

![Tam ekran izleme modu](docs/arayuz_tam_ekran.png)

Yeni haritalar `py -3 scripts/harita_uret.py` ile yeniden üretilebilir; afet modellerinin kuralları ve dört haritadaki sonuçlar [değerlendirme belgesinin 5. bölümündedir](docs/degerlendirme.md#5-farklı-haritalar-ve-afet-türleri).

Kısmi teslimatı komut satırında denemek ve 8. hafta deneylerini üretmek için:

```powershell
py -3 -m ayros.simulate --partial --protect-ratio 0.5
py -3 scripts/run_week8_experiments.py
```

Bölgesel ağda teslim edilen koli kısmi teslimat kapalı/açık/korumalı koşullarda **455 / 440 / 520** olur; kısmi teslimat ilk yardımı hızlandırır ama filoyu öndeki görevlere harcayabilir. Koruma kuralının tek bölgede gereksiz açık yük bıraktığı karşı örnek de raporlanır. [Kurallar, deney tablosu ve sınırlar](docs/hafta8.md).

![Mikro deneylerde teslimat zaman çizelgesi](docs/hafta8_kismi_teslimat.svg)

### Araç hareketi ve yol kapanması

Proje klasöründen çalıştırın:

```powershell
py -3 scripts/run_simulation_examples.py
```

`output/hafta7/simulasyon.svg` görselini tarayıcıda açın. Aynı klasörde her deneyin JSON olay günlüğü oluşur. Küçük örnekte normal teslimat **4 dakika**, kapanan yola alternatif rota ile teslimat **8 dakika** sürer. İki çıkış da kapanırsa araç **K'de bekler**; 100 koli teslim edilmiş sayılmaz.

![Yol açıkken, kapandığında ve alternatif olmadığında araç durumu](docs/simulasyon.svg)

Aynı kurallar 180 düğümlü bölgesel ağda da sınanır. R178 köprüsü kapanınca yalnız bu köprüyü kullanan S02 sağlık aracı R179 üzerinden yeni rota bulur; varışı **53,575 dakikadan 67,79 dakikaya** çıkar, diğer araçların varışı değişmez. Üç köprü birden kapanırsa S02 ve V04 bekler, teslim edilen koli **455'ten 405'e** iner. [Köprü deneyleri](docs/simulasyon.md#bölgesel-ağda-köprü-olayları).

Araçların kullandığı 85 yol tek tek kapatıldığında en büyük toplam gecikmeyi köprü değil, **H0 merkezinin çıkış yolu R079** oluşturur (23,15 dk, 4 araç). Hiçbir yolun tek başına kapanması bir aracı hedefsiz bırakmaz. [Yol kritikliği analizi](docs/simulasyon.md#yol-kritikliği-hangi-yol-kapanırsa-yardım-en-çok-gecikir).

![Bölgesel ağda köprü kapanınca yeniden rota](docs/bolgesel_kopru.svg)

Ana bölgesel senaryoyu tek başına çalıştırmak için:

```powershell
py -3 -m ayros.simulate --json output/hafta7_bolgesel.json
```

Yol olayı olmayan bu koşulda **11 araç hedefine ulaşır**, **455 koli teslim edilir**, **2 sağlık ve 2 kurtarma ekibi ulaşır**; **475 koli** henüz atanmamıştır. Son varış **53,575 dakika** olur. Bunlar simülasyon sonuçlarıdır; gerçek saha teslimatı değildir. Sağlık/kurtarmada yalnız ekip varışı modellenir.

Bir adım sıradaki düğüme varışı işler; sabit bir dakika değildir. Yol olayı kontrol noktalarında uygulanır; üzerinde araç olan yol değişimi reddedilir. Canlı harita kontrolleri ve kısmi teslimat 8. haftada eklendi. [Olay kuralları, durum alanları, örnekler ve sınırlar](docs/simulasyon.md).

### İhtiyaç türüne göre görev dağıtımı

Başlangıçtaki araç görev planını üretmek için proje klasöründen çalıştırın:

```powershell
py -3 -m ayros.dispatch --json output/hafta6_atama.json --svg output/hafta6_atama.svg --html output/hafta6_araclar.html
```

`output/hafta6_araclar.html` dosyasını tarayıcıda açın. Bölge panelinden **A08** seçildiğinde üç bağımsız ihtiyaç görünür: 120 koli lojistik, bir sağlık ekibi ve bir kurtarma ekibi. Bölgenin rotalarını göster düğmesi yalnızca o bölgeye atanan araçları gösterir. Soldan araç seçimi tek rotayı gösterir; tüm görevler bütün rotaları geri getirir. Kareler çıkış merkezlerini, halkalar hedefleri, oklar gidiş yönünü gösterir. Bu ekran başlangıç planıdır; henüz hareketli simülasyon değildir.

![İhtiyaç türlerine göre görev atama ve rotalar](docs/arac_atama.svg)

Varsayılan `data/gorev_senaryosu_12_arac.json`, **12 araç ve 16 görev** içerir. **11 görev atanır:** 7 lojistik görevde 455 koli, 2 sağlık ve 2 kurtarma ekibi görevi. A08'e V03 (lojistik), S01 (sağlık) ve K02 (kurtarma) atanır. K01 daha acil A03 görevindedir. A11 lojistik görevi kapasite nedeniyle beklerken sağlık görevi S02'ye atanır. A12 erişilemez; üç lojistik görevde boş araç kalmaz. Bir görev atanması teslimat gerçekleştiği anlamına gelmez.

Özet kartlarında **930 koli ihtiyaç, 455 koli planlanan yük ve 475 koliye henüz araç atanmadığı** ayrı gösterilir. Araç kartları planlanan yük/kapasite bilgisini içerir. Tekrarlanabilir başlangıç kaydı: [6. hafta deney çıktısı](docs/deneyler/hafta6_baslangic.json).

9 araçlı karşılaştırma sürümü `--fleet data/gorev_senaryosu.json` ile korunmuştur: 8 görev ve 340 koli.

Karar sırası: **görev aciliyeti → bölge ihtiyaç puanı → hedef/görev kimliği**. Uygun türde, boş, müsait, yeterli kapasiteli ve erişebilir araçlar arasından en kısa süreli olan seçilir; eşit sürede araç kimliği kullanılır. Lojistik birimi standart kolidir. Sağlık/kurtarma araçları bir ekip görevini taşır; hasta tahliyesi veya kurtarma başarısı hesaplanmaz. Aciliyet ve miktarlar sentetik senaryo girdileridir; yaralı sayısından otomatik türetilmez.

```powershell
py -3 -m ayros.dispatch --algorithm dijkstra
py -3 -m ayros.dispatch --fleet data/arac_senaryosu.json
py -3 -m ayros.dispatch --help
```

İkinci komut eski, yalnızca koli içeren sürüm 1 senaryosunu çalıştırır (5 atama, 340 koli). Yeni sürüm 2 şeması ve kısıtlar [araç atama yönteminde](docs/arac_atama.md) açıklanır. `--scenario`, `--fleet`, `--priority-policy`, `--damage-factor` girdileri değiştirir. Çıktıların girdiler üzerine yazılması engellenir. Çıkış kodları: başarılı değerlendirme **0**, veri/dosya hatası **1**, hatalı komut **2**. Bazı görevlerin atanamaması tamamlanan değerlendirmenin hatası değildir.

Yöntem tek turluk açgözlü atamadır; global filo optimumunu veya en fazla göreve hizmeti garanti etmez. Stok, çoklu sefer, bölünmüş teslimat ve hareket henüz modellenmez.

### İhtiyaç öncelikleri

```powershell
py -3 -m ayros data/bolgesel_ag.json --start H0 --prioritize --priority-svg output/oncelik.svg --priority-json output/oncelik.json
```

![Bölgesel ağdaki ihtiyaç puanları ve merkezden erişim](docs/oncelik_siralamasi.svg)

Varsayılan politikada ilk üç nokta **A08: 63,24**, **A03: 61,94**, **A11: 61,58** puandır. A12 **31,76** puanla listede kalır; iki girişi kapalı olduğu için erişimi ayrıca **ULAŞILAMIYOR** olarak gösterilir. Puan sırası araç ataması veya ziyaret sırası değildir.

Formül: `100 × [0,50 × aciliyet/5 + 0,30 × min(yaralı/100, 1) + 0,20 × min(afetzede/500, 1)]`.

Ağırlıklar ve 100/500 referansları eğitim amaçlı başlangıç varsayımlarıdır; kurum onaylı karar ölçütleri değildir. Aciliyet 1–5 aralığında olduğundan en düşük aciliyet de puana katkı verir. Yaralı sayısı afetzede sayısının bir alt kümesidir; ayrı katkı yaralı ihtiyacına ek ağırlık vermek içindir.

`data/oncelik_politikasi.json` dosyasının bir kopyasını düzenleyip `--priority-policy DOSYA` ile kullanabilirsiniz. Ağırlıklar 0–1 aralığında ve toplamları 1; referanslar pozitif tam sayı olmalıdır. Sabit referanslar sayesinde başka bir hedefin eklenmesi mevcut puanları değiştirmez. Referansı aşan katkılar doyurulur, ham sayılar JSON'da korunur. Eşit puanda aciliyet, yaralı ve afetzede sayıları azalan, son eşitlikte kimlik artan sırada değerlendirilir. Sıralama yuvarlanmamış puanlarla yapılır.

```powershell
py -3 -m ayros data/bolgesel_ag.json --start H1 --prioritize --algorithm astar --priority-policy data/oncelik_politikasi.json
py -3 scripts/analyze_priorities.py
```

Deney iki ağda üç politika, her merkez, iki hasar katsayısı ve iki algoritmayla **60 değerlendirme ve 576 hedef kaydı** üretir. Aynı politikada merkez, yol maliyeti ve algoritma değişse de ihtiyaç sırası korunur. Etkilenen kişi sayısına daha yüksek ağırlık veren örnekte bölgesel ağın ilk hedefi A11 olur. Ayrıntılar: [Önceliklendirme yöntemi](docs/onceliklendirme.md).

### Rota ve algoritma karşılaştırması

Algoritmayı seçin veya aynı sorguda ikisini karşılaştırın:

```powershell
py -3 -m ayros --start H0 --target A5 --algorithm dijkstra
py -3 -m ayros --start H0 --target A5 --algorithm astar
py -3 -m ayros --start H0 --target A5 --compare --repeats 50
```

Algoritma belirtilmezse Dijkstra kullanılır. `--compare` iki algoritmayı çalıştırır; bu seçenek `--algorithm` ve `--svg` ile birlikte kullanılmaz. `--repeats` yalnızca karşılaştırma için geçerlidir ve 1–1000 arasında seçilir; varsayılanı 30'dur.

Seçilen merkezden bütün afet noktalarını sorgulayın:

```powershell
py -3 -m ayros --start H0 --all-targets
py -3 -m ayros --start H1 --all-targets
py -3 -m ayros --start H0 --all-targets --algorithm astar
py -3 -m ayros --start H0 --all-targets --compare --repeats 50
```

Hasarın ek süre etkisini kaldırarak rota seçimini karşılaştırın:

```powershell
py -3 -m ayros --start H0 --target A5 --damage-factor 1 --svg output/hasar_1.svg
```

Bu sorgu farklı bir rota üzerinden **28,90 dakika** ve **15,18 km** verir. [Karşılaştırma görseli](docs/hafta3_hasar_1.svg) depoda hazır bulunur. Katsayının 1 olması kapalı yolları açmaz.

Kendi JSON senaryonuzu veya küçük doğrulama örneğini çalıştırın:

```powershell
py -3 -m ayros data/hafta3_ornek.json --start S --target T
py -3 -m ayros --help
```

`--all-targets`, her hedef için ayrı sonuç üretir; ziyaret sırası veya araç ataması yapmaz. SVG üretimi için tek bir hedef seçilmelidir. Ulaşılamayan hedefte “Rota bulunamadı” mesajı verilir. Çıkış kodları: başarı **0**, veri/dosya hatası **1**, komut kullanımı hatası **2**, tek hedefe ulaşılamaması **3**. Toplu sorgu tamamlandığında bazı hedefler erişilemez olsa da çıkış kodu **0** olur.

## Yol modeli

### Büyük ağ ve arama görselleştirme

İkinci senaryo **180 düğüm, 348 yol, 3 merkez ve 12 afet noktası** içerir. Önceki 40 düğümlü ağ varsayılan olarak korunur. Büyük ağı karşılaştırmak ve iki aramanın incelediği düğümleri görmek için:

```powershell
py -3 -m ayros data/bolgesel_ag.json --start H0 --target A11 --compare --repeats 50 --search-svg output/arama.svg
```

`output/arama.svg` dosyasını tarayıcıda açın. Sarı halkalar **maliyeti kesinleştirilen** düğümleri, mavi çizgi bulunan rotayı gösterir. Düğüm üzerine gelince sıra numarası okunur. Bu kayıtlar süre deneyinden ayrı iki sorguda alınır; `--search-svg` yalnızca `--compare` ve tek hedefle kullanılır. Erişilemeyen hedefin arama görseli de üretilebilir.

![Bölgesel ağda H0-A11 aramalarının yan yana görünümü](docs/bolgesel_arama.svg)

H0 → A11, hasar katsayısı 2 örneğinde iki algoritma da **53,575 dakika** bulur (terminalde iki basamakla **53,58** gösterilir). Dijkstra **129**, A* **89** düğüm inceler. [40 düğümlü ağdaki arama görünümü](docs/kucuk_ag_arama.svg) de mevcuttur. Görseller araç hareketi göstermez.

Senaryonun tasarımı ve sonraki özelliklerde nasıl kullanılacağı [deney rehberinde](docs/deneyler.md) açıklanır.

### Yol maliyeti ve senaryo verisi

Yol ağı, çift yönlü ve ağırlıklı bir çizgedir. Düğümler yardım merkezi, kavşak veya afet noktası; kenarlar bu noktaları bağlayan yollardır. Dijkstra ve A* uygulamaları proje kodundadır; `heapq` yalnızca öncelik kuyruğu olarak kullanılır.

- **Açık yol:** Maliyet temel geçiş süresidir.
- **Hasarlı yol:** Maliyet, temel süre × hasar katsayısıdır. Katsayı varsayılan olarak **2**, en az **1** olur.
- **Kapalı yol:** Senaryo verisinde tutulur, rota aramasında kullanılmaz.

Maliyet birimi **dakika**, mesafe birimi **kilometredir**. En düşük süre maliyeti aranır; mesafe ayrı raporlanır. Hasar dahil tahmini süre ile rota maliyeti bu modelde aynı değerdir. Afet ihtiyaçları öncelik sırasını ve araç atamasında hedeflerin ele alınma sırasını belirler; tek bir rotanın yol maliyetine eklenmez.

Ana senaryo `data/hafta3_genis_ag.json` dosyasıdır:

- **40 düğüm:** 2 yardım merkezi, 6 afet noktası ve 32 kavşak.
- **65 yol:** 51 açık, 9 hasarlı ve 5 kapalı yol.
- **İki köprü:** Derenin ayırdığı yakaları birbirine bağlar.
- **Erişim örneği:** A6'nın iki girişi de kapalıdır; her merkezden 6 afet noktasının 5'ine ulaşılır.

Yolun isteğe bağlı `via` koordinatları geometrisini, `road_type` alanı sınıfını belirler. Ara geometri noktaları yeni kavşak oluşturmaz. Mesafeler çizilen yol parçalarının toplamından hesaplanır. Temel süreler ana yol, ikincil yol, sokak ve köprü için sırasıyla **40, 30, 20 ve 25 km/saat** varsayımlarına dayanır.

Koordinatlar yerel düzlemdedir; gerçek enlem/boylam değildir. Ağ, hızlar ve hasar katsayısı sentetiktir; gerçek şehir veya canlı saha verisi kullanılmaz. Her komut sabit bir senaryoyu çözer.

Senaryoyu aynı verilerle yeniden üretmek için:

```powershell
py -3 scripts/generate_week3_scenario.py
```

## Algoritmalar ve karşılaştırma

Dijkstra, başlangıçtan gelen birikmiş süreyi (`g`) kullanır. A*, buna hedefe kalan sürenin alt sınırını (`h`) ekleyerek `f = g + h` değeriyle öncelik verir. İki terim de **dakikadır**. Hedef ilk görüldüğünde değil, öncelik kuyruğundan alındığında arama biter.

A* tahmini `h(n) = alpha × Öklid(n, hedef)` biçimindedir. `alpha`, geçilebilir yolların **süre maliyeti / uçlar arasındaki kuş uçuşu mesafe** oranlarının en küçüğüdür. Böylece her kenarda `alpha × mesafe ≤ maliyet` sağlanır; üçgen eşitsizliği tahmini tutarlı kılar. Kapalı yollar hesaba katılmaz. Aynı koordinattaki uçlar oran hesabında atlanır; güvenli bir ölçek üretilemezse `h = 0` kullanılır. Bu seçim farklı hızlara sahip eski JSON senaryolarını da destekler. A*'ın teorik temeli için [Hart, Nilsson ve Raphael'in çalışması](https://www.cs.auckland.ac.nz/courses/compsci709s2c/resources/Mike.d/astarNilsson.pdf) incelenebilir.

Ölçümler her algoritma için **2 ısınma çalıştırmasından** sonra alınır. Algoritmaların sırası her turda değiştirilir; sonuçta **medyan** süre gösterilir. Maliyet ve A* tahmini hazırlama, arama ve rotayı geri kurma süreye dahildir. JSON okuma, terminal çıktısı ve SVG üretimi dahil değildir. İncelenen düğüm sayısı, kuyruktan alınıp maliyeti kesinleştirilen benzersiz düğümlerdir; başlangıç ve erişilen hedef de sayılır. Eşit maliyetli birden fazla rota varsa düğüm dizileri farklı olabilir.

İki merkez × altı hedef × iki hasar katsayısı deneyini yeniden çalıştırın:

```powershell
py -3 scripts/compare_algorithms.py --repeats 50
```

`output/algorithm_comparison.json`, 24 sorgunun rotalarını, düğüm sayılarını, ham süre örneklerini ve medyanlarını içerir. Python/platform bilgisi, UTC ölçüm zamanı ve senaryonun SHA-256 özeti de kaydedilir. Bu üretilen dosya Git'e eklenmez.

Birden fazla ağı aynı deneyde çalıştırmak için `--scenario` tekrar edilebilir:

```powershell
py -3 scripts/compare_algorithms.py --scenario data/hafta3_genis_ag.json --scenario data/bolgesel_ag.json --repeats 50 --output output/ag_karsilastirma.json
```

Bu komut **96 sorgu** üretir: ilk ağda 24, bölgesel ağda 72. JSON sürüm 2'de `scenarios` her ağın kimliğini, boyutunu ve SHA-256 özetini tutar; her sonuç kendi `scenario` alanını taşır. Tek ağda eski üst düzey `scenario` ve `scenario_sha256` alanları da korunur.

**Yerel deney sonucu (Python 3.11.4, Windows, 50 tekrar):** 40 düğümlü ağda 20 erişilebilir sorgunun minimum maliyetleri aynı, A6'ya yönelik 4 sorgu erişilemezdir. Düğüm sayılarının toplamı Dijkstra için **669**, A* için **474** oldu (yaklaşık **%29 azalma**). 180 düğümlü ağda 66 erişilebilir sorgunun maliyetleri aynı, A12'ye yönelik 6 sorgu erişilemezdir. Toplamlar **7203 ve 5094** oldu (yaklaşık **%29 azalma**). Her ağdaki erişilebilir sorguların tamamında A* daha az düğüm inceledi.

Sorgu medyanlarının aritmetik ortalaması 40 düğümlü ağda yaklaşık **0,088 / 0,104 ms**, 180 düğümlü ağda **0,409 / 0,501 ms** oldu (Dijkstra / A*). Bunlar tek bir birleşik medyan değildir. Hazırlık dahil bu deneyde A* iki ağda da toplam sürede üstünlük göstermedi. Süreler bilgisayarın yüküne göre değişir. İki farklı topoloji, genel bir ölçeklenme veya karmaşıklık kanıtı değildir; düğüm sayısı yanında yol sayısı ve ağ yapısı da değişmektedir.

## Proje yapısı

```text
ayros/       Çizge, rota, ihtiyaç önceliği, araç atama, simülasyon, yerel arayüz ve çıktılar
data/        Çalıştırılabilir senaryolar ve küçük doğrulama örneği
docs/        Proje görselleri ve mevcut teknik notlar
scripts/     Tekrarlanabilir senaryo üretimi ve karşılaştırma deneyi
tests/       Veri modeli, rota doğruluğu, geometri ve CLI testleri
```

## Testler

```powershell
py -3 -m unittest discover -s tests -v
```

**234 test metodu**, veri doğrulama, kapalı yollar, hasar etkisi, ulaşılamayan hedefler, yol geometrisi, köprü kapanmaları, SVG ve komut satırı davranışlarını kapsar. Önceki 48 küçük ağ sorgusu bağımsız tam yol taramasıyla kontrol edilir. A* için 12 sabit tohumlu küçük ağdaki **144 sorgu**, 40 düğümlü ağdaki **24 sorgu** ve bölgesel ağdaki **72 sorgu** bağımsız Bellman–Ford hesabıyla karşılaştırılır. Tahminin tutarlılığı, arama kayıtlarının sonuçları değiştirmemesi, SVG düğümlerinin tam kayda eşitliği, düzlemsel topoloji, köprü kapanmaları ve çoklu ağ deney dosyası ayrıca sınanır. Döngü içindeki sorgular test metodu sayısına eklenmez. Önceliklendirme için eklenen 23 test; puan hesabı, 300 bağımsız rasyonel örnek, monotonluk, doygunluk, eşitlik, erişim bağımsızlığı, JSON/SVG ve CLI hata durumlarını kapsar.

Araç ataması için 35 yeni test; hizmet türü, görev aciliyeti, bağımsız bölge ihtiyaçları, koli/ekip birimleri, eski şema uyumluluğu, kapasite, müsaitlik, tek görev, eşitlik, erişim gerekçeleri, A*/Dijkstra uyumu, JSON/SVG eşleşmesi, girdi koruması ve açgözlü yöntemin karşı örneğini kapsar.

Simülasyon için 27 yeni test; zamanlı hareket, kapanmada yeniden rota, yol açılamadığında bekleme, yeniden açılma, tek seferlik teslimat, miktar korunumu, veri sırası, hata sonrası durumun korunması, tekrarlanabilir JSON üretimi, bölgesel ağda köprü kapanması/hasarı/izolasyonu ve yayımlanan deney kayıtlarının yeniden üretimle eşleşmesini ve Türkçe karakter desteklemeyen konsollarda (ör. İngilizce Windows) komut satırının çökmemesini ve yol kritikliği sıralamasını kapsar.

8. hafta için 24 yeni test; kısmi teslimat kuralları, büyük araç koruması ve karşı örneği, kısmi teslimattan sonra yol kapanması/izolasyonu, miktar korunumu, araç başına tek sefer, arayüz oturumunun komut satırı motoruyla aynı sonucu vermesi, HTTP uç noktaları ve hata mesajları ile yayımlanan 8. hafta deney kayıtlarının yeniden üretimini kapsar.

9. hafta için 34 yeni test; rastgele yol açma/kapama/hasar olaylarıyla 5 ağda ve 4 politikada yürütülen bağımsız simülasyon denetimi (her adımda kalan rotanın bağımsız Dijkstra ile en kısa olduğu, "yol yok" diyen aracın gerçekten yolsuz olduğu, miktar korunumu, kapalı yola hiç girilmemesi), A* ve Dijkstra ile aynı varış zamanları, açılan yolun başka araçlara da kısa rota vermesi (düzeltilen hata), deprem modelinin doğrulaması, belirlenimciliği, yalnız etki alanında ve yalnız kötüleştirerek çalışması, araç üzerindeki yolları koruması, karşılaştırmanın ekrandaki sonucu aynen tekrarlaması, Macar yönteminin 250 rastgele matriste kaba kuvvetle aynı sonucu vermesi, optimal yöntemin kuralları (tek görev, tür, kapasite, erişim) koruması ve 25 rastgele filoda açgözlüden hiç kötü olmaması, dayanıklılık kaydının yeniden üretimi ve istatistik tutarlılığı, işaret testi, doğrulama komutunun bütün kontrolleri geçmesi, rapor sayılarının uygulamadan aynen çıkması, yanlış sayının beklenen/bulunan değerle raporlanması, tanınmayan veya bozuk veri dosyası mesajları, dolu port mesajı ve sıradaki boş porta geçiş ile Windows başlatıcılarını kapsar.

Afet türleri için 17 yeni test; yangın/sel/heyelan girdilerinin doğrulanması, yangının büyümesi ve üst sınırı, iç bölgenin kapanıp kenarın hasarlanması, selin nehir gerektirmesi ve seviyeyle genişlemesi, yüksek seviyede bütün köprülerin kapanması, heyelanın yalnız yarıçap içinde çalışması, afetlerin yalnız kötüleştirmesi ve araç üzerindeki yolu koruması, dört yeni haritanın yüklenmesi, bütün yeni senaryoların tutarlı bitmesi, yangın büyürken hiçbir aracın kapalı yola girmemesi, karşılaştırmanın henüz gerçekleşmemiş afetleri de içermesi ve ekrandaki sonucu aynen tekrarlaması ile `/api/hazard` uç noktasını kapsar. Bağımsız simülasyon denetimi dört yeni haritayla birlikte 9 ağda çalışır. Kullanıcı senaryosu için 7 test; taslağın senaryoya dönüşümü (mesafe, süre, araç ve görev kimlikleri), 14 hatalı taslağın anlaşılır mesajla reddedilmesi, sınırlar, kendi haritada simülasyon/karşılaştırma/afet ve `/api/custom` akışını (hatalı taslağın çalışan oturumu bozmaması dahil) kapsar.

Testler her gönderimde [GitHub Actions](.github/workflows/testler.yml) ile Windows ve Linux üzerinde, Python 3.11 ve 3.13 ile otomatik çalışır.

Hesaplama süresi maliyet hazırlama, arama ve rota kurmayı içerir; dosya okuma ve SVG üretimini içermez. Tek çalıştırmanın süresi karşılaştırmalı performans sonucu olarak değerlendirilmez.

## Yol haritası

- [x] Çizge modeli ve JSON senaryo doğrulama
- [x] Dijkstra, yol durumu maliyeti ve erişilebilirlik sorguları
- [x] Geometri içeren yol ağı ve SVG rota görselleştirme
- [x] A* ve aynı koşullarda algoritma karşılaştırması
- [x] Afet noktalarının açıklanabilir ihtiyaç puanı ve merkezden erişim değerlendirmesi
- [x] Temel çoklu araç görev dağıtımı (tek tur, kapasite ve müsaitlik)
- [x] Düğüm adımlı hareket, yol olayından sonra yeniden rota ve teslimat takibi
- [x] Simülasyonun yerel harita arayüzüne bağlanması
- [x] Kontrollü kısmi teslimat ve yakın küçük / uzak büyük araç deneyleri
- [x] Uçtan uca doğrulama komutu, tek tıkla başlatma ve demo rehberi
- [x] İkinci atama yöntemi (optimal eşleştirme) ve istatistiksel dayanıklılık deneyi
- [x] Deprem merkezli hasar modeli, arayüzde deprem modu ve yöntem karşılaştırma paneli
- [x] Bağımsız simülasyon denetimi ve yeniden tasarlanan, tarayıcıda test edilen arayüz
- [x] Dört yeni harita (kasaba, ızgara şehir, dağ köyleri, nehir deltası), yangın/sel/heyelan, sözlük ve anlatım kutusu
- [x] Kendi senaryonu kur editörü ve tam ekran izleme modu
- [x] Final raporu ([PDF](docs/final/AYROS_MMY_Final_Proje_Raporu.pdf), [DOCX](docs/final/AYROS_MMY_Final_Proje_Raporu.docx))
- [ ] Ekip sunumu

9. hafta final teslimine yönelik kabul ölçütleri: [Kalan haftaların planı](docs/yol_haritasi.md).

## Ekip ve akademik bağlam

**Muhammet Altınoluk · Mert Aydın · Yusuf Öksüz**

Fırat Üniversitesi, Mühendislik Fakültesi, Bilgisayar Mühendisliği — Bilgisayar Mühendisliği Tasarım Dersi.

**Akademik proje başlığı:** Simüle Edilmiş Afet Bölgesinde Yardım Araçları İçin Rota Planlama.
