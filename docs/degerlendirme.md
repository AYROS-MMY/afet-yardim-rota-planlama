# 9. hafta — Optimuma uzaklık ve dayanıklılık değerlendirmesi

Bu belge iki soruyu yanıtlar: (1) Açgözlü atama, aynı kurallar altındaki en iyi atamadan ne kadar uzak? (2) Atama politikaları rastgele yol kapanmalarına karşı ne kadar dayanıklı? Bütün sayılar aşağıdaki komutlarla yeniden üretilir ve testlerde yayımlanan kayıtlarla karşılaştırılır.

```powershell
py -3 scripts/compare_optimal.py     # docs/deneyler/eniyi_karsilastirma.json
py -3 scripts/run_robustness.py      # docs/deneyler/dayaniklilik_sonuclar.json, docs/dayaniklilik.svg (~1-2 dk)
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

## Sınırlar

- Kapanmalar düzgün rastgele seçilir; gerçek afetlerde hasar mekânsal olarak kümelenir (ör. aynı mahalledeki yollar). Kümelenmiş hasar modeli kapsam dışıdır.
- Güven aralıkları normal yaklaşımıyla hesaplanır (n = 100); dağılımın uçları için bootstrap kullanılmamıştır.
- Bütün senaryolar sentetiktir; sonuçlar yöntemlerin göreli davranışını gösterir, gerçek afet performansını göstermez.

## Kaynaklar

- Burkard, R., Dell'Amico, M., & Martello, S. (2009). *Assignment Problems*. SIAM.
- Kuhn, H. W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly*, 2(1-2), 83-97.
- Özdamar, L., & Ertem, M. A. (2015). Models, solutions and enabling technologies in humanitarian logistics. *European Journal of Operational Research*, 244(1), 55-65.
