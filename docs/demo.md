# Demo rehberi (yaklaşık 10 dakika)

Sunumdan önce bir kez `dogrula.bat` (veya `py -3 -m ayros.dogrula --tam`) çalıştırın; sonuç satırı **"… kontrol geçti. Proje teslime hazır."** olmalıdır. Sonra `baslat.bat` ile arayüzü açın. Aşağıdaki sayılar uygulamanın verdiği sayılardır ve [rapor_sayilari.json](rapor_sayilari.json) ile otomatik olarak denetlenir.

İnternet bağlantısı gerekmez. Arayüz açılmazsa aynı senaryoların sabit çıktıları `docs/` klasöründedir (aşağıdaki "Yedek plan").

## 0. Yeşilköy — ekranı tanıtma (1 dk)

1. Arayüz **Yeşilköy: ilk adım** ile açılır (rehber açılırsa "Başlayalım"). Haritada yerlerin adları yazar: AFAD deposu, Devlet hastanesi, Okul bahçesi, Pazar yeri…
2. Haritanın üstündeki kutuyu gösterin: “Plan hazır: 6 araç görevlendirildi. En acil yer: A2 (Pazar yeri)”. **▶ Oynat** ile her adımda bu kutunun ne olduğunu düz cümleyle anlattığını gösterin.
3. Soldaki **Büyük aracı sakla** yanındaki **?** düğmesine basın: sözlük açılır ve terim örnekle açıklanır. Jüri bir terimi sorarsa buradan gösterin.
4. **Yeşilköy: çarşıda yangın** kartı → **⏭ Adım** birkaç kez: ikinci varıştan sonra çarşıda yangın çıkar, her adımda büyür (kutuda “Yangın büyüyor”), araçlar etrafından dolaşır, ortada kalan sağlık aracı mahsur kalır.

## 1. Normal teslimat — sistemin ne yaptığı (1 dk)

1. Soldaki **Bölgesel ağ (rapor senaryoları)** grubunu açıp **Normal teslimat (12 araç)** kartına tıklayın.
2. Sağdaki **Görevler** sekmesini gösterin: 16 görev, 930 koli lojistik ihtiyaç. Teslim + araçta + atanmamış her satırda ihtiyaca eşittir.
3. Araç listesinde **V05 "Müsait değil"**, görev tablosunda **A12 "Hiçbir merkezden ulaşılamıyor"** olduğunu gösterin.
4. **▶ Oynat** ile araçların hareketini gösterin, sonra **⏩ Sona git**: 11 araç hedefe ulaşır, **455 koli** teslim edilir.

Anlatılacak: Görevler aciliyet → bölge puanı → kimlik sırasıyla ele alınır; her görev için türü uygun, müsait, kapasitesi yeten ve hedefe ulaşabilen en kısa süreli araç seçilir (A*).

## 2. Köprü kapanması — dinamik yeniden rota (1,5 dk)

1. Soldan **Köprü kapanması → alternatif rota** kartını seçin.
2. **Araçlar** sekmesinde **S02**'ye tıklayın. **⏭ Adım** (veya Boşluk tuşu) ile 1. adımdan sonra R178'in kapandığını olay kaydında gösterin.
3. Birkaç adım daha ilerletin: S02 bulunduğu düğümden yeni rota hesaplar. Gri kesikli çizgi eski rota, hareketli mor çizgi kalan rotadır. Varış **53,575 → 67,79 dakika** olur; diğer araçlar etkilenmez.

Anlatılacak: Araç yolun ortasında dönmez; bir sonraki düğüme varınca güncel yol durumlarıyla yeniden planlanır. Üzerinde araç bulunan yol kapatılamaz (arayüz motorun hata mesajını gösterir).

## 3. Canlı yol kapatma (30 sn, isteğe bağlı)

Herhangi bir senaryoda haritada bir yola tıklayın → açılan menüden **Kapalı**. Etkilenen araçlar sonraki düğümde yeni rota alır; yol yoksa "Rota yok, bekliyor" olur ve yük araçta kalır.

## 4. Tüm köprüler kapalı — hedefe giriş yok (45 sn)

**Tüm köprüler kapalı** kartı → **⏩ Sona git**. **S02 ve V04** beklemede kalır; **405 koli** teslim edilir, **50 koli araçta** kalır. Planlanan yükün teslim edilmiş yardım olmadığını burada vurgulayın.

## 5. Kısmi teslimat ve büyük araç koruması (1,5 dk)

1. Senaryo: **Mikro: yakın 80 / uzak 120 kapasite**. **⏩ Sona git**: 80 koli **2. dakikada**, kalan 20 koli 10. dakikada gelir. Soldaki **Kısmi teslimat** anahtarını kapatın (simülasyon baştan başlar), sonra **Sona git**: 100 koli ancak **10. dakikada** gelir.
2. Senaryo: **Mikro: iki bölge aynı büyük aracı ister**. Koruma açıkken büyük araç B'ye gider, teslim **190 koli**; **Büyük araç koruması** kaydırıcısını 0'a çekip **Sona git**: **100 koli**.
3. Sonucu söyleyin: Bölgesel ağda teslim kısmi teslimat kapalı/açık/korumalı için **455 / 440 / 520 koli**. Kısmi teslimat ilk yardımı hızlandırır ama filoyu öndeki görevlere harcayabilir; koruma kuralının da tek bölgede 20 koliyi gereksiz yere açık bıraktığı bir karşı örnek vardır. Hiçbir kural her durumda üstün değildir.

