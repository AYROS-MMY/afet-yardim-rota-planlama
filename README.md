<p align="center">
  <img src="docs/readme/banner.svg" alt="AYROS MMY — Afet Yardım Rota Planlama ve Simülasyon Sistemi" width="100%">
</p>

<p align="center">
  <a href="https://github.com/AYROS-MMY/afet-yardim-rota-planlama/actions/workflows/testler.yml"><img src="https://github.com/AYROS-MMY/afet-yardim-rota-planlama/actions/workflows/testler.yml/badge.svg" alt="Testler"></a>
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.13-3776AB?logo=python&logoColor=white" alt="Python 3.11 | 3.13">
  <img src="https://img.shields.io/badge/test-234%20birim%20%2B%2060%20taray%C4%B1c%C4%B1-2563eb" alt="234 birim testi ve 60 tarayıcı kontrolü">
  <img src="https://img.shields.io/badge/ba%C4%9F%C4%B1ml%C4%B1l%C4%B1k-yok-16a34a" alt="Bağımlılık yok">
</p>

<p align="center">
  <b>Afet sonrası yollar kapanırken yardım araçları nereye, hangi sırayla ve hangi yoldan gitmeli?</b><br>
  AYROS MMY bu soruyu simüle edilmiş afet bölgelerinde yanıtlayan, yol koşulları değiştikçe planı canlı olarak güncelleyen bir karar destek sistemidir.
</p>

<p align="center">
  <a href="#-30-saniyede-başla">Başla</a> ·
  <a href="#-neler-yapabilirsin">Özellikler</a> ·
  <a href="#-nasıl-çalışır">Nasıl çalışır</a> ·
  <a href="#-sonuçlar">Sonuçlar</a> ·
  <a href="#-doğruluk">Doğruluk</a> ·
  <a href="#-sık-sorulan-sorular">SSS</a> ·
  <a href="#-proje-yolculuğu">Yolculuk</a> ·
  <a href="docs/final/AYROS_MMY_Final_Proje_Raporu.pdf"><b>Final raporu (PDF)</b></a> ·
  <a href="#-ekip">Ekip</a>
</p>

```bash
git clone https://github.com/AYROS-MMY/afet-yardim-rota-planlama.git
cd afet-yardim-rota-planlama
py -3 -m ayros.arayuz          # Windows: baslat.bat'a çift tıkla · macOS/Linux: python3 -m ayros.arayuz
```

<p align="center">
  <img src="docs/readme/demo.gif" alt="Yeşilköy'de çarşıda çıkan yangın büyürken araçların yeniden rota alması" width="92%">
  <br><sub>Tam ekran (F) → oynat → <kbd>Y</kbd> ile haritaya tıklayıp yangın başlat → yangın büyür, kapanan yolların çevresinden araçlar ilerler → “Karşılaştır” aynı afette dört yöntemi yan yana koyar.</sub>
</p>

---

## 🎯 Bir bakışta

<p align="center"><img src="docs/readme/ozet.svg" alt="565 koli (optimal) · +110,5 koli fark (60 yol kapalı) · A* ile %33 daha az düğüm · 800 senaryoda 0 ihlal" width="100%"></p>

Bölge, yolları *açık / hasarlı (×2 süre) / kapalı* olabilen ağırlıklı bir çizgedir. Rotalar **Dijkstra** ve **A\*** ile, afet noktalarının önceliği açıklanabilir bir **0–100 ihtiyaç puanıyla** hesaplanır. Görevler araçlara iki yöntemle atanır: *önce en acil* (açgözlü) ve **Macar yöntemiyle** kesin çözülen *en çok yardım* (optimal). İstenirse yük araçlara bölünür. Simülasyon araçları adım adım ilerletir; **deprem, yangın, sel ve heyelan** yolları kapattıkça etkilenen araçlar sıradaki kavşakta yeni rota alır. Her şey yalnız Python standart kütüphanesiyle çalışır.

---

## 🚀 30 saniyede başla

> Gerekli olan tek şey **Python 3.11+** ve Git. Hiçbir paket kurulmaz.

```bash
git clone https://github.com/AYROS-MMY/afet-yardim-rota-planlama.git
cd afet-yardim-rota-planlama
```

| Ne yapmak istiyorsun? | Windows (çift tıkla) | Komut satırı |
|---|---|---|
| Simülasyon arayüzünü aç | **`baslat.bat`** | `py -3 -m ayros.arayuz` |
| Her şeyi tek seferde doğrula | **`dogrula.bat`** | `py -3 -m ayros.dogrula --tam` |
| Testleri çalıştır | — | `py -3 -m unittest discover -s tests` |

Tarayıcıda `http://127.0.0.1:8765/` açılır (port doluysa sıradaki boş port kullanılır). İlk açılışta kısa bir rehber gösterilir ve yer adları yazılı **Yeşilköy** eğitim kasabası yüklenir. **▶ Oynat**’a basman yeterli.

<details>
<summary><b>macOS / Linux ve Python sürümü</b></summary>

- macOS/Linux’ta `py -3` yerine `python3` yazın.
- `py` komutu yoksa `python` deneyin. *“No suitable Python runtime found”* istenen sürümün kurulu olmadığını gösterir; `py -0` kurulu sürümleri listeler.
- Python 3.11’den eski bir sürümle çalıştırılırsa program Türkçe bir uyarı verip durur.
- Arayüz yalnız bu bilgisayarı (`127.0.0.1`) dinler, internet gerekmez.
- Komut satırı çıktıları `output/` klasörüne yazılır; bu klasör Git’e alınmaz.

</details>

---

