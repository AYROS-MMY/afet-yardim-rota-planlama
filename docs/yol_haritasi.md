# 9. hafta finaline kadar geliştirme planı

Bu plan, 6. hafta sonunda çalışan çizge, Dijkstra/A*, ihtiyaç puanı ve üç hizmet türünde bağımsız görevlere tek turluk araç atamasının üzerine kuruludur. Bölge ihtiyaç paneli ve araç seçilebilir HTML görünümü hesaplanmış başlangıç planını gösterir. 7. haftada hareket, yol olayları ve teslimat takibi ayrı bir hesap motorunda tamamlandı; mevcut HTML ekranı başlangıç planını göstermeye devam eder.

## 7. hafta — Tamamlanan durum takibi ve yeniden planlama

Araç konumu ve görev durumu zaman içinde izlenir. Her adım sıradaki düğüme varışa ilerler; aynı anda varan araçlar kimlik sırasıyla işlenir. Kontrol noktalarında yol değişimi uygulanır. Üzerinde araç olan yol değiştirilemez; ilerideki rotası etkilenen araç mevcut yolunu tamamlayıp ulaştığı düğümden aynı hedefe yeniden rota hesaplar. Alternatif yoksa bekler. Başlangıç ataması korunur; araç merkeze geri taşınmaz. Teslimat yalnız hedefe varıldığında bir kez sayılır. Sağlık/kurtarmada ekip varışı kaydedilir.

Doğrulandı: küçük ağda normal 4 dakika, alternatif rota 8 dakika; iki çıkış kapalıyken 0 teslim ve araçta 100 koli. Bölgesel örnekte 11 araç varışı, 455 koli teslimi, 4 ekip varışı ve 475 koli açık ihtiyaç. Bölgesel ağda R178 köprüsü kapanınca yalnız S02 yeniden rota bulur (53,575 → 67,79 dk); üç köprü kapanınca S02 ve V04 bekler, teslim 405 koliye iner. 85 yolun tek tek kapatıldığı kritiklik analizinde en kritik yol H0 merkezinin çıkışı R079 oldu (23,15 dk toplam gecikme); hiçbir tek yol kapanması aracı hedefsiz bırakmadı. 27 yeni testle tüm proje 152 teste ulaştı; testler GitHub Actions ile her gönderimde çalışır. Olay günlüğü ve SVG karşılaştırması üretilebilir. Ayrıntılar: [Simülasyon kılavuzu](simulasyon.md).

Kabul koşulları karşılandı: mevcut konumdan yeniden rota, kapalı yola girmeme, etkilenmeyen görevin korunması, alternatif yokken açık bekleme durumu ve çift sayılmayan teslimat. Simülasyon komut satırında çalışır; canlı harita bağlantısı 8. haftadır. Başlangıçta atanmayan görevler otomatik yeniden atanmaz. Bütün araçlar durduğunda zaman ilerlemez; bekleyen araca yol açılması aynı kontrol noktasında API üzerinden uygulanabilir. Süreye bağlı olay kuyruğu bu aşamanın kapsamına alınmadı.

## 8. hafta — Tamamlanan kısmi teslimat, karar karşılaştırması ve arayüz

7. haftanın motoru `python -m ayros.arayuz` ile yerel bir tarayıcı arayüzüne bağlandı. Başlat/sıfırla, adım ilerlet, oynat ve sona kadar kontrolleri; yola tıklayarak açma, hasarlandırma veya kapatma; araç konumu, kalan ve eski rota, olay kaydı ve görev tablosu gösterilir. Hesap motoru Python'da kaldı; sayfa hesap yapmaz. Normal teslimat, köprü kapanması, girişleri kapanan hedef ve müsait olmayan araç senaryoları ekrandan açıklanabilir; ekran ile `ayros.simulate` son durumlarının eşleştiği testlerle doğrulandı.

