"""Duyarlılık analizi: yaya ve afetzede sayısı değiştiğinde sonuç değişiyor mu?

Afetzedeler ağır enkaz altında (N4), hız 25 bayt/sn, A / C / D senaryoları, 10 tohum.
Varsayılan ayar (40 afetzede, 150 yaya) rapordaki E1 sonuçlarından alınır.
Çıktı: veri/duyarlilik.csv
"""
import sys, os, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, '.')
from simulasyon import *

CIKTI = 'veri/duyarlilik.csv'
AYARLAR_LISTESI = {"75 yaya": dict(N_YAYA=75), "300 yaya": dict(N_YAYA=300),
                   "20 afetzede": dict(N_AFETZEDE=20), "80 afetzede": dict(N_AFETZEDE=80)}
SEC = ["A: Ham metin", "C: Anlamsal", "D: Anlamsal + öncelik"]

def is_(arg):
    ad, tohum, sen = arg
    bicim, onc = SENARYOLAR[sen]
    A = dict(AYARLAR, MENZIL=57.3, KURULUM=2.0, MENZIL_ENKAZ=12.7, KURULUM_ENKAZ=4.4, HIZ=25, **AYARLAR_LISTESI[ad])
    return dict(ayar=ad, tohum=tohum, senaryo=sen, **simule_et(bicim, onc, tohum, A))

if __name__ == "__main__":
    isler = [(a, t, s) for a in AYARLAR_LISTESI for t in range(1, 11) for s in SEC]
    satir = pd.read_csv(CIKTI).to_dict("records") if os.path.exists(CIKTI) else []
    bitti = {(r["ayar"], r["tohum"], r["senaryo"]) for r in satir}
    isler = [i for i in isler if i not in bitti]
    print("kalan", len(isler), flush=True)
    with Pool(2) as p:
        for i, r in enumerate(p.imap_unordered(is_, isler), 1):
            satir.append(r)
            if i % 10 == 0:
                print(i, "/", len(isler), flush=True); pd.DataFrame(satir).to_csv(CIKTI, index=False)
    pd.DataFrame(satir).to_csv(CIKTI, index=False); print("BITTI", flush=True)