## ✨ Neler yapabilirsin?

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/arayuz_yangin.png" alt="Yeşilköy'de yangın">
<b>Afet çıkar, planın nasıl değiştiğini izle</b><br>
<sub>Haritaya tıklayarak deprem, yangın ya da heyelan başlat; sel için su seviyesini seç. Yangın her adımda büyür, kapanan yollardaki araçlar sıradaki kavşakta yeni rota alır. Üstteki kutu olanı düz bir cümleyle anlatır.</sub>
</td>
<td width="50%" valign="top">
<img src="docs/arayuz_sel.png" alt="Nehir deltasında taşkın ve karşılaştırma">
<b>Dört yöntemi aynı afette yarıştır</b><br>
<sub>“Karşılaştır” sekmesi ekrandaki senaryoyu aynı afetlerle, aynı dakikalarda dört yöntemle baştan sona çalıştırır: hangisi daha çok, hangisi daha hızlı yardım ulaştırıyor, kaç araç mahsur kalıyor?</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/arayuz_editor.png" alt="Kendi senaryonu kur editörü">
<b>Kendi senaryonu kur</b><br>
<sub>Boş 12 × 8 km haritaya depo, afet noktası, kavşak ve yol yerleştir; depolara araç koy, noktaları sürükle. Kontrol listesi eksikleri anında söyler. Çizimin tarayıcıda saklanır, JSON olarak kaydedilip paylaşılabilir.</sub>
</td>
<td width="50%" valign="top">
<img src="docs/arayuz_tam_ekran.png" alt="Tam ekran izleme modu">
<b>Tam ekranda izle</b><br>
<sub><kbd>F</kbd> tuşu ayar panelini gizler, haritayı büyütür; göstergeler, anlatım kutusu ve araç paneli yerinde kalır. Sunum ve demo için ideal.</sub>
</td>
</tr>
</table>

**Teknik terim korkusu yok.** Ayarlar düz dille yazılır ve örnekle açıklanır:

| Ekranda | Ne demek? |
|---|---|
| **Önce en acil** (açgözlü) | En acil göreve, ona ulaşabilen en yakın uygun araç gider. Her karar tek cümleyle açıklanır. |
| **En çok yardım** (optimal) | Bütün araç–görev eşleşmeleri birlikte hesaplanır; toplam *aciliyet × koli* en büyük olur. |
| **Yükü böl** (kısmi teslimat) | Bir aracın kapasitesi yetmezse ihtiyaç birden çok araca bölünür. |
| **Büyük aracı sakla** | *“%50: 100 koliluk araç, 50 koliden az kalan yük için yola çıkmaz; başka bir nokta için saklanır.”* |

Her ayarın yanındaki **?** düğmesi 14 terimlik **Sözlük**’ü açar.

<details>
<summary><b>18 hazır senaryo</b></summary>

| Grup | Senaryolar |
|---|---|
| **Başlangıç** | Yeşilköy: ilk adım · Yeşilköy: eski köprü yıkılıyor · Yeşilköy: çarşıda yangın |
| **Farklı haritalar ve afetler** | Izgara şehir · Şehirde yayılan yangın · Dağ köyleri · Dağ köyleri: heyelan · Nehir deltası · Nehir deltası: taşkın |
| **Bölgesel ağ** (rapor senaryoları) | Normal teslimat · Köprü kapanması · Tüm köprüler kapalı · Optimal eşleştirme · Kısmi teslimat · Kısmi teslimat + koruma |
| **Deney ağları** (küçük) | Yakın küçük / uzak büyük araç · İki bölge aynı aracı ister · Kısmi teslimattan sonra izolasyon |
| **Kendi senaryon** | Editörde çizdiğin harita |

</details>

<details>
<summary><b>Klavye kısayolları</b></summary>

| Tuş | İşlev | Tuş | İşlev |
|---|---|---|---|
| <kbd>Boşluk</kbd> / <kbd>→</kbd> | Bir adım | <kbd>F</kbd> | Tam ekran |
| <kbd>P</kbd> | Oynat / duraklat | <kbd>0</kbd> | Tümünü göster |
| <kbd>S</kbd> | Baştan | <kbd>N</kbd> | Yer adları |
| <kbd>D</kbd> | Deprem | <kbd>M</kbd> | Harita stili (Açık · Arazi · Gece · Yüksek kontrast) |
| <kbd>Y</kbd> | Yangın | <kbd>+</kbd> / <kbd>−</kbd> | Yakınlaştır |
| <kbd>Esc</kbd> | İptal / tam ekrandan çık | 1–6 | Editörde araç seçimi |

</details>

---

## 🧠 Nasıl çalışır?

```mermaid
flowchart LR
    A[Senaryo JSON<br/>veya editör taslağı] --> B[Doğrulama<br/>ağırlıklı çizge]
    B --> C[İhtiyaç puanı<br/>0–100]
    C --> D[Araç atama<br/>açgözlü · optimal · kısmi]
    D --> E[Rota<br/>Dijkstra / A*]
    E --> F[Simülasyon adımı]
    F --> G{Olay / afet?}
    G -- evet --> H[Sıradaki kavşakta<br/>yeniden rota]
    H --> F
    G -- hayır --> I{Araç yolda mı?}
    I -- evet --> F
    I -- hayır --> J[Sonuç, olay günlüğü,<br/>karşılaştırma]
```

<details>
<summary><b>Katman katman sistem mimarisi</b></summary>

<p align="center"><img src="docs/readme/mimari.png" alt="Sistem mimarisi" width="95%"></p>

</details>

<details>
<summary><b>Rota: Dijkstra ve A*</b></summary>

Yol maliyeti **dakikadır**: açık yolda temel süre, hasarlı yolda temel süre × hasar katsayısı (varsayılan **2**). Kapalı yollar veride tutulur ama aramaya girmez. Mesafe ayrı raporlanır.

