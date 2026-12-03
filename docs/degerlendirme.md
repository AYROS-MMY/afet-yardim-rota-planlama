# 9. hafta — Optimuma uzaklık, dayanıklılık ve deprem değerlendirmesi

Bu belge üç soruyu yanıtlar: (1) Açgözlü atama, aynı kurallar altındaki en iyi atamadan ne kadar uzak? (2) Atama politikaları rastgele yol kapanmalarına karşı ne kadar dayanıklı? (3) Hasar bir deprem merkezinde kümelendiğinde ne değişir? Bütün sayılar aşağıdaki komutlarla yeniden üretilir ve testlerde yayımlanan kayıtlarla karşılaştırılır.

```powershell
py -3 scripts/compare_optimal.py     # docs/deneyler/eniyi_karsilastirma.json
py -3 scripts/run_robustness.py      # docs/deneyler/dayaniklilik_sonuclar.json, docs/dayaniklilik.svg (~1-2 dk)
py -3 scripts/run_earthquake.py      # docs/deneyler/deprem_sonuclar.json, docs/deprem.svg (~1 dk)
py -3 -m ayros.simulate --method optimal
py -3 -m ayros.dispatch --method optimal
```

## 1. Optimal eşleştirme (ikinci atama yöntemi)

**Problem.** Açgözlü atamanın kuralları sabit tutulur: her araç en fazla bir görev alır, araç yalnız kendi hizmet türüne atanır, kapasite talebi karşılamalıdır (talep bölünmez), araç müsait olmalı ve hedefe rota bulunmalıdır. Bu kurallar altında atama, görevler ile araçlar arasında iki parçalı ağırlıklı eşleştirmedir ve **Macar yöntemiyle** (Kuhn, 1955; Burkard vd., 2009) O(n³) sürede kesin olarak çözülür. Uygulama `ayros/macar.py` dosyasındadır; 250 rastgele matriste kaba kuvvet aramasıyla aynı sonucu verdiği test edilmiştir.

**Amaç.** Her hizmet türü için ayrı ayrı, önce toplam *aciliyet × talep* en büyük; eşitlikte toplam varış süresi en küçük. Bu, acil ve büyük talepleri önceleyen tek bir sayısal ölçüttür. Sistemde `--method optimal` ile seçilir; arayüzde "Atama: Optimal" seçeneği ve "Optimal eşleştirme (12 araç)" hazır senaryosu vardır. Kısmi teslimatla birlikte kullanılamaz.

**Sonuç (bölgesel ağ):**

| Filo | Yöntem | Atanan görev | Planlanan koli | Optimuma oran | Aciliyet ağırlıklı kapsama | Ort. varış |
|---|---|---|---|---|---|---|
| 12 araç | Açgözlü | 11/16 | 455/930 | %80,5 | %50,9 | 31,2 dk |
| | **Optimal** | 11/16 | **565/930** | %100 | %60,9 | 26,8 dk |
| | Kısmi + koruma 0,5 | 10/16 | 520/930 | %92,0* | %61,6 | 23,5 dk |
| 9 araç | Açgözlü | 8/16 | 340/930 | %79,1 | %40,5 | 34,1 dk |
| | **Optimal** | 8/16 | **430/930** | %100 | %48,6 | 30,6 dk |
| | Kısmi + koruma 0,5 | 7/16 | 420/930 | %97,7* | %52,6 | 26,0 dk |

\* Kısmi teslimat talebi bölebildiği için bölünmez optimum onun için üst sınır değildir; oran yalnız karşılaştırma içindir. Ortalama varış, atanan bütün görevlerin (ekipler dahil) rota süresi ortalamasıdır.

**Yorum.** Açgözlü yöntem aynı yedi lojistik araçla optimumun yaklaşık %80'ini taşır. Kayıp, öndeki görevlerin büyük araçları küçük taleplere bağlamasından gelir: 12 araçlı örnekte açgözlü yöntem 100 kapasiteli V08'i sırası önce gelen 45 kolilik A01'e verir; optimal eşleştirme aynı aracı 90 kolilik A02'ye verir ve A01 atanmaz. Toplamda küçük talepli A01, A04 ve A06 (135 koli) yerine büyük talepli A02, A05 ve A10 (245 koli) araç alır; fark 110 kolidir. Bunun bedeli, küçük taleplerin hiç yardım almamasıdır; bu bir adalet (hakkaniyet) ödünleşimidir. Aciliyeti 5 olan üç görevin üçü de iki yöntemde atanır; yani optimal yöntem en acil görevlerden ödün vermez. Optimal yöntem rastgele kapasite ve müsaitlikle üretilen 25 filoda da hiçbir zaman açgözlüden kötü değildir (test). A11'in 200 kolilik talebi her iki yöntemde de karşılanamaz, çünkü 200 kapasiteli V05 müsait değildir.

