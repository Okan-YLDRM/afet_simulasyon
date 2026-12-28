"""Rapordaki 420 simülasyon çalıştırmasını yapar ve sonuçları veri/sonuclar_saha_kalibre.csv dosyasına yazar.

E1: afetzedeler ağır enkaz altında (N4), hız 25-1000 bayt/sn, 6 senaryo x 10 tohum
E2: hız 50 bayt/sn, afetzedeler açık alanda ve hafif enkaz altında (N3), 6 senaryo x 10 tohum
(A-D ana karşılaştırma; E-F yapılandırılmış metin ek analizi)
Yarıda kalırsa yeniden çalıştırın: bitmiş çalıştırmaları atlar. İki çekirdekte yaklaşık 25-30 dakika sürer.
"""
import sys, itertools, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, '.')
CIKTI = 'veri/sonuclar_saha_kalibre.csv'
from simulasyon import *

ORTAM = {"Açık alan": (57.3, 2.0), "Hafif enkaz": (23.0, 2.6), "Ağır enkaz": (12.7, 4.4)}
def is_(arg):
    deney, ortam, hiz, tohum, ad = arg
    bicim, onc = SENARYOLAR[ad]
    m, k = ORTAM[ortam]
    A = dict(AYARLAR, MENZIL=57.3, KURULUM=2.0, MENZIL_ENKAZ=m, KURULUM_ENKAZ=k, HIZ=hiz)
    r = simule_et(bicim, onc, tohum, A)
    return dict(deney=deney, ortam=ortam, HIZ=hiz, tohum=tohum, senaryo=ad, **r)

isler = [("E1", "Ağır enkaz", h, t, s) for h in [25, 50, 100, 200, 1000] for t in range(1, 11) for s in SENARYOLAR]
isler += [("E2", o, 50, t, s) for o in ["Açık alan", "Hafif enkaz"] for t in range(1, 11) for s in SENARYOLAR]
if __name__ == "__main__":
    import os
    satir = pd.read_csv(CIKTI).to_dict("records") if os.path.exists(CIKTI) else []
    bitti = {(r["deney"], r["ortam"], r["HIZ"], r["tohum"], r["senaryo"]) for r in satir}
    isler = [i for i in isler if i not in bitti]
    print("kalan", len(isler), flush=True)
    with Pool(2) as p:
        for i, r in enumerate(p.imap_unordered(is_, isler, chunksize=2), 1):
            satir.append(r)
            if i % 20 == 0:
                print(i, "/", len(isler), flush=True)
                pd.DataFrame(satir).to_csv(CIKTI, index=False)
    pd.DataFrame(satir).to_csv(CIKTI, index=False)
    print("BITTI", flush=True)