Dijkstra birikmiş süreye (`g`), A* ise `f = g + h` değerine göre öncelik verir. A* tahmini `h(n) = α × Öklid(n, hedef)` biçimindedir; `α`, geçilebilir yolların *süre / kuş uçuşu mesafe* oranlarının en küçüğüdür. Böylece her kenarda `α × mesafe ≤ maliyet` sağlanır ve tahmin **tutarlıdır**: A* her sorguda Dijkstra ile aynı maliyeti bulur. Güvenli ölçek üretilemezse `h = 0` kullanılır. Algoritmalar proje kodundadır; `heapq` yalnız öncelik kuyruğudur. ([Hart, Nilsson ve Raphael, 1968](https://www.cs.auckland.ac.nz/courses/compsci709s2c/resources/Mike.d/astarNilsson.pdf))

Ölçümler her algoritma için 2 ısınmadan sonra alınır, sıra her turda değişir, **medyan** raporlanır. İncelenen düğüm = kuyruktan alınıp maliyeti kesinleştirilen benzersiz düğüm.

</details>

<details>
<summary><b>İhtiyaç puanı</b></summary>

`P = 100 × [0,50 × aciliyet/5 + 0,30 × min(yaralı/100, 1) + 0,20 × min(afetzede/500, 1)]`

Sabit referanslar sayesinde yeni bir nokta eklemek diğerlerinin puanını değiştirmez; referans üstünde katkı doyar.

> **Örnek, A12:** Bölgeye hiçbir merkezden yol yoktur, ama ihtiyaç puanı silinmez: **31,76/100** (aciliyet 20,00 + yaralı 1,80 + afetzede 9,96) olarak kalır ve yanında ayrıca **ULAŞILAMIYOR** yazılır. Böylece “ihtiyaç yok” ile “ihtiyaç var ama ulaşılamıyor” birbirine karışmaz.
 Eşitlikte aciliyet, yaralı, afetzede ve kimlik sırası kullanılır. Ağırlıklar eğitim amaçlı başlangıç varsayımlarıdır; tıbbi triyaj standardı değildir. Bölgesel ağda ilk üç: **A08 63,24 · A03 61,94 · A11 61,58**. Ayrıntı: [önceliklendirme yöntemi](docs/onceliklendirme.md).

</details>

<details>
<summary><b>Atama: açgözlü, optimal ve kısmi teslimat</b></summary>

- **Açgözlü:** görevler *aciliyet → bölge puanı → kimlik* sırasıyla ele alınır; tür, kapasite, müsaitlik ve erişim koşullarını sağlayan **en yakın** araç seçilir. Atanamayan görevin nedeni yazılır.
- **Optimal:** aynı kurallar (araç başına tek görev, bölünmez talep) korunur; her hizmet türü için *aciliyet × talep* toplamını en büyük, eşitlikte toplam süreyi en küçük yapan atama **Macar yöntemiyle** O(n³) sürede kesin bulunur ([`ayros/macar.py`](ayros/macar.py); 250 rastgele matriste kaba kuvvetle aynı sonuç).
- **Kısmi teslimat:** lojistik talep yakınlık sırasıyla birden çok araca bölünür; *teslim + araçta + açık = ihtiyaç* her an korunur. **Koruma kuralı**, kalan yük aracın kapasitesinin seçilen oranından azsa büyük aracı o yüke harcamaz.

Ayrıntı: [araç atama](docs/arac_atama.md) · [kısmi teslimat](docs/hafta8.md) · [optimal eşleştirme](docs/degerlendirme.md#1-optimal-eşleştirme-ikinci-atama-yöntemi).

</details>

<details>
<summary><b>Dinamik simülasyon</b></summary>

<p align="center"><img src="docs/readme/dongu.png" alt="Simülasyon döngüsü" width="90%"></p>

Her adımda yoldaki araçlardan sıradaki kavşağa **en erken** varacak olan ilerler. Ardından zamanlanmış olaylar ve afetler uygulanır. Yolu kapanan veya hasarlanan araç sıradaki kavşakta yeni en kısa rotayı alır; yol kalmazsa **mahsur** kalır ve yükünü araçta tutar. Bir yol **açıldığında** yoldaki bütün araçlar rotalarını kontrol eder ve yalnız kesin daha kısa bir rota varsa değiştirir. Üzerinde araç bulunan yol o an değiştirilmez. Ayrıntı: [simülasyon kılavuzu](docs/simulasyon.md).

</details>

<details>
<summary><b>Afet modelleri</b></summary>

| Afet | Kural (modelleme varsayımı) |
|---|---|
| **Deprem** | Yakınlık `t = 1 − uzaklık / yarıçap`; kapanma olasılığı `şiddet × t²` (köprülerde ×1,5), hasar olasılığı `1,5 × şiddet × t`. Tohumla belirlenir. |
| **Yangın** | Bir noktada başlar, yarıçapı her dakika büyür (üst sınırlı); iç %70’teki yollar kapanır, kenarı hasarlanır. Her adımda yeniden uygulanır. |
| **Sel** | Nehre uzaklığa göre: `0,15 + 0,45·s` km’ye kadar kapalı, `0,35 + 1,1·s` km’ye kadar hasarlı (`s`: su seviyesi). Köprüler `s ≥ 0,7`’de kapanır, `s ≥ 0,4`’te hasarlanır. |
| **Heyelan** | Seçilen noktanın yarıçapı içindeki bütün yollar hemen kapanır. |

Hepsi yalnız **kötüleştirir**, üzerinde araç olan yolu değiştirmez ve belirlenimcidir. Fiziksel bir yayılma, hidroloji veya sismik model değildir.

</details>

---

## 📊 Sonuçlar

> Bütün sayılar depodaki betiklerle yeniden üretilir ve testlerde yayımlanan kayıtlarla karşılaştırılır. Ayrıntılar, güven aralıkları ve sınırlar: **[değerlendirme belgesi](docs/degerlendirme.md)** · **[final raporu (PDF)](docs/final/AYROS_MMY_Final_Proje_Raporu.pdf)**.

### 1 · Açgözlü kural optimumun ~%80’inde kalıyor

<p align="center"><img src="docs/readme/optimal.png" alt="Açgözlü ve optimal atama" width="95%"></p>

Aynı kurallarla optimal eşleştirme 12 araçla **455 yerine 565**, 9 araçla **340 yerine 430** koli taşır. Fark, açgözlü yöntemin 100 kapasiteli V08’i sırası önce gelen 45 kolilik A01’e bağlamasından doğar; optimal yöntem aynı aracı 90 kolilik A02’ye verir. Bedeli: küçük talepli noktalar yardımsız kalır. Bu bir **hakkaniyet ödünleşimidir**.

### 2 · Fark yoğun hasarda da korunuyor

<p align="center"><img src="docs/dayaniklilik.svg" alt="Rastgele yol kapanmalarında dayanıklılık" width="95%"></p>

10, 30 ve 60 yol rastgele kapatıldı (her düzeyde 100 tohum, aynı kapanmalar üç politikaya; toplam **900 simülasyon**). 60 yol kapalıyken optimal eşleştirme açgözlüden **+110,5 koli** fazla taşır (%95 GA +109,2…+111,9; 100/100 tohum; işaret testi p < 0,001). **Yükü böl + koruma** yardımı en erken ulaştırır ve kapanmalardan en az etkilenir (+4,6 dk; açgözlüde +8,7 dk).

### 3 · Hasarın *yeri*, *miktarından* daha belirleyici

<p align="center"><img src="docs/deprem.svg" alt="Deprem deneyi" width="95%"></p>

Şiddetli bir deprem ortalama yalnız **21 yol** kapatır, ama depremlerin **%16’sında** en az bir afet noktasını tamamen koparır ve **%10–14’ünde** araç mahsur kalır. Rastgele kapanmada ise 30 yol kapanınca hiç, **60 yol** kapanınca koşuların yalnız **%4–5’inde** araç mahsur kalmıştı. Bu ağda ve bu ölçütle, hasarın *nerede* olduğu *kaç yol* olduğundan daha belirleyici görünüyor. En sık kopan hedefler girişleri birbirine yakın A10, A01 ve A05: yedek giriş yolu veya önceden konuşlandırılmış malzeme için adaylar.

### 4 · Ağın yapısı afetin etkisini belirliyor

<p align="center"><img src="docs/readme/haritalar.png" alt="Haritalar ve afetler" width="95%"></p>

Optimal eşleştirme hiçbir haritada açgözlüden kötü değil; en büyük fark az araçlı **dağ köylerinde** (+90 koli, %53). Izgara şehirde büyüyen yangın 16 yolu kapatır ama teslimat değişmez; kasabada tek kavşağın çıkışları kapanınca araç mahsur kalır. Dikkat: **yükü bölmek afette riski artırabilir.** Yeşilköy yangınında *Yükü böl* aynı yangın altında açgözlüden az taşır (120’ye karşı 300 koli), çünkü bölünmüş görevler aynı bölgeye daha çok araç gönderir ve iki araç birden mahsur kalır. Yangın, *Yükü böl*’ün kendi teslimini de 220’den 120 koliye düşürür.

<details>
<summary><b>Tablolar: optimal karşılaştırma, dayanıklılık, deprem ve haritalar</b></summary>

**Açgözlü ve optimal atama (bölgesel ağ)**

| Filo | Yöntem | Atanan görev | Planlanan koli | Optimuma oran | Aciliyet ağırlıklı kapsama | Ort. varış |
|---|---|---:|---:|---:|---:|---:|
| 12 araç | Açgözlü | 11/16 | 455 | %80,5 | %50,9 | 31,2 dk |
| | **Optimal** | 11/16 | **565** | %100 | %60,9 | 26,8 dk |
| | Kısmi + koruma 0,5 | 10/16 | 520 | %92,0* | %61,6 | 23,5 dk |
| 9 araç | Açgözlü | 8/16 | 340 | %79,1 | %40,5 | 34,1 dk |
| | **Optimal** | 8/16 | **430** | %100 | %48,6 | 30,6 dk |
| | Kısmi + koruma 0,5 | 7/16 | 420 | %97,7* | %52,6 | 26,0 dk |

<sub>* Kısmi teslimat talebi bölebildiği için bölünmez optimum onun için üst sınır değildir.</sub>

**Dayanıklılık (ortalama, %95 GA)**

| Kapanan yol | Politika | Teslim edilen koli | Ort. teslim süresi | Mahsur araçlı koşu |
|---:|---|---:|---:|---:|
| 0 | Açgözlü / Optimal / Kısmi+koruma | 455 / 565 / 520 | 33,2 / 26,4 / 17,1 dk | %0 |
| 30 | Açgözlü / Optimal / Kısmi+koruma | 455 / 565 / 520 | 36,5 / 29,2 / 18,8 dk | %0 |
| 60 | Açgözlü | 451,2 (446,3–456,1) | 41,9 (40,8–43,0) | %5 |
| | Optimal | 561,8 (556,5–567,0) | 34,0 (33,0–35,0) | %4 |
| | Kısmi + koruma | 518,1 (515,7–520,4) | 21,7 (20,8–22,5) | %4 |

**Deprem (her şiddette 100 rastgele merkez)**

| Şiddet | Kapanan / hasarlı yol | Hedefi kopan | Açgözlü | Optimal | Kısmi + koruma |
|---|---:|---:|---:|---:|---:|
| Orta (4 km, 0,6) | 5,6 / 8,0 | %0 | 455 | 565 | 520 |
| Şiddetli (7 km, 0,9) | 20,7 / 29,8 | %16 | 448,1 | 554,2 | 512,9 |

**Haritalar ve afetler (teslim / istenen koli, parantezde mahsur araç)**

| Senaryo | Önce en acil | En çok yardım | Yükü böl | Yükü böl + sakla |
|---|---:|---:|---:|---:|
| Yeşilköy (18 düğüm) | 300/360 | 300/360 | 220/360 | 230/360 |
| Yeşilköy: çarşıda yangın | 300/360 (1) | 300/360 (1) | 120/360 (2) | 130/360 (2) |
| Izgara şehir (48 düğüm) | 330/600 | 390/600 | 300/600 | 360/600 |
| Şehirde yayılan yangın | 330/600 | 390/600 | 300/600 | 360/600 |
| Dağ köyleri (12 düğüm) | 170/340 | 260/340 | 200/340 | 200/340 |
| Dağ köyleri: heyelan | 170/340 | 260/340 | 200/340 | 200/340 |
| Nehir deltası (17 düğüm) | 340/450 | 400/450 | 330/450 | 390/450 |
| Nehir deltası: taşkın %80 | 340/450 | 400/450 | 320/450 (1) | 390/450 |

</details>

<details>
<summary><b>Önceki haftaların öne çıkan sonuçları</b></summary>

| Konu | Sonuç |
|---|---|
| **A* ve Dijkstra** | Bölgesel ağda (8. hafta, 36 sorgu) 33 erişilebilir sorgunun hepsinde aynı maliyet; A* ortalama **62,3**, Dijkstra **93,5** düğüm (**%33,3** az). 4. haftanın 40 düğümlü ağ deneyinde azalma yaklaşık **%29**. Bu ölçekte A* daha hızlı değil (medyan 0,41 / 0,50 ms). |
| **Araç atama** (12 araç) | 16 görevin 11’i atanır, 930 kolinin 455’i planlanır; A11’in 200 kolisi için uygun araç (V05) müsait değil, A12 erişilemez. |
| **Köprü kapanması** | R178 kapanınca yalnız S02 yeni rota alır: varış **53,58 → 67,79 dk**. Üç köprü birlikte kapanınca S02 ve V04 mahsur: **405 koli** teslim, 50 koli araçta. |
| **Yol kritikliği** (85 yol tek tek) | En kritik yol köprü değil, H0’ın çıkış yolu **R079** (23,15 dk toplam gecikme, 4 araç). |
| **Kısmi teslimat** | Yardım alan görevlerde ortalama ilk yardım **32,6 → 20,0 dk** öne gelir; ama yardım alan lojistik görev **7 → 4**’e, teslim **455 → 440** koliye düşer (daha erken yardım ↔ daha geniş kapsama). Koruma %50 ile **520 koli**. |

</details>

---

## ✅ Doğruluk

Bir simülasyonun “çalışması” yetmez, **doğru** çalıştığı gösterilmeli. Dört katmanlı doğrulama:

| Katman | Ne yapıyor? |
|---|---|
| **234 birim testi** | Sonuçları bağımsız hesaplarla karşılaştırır: A* 240 sorguda Bellman–Ford ile, ihtiyaç puanı 300 örnekte rasyonel hesapla, Macar yöntemi 250 matriste kaba kuvvetle. Yayımlanan deney kayıtları bayt düzeyinde yeniden üretilir. |
| **Bağımsız denetçi** | 9 ağda, 4 politikada, rastgele yol olaylarıyla **800 senaryo**; her adımda ayrı bir Dijkstra ile kalan rotanın en kısa olduğu, “yol yok” diyen aracın gerçekten yolsuz olduğu, miktarın korunduğu ve kapalı yola girilmediği kontrol edilir. |
| **Tarayıcı testi** | Playwright ile gerçek Chromium’da **60 kontrol**: düğmeler, 18 senaryo, afetler, sözlük, harita stilleri, editör, tam ekran, hızlı tıklama stres testi, 1366×768 ekran, konsol hatası. |
| **Rapor sayıları** | `ayros.dogrula`, raporlarda geçen 12 sayı grubunu ([`rapor_sayilari.json`](docs/rapor_sayilari.json)) uygulamadan yeniden hesaplar; ortam, veri dosyaları ve arayüzle birlikte **48/48** kontrol, `--tam` ile testler dahil **49/49**. |

Her gönderimde [GitHub Actions](.github/workflows/testler.yml) **Windows + Linux**, **Python 3.11 + 3.13** üzerinde birim testlerini, deney betiklerinin kısa sürümlerini (7. ve 8. hafta, optimal, 10 tohumlu dayanıklılık, 10 depremlik deprem) ve `ayros.dogrula`’yı çalıştırır. 60 kontrollük tarayıcı testi Playwright gerektirdiği için ayrı çalıştırılır.

> [!IMPORTANT]
> **Denetçinin bulduğu gerçek hata:** İlk denetimde 40 senaryonun 108 adımında kalan rota en kısa değildi. Bir yol *açıldığında* yalnız o yoldan geçen araçlar yeniden planlanıyordu; oysa açılan yol başka araçlara da kısa yol verebilir. Düzeltildi; 800 senaryoda **0 ihlal**, yayımlanan sonuçların hiçbiri değişmedi. Arayüzde hızlı senaryo değişiminde oluşan donma da tarayıcı stres testiyle yakalanıp düzeltildi.

<details>
<summary><b>Testleri ve tarayıcı testini çalıştırmak</b></summary>

```powershell
py -3 -m unittest discover -s tests -v       # 234 test
py -3 -m ayros.dogrula --tam                 # 49 kontrol + bütün testler
pip install playwright && py -3 -m playwright install chromium
py -3 scripts/arayuz_tarayici_testi.py       # 60 tarayıcı kontrolü
```

| Alan | Test |
|---|---:|
| Veri modeli ve senaryo | 28 |
| Rota (Dijkstra, A*, arama) | 39 |
| İhtiyaç önceliklendirme | 23 |
| Araç atama ve görevler | 35 |
| Dinamik simülasyon | 27 |
| Kısmi teslimat ve 8. hafta deneyleri | 16 |
| Optimal atama ve deprem | 20 |
| Afetler, haritalar, kullanıcı senaryosu | 24 |
| Arayüz, doğrulama, bağımsız denetim | 22 |
| **Toplam** | **234** |

</details>

---

## ⌨️ Komut satırı

Arayüzdeki her şey komut satırından da çalışır; çıktılar tekrarlanabilir JSON ve SVG’dir (girdi dosyalarının SHA-256 özetleriyle).

```powershell
py -3 -m ayros --start H0 --target A5 --algorithm astar --svg output/rota.svg   # tek rota
py -3 -m ayros.dispatch --method optimal                                       # araç atama
py -3 -m ayros.simulate --partial --protect-ratio 0.5                          # simülasyon
py -3 scripts/run_robustness.py                                                # 900 simülasyonluk deney
```

<details>
<summary><b>Rota ve algoritma karşılaştırması</b></summary>

```powershell
py -3 -m ayros --start H0 --target A5 --algorithm dijkstra
py -3 -m ayros --start H0 --target A5 --compare --repeats 50
py -3 -m ayros --start H0 --all-targets --algorithm astar
py -3 -m ayros --start H0 --target A5 --damage-factor 1 --svg output/hasar_1.svg
py -3 -m ayros data/bolgesel_ag.json --start H0 --target A11 --compare --repeats 50 --search-svg output/arama.svg
py -3 scripts/compare_algorithms.py --repeats 50
```

Varsayılan senaryoda beklenen sonuç:

```text
Rota: H0 -> K09 -> K10 -> K11 -> K25 -> K26 -> K30 -> K31 -> K28 -> A5
Maliyet / hasar dahil tahmini süre: 38.08 dk
Temel süre (hasar etkisi hariç): 34.84 dk
Toplam mesafe: 17.60 km
```

Hasar katsayısı 1 ile farklı bir rota üzerinden **28,90 dk** ve **15,18 km** bulunur. Çıkış kodları: başarı **0**, veri/dosya hatası **1**, kullanım hatası **2**, tek hedefe ulaşılamaması **3**. Algoritma belirtilmezse Dijkstra kullanılır; `--compare` ile `--algorithm`/`--svg` birlikte kullanılmaz; `--repeats` 1–1000 (varsayılan 30).

<p align="center"><img src="docs/bolgesel_arama.svg" alt="Bölgesel ağda Dijkstra ve A* arama görünümü" width="95%"></p>

H0 → A11 örneğinde iki algoritma da **53,575 dk** bulur; Dijkstra **129**, A* **89** düğüm inceler.

</details>

<details>
<summary><b>İhtiyaç öncelikleri</b></summary>

```powershell
py -3 -m ayros data/bolgesel_ag.json --start H0 --prioritize --priority-svg output/oncelik.svg --priority-json output/oncelik.json
py -3 -m ayros data/bolgesel_ag.json --start H1 --prioritize --priority-policy data/oncelik_politikasi.json
py -3 scripts/analyze_priorities.py
```

<p align="center"><img src="docs/oncelik_siralamasi.svg" alt="İhtiyaç puanları" width="90%"></p>

Deney iki ağda üç politika, her merkez, iki hasar katsayısı ve iki algoritmayla **60 değerlendirme ve 576 hedef kaydı** üretir. `data/oncelik_politikasi.json` kopyalanıp düzenlenerek ağırlıklar değiştirilebilir (0–1 aralığında, toplam 1).

</details>

<details>
<summary><b>Araç atama</b></summary>

```powershell
py -3 -m ayros.dispatch --json output/atama.json --svg output/atama.svg --html output/araclar.html
py -3 -m ayros.dispatch --method optimal
py -3 -m ayros.dispatch --fleet data/gorev_senaryosu.json     # 9 araçlı sürüm
py -3 scripts/compare_optimal.py
```

<p align="center"><img src="docs/arac_atama.svg" alt="Görev atama ve rotalar" width="90%"></p>

`output/araclar.html` tarayıcıda açılır; bölge ve araç seçilerek rotalar incelenir. Karar sırası: **görev aciliyeti → bölge ihtiyaç puanı → kimlik**. `--scenario`, `--fleet`, `--priority-policy`, `--damage-factor` girdileri değiştirir; çıktıların girdilerin üzerine yazılması engellenir.

</details>

<details>
<summary><b>Simülasyon, köprü olayları ve yol kritikliği</b></summary>

```powershell
py -3 scripts/run_simulation_examples.py                # küçük ağ: normal / kapanma / izolasyon
py -3 -m ayros.simulate --json output/bolgesel.json     # bölgesel ağ
py -3 -m ayros.simulate --method optimal
py -3 -m ayros.simulate --partial --protect-ratio 0.5
py -3 scripts/analyze_road_criticality.py
py -3 scripts/run_week8_experiments.py
```

<p align="center"><img src="docs/simulasyon.svg" alt="Yol kapanmasında araç durumu" width="90%"></p>
<p align="center"><img src="docs/bolgesel_kopru.svg" alt="Köprü kapanınca yeniden rota" width="90%"></p>

Küçük örnekte normal teslimat **4 dk**, kapanan yola alternatif rotayla **8 dk** sürer; iki çıkış da kapanırsa araç bekler ve 100 koli teslim sayılmaz. Bölgesel ağda olay yokken **11 araç hedefine ulaşır, 455 koli teslim edilir**, son varış 53,575 dk.

</details>

<details>
<summary><b>Deprem ve dayanıklılık deneyleri, harita üretimi</b></summary>

```powershell
py -3 scripts/run_robustness.py      # ~1–2 dk, docs/deneyler/dayaniklilik_sonuclar.json
py -3 scripts/run_earthquake.py      # ~1 dk,   docs/deneyler/deprem_sonuclar.json
py -3 scripts/harita_uret.py         # dört yeni harita ve filoları
```

</details>

<details>
<summary><b>Yerel arayüz uç noktaları (HTTP API)</b></summary>

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/presets`, `/api/map`, `/api/state` | Senaryo listesi, harita, güncel durum |
| POST | `/api/reset` | Senaryo, yöntem, kısmi teslimat ve koruma eşiğiyle baştan başlat |
| POST | `/api/step`, `/api/run` | Bir adım / sona kadar |
| POST | `/api/roads` | Yol durumlarını değiştir |
| POST | `/api/earthquake`, `/api/hazard` | Deprem; yangın, sel, heyelan |
| POST | `/api/compare` | Aynı olaylarla dört yöntemi karşılaştır |
| GET/POST | `/api/custom` | Kullanıcı senaryosunu al / doğrulayıp başlat |

</details>

<details>
<summary><b>Senaryo verisi ve yol modeli</b></summary>

Yol ağı çift yönlü ağırlıklı bir çizgedir. Düğümler **yardım merkezi**, **kavşak** veya **afet noktasıdır**; yollar mesafe (km), temel süre (dk), tür (ana yol, ara yol, sokak, köprü) ve durum (açık, hasarlı, kapalı) taşır. İsteğe bağlı `via` koordinatları yol geometrisini çizer. Koordinatlar yerel düzlemdedir; ağlar, hızlar ve hasar katsayısı sentetiktir.

| Ağ | Düğüm | Yol | Not |
|---|---:|---:|---|
| `hafta3_genis_ag.json` | 40 | 65 | 2 merkez, 6 afet noktası, 2 köprü |
| `bolgesel_ag.json` | 180 | 348 | 3 merkez, 12 afet noktası, nehir ve 3 köprü |
| `egitim_kasaba.json` | 18 | 24 | Yer adları yazılı eğitim kasabası |
| `sehir_izgara.json` | 48 | 82 | Düzenli şehir, çok alternatif yol |
| `dag_koyleri.json` | 12 | 15 | Kıvrımlı, az alternatifli dağ yolları |
| `nehir_deltasi.json` | 17 | 22 | İki yaka, köprüler, sel için nehir |

Kendi JSON senaryonuz: `py -3 -m ayros data/hafta3_ornek.json --start S --target T`. Girdi hataları alan adı ve nedeniyle bildirilir.

</details>

---

## ❓ Sık sorulan sorular

<details>
<summary><b>Optimal yöntem daha çok yük taşıyorsa neden varsayılan değil?</b></summary>

Optimal eşleştirme toplam taşınan yükte daha iyidir (565 / 455 koli), ama bedeli vardır: bölgesel ağda küçük talepli A01, A04 ve A06 hiç araç almaz (hakkaniyet ödünleşimi). Ayrıca bir aracın neden başka göreve verildiği tek görevin içinden açıklanamaz. *Önce en acil* yöntemi her kararı tek cümleyle açıklar ve aciliyet sırasını korur. İkisi de arayüzde seçilebilir; hangisinin tercih edileceği bir değer yargısıdır ve sistem bu farkı sayılarla görünür kılar.

</details>

<details>
<summary><b>Optimal yöntem neden “Yükü böl” ile birlikte kullanılamıyor?</b></summary>

Macar yöntemi her aracı en fazla bir göreve, her görevi en fazla bir araca eşleştirir; yani talebi bölünmez kabul eder. Yükü bölmek bir görevin birden çok araca gitmesi demektir ve bu, problemi eşleştirmeden farklı (bölünmüş teslimatlı rotalama) bir probleme dönüştürür. Arayüz bu yüzden optimal seçilince “Yükü böl”ü kapatır.

</details>

<details>
<summary><b>A* daha az düğüm inceliyorsa neden daha hızlı değil?</b></summary>

180 düğümlü ağda A* %33 daha az düğüm inceler, ama her düğümde sezgisel hesabı (kuş uçuşu mesafe) ve başlangıçta güvenli ölçek hesabı yapar. Bu ölçekte bu ek iş, kazanılan düğümlerden pahalıya gelir (medyan 0,41 ms Dijkstra, 0,50 ms A*). Çok daha büyük ağlarda sonucun değişip değişmediğini bu projede ölçmedik. Süre makineye bağlı olduğu için raporlarda kesin olan düğüm sayısı da verilir.

</details>

<details>
<summary><b>Afet modelleri gerçekçi mi? Gerçek bir haritayla çalışır mı?</b></summary>

Afet modelleri fiziksel değildir; hasarın *biçimini* (kümelenmiş, büyüyen, nehir boyu, noktasal) temsil eden kurallardır. Amaç yöntemlerin farklı hasar biçimlerinde nasıl davrandığını karşılaştırmaktır. Sistem herhangi bir yol ağıyla çalışır: aynı JSON biçiminde bir ağ (ör. OpenStreetMap’ten dönüştürülmüş) verilebilir ya da arayüzdeki editörle çizilebilir. Gerçek veriyle kalibrasyon gelecek çalışmadır.

</details>

<details>
<summary><b>Arayüz açılmıyor ya da tarayıcı kendiliğinden açılmadı</b></summary>

- Terminalde yazan adresi (`http://127.0.0.1:8765/` veya sıradaki port) tarayıcıya elle yapıştırın.
- 8765–8774 portlarının hepsi doluysa başka bir port verin: `py -3 -m ayros.arayuz --port 9000`.
- Tarayıcının otomatik açılmasını istemiyorsanız: `--no-browser`.
- `py` bulunamadı hatasında `python` deneyin; Python 3.11+ kurulu olmalı (`py -0` kurulu sürümleri listeler).
- Sayfa beklenmedik bir durumda kalırsa **⟲ Baştan** ya da sayfayı yenilemek (F5) yeterlidir; motor sunucuda çalıştığı için hiçbir şey kaybolmaz.

</details>

<details>
<summary><b>Kendi çizdiğim senaryoyu nasıl saklarım veya paylaşırım?</b></summary>

Editördeki çizim tarayıcıda otomatik saklanır. **⬇ Dosyaya kaydet** ile JSON olarak indirip başka bir bilgisayarda **⬆ Dosyadan yükle** ile açabilirsiniz. Aynı dosya `POST /api/custom` ile de çalıştırılabilir.

</details>

<details>
<summary><b>Sonuçları nasıl yeniden üretirim?</b></summary>

`py -3 -m ayros.dogrula --tam` raporlarda geçen bütün sayıları uygulamadan yeniden hesaplar ve testleri çalıştırır. Deneylerin kendisi `scripts/` altındaki betiklerle tekrar üretilir (Komut satırı bölümü); rastgele deneyler tohumla sabitlendiği için aynı sonuçları verir.

</details>

---

## 📁 Proje yapısı

```text
afet-yardim-rota-planlama/
├── ayros/                  # uygulama (yalnız standart kütüphane)
│   ├── model.py, scenario.py     çizge ve senaryo doğrulama
│   ├── routing.py                Dijkstra ve A*
│   ├── priority.py               ihtiyaç puanı
│   ├── assignment.py, macar.py   açgözlü / optimal atama, kısmi teslimat
│   ├── simulation.py             düğüm adımlı simülasyon
│   ├── deprem.py, afet.py        deprem, yangın, sel, heyelan
│   ├── oturum.py, arayuz.py      hazır senaryolar ve yerel HTTP sunucusu
│   ├── arayuz.html               tarayıcı arayüzü (tek dosya)
│   ├── ozel.py                   kullanıcının çizdiği senaryo
│   └── dogrula.py                uçtan uca doğrulama
├── data/                   # senaryolar, filolar, olaylar (29 dosya)
├── scripts/                # deney ve üretim betikleri
├── tests/                  # 234 test
├── docs/                   # belgeler, görseller, deney kayıtları, final raporu
├── baslat.bat · dogrula.bat
└── .github/workflows/      # CI: Windows + Linux, Python 3.11 + 3.13
```

---

## 📅 Proje yolculuğu

Her hafta ayrı bir dalda geliştirildi, testlerden geçtikten sonra `main`’e birleştirildi.

| Hafta | Dal | Ne eklendi? |
|:---:|---|---|
| 1 | [ilk kapsam belgesi](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/blob/60558a8/README.md) | Problem tanımı ve proje kapsamı: hedefler, Dijkstra/A* seçimi, iş paketleri ve görev dağılımı |
| 2 | [`hafta-2-veri-modeli`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-2-veri-modeli) | Çizge modeli, 10 düğüm / 14 yolluk ilk JSON senaryosu ve veri doğrulama ([veri sözlüğü](docs/hafta2.md#veri-sözlüğü)) |
| 3 | [`hafta-3-dijkstra`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-3-dijkstra) | Dijkstra, hasar maliyeti, düzensiz yol ağı ve köprüler, SVG |
| 4 | [`hafta-4-astar`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-4-astar) | A*, 180 düğümlü bölgesel ağ, yan yana arama görselleştirmesi |
| 5 | [`hafta-5-onceliklendirme`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-5-onceliklendirme) | Açıklanabilir ihtiyaç puanı ve erişim raporu |
| 6 | [`hafta-6-arac-atama`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-6-arac-atama) | Hizmet türüne göre araç atama ve görüntüleyici |
| 7 | [`hafta-7-dinamik-simulasyon`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-7-dinamik-simulasyon) | Zamanlı simülasyon, yeniden rota, köprü deneyleri, yol kritikliği, CI |
| 8 | [`hafta-8-kismi-teslimat`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-8-kismi-teslimat) | Kısmi teslimat, büyük araç koruması, yerel tarayıcı arayüzü |
| 9 | [`hafta-9-final-degerlendirme`](https://github.com/AYROS-MMY/afet-yardim-rota-planlama/tree/hafta-9-final-degerlendirme) | Optimal atama, dayanıklılık ve deprem deneyleri, bağımsız denetim, yeni arayüz, 4 harita ve 3 afet, editör, final raporu |

- [x] Problem tanımı ve proje kapsamı
- [x] Çizge modeli ve senaryo doğrulama
- [x] Dijkstra, A* ve algoritma karşılaştırması
- [x] Açıklanabilir ihtiyaç puanı
- [x] Hizmet türüne göre araç atama
- [x] Dinamik simülasyon ve yeniden rota
- [x] Kısmi teslimat ve yerel arayüz
- [x] Optimal eşleştirme, istatistiksel deneyler, bağımsız denetim
- [x] Yeni haritalar, yangın/sel/heyelan, sözlük, editör, tam ekran
- [x] Final raporu ([PDF](docs/final/AYROS_MMY_Final_Proje_Raporu.pdf) · [DOCX](docs/final/AYROS_MMY_Final_Proje_Raporu.docx))
- [ ] Ekip sunumu

---

## Belgeler

| Belge | İçerik |
|---|---|
| [Final raporu](docs/final/AYROS_MMY_Final_Proje_Raporu.pdf) | Projenin tamamı: yöntem, deneyler, sonuçlar, proje yönetimi |
| [Değerlendirme](docs/degerlendirme.md) | Optimal atama, dayanıklılık, deprem, denetim, haritalar ve afetler |
| [Simülasyon kılavuzu](docs/simulasyon.md) | Olay kuralları, köprü deneyleri, yol kritikliği |
| [Kısmi teslimat](docs/hafta8.md) | Kurallar, karşı örnekler, deney tablosu |
| [Araç atama](docs/arac_atama.md) · [Önceliklendirme](docs/onceliklendirme.md) | Yöntemler ve şemalar |
| [Demo rehberi](docs/demo.md) · [Sunum notları](docs/sunum_notlari.md) | 10 dakikalık demo akışı, olası sorular |
| [Yol haritası](docs/yol_haritasi.md) · [Deney kayıtları](docs/deneyler/) | Haftalık kabul ölçütleri, yeniden üretilebilir sonuçlar |

---

## ⚠️ Sınırlar

- Bütün senaryolar **sentetiktir**; sonuçlar yöntemlerin *göreli* davranışını gösterir, gerçek bir afetteki performansı değil.
- Her araç **tek sefer** yapar; çok duraklı tur, yeniden yükleme ve stok modellenmez.
- Afet modelleri fiziksel değildir; yol bilgisi tam ve anlıktır (gerçekte hasar bilgisi gecikmeli gelir).
- İhtiyaç puanı ağırlıkları paydaşlarla doğrulanmamış başlangıç değerleridir.

---

## 👥 Ekip

<table>
<tr>
<td align="center" width="33%"><b>Muhammet Altınoluk</b><br><sub>235260022</sub><br><br><b>Algoritmalar</b><br><sub>Dijkstra, A*, araç atama, dinamik simülasyon, kısmi teslimat, Macar yöntemi</sub><br><a href="https://github.com/Altinolukk">@Altinolukk</a></td>
<td align="center" width="33%"><b>Mert Aydın</b><br><sub>235260052</sub><br><br><b>Veri, senaryo ve deneyler</b><br><sub>Çizge modeli, yol ağları, önceliklendirme, dayanıklılık ve deprem deneyleri, haritalar ve afetler</sub><br><a href="https://github.com/Merd0">@Merd0</a></td>
<td align="center" width="33%"><b>Yusuf Öksüz</b><br><sub>235260058</sub><br><br><b>Arayüz, doğrulama ve belgeler</b><br><sub>Görselleştirme, tarayıcı arayüzü ve editör, doğrulama komutu, testler, raporlar</sub></td>
</tr>
</table>

<p align="center">
  <b>Fırat Üniversitesi</b> · Mühendislik Fakültesi · Bilgisayar Mühendisliği<br>
  Bilgisayar Mühendisliği Tasarım Dersi · <i>Simüle Edilmiş Afet Bölgesinde Yardım Araçları İçin Rota Planlama</i>
</p>

<details>
<summary><b>Kaynaklar</b></summary>

- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.
- Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. *IEEE Trans. SSC*, 4(2), 100–107.
- Kuhn, H. W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly*, 2(1–2), 83–97.
- Burkard, R., Dell’Amico, M., & Martello, S. (2009). *Assignment Problems*. SIAM.
- Dror, M., & Trudeau, P. (1989). Savings by split delivery routing. *Transportation Science*, 23(2), 141–145.
- Archetti, C., & Speranza, M. G. (2012). Vehicle routing problems with split deliveries. *ITOR*, 19(1–2), 3–22.
- Pillac, V., Gendreau, M., Guéret, C., & Medaglia, A. L. (2013). A review of dynamic vehicle routing problems. *EJOR*, 225(1), 1–11.
- Kovacs, G., & Spens, K. M. (2007). Humanitarian logistics in disaster relief operations. *IJPDLM*, 37(2), 99–114.
- Özdamar, L., & Ertem, M. A. (2015). Models, solutions and enabling technologies in humanitarian logistics. *EJOR*, 244(1), 55–65.
- Toth, P., & Vigo, D. (Eds.). (2014). *Vehicle Routing: Problems, Methods, and Applications* (2nd ed.). SIAM.

</details>