**Neden açgözlü yöntem hâlâ varsayılan?** Açgözlü yöntem her kararı tek cümleyle açıklar ("en acil görev, ona ulaşan en yakın uygun araç") ve önceki haftaların bütün raporları onunla üretilmiştir. Optimal yöntem toplam ölçütte daha iyidir ama bir aracın neden başka göreve verildiğini tek bir görevin içinden açıklamak zordur; bu yüzden atanmayan görevler "Uygun araç başka göreve verildi (optimal eşleştirme)" nedeniyle raporlanır. İki yöntem de araç başına tek sefer ve bölünmez talep kuralına bağlıdır; çok duraklı tur veya stok çözülmez.

## 2. Dayanıklılık deneyi (rastgele yol kapanmaları)

**Tasarım.** Bölgesel ağ, 12 araçlı filo. Her tohum için k yol (k = 10, 30, 60) rastgele seçilir ve ilk varış adımından sonra kapatılır. Seçim, o anda hiçbir politikada üzerinde araç bulunmayan 329 kapatılabilir yoldan yapılır; böylece **aynı kapanmalar üç politikaya birden** uygulanır (eşleştirilmiş tasarım). Her k için 100 tohum, toplam 900 simülasyon. Rastgele sayı üreteci tohumla sabitlenmiştir; aynı komut aynı sonucu verir.

**İstatistik.** Ortalama, standart sapma ve %95 güven aralığı (normal yaklaşımı); açgözlüye göre eşleştirilmiş fark, kazanma/eşitlik/kaybetme sayısı ve kesin iki yönlü işaret testi.

![Rastgele yol kapanmalarında teslim süresi ve teslim edilen koli](dayaniklilik.svg)

| Kapanan yol | Politika | Teslim edilen koli (ort., %95 GA) | Koli ağırlıklı ort. teslim süresi | Süre artışı | En az bir aracın beklediği koşu |
|---|---|---|---|---|---|
| 0 | Açgözlü / Optimal / Kısmi+koruma | 455 / 565 / 520 | 33,2 / 26,4 / 17,1 dk | – | %0 |
| 10 | Açgözlü | 455 | 34,4 dk (34,2–34,7) | +1,2 | %0 |
| | Optimal | 565 | 27,3 dk (27,1–27,5) | +0,9 | %0 |
| | Kısmi + koruma | 520 | 17,6 dk (17,4–17,7) | +0,5 | %0 |
| 30 | Açgözlü | 455 | 36,5 dk (36,1–37,0) | +3,3 | %0 |
| | Optimal | 565 | 29,2 dk (28,9–29,6) | +2,8 | %0 |
| | Kısmi + koruma | 520 | 18,8 dk (18,4–19,1) | +1,7 | %0 |
| 60 | Açgözlü | 451,2 (446,3–456,1) | 41,9 dk (40,8–43,0) | +8,7 | %5 |
| | Optimal | 561,8 (556,5–567,0) | 34,0 dk (33,0–35,0) | +7,6 | %4 |
| | Kısmi + koruma | 518,1 (515,7–520,4) | 21,7 dk (20,8–22,5) | +4,6 | %4 |

