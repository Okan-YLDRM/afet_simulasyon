"""Rapordaki saha ve simülasyon bulgularını yeniden üretir.

Girdi : veri/saha_baglanma_olcumleri.csv, veri/saha_menzil_olcumleri.csv,
        veri/sonuclar_saha_kalibre.csv (deneyler.py üretir)
Çıktı : ekrana tablolar ve test sonuçları, grafikler/ klasörüne Şekil 7 ve Şekil 8
"""
import os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("grafikler", exist_ok=True)
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", None)


def baslik(metin):
    print("\n" + "=" * 70 + "\n" + metin + "\n" + "=" * 70)


# ---------------------------------------------------------------- Saha ölçümleri
saha = pd.read_csv("veri/saha_baglanma_olcumleri.csv")
saha["sn"] = saha.baglanma_ms / 1000
kurulan = saha[saha.baglandi == 1]

baslik("Tablo 5 - Saha ölçümlerinin noktalara göre özeti")
menzil = pd.read_csv("veri/saha_menzil_olcumleri.csv").set_index("nokta")
ozet = saha[saha.nokta.str.startswith("N")].groupby("nokta").agg(
    kurulan=("baglandi", "sum"), denenen=("baglandi", "size"))
ozet["ort_baglanma_sn"] = kurulan.groupby("nokta").sn.mean().round(2)
ozet["ort_menzil_m"] = menzil.mean(axis=1).round(1)
print(ozet)

baslik("Ortamlar arası fark (Kruskal-Wallis, N1-N5, her mesafe ayrı)")
for m in (1, 5, 10):
    alt = kurulan[(kurulan.mesafe_m == m) & kurulan.nokta.isin(["N1", "N2", "N3", "N4", "N5"])]
    gruplar = [g.sn.values for _, g in alt.groupby("nokta")]
    h, p = stats.kruskal(*gruplar)
    print(f"{m:>3} m: H = {h:.2f}, p = {p:.3f}   ortalamalar:",
          alt.groupby("nokta").sn.mean().round(2).to_dict())

baslik("Mesafe ile bağlanma süresi ilişkisi (Spearman)")
for n, g in kurulan[kurulan.nokta.str.startswith("N")].groupby("nokta"):
    r, p = stats.spearmanr(g.mesafe_m, g.sn)
    print(f"{n:>4}: rho = {r:.2f}, p = {p:.4f}")

a = kurulan[kurulan.nokta == "N6"].sn
b = kurulan[kurulan.nokta == "N6*"].sn
u = stats.mannwhitneyu(a, b)
print(f"\nN6 (2 telefon) {a.mean():.2f} sn  -  N6* (3+ telefon) {b.mean():.2f} sn  -  Mann-Whitney p = {u.pvalue:.3f}")

# Şekil 7
plt.figure(figsize=(8, 4))
noktalar = ["N1", "N2", "N3", "N4", "N5"]
for i, m in enumerate((1, 5, 10)):
    ort = [kurulan[(kurulan.nokta == n) & (kurulan.mesafe_m == m)].sn.mean() for n in noktalar]
    plt.bar(np.arange(5) + (i - 1) * 0.27, ort, 0.27, label=f"{m} m", color="tab:blue", alpha=0.35 + 0.3 * i)
plt.xticks(range(5), ["N1\nAçık alan", "N2\n20 cm tuğla", "N3\n50 cm moloz", "N4\n80 cm moloz+beton", "N5\n30 cm metal"])
plt.ylabel("Ortalama bağlanma süresi (sn)")
plt.title("Şekil 7. Noktalara ve mesafeye göre bağlanma süresi")
plt.legend(frameon=False)
plt.tight_layout()
plt.savefig("grafikler/sekil7_baglanma_suresi.png", dpi=200)

# ---------------------------------------------------------------- Simülasyon
sim_tum = pd.read_csv("veri/sonuclar_saha_kalibre.csv")
DORT = ["A: Ham metin", "B: gzip", "C: Anlamsal", "D: Anlamsal + öncelik"]
# Ana karşılaştırma dört senaryo üzerinden yapılır; E ve F (yapılandırılmış metin) en sonda ayrıca incelenir.
sim = sim_tum[sim_tum.senaryo.isin(DORT)].copy()
sim["kritik_disi"] = ((sim.tum_ulasma * sim.mesaj_sayisi - sim.kritik_ulasma * sim.kritik_sayisi)
                      / (sim.mesaj_sayisi - sim.kritik_sayisi))
print(f"\nToplam çalıştırma sayısı: {len(sim_tum)} (ana karşılaştırma A-D: {len(sim)})")

baslik("Ortalama paket boyutu (bayt, 30 baytlık taşıma ek yükü hariç)")
print((sim.groupby("senaryo").ort_paket_bayt.mean() - 30).round(1))

baslik("Kritik mesaj ulaşma oranı (%) - afetzedeler ağır enkaz altında")
e1 = sim[sim.deney == "E1"]
print(e1.pivot_table(index="HIZ", columns="senaryo", values="kritik_ulasma").round(1))