Lojistikte kontrollü kısmi teslimat (`--partial`) ve büyük araç koruması (`--protect-ratio`) eklendi. Ana ihtiyaç kaydı korunur; teslim edilen, araçta ayrılmış ve atanmamış miktarlar ayrı izlenir. Araç başına tek sefer kuralı korundu. Varsayılan kapalıdır; kapalıyken önceki haftaların sonuçları değişmez.

Deneyler (aynı kurallar, yalnız politika değişir): 100 koli ihtiyaca yakın 80/uzak 120 kapasitede kısmi teslimat ilk yardımı 10 dakikadan 2 dakikaya indirir; koruma kuralı bu tek bölgeli karşı örnekte 20 koliyi gereksiz yere açık bırakır. İki bölge aynı büyük aracı istediğinde koruma teslimi 100'den 190 koliye çıkarır. D3b’de ilk varış adımından sonra uzak aracın hedefe erişimi kesilir. Kısmi teslimat açıkken 80 koli teslim edilmiş olur ve 20 koli araçta kalır. Kapalı koşulda teslimat yapılamaz. Bölgesel ağda teslim kapalı/açık/koruma için 455/440/520 koli; yardım alan lojistik görev 7/4/6. A*, Dijkstra'ya göre %33,3 daha az düğüm kesinleştirdi. Üstünlük varsayılmadı. 24 yeni testle toplam 176 test. Ayrıntılar: [8. hafta belgesi](hafta8.md).

Özellik kapsamı bu hafta sonunda donduruldu. İkinci eşleştirme algoritması ve ekipman uygunluğu eklenmedi.

## 9. hafta — Doğrulama ve final teslimi (devam ediyor)

Uçtan uca senaryolar, bütün testler, temiz klasörden kurulum/çalıştırma, veri dosyaları ve çıktı bağlantıları kontrol edilecek. Final raporu, kısa demo akışı ve ekip sunumu tamamlanacak. GitHub yayını kullanıcı onayıyla yapılacak. Canlı demo için aynı senaryonun sabit çıktıları da hazırlanacak.

Kabul koşulları: tek belgelenmiş başlangıç akışı; tekrarlanabilir senaryo; hata halinde anlaşılır mesaj; raporla uygulamanın aynı sayıları göstermesi; bütün ekip üyelerinin kendi modülünü ve temel sınırlamaları anlatabilmesi.

Tamamlananlar:

