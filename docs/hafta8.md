# 8. hafta — Kısmi teslimat, karar karşılaştırması ve arayüz

Bu hafta üç iş tamamlandı: lojistikte kontrollü kısmi teslimat, büyük araç koruma kuralı ve 7. haftanın simülasyon motorunu haritaya bağlayan yerel arayüz. Kısmi teslimat varsayılan olarak **kapalıdır**; kapalıyken 6. ve 7. haftanın bütün sonuçları birebir korunur.

## Yerel arayüz

```powershell
py -3.11 -m ayros.arayuz
```

Komut `http://127.0.0.1:8765/` adresini tarayıcıda açar (`--no-browser` ile açmaz, `--port` ile başka port seçilir). Ek paket gerekmez. Sunucu yalnız bu bilgisayardan erişilebilir.

![Köprü kapanması senaryosunda S02 aracı seçili](arayuz_kopru.png)

- **Başlat / Sıfırla, Adım ilerlet, Oynat, Sona kadar:** Bir adım, sıradaki düğüme varıştır; sabit dakika değildir.
- **Yol seçimi:** Haritada bir yola tıklayıp açık, hasarlı veya kapalı yapılabilir. Üzerinde araç olan yol değiştirilemez; motorun hata mesajı ekranda gösterilir.
- **Araç seçimi:** Kalan rota mavi, yeniden planlamadan önceki rota gri kesikli çizilir. Araç kartında konum, yük/kapasite, tahmini veya gerçekleşen varış görünür.
- **Olay kaydı:** Yol olayları, yeniden rotalar, beklemeler ve teslimler. "Ayrıntılı" seçilirse her düğüm varışı da listelenir.
- **Görev tablosu:** Her görev için teslim edilen, araçta ayrılmış ve henüz atanmamış miktar; toplamları her zaman ihtiyaca eşittir.

Hazır senaryolar: normal teslimat, köprü kapanması, tüm köprüler kapalı (hedefe giriş yok), kısmi teslimat, kısmi teslimat + koruma ve üç mikro deney. Bütün bölgesel senaryolarda V05 müsait değildir ve A12 hiçbir merkezden erişilemez.

**Mimari:** Tarayıcı hiçbir rota veya teslimat hesabı yapmaz. `ayros/oturum.py` motoru çağırır, `ayros/arayuz.py` standart kütüphanedeki HTTP sunucusuyla durumu JSON olarak verir. Testler, arayüz oturumunun son durumunun `python -m ayros.simulate` çıktısıyla aynı olduğunu dört senaryoda doğrular.

| Uç nokta | İşlev |
|---|---|
| `GET /api/presets`, `GET /api/map`, `GET /api/state` | Senaryolar, ağ geometrisi, güncel durum |
| `POST /api/reset` | `{"preset": "...", "partial": true, "protect_ratio": 0.5}` |
| `POST /api/step`, `POST /api/run` | Bir adım / sona kadar |
| `POST /api/roads` | `{"changes": {"R178": "closed"}}` |

## Kontrollü kısmi teslimat

```powershell
py -3.11 -m ayros.simulate --partial
py -3.11 -m ayros.simulate --partial --protect-ratio 0.5
py -3.11 -m ayros.dispatch --partial
```

Kurallar (yalnız lojistik; sağlık ve kurtarma ekipleri bölünmez):

1. Görev sırası değişmez: görev aciliyeti → bölge puanı → kimlik.
2. Erişebilen boş araçlar arasından en kısa süreli olan, taşıyabildiği kadar yük alır.
3. Kalan yük için sıradaki en yakın araç değerlendirilir. Her araç tek sefer yapar; boşalan araç yeniden yüklenmez.
4. Ana ihtiyaç kaydı korunur. Teslim edilen, araçta ayrılmış ve henüz atanmamış miktarlar ayrı izlenir.
5. Her araç kendi yükünü hedefe vardığında bir kez teslim eder (`partially_delivered` / `delivered`).

**Büyük araç koruması (`--protect-ratio`):** Bölünmeden kalan yük, aracın kapasitesinin bu oranından küçükse araç o yük için kullanılmaz ve sonraki görevlere saklanır. Kalan yük `protected_large_vehicle` nedeniyle açık kalır. Eşik bir deney parametresidir, saha standardı değildir.

## Deneyler

```powershell
py -3.11 scripts/run_week8_experiments.py
```

Aynı senaryo, görev sırası, A* rota ve hasar katsayısı 2 kullanılır; yalnız kısmi teslimat politikası değişir. Kayıt: [hafta8_sonuclar.json](deneyler/hafta8_sonuclar.json).