## 5b. Optimal eşleştirme (45 sn)

**Optimal eşleştirme (12 araç)** kartı → **⏩ Sona git**: **565 koli** teslim edilir (açgözlüde 455). **Görevler** sekmesinde A01, A04 ve A06'nın "Araç başka göreve verildi (optimal)" nedeniyle beklediğini gösterin: toplam daha fazla, ama küçük talepler yardım almıyor.

## 5c. Deprem ve karşılaştırma (1 dk) — en etkileyici bölüm

1. **Normal teslimat** kartı → birkaç kez **⏭ Adım**.
2. Soldaki **⚡ Deprem oluştur** (veya **D**), yarıçap 5 km, şiddet Yüksek; haritada sağ yakada A08 ile A10 arasına tıklayın. Kırmızı daire ve çarpı belirir; bildirimde kaç yolun kapandığı yazar. **Olaylar** sekmesinde araçların yeni rotaları görünür.
3. **Karşılaştır** sekmesi → **Yöntemleri karşılaştır**: aynı deprem dört politikaya uygulanır; teslim edilen koli, teslim süresi, araçta kalan yük, bekleyen araç ve gidilen yol grafiklerle yan yana çıkar ve bir özet cümlesi yazılır.

Anlatılacak: Hasar kümelendiğinde az sayıda yol bile bir bölgeyi koparabilir (200 depremlik deneyde şiddetli depremlerin %16'sı). Hangi yöntem en iyi? Duruma göre: optimal en çok koliyi, kısmi teslimat en erken yardımı verir.

## 5d. Farklı haritalar ve afetler (1 dk, isteğe bağlı)

1. **Nehir deltası** kartı → solda **🌊 Sel**, su seviyesini %90'a getirin (altındaki cümle köprülerin kapanacağını söyler) → **Nehri taşır**. Taşkın bandı haritada mavi görünür; bütün köprüler kapanır.
2. **Karşılaştır** → aynı taşkınla dört yöntem: optimal 400, açgözlü 340 koli.
3. İsterseniz **◐** ile **Gece** veya **Yüksek kontrast** stiline geçin (projeksiyonda okunurluk için), **Aa** ile yer adlarını açıp kapatın.

Anlatılacak: Ağ yapısı afetin etkisini belirler. Izgara şehirde yangın 16 yolu kapatır ama teslimat değişmez (çok alternatif yol); dağ köylerinde tek heyelan aracı uzun yola saptırır.

## 5e. Kendi senaryonu kur (1 dk, jüri isterse)

1. Senaryo listesinin üstündeki **✏️ Kendi senaryonu kur** → **Örnek yükle** (ya da boş haritaya **Depo**, **Afet noktası**, **Yol** ile 30 saniyede çizin).
2. Jürinin söylediği bir yeri sürükleyin veya bir yolu **Kapalı** yapın; soldaki kontrol listesi depodan yolu kalmayan noktayı hemen gösterir.
3. **▶ Simülasyonu başlat** → **F** ile tam ekran → **▶ Oynat**. Aynı motor, aynı kurallar: jürinin kendi verdiği senaryoda da çalıştığını gösterir.

## 6. Kapanış (30 sn)

- A*, Dijkstra ile aynı maliyeti verir ve %33,3 daha az düğüm inceler (36 sorgunun 33'ü erişilebilir).
- Açgözlü yöntem optimumun %80,5'inde; 900 simülasyonluk rastgele kapanma deneyinde ağ 30 yola kadar hiçbir aracı mahsur bırakmadı.
- 234 test, bağımsız simülasyon denetimi (800 rastgele senaryo, 9 ağ) ve tek komutluk doğrulama: raporlardaki sayılar uygulamadan yeniden hesaplanıp karşılaştırılır.
- Sınırlar: sentetik veri, araç başına tek sefer, açgözlü atama (global optimum değil), sağlık/kurtarmada yalnız ekip varışı.

## Yedek plan

Arayüz açılmazsa:

- Rota ve yeniden planlama görselleri: `docs/simulasyon.svg`, `docs/bolgesel_kopru.svg`, `docs/arayuz_kopru.png`
- Kısmi teslimat zaman çizelgesi: `docs/hafta8_kismi_teslimat.svg`
- Komut satırında aynı senaryo: `py -3 -m ayros.simulate --events data/hafta7_bolgesel_kopru_kapanmasi.json`

Sık karşılaşılan sorunlar:

| Belirti | Çözüm |
|---|---|
| "No suitable Python runtime found" | `py -3` veya `python` kullanın; `baslat.bat` bunu kendisi dener. |
| "Python 3.11 veya üzeri gerekir" | python.org'dan güncel Python kurun, "Add python.exe to PATH" kutusunu işaretleyin. |
| "8765 portu kullanımda" | Arayüz zaten açık olabilir; tarayıcıda adresi açın. Port verilmezse sıradaki boş port otomatik kullanılır. |
| Tarayıcı açılmadı | Konsolda yazan `http://127.0.0.1:…` adresini elle açın. |
