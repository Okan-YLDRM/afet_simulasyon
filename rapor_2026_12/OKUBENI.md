# AfetMesaj Simülasyon Paketi

Bu paket, "Deprem Sonrası İnternetsiz Akıllı Telefon Ağlarında Anlamsal Sıkıştırma ve Önceliklendirmenin Kritik Mesaj İletimine Etkisi" proje raporundaki saha istatistiklerini ve simülasyon sonuçlarını yeniden üretmek için gereken tüm dosyaları içerir.

## İçerik

| Dosya | Açıklama |
| --- | --- |
| `AfetMesaj_Rapor_Sonuclari.ipynb` | Google Colab defteri. Tek başına çalışır, diğer dosyalara ihtiyaç duymaz. |
| `simulasyon.py` | Simülasyon çekirdeği: hareket modeli, mesaj üretimi, taşı-ilet, 6 senaryo (A-D ana karşılaştırma, E-F yapılandırılmış metin) |
| `deneyler.py` | Rapordaki 420 çalıştırmayı yapar (E1: 5 hız, E2: 3 ortam; 6 senaryo × 10 tohum) |
| `analiz.py` | Tablo 5, Tablo 6, istatistiksel testler, Şekil 7 ve Şekil 8 |
| `veri/saha_baglanma_olcumleri.csv` | AFAD saha ölçümleri: her denemenin bağlanma süresi (ms) |
| `veri/saha_menzil_olcumleri.csv` | AFAD saha ölçümleri: menzil denemeleri (m) |
| `veri/sonuclar_saha_kalibre.csv` | 420 simülasyon çalıştırmasının sonuçları |
| `grafikler/` | analiz.py'nin ürettiği grafikler |

## Çalıştırma

**Google Colab (önerilen):** `AfetMesaj_Rapor_Sonuclari.ipynb` dosyası Colab'da açılır ve *Çalışma zamanı → Tümünü çalıştır* seçilir.

**Bilgisayarda:** Python 3.10 veya üzeri gerekir.

```
pip install numpy pandas scipy matplotlib
python deneyler.py   # 420 çalıştırma, yaklaşık 25-30 dakika (kayıtlı sonuçlar varsa atlanır)
python analiz.py     # tablolar, testler ve grafikler
```

## Saha ölçümlerinden alınan parametreler

| Parametre | Değer | Kaynak |
| --- | --- | --- |
| Açık alan menzili | 57,3 m | N1, 3 menzil denemesinin ortalaması |
| Açık alan bağlanma süresi | 2,0 sn | N1, kurulan 14 bağlantının medyanı |
| Ağır enkaz menzili | 12,7 m | N4 (80 cm moloz + beton) |
| Ağır enkaz bağlanma süresi | 4,4 sn | N4, kurulan 8 bağlantının medyanı |
| Hafif enkaz menzili / bağlanma süresi | 23,0 m / 2,6 sn | N3 (50 cm moloz) |

Aktarım hızı sahada ölçülemediği için 25, 50, 100, 200 ve 1.000 bayt/sn değerleri denenmiştir.
Aynı tohum aynı hareketleri ve aynı mesajları ürettiğinden sonuçlar her çalıştırmada aynıdır.

## Ek analizler

| Dosya | İçerik |
|---|---|
| `duyarlilik.py` | Yaya (75, 300) ve afetzede (20, 80) sayısına duyarlılık; 25 bayt/sn, A / C / D, 10 tohum (120 çalıştırma) → `veri/duyarlilik.csv` |
| `tavan.py` | En yüksek hızda bile ulaşmayan kritik mesajların nedeni: oluşturulduktan sonra afetzedenin menziline hiç telefon girmeyen mesajların payı → `veri/tavan_analizi.csv` |