![Mikro deneylerde teslimat zaman çizelgesi](hafta8_kismi_teslimat.svg)

| Deney | Koşul | Teslim (koli) | Yardım alan görev | Ort. ilk yardım | Not |
|---|---|---|---|---|---|
| D1 · 100 koli, yakın 80 / uzak 120 | Kapalı | 100/100 | 1/1 | 10 dk | Yakın araç boşta kalır |
| | Açık | 100/100 | 1/1 | 2 dk | 80 koli 2. dk, 20 koli 10. dk |
| | Açık + koruma 0,5 | 80/100 | 1/1 | 2 dk | **Karşı örnek:** 20 koli gereksiz yere açık kalır |
| D2 · İki bölge, aynı büyük araç | Kapalı | 100/210 | 1/2 | 10 dk | B için kapasite yetersiz |
| | Açık | 100/210 | 1/2 | 2 dk | Büyük araç 20 koli için harcanır |
| | Açık + koruma 0,5 | 190/210 | 2/2 | 2,5 dk | Büyük araç B'ye 110 koli götürür |
| D3a · İlk varış adımından sonra R3 kapanır | Kapalı / Açık | 100 / 100 | 1/1 | 12 / 2 dk | Uzak araç K'den J üzerinden 12. dk'da varır |
| D3b · İlk varış adımından sonra uzak aracın A’ya erişimi kesilir | Kapalı | 0/100 | 0/1 | – | 100 koli araçta kalır |
| | Açık | 80/100 | 1/1 | 2 dk | 20 koli araçta kalır |
| D4 · Bölgesel, 12 araç | Kapalı | 455/930 | 7/12 | 32,6 dk | 7 görev tam karşılanır |
| | Açık | 440/930 | 4/12 | 20,0 dk | A11 (200 koli) üç araçla karşılanır, kapalı koşulda yardım alan dört görev bu kez araçsız kalır |
| | Açık + koruma 0,5 | 520/930 | 6/12 | 20,1 dk | A11 iki araçla 9,1. dk'da tamamlanır; A08'de 20 koli açık |
| D5 · Bölgesel, üç köprü kapalı | Kapalı | 405/930 | 6/12 | 29,3 dk | V04 50 koliyle bekler |
| | Açık | 400/930 | 4/12 | 20,0 dk | V02 40 koliyle bekler |
| | Açık + koruma 0,5 | 520/930 | 6/12 | 20,1 dk | Lojistik araç beklemez; yalnız S02 bekler |

D3a ve D3b’de yol olayı ilk varış adımının ardından uygulanır. Bu adım kısmi teslimat açıkken 2. dakikada (yakın aracın teslimatı), kapalıyken 4. dakikada (uzak aracın K kavşağına varışı) gerçekleşir. D3b’de R3 ve R5 kapanırken yakın merkezin A’ya bağlantısı açık kalır.

Ortalama ilk yardım süresi yalnız yardım alan görevler üzerinden hesaplanır; koşullar arasında görev kümesi farklı olduğundan tek başına üstünlük göstergesi değildir.

**Sonuç:** Kısmi teslimat ilk yardımı hızlandırır, fakat açgözlü sırada filoyu öndeki görevlere harcayabilir (D4'te 455 → 440 koli). Koruma kuralı bölgesel ağda teslimi 520 koliye çıkarır, ancak tek bölgeli karşı örnekte gereksiz açık yük bırakır (D1). Hiçbir koşul her durumda üstün değildir. Koruma eşiği duyarlılığı (bölgesel): 0 → 440, 0,25 → 485, 0,5 → 520, 0,75 → 520 koli.

## A* ve Dijkstra ölçümü

Bölgesel ağda 3 merkez × 12 afet noktası = 36 sorgu (33'ü erişilebilir; A12 yalıtılmıştır). İki algoritma her sorguda aynı maliyeti verdi. A* ortalama 62,3, Dijkstra 93,5 düğüm kesinleştirdi (%33,3 az). Yayımlanan ölçümde medyan süre Dijkstra için 0,41 ms, A* için 0,50 ms oldu; sezgisel hazırlık nedeniyle A* bu ağda daha az düğüme rağmen daha hızlı değildir. Süreler makineye göre değişir; düğüm sayıları deterministiktir. Kayıt: [hafta8_olcumler.json](deneyler/hafta8_olcumler.json).

## Sınırlar

Araç başına tek sefer; boşalan araç yeniden yüklenmez. İkinci eşleştirme algoritması eklenmedi; 9. haftada temel simülasyonun doğrulanması önceliklidir. Bekleyen görevler zaman içinde yeniden atanmaz. Senaryolar sentetiktir; sonuçlar gerçek afet performansı değildir.