- **Tek başlangıç akışı:** `baslat.bat` uygun Python'u (`py -3` veya `python`, 3.11+) kendisi bulur ve arayüzü açar; Python yoksa ne yapılacağını yazar. Belgelerdeki `py -3.11` komutları, yalnız 3.12/3.13 kurulu bilgisayarlarda da çalışan `py -3` ile değiştirildi.
- **Raporla aynı sayılar:** `python -m ayros.dogrula` ortamı, 29 veri dosyasını, raporlarda geçen sayı gruplarını ([rapor_sayilari.json](rapor_sayilari.json)), arayüzü ve `--tam` ile bütün testleri kontrol eder (49/49). `dogrula.bat` aynısını çift tıklamayla yapar.
- **Anlaşılır hata mesajları:** Eski Python sürümünde Türkçe uyarı; dolu port için açıklama ve port verilmezse sıradaki boş porta otomatik geçiş; tanınmayan veya bozuk veri dosyası için dosya adıyla tek satırlık mesaj.
- **Demo ve sunum:** [Demo rehberi](demo.md) (6 dk, beklenen sayılarla ve yedek planla) ve [sunum notları](sunum_notlari.md) (her üyenin modülü, sık sorular). Arayüze klavye kısayolları, oynatma hızı ve durumu JSON olarak indirme eklendi.
- **İkinci atama yöntemi:** Macar yöntemiyle optimal eşleştirme (`--method optimal`, arayüzde seçilebilir). Aynı kurallarla 455 yerine 565 koli; açgözlü yöntem optimumun %80,5'inde. Bedeli: küçük talepli üç görev araçsız kalır.
- **Dayanıklılık deneyi:** 10/30/60 rastgele yol kapanması × 100 tohum × 3 politika (900 simülasyon, eşleştirilmiş tasarım, %95 GA, işaret testi). 30 yol kapansa bile hiçbir araç mahsur kalmaz; 60 yolda koşuların %4–5'inde bekleyen araç olur. [Değerlendirme](degerlendirme.md).
- **Deprem modeli:** Hasar merkez etrafında kümelenir (`ayros/deprem.py`); arayüzde haritaya tıklayarak deprem, tek tıkla dört politikanın aynı olaylarla karşılaştırması. 200 depremlik deney: şiddetli depremlerin %16'sında bir afet noktası tamamen kopar.
- **Bağımsız denetim:** 800 rastgele senaryoda (5 ağ, 4 politika, rastgele yol açma/kapama/hasar) her adımda bağımsız Dijkstra ile kontrol. Bulunan hata düzeltildi: yol açılınca/onarılınca yoldaki bütün araçlar sonraki kavşakta daha kısa rota varsa ona geçer.
- **Yeniden tasarlanan arayüz:** Senaryo kartları, kullanım rehberi, animasyonlu araç hareketi, yakınlaştırma/kaydırma, ipuçları, sekmeli ayrıntı paneli, grafikli karşılaştırma. Gerçek tarayıcıda 23 kontrollük otomatik test (`scripts/arayuz_tarayici_testi.py`).
- 34 yeni testle toplam 210 test.
- **Farklı haritalar ve afetler:** Yeşilköy eğitim kasabası (varsayılan, yer adları yazılı), ızgara şehir, dağ köyleri ve nehir deltası; yangın (her adımda büyür), sel (su seviyesi) ve heyelan. 9 yeni hazır senaryo, karşılaştırma panelinde henüz gerçekleşmemiş afetler de aynı adımda uygulanır. [Değerlendirme §5](degerlendirme.md).
- **Daha anlaşılır arayüz:** Ayarlar düz dille (“Önce en acil”, “En çok yardım”, “Yükü böl”, “Büyük aracı sakla” + örnek), her terimde **?** ve sözlük, “şu an ne oluyor” anlatım kutusu, gruplanmış senaryolar, dört harita stili. Tarayıcı testi 44 kontrole çıktı; 17 yeni testle toplam 227 test.
- **Kendi senaryonu kur ve tam ekran:** Boş haritaya depo, afet noktası, kavşak, yol ve araç yerleştirilen editör (kontrol listesi, JSON kaydet/yükle); F ile harita odaklı tam ekran. Hızlı senaryo değiştirip oynatınca donma hatası düzeltildi (stres testi). 7 yeni testle 234 test, tarayıcı testi 60 kontrol.

Final raporu tamamlandı ([PDF](final/AYROS_MMY_Final_Proje_Raporu.pdf)). Kalanlar: sunum provası ve temiz bir bilgisayarda `baslat.bat` denemesi.

## Kapsam sınırı ve riskler

Global filo optimumu, gerçek şehir/OSM verisi, canlı saha entegrasyonu, stok, çok duraklı tur final kapsamı dışında kalacak. Mevcut açgözlü yöntemin büyük aracı erken tüketebilmesi testli bir sınırlamadır. Bazı görevlere ilk turda atama yapılamaması veri/kaynak kısıtlarının sonucudur; başarılı teslimat oranı veya gerçek afet performansı değildir.

7. haftanın durum ve olay motoru tamamlandı. 8. haftanın kısmi teslimat ve harita bağlantısı tamamlandı; kalan risk 9. haftadaki uçtan uca doğrulama ve sunum hazırlığıdır. Sıkışma halinde animasyon ve görsel efektler azaltılacak; doğrulanmış adımlı simülasyon ve yeniden planlama korunacak. 9. haftaya temel algoritma geliştirmesi bırakılmayacak. Hoca ayrıca zorunlu özellik belirtirse bu kapsam yeniden değerlendirilmeli.