baslik("Kritik mesajların medyan gecikmesi (dk, 10 tekrarın ortalaması)")
print(e1.pivot_table(index="HIZ", columns="senaryo", values="kritik_gecikme_dk").round(1))

baslik("Kritik olmayan mesajların ulaşma oranı (%) - önceliğin bedeli")
print(e1.pivot_table(index="HIZ", columns="senaryo", values="kritik_disi").round(1))

baslik("İstatistiksel testler (eşleştirilmiş tohumlar)")
for h, g in e1.groupby("HIZ"):
    p = g.pivot(index="tohum", columns="senaryo", values="kritik_ulasma")
    kw = stats.kruskal(*[p[c] for c in p])
    A, C, D = p["A: Ham metin"], p["C: Anlamsal"], p["D: Anlamsal + öncelik"]
    da = stats.wilcoxon(D, A).pvalue
    dc = stats.wilcoxon(D, C).pvalue if (D != C).any() else float("nan")
    print(f"{h:>5} bayt/sn: Kruskal-Wallis p = {kw.pvalue:.4f} | Wilcoxon D-A p = {da:.4f} | D-C p = {dc:.4f}")

baslik("Tablo 6 - 50 bayt/sn'de afetzedenin ortamına göre kritik ulaşma (%)")
e2 = pd.concat([sim[sim.deney == "E2"], e1[e1.HIZ == 50]])
print(e2.pivot_table(index="ortam", columns="senaryo", values="kritik_ulasma").round(1))

# Şekil 8
tablo = e1.pivot_table(index="HIZ", columns="senaryo", values="kritik_ulasma")
plt.figure(figsize=(8, 4))
stiller = {"A: Ham metin": ("grey", "-"), "B: gzip": ("grey", "--"),
           "C: Anlamsal": ("darkgrey", "-"), "D: Anlamsal + öncelik": ("tab:blue", "-")}
x = np.arange(len(tablo.index))
for s, (renk, cizgi) in stiller.items():
    plt.plot(x, tablo[s], cizgi, marker="o", color=renk, lw=2.5 if s.startswith("D") else 1.5, label=s)
plt.axvspan(-0.2, 2.2, color="0.92", zorder=0)
plt.xticks(x, [f"{h:,}".replace(",", ".") for h in tablo.index])
plt.xlabel("Bağlantı hızı (bayt/sn)")
plt.ylabel("Kritik mesaj ulaşma oranı (%)")
plt.title("Şekil 8. Bağlantı hızına göre kritik mesaj ulaşma oranı")
plt.legend(frameon=False)
plt.ylim(0, 70)
plt.tight_layout()
plt.savefig("grafikler/sekil8_kritik_ulasma.png", dpi=200)

# ---------------------------------------------------------------- Ek analiz: yapılandırılmış metin
baslik("Tablo 7 - Farkın kaynağı: ikili kodlama mı, forma dönüştürme mi? (ağır enkaz)")
EF = ["E: Yapılandırılmış metin", "F: Yapılandırılmış metin + öncelik"]
if sim_tum.senaryo.isin(EF).any():
    tum = sim_tum.copy()
    tum["kritik_disi"] = ((tum.tum_ulasma * tum.mesaj_sayisi - tum.kritik_ulasma * tum.kritik_sayisi)
                          / (tum.mesaj_sayisi - tum.kritik_sayisi))
    print("Ortalama paket boyutu (bayt, ek yük hariç):")
    print((tum.groupby("senaryo").ort_paket_bayt.mean() - 30).round(1))
    t1 = tum[tum.deney == "E1"]
    sec = ["A: Ham metin", "E: Yapılandırılmış metin", "C: Anlamsal", "F: Yapılandırılmış metin + öncelik", "D: Anlamsal + öncelik"]
    print(t1.pivot_table(index="HIZ", columns="senaryo", values="kritik_ulasma")[sec].round(1))
    print("\nEşleştirilmiş Wilcoxon testleri (10 tohum):")
    for h, g in t1.groupby("HIZ"):
        p = g.pivot(index="tohum", columns="senaryo", values="kritik_ulasma")
        def w(x, y):
            return stats.wilcoxon(p[x], p[y]).pvalue if (p[x] != p[y]).any() else float("nan")
        print(f"{h:>5} bayt/sn: E-A p = {w(EF[0], 'A: Ham metin'):.4f} | C-E p = {w('C: Anlamsal', EF[0]):.4f}"
              f" | D-F p = {w('D: Anlamsal + öncelik', EF[1]):.4f} | F-E p = {w(EF[1], EF[0]):.4f}")
    print("\n50 bayt/sn, ortama göre:")
    t2 = pd.concat([tum[tum.deney == "E2"], t1[t1.HIZ == 50]])
    print(t2.pivot_table(index="ortam", columns="senaryo", values="kritik_ulasma")[sec].round(1))

print("\nGrafikler grafikler/ klasörüne kaydedildi.")