Eşleştirilmiş karşılaştırma (60 yol kapalı): optimal eşleştirme açgözlüden ortalama **+110,5 koli** fazla teslim eder (%95 GA +109,2…+111,9; 100 tohumun 100'ünde daha iyi; işaret testi p < 0,001). Kısmi teslimat + koruma ortalama **+66,8 koli** (%95 GA +62,5…+71,2; 99 kazanma, 1 kaybetme; p < 0,001).

**Yorum.**

- **Ağ yedekli:** 30 yol (%9) kapansa bile hiçbir koşuda araç mahsur kalmaz; teslim edilen koli değişmez, yalnız rotalar uzar. 7. haftanın tek yol kritikliği analiziyle tutarlıdır (hiçbir tek yol kapanması aracı hedefsiz bırakmamıştı).
- **Kayıp ancak yoğun hasarda başlar:** 60 yol (%18) kapandığında koşuların %4–5'inde en az bir araç hedefe ulaşamaz ve yükü araçta kalır.
- **Politikalar farklı şeyleri iyileştirir:** Optimal eşleştirme en çok koliyi taşır; kısmi teslimat + koruma ise yardımı en erken ulaştırır (koli ağırlıklı ortalama teslim süresi açgözlünün yaklaşık yarısı) ve yol kapanmalarından en az etkilenir (60 yolda +4,6 dk; açgözlüde +8,7 dk). Hiçbiri her ölçütte üstün değildir.
- **Sıralama dayanıklıdır:** Üç politikanın teslim edilen koli sıralaması (optimal > kısmi+koruma > açgözlü) bütün kapanma düzeylerinde korunur.

## 3. Deprem senaryosu (mekânsal olarak kümelenmiş hasar)

Rastgele kapanmalar ağın her yerine eşit dağılır; gerçek bir depremde hasar merkez çevresinde yoğunlaşır. `ayros/deprem.py` her yol için deprem merkezine en yakın noktasının uzaklığından yakınlık t = 1 − uzaklık/yarıçap hesaplar; kapanma olasılığı şiddet × t² (köprülerde × 1,5), hasar olasılığı 1,5 × şiddet × t'dir. Hasar yalnız kötüleştirir ve tohumla belirlenir. Katsayılar modelleme varsayımıdır, sismik bir hesap değildir.

**Arayüzde:** "Deprem modu" açılıp haritaya tıklanınca o nokta merkez olur; seçilen yarıçap ve şiddetle hasar o anda uygulanır (üzerinde araç olan yollar korunur), araçlar sonraki düğümde yeniden rota alır. "Yöntemleri karşılaştır" düğmesi aynı yol olaylarını (zamanlanmış, elle, deprem) aynı dakikalarda dört politikaya uygulayıp sonuçları yan yana gösterir.

**Deney** (`py -3 scripts/run_earthquake.py`, ~1 dk): her şiddet için ağın sınır kutusunda düzgün rastgele 100 deprem merkezi; hasar ilk varış adımından sonra; aynı hasar üç politikaya (eşleştirilmiş).

![Deprem senaryolarında teslim edilen koli](deprem.svg)

| Şiddet | Ort. kapanan / hasarlanan yol | Hedefi kopan deprem | Politika | Teslim edilen koli (%95 GA) | Araçta kalan | Bekleyen araçlı deprem |
|---|---|---|---|---|---|---|
| Orta (4 km, 0,6) | 5,6 / 8,0 | %0 | Açgözlü / Optimal / Kısmi+koruma | 455 / 565 / 520 | 0 | %0 |
| Şiddetli (7 km, 0,9) | 20,7 / 29,8 | %16 | Açgözlü | 448,1 (444,1–452,0) | 7,0 | %12 |
| | | | Optimal | 554,2 (548,8–559,6) | 10,8 | %14 |
| | | | Kısmi + koruma | 512,9 (508,4–517,4) | 7,1 | %10 |

**Yorum.**

- **Kümelenme etkisi:** Şiddetli bir deprem ortalama yalnız 21 yolu kapatır, ama depremlerin %16'sında en az bir afet noktasını bütünüyle koparır ve %10–14'ünde araçlar yolda bekler. Rastgele kapanmada ise 30 yol kapanınca hiçbir koşuda, 60 yol kapanınca koşuların yalnız %4–5'inde araç mahsur kalmıştı (aynı ölçüt: mahsur araçlı koşu oranı). Bu ağda hasarın *nerede* olduğu, *kaç yol* olduğundan daha belirleyici görünmektedir; değerlendirme yalnız rastgele kapanmayla yapılsaydı risk olduğundan düşük görünürdü. Hedef izolasyonu (%16) ise ayrı bir ölçüttür ve rastgele kapanma deneyinde ölçülmemiştir.
- **En sık kopan hedefler** A10 (5 deprem), A01 (3) ve A05 (2): girişleri birbirine yakın, alternatif yolu az noktalar. Bu noktalar için yedek giriş yolu veya önceden konuşlandırılmış malzeme önerilebilir.
- **Politikalar:** Sıralama korunur; optimal eşleştirme açgözlüden +106 koli (100 depremin 100'ünde, p < 0,001), kısmi teslimat + koruma +65 koli fazla teslim eder. Optimal yöntem daha çok yük taşıdığı için hasarda araçta kalan yükü de en yüksektir (10,8 koli); kısmi teslimat en erken teslimatı korur (ort. 20,3 dk).

## 4. Bağımsız doğrulama ve bulunan hata

Simülasyon, kendi kodundan bağımsız bir denetçiyle sınandı (`tests/test_denetim.py`). Beş farklı ağda, rastgele filo ve görevlerle, dört atama politikasında ve her adımda %35 olasılıkla rastgele yol kapatma, hasarlandırma veya açma olayıyla simülasyon çalıştırıldı. Her adımda ayrı yazılmış bir Dijkstra ile şunlar kontrol edildi: kavşakta bekleyen her aracın kalan rotası güncel yollarda en kısa rotadır; "yol yok" durumundaki araç için gerçekten yol yoktur; teslim + araçta + atanmamış = ihtiyaç; zaman geri gitmez; hiçbir araç kapalı yola girmez; teslim edilen koli olay kayıtlarının toplamına eşittir. Ayrıca A* ve Dijkstra her rastgele senaryoda aynı varış zamanlarını verir.

**Bulunan hata:** İlk denetimde 40 senaryonun 108 adımında kalan rota en kısa değildi. Neden: bir yol değiştiğinde yalnız rotası o yoldan geçen araçlar yeniden planlanıyordu; oysa bir yol *açıldığında veya onarıldığında* o yolu kullanmayan araçlar için de daha kısa rota oluşabilir. **Düzeltme:** bir yol iyileştiğinde yoldaki bütün araçlar sıradaki kavşakta rotalarını kontrol eder ve yalnız kesin olarak daha kısa bir rota varsa değiştirir (gereksiz rota değişikliği kaydı oluşmaz). Kapanma ve hasarda davranış değişmediği için yayımlanmış bütün sonuçlar aynen korunmuştur. Düzeltmeden sonra 800 rastgele senaryoda hiçbir ihlal bulunmamıştır; hatayı yakalayan regresyon testi eklenmiştir.

Ayrıca belgelerdeki komutların hepsi çalıştırılmış ve arayüz gerçek bir tarayıcıda 60 kontrollük otomatik testten geçmiştir.

**Arayüzde bulunan hata:** Senaryolar 4× hızda art arda değiştirilip oynatıldığında arayüz “Duraklat” durumunda donup kalabiliyordu (sayfa yenilenince düzeliyordu). Neden: oynatma sürerken senaryo değişince yarıda kesilen animasyon, bekleyen adımı hiç serbest bırakmıyordu; ayrıca eski senaryoya ait geç gelen bir yanıt yeni senaryonun ekranına karışabiliyordu. **Düzeltme:** istekler sırayla gönderilir, her senaryo değişikliği yeni bir kuşak başlatır ve eski kuşağın yanıtları yok sayılır, kesilen animasyon bekleyen adımı serbest bırakır. Tarayıcı testine 18 hızlı değiştir-oynat döngüsünden sonra oynatmanın ilerlediğini ve ekrandaki durumun sunucuyla aynı olduğunu doğrulayan stres testi eklendi. Denetim, aşağıdaki dört yeni haritayı da kapsayacak biçimde 9 ağa genişletilmiştir.

## 5. Farklı haritalar ve afet türleri

Sonuçların tek bir ağa bağlı olmadığını görmek için yapısı farklı dört harita (`scripts/harita_uret.py` ile üretilir) ve deprem dışında üç afet türü (`ayros/afet.py`) eklendi. Bütün afetler yalnız yolları **kötüleştirir**, üzerinde araç bulunan yolu değiştirmez ve belirlenimcidir.

| Afet | Etki kuralı (modelleme varsayımı) |
|---|---|
| Yangın | Bir noktadan başlar, yarıçapı her dakika büyür (üst sınırlı); yangın alanının iç %70'indeki yollar kapanır, kenarı hasarlanır. Her adımdan sonra yeniden uygulanır. |
| Sel | Nehir çizgisine uzaklığa göre: 0,15 + 0,45·s km'ye kadar kapalı, 0,35 + 1,1·s km'ye kadar hasarlı (s: su seviyesi 0–1). Köprüler s ≥ 0,7'de kapanır, s ≥ 0,4'te hasarlanır. |
| Heyelan | Seçilen noktanın yarıçapı içindeki bütün yollar hemen kapanır. |

Her hazır senaryo dört yöntemle, afetler aynı adımda uygulanarak çalıştırıldı (teslim edilen / istenen koli; parantezde mahsur araç):

| Senaryo | Düğüm / yol | Önce en acil | En çok yardım (optimal) | Yükü böl | Yükü böl + sakla %50 |
|---|---|---|---|---|---|
| Yeşilköy (kasaba) | 18 / 24 | 300/360 | 300/360 | 220/360 | 230/360 |
| Yeşilköy: çarşıda yangın | 18 / 24 | 300/360 (1) | 300/360 (1) | 120/360 (2) | 130/360 (2) |
| Izgara şehir | 48 / 82 | 330/600 | 390/600 | 300/600 | 360/600 |
| Şehirde yayılan yangın | 48 / 82 | 330/600 | 390/600 | 300/600 | 360/600 |
| Dağ köyleri | 12 / 15 | 170/340 | 260/340 | 200/340 | 200/340 |
| Dağ köyleri: heyelan | 12 / 15 | 170/340 | 260/340 | 200/340 | 200/340 |
| Nehir deltası | 17 / 22 | 340/450 | 400/450 | 330/450 | 390/450 |
| Nehir deltası: taşkın (%80) | 17 / 22 | 340/450 | 400/450 | 320/450 (1) | 390/450 |

Gözlemler:

- **Optimal eşleştirme hiçbir haritada açgözlüden kötü değildir**; en büyük fark az araçlı dağ ağındadır (+90 koli, %53 artış). Küçük kasabada iki yöntem aynı sonucu verir: araç sayısı yeterli olduğunda sıralama fark yaratmaz.
- **Ağ yapısı afetin etkisini belirler.** Izgara şehirde çok alternatif yol olduğu için büyüyen yangın 16 yolu kapattığı hâlde teslim edilen koli değişmez, yalnız ortalama teslim süresi uzar (14,7 → 16,6 dk). Kasabada yangın tek bir kavşağın çevresindeki bütün çıkışları kapattığında araç mahsur kalır.
- **Yükü bölmek afette riski artırabilir:** aynı yangın altında *Yükü böl* açgözlüden az taşır (120'ye karşı 300 koli), çünkü bölünmüş görevlerde aynı bölgeye daha çok araç gider ve yangın alanında iki araç birden mahsur kalır. Yangın, *Yükü böl*'ün kendi teslimini de 220'den 120 koliye düşürür. Bu, 8. haftadaki "hiçbir kural her durumda üstün değildir" bulgusunu destekler.
- **Taşkın teslimatı geciktirir ama koparmaz:** %80 seviyede bütün köprüler kapandığı hâlde araçlar sudan uzak yollardan dolaşır; açgözlü yöntemde koli başına ortalama süre 6,9 → 10,7 dk olur.

Bu sonuçlar tek bir çalıştırmadır (afetler belirlenimci olduğu için tekrarlandığında aynıdır); istatistiksel genelleme için 2. ve 3. bölümdeki çok tohumlu deneylere bakılmalıdır.

## Sınırlar

- Rastgele kapanma deneyinde yollar düzgün rastgele seçilir; deprem modeli kümelenmeyi temsil eder ama katsayıları sismik verilere dayanmaz. Yangın, sel ve heyelan kuralları da gerçek yayılma veya hidroloji modeli değildir; yolları hangi sırayla ve ne kadar geniş bir alanda etkilediklerini temsil eder.
- Güven aralıkları normal yaklaşımıyla hesaplanır (n = 100); dağılımın uçları için bootstrap kullanılmamıştır.
- Bütün senaryolar sentetiktir; sonuçlar yöntemlerin göreli davranışını gösterir, gerçek afet performansını göstermez.

## Kaynaklar

- Burkard, R., Dell'Amico, M., & Martello, S. (2009). *Assignment Problems*. SIAM.
- Kuhn, H. W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly*, 2(1-2), 83-97.
- Özdamar, L., & Ertem, M. A. (2015). Models, solutions and enabling technologies in humanitarian logistics. *European Journal of Operational Research*, 244(1), 55-65.
