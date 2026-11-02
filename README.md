# AfetMesaj Simülasyonu

Afet sonrasında internet ve baz istasyonu çalışmazken, telefonların mesajları birbirine
(Bluetooth / Wi-Fi Direct ile) elden ele aktararak kurtarma ekiplerine ulaştırmasını simüle eder.
Amaç, **mesaj biçiminin** (ham metin, gzip, anlamsal kodlama) ve **acil mesajlara öncelik vermenin**
kritik mesajların ulaşmasına etkisini ölçmektir.

## Model

| | |
|---|---|
| Alan / süre | 2 km × 2 km mahalle, 2 saat mesaj üretimi + 30 dk ek süre |
| Kişiler | 40 afetzede (sabit), 150 yaya (rastgele hedef modeliyle yürür), 5 toplanma alanında kurtarma ekibi |
| Bağlantı | 40 m menzil, 8 sn kurulum; uzaklaşınca kopar ve yarım kalan paket kaybolur |
| Kapasite | Her telefonun toplam hızı `HIZ`; bağlantıları arasında paylaşılır |
| Bağlantı sınırı | Bir telefon aynı anda en fazla 4 bağlantı sürdürür; aktaracak bir şey kalmayınca bağlantı kapanır. Uygulama Nearby Connections `P2P_CLUSTER` kullandığı için gerçek sınır bilinmiyor; Hücre 8b'ye göre sonuçlar bu değere neredeyse duyarsız |
| Mesajlar | Enkaz altı, Yaralı (kritik), İhtiyaç, Güvende; en fazla 10 sıçrama |

Karşılaştırılan senaryolar:

- **A:** Ham metin
- **B:** gzip
- **C:** Anlamsal kodlama (20 bayt + kısa not)
- **D:** Anlamsal kodlama + öncelik (önce en acil, sonra en eski mesaj)

Her senaryo 30 tohumla çalıştırılır. Aynı tohum aynı hareketleri ve aynı mesajları ürettiği için
karşılaştırmalar eşleştirilmiştir (Wilcoxon işaretli sıra testi, Kruskal-Wallis).

Tüm ayarlar notebook'un ilk kod hücresindeki `AYARLAR` sözlüğündedir. `ESKI_MODEL` ayarları önceki sürümün
davranışını (çift başına tam hız, sınırsız bağlantı, ek süre yok) birebir yeniden üretir.

## Ölçütler

- `kritik_ulasma`: Kurtarma ekibine ulaşan kritik mesajların oranı (%)
- `kritik_zamaninda`: Kritik mesajların 30 dakika içinde ulaşma oranı (%). Gecikmeyi, yalnızca ulaşan mesajlara bakmanın getirdiği yanlılık olmadan ölçer.
- `kritik_gecikme_dk`: Ulaşan kritik mesajların medyan gecikmesi (dakika)

## Öne çıkan sonuçlar

- Telefonlarda ölçülen hızda (kurulum 5,9 sn, tek yönde 428 B/sn) dört senaryo arasında **anlamlı fark yok**.
  Kritik mesajların yaklaşık %92'si ulaşıyor. Bu hızda darboğaz bant genişliği değil, insanların karşılaşma fırsatı.
- Hız düştükçe senaryolar belirgin şekilde ayrışıyor. 25 B/sn'de kritik mesajların 30 dk içinde ulaşma oranı
  ham metinde %19, anlamsal kodlamada %36, anlamsal kodlama + öncelikte %69.
- Bağlantı sınırı (1, 2, 4, 8, sınırsız) sonuçları neredeyse değiştirmiyor. Tek istisna: Telefon aynı anda
  yalnızca 1 bağlantı tutabiliyor ve bu bağlantıyı aktarım bitince kapatmıyorsa kritik mesajların ulaşma oranı
  %95'ten %88'e düşüyor. Uygulama bu davranışa sahipse, aktarım bitince bağlantıyı kapatmak faydalı olur.
- Kısa mesajlarda gzip mesajı küçültmek yerine büyütüyor (gzip başlığı yaklaşık 18 bayt).

## Çalıştırma

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Ardından `AfetMesaj_Simulasyon.ipynb` dosyasını VS Code veya Jupyter'de açıp hücreleri sırayla çalıştırın.
Deneyler tüm işlemci çekirdeklerinde paralel çalışır; 16 çekirdekte notebook'un tamamı yaklaşık 8-9 dakika sürer
(bunun yaklaşık 5 dakikası Hücre 8b'deki bağlantı sınırı analizi).

Notebook'u komut satırından çalıştırmak için:

```powershell
pip install nbconvert
jupyter nbconvert --to notebook --execute --inplace AfetMesaj_Simulasyon.ipynb
```

## Etkileşimli simülatör (tarayıcı)

`uygulama/index.html` dosyasını çift tıklayıp tarayıcıda açmak yeterli. Kurulum ya da internet bağlantısı gerekmez.

- **Canlı harita:** Dört senaryo yan yana izlenir. Hepsi aynı afet gününü yaşar; aynı kişiler aynı yollarda yürür, aynı anda aynı mesajları yazar.
  - Bir afetzedeye tıklanınca kritik mesajlarının dört senaryoda izlediği yol çizilir.
  - Senaryoya göre farklı sonuçlanan afetzedeler mavi halkayla işaretlenir.
  - Haritaların altındaki grafik, kurtarma ekibine ulaşan kritik mesaj sayısını zamana göre gösterir.
- **Toplu deney ve hız taraması:** Not defterindeki Hücre 5, 6 ve 8'in tarayıcıdaki karşılığıdır.
- **Model:** Simülatör not defteriyle aynı modeli kullanır. `node uygulama/dogrula.js` komutu, tarayıcıdaki simülasyon kodunu aynen çalıştırıp sonuçlarını not defterinin sonuçlarıyla karşılaştırır.
  Rastgele sayı üreteci farklı olduğu için aynı tohum iki tarafta farklı bir afet gününe karşılık gelir. Bu yüzden karşılaştırma tek tek tohumlar üzerinden değil, ortalamalar üzerinden yapılır. Rapordaki kesin sayılar için not defteri kullanılmalıdır.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `AfetMesaj_Simulasyon.ipynb` | Simülasyon, deneyler, istatistikler, grafikler |
| `olcum-telA.csv`, `olcum-telB.csv` | İki telefondan alınan bağlantı ve aktarım ölçümleri |
| `sonuclar.csv` | 4 senaryo × 30 tekrar (varsayılan ayarlar) |
| `sonuclar_olculen.csv` | Aynı deney, telefonlarda ölçülen kurulum süresi ve hızla |
| `duyarlilik.csv` | 6 farklı hız × 4 senaryo × 10 tekrar |
| `baglanti_duyarlilik.csv` | Bağlantı sınırı ve boşta kapatma seçenekleri × 2 hız × 4 senaryo × 10 tekrar |
| `sonuc_grafik.png`, `duyarlilik_grafik.png`, `harita.png` | Grafikler |
| `uygulama/index.html` | Etkileşimli simülatör (tek dosya, internetsiz çalışır) |
| `uygulama/dogrula.js` | Simülatörün modelini not defterinin sonuçlarıyla karşılaştıran betik |
