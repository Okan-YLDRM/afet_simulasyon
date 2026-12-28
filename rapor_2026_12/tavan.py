"""Neden en yüksek hızda bile kritik mesajların yaklaşık üçte biri ulaşmıyor?

Mesaj biçiminden bağımsız olarak, yalnızca hareket modeli incelenir: her kritik mesaj için,
mesaj oluşturulduktan sonra afetzedenin menziline (ağır enkaz, 12,7 m) en az bir telefon girdi mi?
Hiç telefon girmediyse o mesaj hangi yöntem kullanılırsa kullanılsın ekibe ulaşamaz.
simule_et ile aynı tohumlar kullanılır (hareket: tohum, mesajlar: tohum + 1.000.000).
"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '.')
from simulasyon import *

A = dict(AYARLAR, MENZIL=57.3, KURULUM=2.0, MENZIL_ENKAZ=12.7, KURULUM_ENKAZ=4.4, HIZ=1000)
na = A["N_AFETZEDE"]
satirlar = []
for tohum in range(1, 11):
    H = Hareket(A, np.random.default_rng(tohum))
    mesajlar = mesajlari_olustur(A, np.random.default_rng(tohum + 1_000_000))
    temas = [[] for _ in range(na)]          # her afetzedenin, kurulum süresi kadar süren temas anları
    sure = np.zeros((na, H.n), dtype=int)
    for t in range(A["SURE"]):
        H.adim()
        yakin = H.yakin_ciftler()
        simdi = np.zeros_like(sure, dtype=bool)
        for (a, b) in yakin:
            if a < na: simdi[a, b] = True
        sure = np.where(simdi, sure + 1, 0)
        for a in np.where((sure >= A["KURULUM_ENKAZ"] + 1).any(axis=1))[0]:
            temas[a].append(t)
    kritik = [m for m in mesajlar if m[1] < na and m[2] in KRITIK]
    alinamaz = sum(1 for m in kritik if not any(tt >= m[0] for tt in temas[m[1]]))
    hic = sum(1 for a in range(na) if not temas[a])
    satirlar.append(dict(tohum=tohum, kritik=len(kritik), alinamaz=alinamaz, hic_temas_afetzede=hic))
d = pd.DataFrame(satirlar)
d["alinamaz_yuzde"] = 100 * d.alinamaz / d.kritik
print(d.to_string(index=False))
print(f"\nOrtalama: kritik mesajların %{d.alinamaz_yuzde.mean():.1f}'inin oluşturulmasından sonra afetzedenin "
      f"yanından hiç telefon geçmemiştir; afetzedelerin ortalama {d.hic_temas_afetzede.mean():.1f}/{na}'i 2 saat boyunca hiç temas kurmamıştır.")
d.to_csv("veri/tavan_analizi.csv", index=False)
