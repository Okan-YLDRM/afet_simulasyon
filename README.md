# AfetMesaj Simülasyonu

> **TÜBİTAK 2204-A proje raporunda kullanılan sürüm: [`rapor_2026_12/`](rapor_2026_12/)**
>
> Rapordaki simülasyon bulguları (Tablo 6, Şekil 8) ve saha ölçümü istatistikleri (Tablo 5, Şekil 7) bu klasördeki
> kod ve verilerle üretilmiştir. Klasördeki model, AFAD Bursa Afet Eğitim Merkezi'nde 7 Aralık 2026'da yapılan saha
> ölçümleriyle (açık alan menzili 57,3 m, ağır enkaz altında 12,7 m) beslenir. Sonuçları yeniden üretmek için
> [`rapor_2026_12/AfetMesaj_Rapor_Sonuclari.ipynb`](rapor_2026_12/AfetMesaj_Rapor_Sonuclari.ipynb) defterini Google Colab'da açıp
> "Tümünü çalıştır" demek yeterlidir
> ([Colab'da aç](https://colab.research.google.com/github/Okan-YLDRM/afet_simulasyon/blob/main/rapor_2026_12/AfetMesaj_Rapor_Sonuclari.ipynb)). Ayrıntılar: [`rapor_2026_12/OKUBENI.md`](rapor_2026_12/OKUBENI.md).
>
> **Web simülatörünü tarayıcıda aç:** https://okan-yldrm.github.io/afet_simulasyon/uygulama/
>
> `uygulama/` klasöründeki web simülatörü rapordaki modelin (`rapor_2026_12/simulasyon.py`) tarayıcıdaki karşılığıdır.
> AFAD saha ölçümleri (açık alan 57,3 m / 2,0 sn, ağır enkaz 12,7 m / 4,4 sn) varsayılan ayardır ve açılışta
> 25 bayt/sn seçilidir. Üstteki düğmelerle hız değiştirildiğinde, yavaş bağlantıda anlamsal paket ve önceliğin
> fark yarattığı, 100 bayt/sn'nin üzerinde yöntemlerin eşitlendiği görülür. "Hız taraması" sekmesi raporun Şekil 8'ini
> gösterir ve aynı deneyi tarayıcıda yeniden çalıştırır.
> "Ek senaryoları da göster" kutusu işaretlenince E (yapılandırılmış kısa metin) ve F (yapılandırılmış metin + öncelik)
> senaryoları da eklenir; "Farkın kaynağı" kartı raporun Tablo 7'sini, yani kazancın ne kadarının mesajı forma
> dönüştürmekten, ne kadarının ikili kodlamadan ve öncelikten geldiğini gösterir.
>
> Kök klasördeki notebook ve `gelistirilmis_model/` klasöründeki simülatör, modelin rapordan bağımsız, daha sonra
> denenmiş bir sürümüdür (telefon başına paylaşılan hız, bağlantı sınırı, 30 tohum). Bu sürümün sonuçları rapordaki sayılardan farklıdır.
>
> Android uygulamasının kaynak kodu: [Okan-YLDRM/AfetMesaj](https://github.com/Okan-YLDRM/AfetMesaj)


Afet sonrasında internet ve baz istasyonu çalışmazken, telefonların mesajları birbirine
(Bluetooth / Wi-Fi Direct ile) elden ele aktararak kurtarma ekiplerine ulaştırmasını simüle eder.
Amaç, **mesaj biçiminin** (ham metin, gzip, anlamsal kodlama) ve **acil mesajlara öncelik vermenin**
kritik mesajların ulaşmasına etkisini ölçmektir.

## Model

| | |
|---|---|
| Alan / süre | 2 km × 2 km mahalle, 2 saat mesaj üretimi + 30 dk ek süre |
| Kişiler | 40 afetzede (yerinden kıpırdamaz), 150 yaya (rastgele hedef modeliyle yürür), 5 toplanma alanında kurtarma ekibi |
| Afetzede durumu | Her afetzedenin durumu baştan belirlenir ve değişmez: %30 enkaz altı, %30 yaralı, %25 ihtiyaç, %15 güvende. Bütün mesajları bu türdedir |
| Bağlantı | 40 m menzil, 8 sn kurulum; uzaklaşınca kopar ve yarım kalan paket kaybolur |
| Enkaz altında menzil | Enkaz altındaki telefonun menzili 5–10 m arasında rastgeledir (projede ölçüldü). İki telefon, kısa menzilli olanın menzili kadar yaklaşınca bağlanır |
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
davranışını (çift başına tam hız, sınırsız bağlantı, ek süre yok, her mesajın türü ayrı rastgele, enkaz altında
menzil kısalmaz) birebir yeniden üretir.

## Ölçütler

- `kritik_ulasma`: Kurtarma ekibine ulaşan kritik mesajların oranı (%)
- `kritik_zamaninda`: Kritik mesajların 30 dakika içinde ulaşma oranı (%). Gecikmeyi, yalnızca ulaşan mesajlara bakmanın getirdiği yanlılık olmadan ölçer.
- `kritik_gecikme_dk`: Ulaşan kritik mesajların medyan gecikmesi (dakika)

## Öne çıkan sonuçlar

- Enkaz altındaki telefonun menzili 5–10 m'ye düşünce kritik mesajların ulaşma oranı yaklaşık %92'den %75'e iniyor.
  Enkaz altındaki birinin mesajını alabilmek için yanından çok yakın geçmek gerekiyor; bu en büyük darboğaz.
- Varsayılan hızda (1000 B/sn) anlamsal kodlama ham metne göre küçük ama istatistiksel olarak anlamlı bir kazanç sağlıyor
  (kritik ulaşmada +1,0 puan, Wilcoxon p < 0,001). Sebebi: Enkaz yanından yürüyerek geçen biriyle temas yalnızca birkaç saniye
  sürüyor ve bu sürede küçük paket geçebiliyor, büyük paket geçemiyor. Öncelik bu hızda ek kazanç sağlamıyor.
- Hız düştükçe senaryolar belirgin şekilde ayrışıyor. 25 B/sn'de kritik mesajların 30 dk içinde ulaşma oranı
  ham metinde %10, anlamsal kodlamada %19, anlamsal kodlama + öncelikte %32.
- Bağlantı sınırı (1, 2, 4, 8, sınırsız) sonuçları neredeyse değiştirmiyor. Tek istisna: Telefon aynı anda
  yalnızca 1 bağlantı tutabiliyor ve bu bağlantıyı aktarım bitince kapatmıyorsa kritik mesajların ulaşma oranı
  yaklaşık %80'den %70'e düşüyor. Uygulama bu davranışa sahipse, aktarım bitince bağlantıyı kapatmak faydalı olur.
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

> Bu bölüm kök klasördeki geliştirilmiş modelin simülatörünü (`gelistirilmis_model/index.html`) anlatır. Rapordaki modelin simülatörü `uygulama/index.html`'dir (yukarıya bakın).

`gelistirilmis_model/index.html` dosyasını çift tıklayıp tarayıcıda açmak yeterli. Kurulum ya da internet bağlantısı gerekmez.

- **Canlı harita:** Dört senaryo yan yana izlenir. Hepsi aynı afet gününü yaşar; aynı kişiler aynı yollarda yürür, aynı anda aynı mesajları yazar.
  - Bir afetzedeye tıklanınca kritik mesajlarının dört senaryoda izlediği yol çizilir.
  - Senaryoya göre farklı sonuçlanan afetzedeler mavi halkayla işaretlenir.
  - Haritaların altındaki grafik, kurtarma ekibine ulaşan kritik mesaj sayısını zamana göre gösterir.
- **Toplu deney ve hız taraması:** Not defterindeki Hücre 5, 6 ve 8'in tarayıcıdaki karşılığıdır.
- **Model:** Simülatör not defteriyle aynı modeli kullanır. `node gelistirilmis_model/dogrula.js` komutu, tarayıcıdaki simülasyon kodunu aynen çalıştırıp sonuçlarını not defterinin sonuçlarıyla karşılaştırır.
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
| `uygulama/index.html` | Rapordaki modelin web simülatörü (tek dosya, internetsiz çalışır; GitHub Pages bu dosyayı açar) |
| `gelistirilmis_model/index.html` | Geliştirilmiş modelin simülatörü |
| `gelistirilmis_model/dogrula.js` | Geliştirilmiş simülatörü not defterinin sonuçlarıyla karşılaştıran betik |
