"""AfetMesaj simülasyon çekirdeği.

Deprem sonrası 2 km x 2 km'lik bir mahallede internetsiz telefon ağını 1 saniyelik
adımlarla canlandırır. Dört senaryo karşılaştırılır:
  A: ham metin, geliş sırası     B: gzip, geliş sırası
  C: anlamsal paket, geliş sırası D: anlamsal paket, öncelik sırası (uygulamadaki yöntem)
  E: kısa yapılandırılmış metin (anlamsal paketle aynı bilgiler, metin olarak), geliş sırası
  F: kısa yapılandırılmış metin, öncelik sırası

Saha ölçümleri iki ayarla aktarılır:
  MENZIL / KURULUM              : açık alandaki telefonlar (AFAD N1: 57,3 m, 2,0 sn)
  MENZIL_ENKAZ / KURULUM_ENKAZ  : enkaz altındaki afetzedeler (AFAD N4: 12,7 m, 4,4 sn)
"""
import gzip
import time
import numpy as np
import pandas as pd
from scipy import stats

# Mesaj türleri (sayı büyüdükçe öncelik artar, uygulamadaki ile aynı)
GUVENDE, IHTIYAC, YARALI, ENKAZ = 1, 2, 3, 4
DURUM_ADI = {GUVENDE: "Güvende", IHTIYAC: "İhtiyaç", YARALI: "Yaralı", ENKAZ: "Enkaz altı"}
KRITIK = {ENKAZ, YARALI}

# Simülasyonun tüm ayarları tek yerde. Bir değeri değiştirmek için sadece burayı düzenle.
AYARLAR = dict(
    ALAN=2000,                 # metre: 2 km x 2 km'lik kare bir mahalle
    SURE=2 * 60 * 60,          # saniye: 2 saatlik afet sonrası dönem
    N_AFETZEDE=40,             # sabit duran, mesaj üreten kişi
    N_YAYA=150,                # dolaşan kişi (mesaj taşıyıcı)
    MENZIL=40,                 # metre: iki telefonun birbirini görebildiği uzaklık
    KURULUM=8,                 # saniye: telefonlar karşılaştıktan sonra bağlantının kurulma süresi
    HIZ=1000,                  # bayt/saniye: bir bağlantının toplam aktarım hızı (iki yöne bölünür)
    EK_BAYT=30,                # bayt: her paketin taşıma ek yükü (başlık vb.)
    MAKS_HOP=10,               # bir mesaj en fazla kaç telefondan geçebilir
    YAYA_HIZ=(0.5, 1.5),       # metre/saniye: yürüme hızı aralığı
    BEKLEME=(0, 120),          # saniye: bir hedefe varınca bekleme süresi aralığı
    TOPLANMA_OLASILIGI=0.3,    # yayanın bir sonraki hedefinin toplanma alanı olma olasılığı
    MENZIL_ENKAZ=None,         # metre: enkaz altındaki afetzedenin menzili (None = MENZIL)
    KURULUM_ENKAZ=None,        # saniye: enkaz altındaki afetzedenin bağlantı kurma süresi (None = KURULUM)
    AFETZEDE_ARALIK=15 * 60,   # saniye: bir afetzedenin ortalama mesaj gönderme aralığı
    YAYA_ARALIK=60 * 60,       # saniye: bir yayanın ortalama mesaj gönderme aralığı
)

# Kurtarma ekiplerinin beklediği toplanma alanları (metre cinsinden x, y)
TOPLANMA_ALANLARI = np.array([[400, 400], [1600, 400], [1000, 1000], [400, 1600], [1600, 1600]], dtype=float)

# Karşılaştıracağımız 4 senaryo: (mesaj biçimi, öncelikli mi?)
SENARYOLAR = {
    "A: Ham metin": ("ham", False),
    "B: gzip": ("gzip", False),
    "C: Anlamsal": ("anlamsal", False),
    "D: Anlamsal + öncelik": ("anlamsal", True),
    "E: Yapılandırılmış metin": ("yapisal", False),
    "F: Yapılandırılmış metin + öncelik": ("yapisal", True),
}
# E ve F, farkın ikili kodlamadan mı yoksa mesajın forma dönüştürülmesinden mi geldiğini ayırmak için eklenmiştir.
DURUM_KISA = {ENKAZ: "ENKAZ", YARALI: "YARALI", IHTIYAC: "IHTIYAC", GUVENDE: "GUVENDE"}


# ----- Gerçekçi mesajlar ve boyutları -----
SABLONLAR = {
    ENKAZ: [
        "Acil! {kim} enkaz altında kaldı, {kat}. katta, sesi geliyor. Konum: {konum}. Lütfen yardım edin, bu mesajı yayın.",
        "Yardım edin! Bina çöktü, {sayi} kişi enkaz altında. {kim} seslerimize cevap veriyor. Konum: {konum}. Ekip gönderin.",
    ],
    YARALI: [
        "{sayi} yaralımız var, {kim} ağır yaralı, kanaması durmuyor. Ambulans ve doktor lazım. Konum: {konum}.",
        "Acil sağlık ekibi lazım! {kim} bacağı kırık, yürüyemiyor. Yanımızda {sayi} kişi daha var. Konum: {konum}.",
    ],
    IHTIYAC: [
        "{sayi} kişiyiz, {ihtiyac} lazım. Aramızda çocuklar ve yaşlılar var. Konum: {konum}. Yardımcı olabilecek var mı?",
        "Acil {ihtiyac} ihtiyacımız var. Sokakta bekliyoruz, {sayi} kişiyiz, hava çok soğuk. Konum: {konum}.",
    ],
    GUVENDE: [
        "Ben ve ailem güvendeyiz, {sayi} kişiyiz, toplanma alanındayız. Konum: {konum}. Merak etmeyin, lütfen haber verin.",
        "Herkese duyurulur: {kim} ve ben iyiyiz, yaralı yok. {sayi} kişi birlikteyiz. Konum: {konum}.",
    ],
}
NOT_SABLONLARI = {
    ENKAZ: ["{kim} {kat}. katta, sesi geliyor", "{sayi} kişi enkazda, ses var"],
    YARALI: ["{kim} ağır yaralı, kanama var", "{kim} bacak kırık, yürüyemiyor"],
    IHTIYAC: ["{ihtiyac} lazım, çocuk ve yaşlı var", "{ihtiyac} lazım, sokaktayız"],
    GUVENDE: ["Ailece güvendeyiz", "{kim} ve ben iyiyiz"],
}
KIMLER = ["Annem", "Babam", "Kardeşim", "Komşumuz", "Dedem", "Ablam"]
IHTIYACLAR = ["su ve battaniye", "çadır", "bebek maması", "ilaç", "ekmek ve su"]


def mesaj_boyutlari(durum, rng):
    """Bir mesaj üretir; dört biçimdeki boyutunu (bayt) döndürür: ham, gzip, anlamsal, yapılandırılmış metin."""
    alanlar = dict(
        kim=rng.choice(KIMLER), kat=int(rng.integers(1, 8)), sayi=int(rng.integers(1, 9)),
        ihtiyac=rng.choice(IHTIYACLAR),
        konum=f"{37 + rng.random():.5f}, {36 + rng.random():.5f}",
    )
    metin = rng.choice(SABLONLAR[durum]).format(**alanlar)
    not_ = rng.choice(NOT_SABLONLARI[durum]).format(**alanlar)

    ham = len(metin.encode("utf-8"))
    sikistirilmis = len(gzip.compress(metin.encode("utf-8"), mtime=0))
    anlamsal = 20 + min(60, len(not_.encode("utf-8")))   # uygulamadaki PaketKodlayici ile aynı
    # Yapılandırılmış metin: paketteki bilgilerin aynısı, ayırıcılı düz metin olarak.
    # durum;kişi;enlem,boylam;zaman;mesaj kimliği;sıçrama;not  (yeni rastgele sayı çekilmez, diğer sonuçlar değişmez)
    enlem, boylam = alanlar["konum"].split(", ")
    yapisal_metin = f"{DURUM_KISA[durum]};{alanlar['sayi']};{enlem},{boylam};1675900800;1a2b3c4d;0;{not_}"
    yapisal = len(yapisal_metin.encode("utf-8"))
    return ham, sikistirilmis, anlamsal, yapisal



# ----- İnsanların hareketi -----
class Hareket:
    """Telefonların konumlarını tutar ve her saniye günceller.

    Sıra: önce afetzedeler (sabit), sonra yayalar (hareketli), en son kurtarma ekipleri (sabit).
    Yayalar "rastgele hedef" (random waypoint) modeline göre yürür:
    bir hedef seçer, oraya yürür, biraz bekler, yeni hedef seçer.
    """

    def __init__(self, A, rng):
        self.A, self.rng = A, rng
        na, ny = A["N_AFETZEDE"], A["N_YAYA"]
        self.yaya = slice(na, na + ny)
        afetzede = rng.uniform(0, A["ALAN"], (na, 2))
        yaya = rng.uniform(0, A["ALAN"], (ny, 2))
        self.konum = np.vstack([afetzede, yaya, TOPLANMA_ALANLARI])
        self.n = len(self.konum)
        self.kurtarma = set(range(na + ny, self.n))
        self.hedef = self._yeni_hedef(ny)
        self.hiz = rng.uniform(*A["YAYA_HIZ"], ny)
        self.bekle = np.zeros(ny)

    def _yeni_hedef(self, k):
        hedef = self.rng.uniform(0, self.A["ALAN"], (k, 2))
        toplanmaya = self.rng.random(k) < self.A["TOPLANMA_OLASILIGI"]
        secilen = self.rng.integers(0, len(TOPLANMA_ALANLARI), k)
        sapma = self.rng.normal(0, 15, (k, 2))   # toplanma alanının tam ortasına değil, çevresine
        hedef[toplanmaya] = TOPLANMA_ALANLARI[secilen[toplanmaya]] + sapma[toplanmaya]
        return hedef

    def adim(self):
        """1 saniyelik hareket."""
        p = self.konum[self.yaya]
        bekleyen = self.bekle > 0
        self.bekle[bekleyen] -= 1
        yuruyen = ~bekleyen
        fark = self.hedef - p
        mesafe = np.linalg.norm(fark, axis=1)
        vardi = yuruyen & (mesafe <= self.hiz)
        gidiyor = yuruyen & ~vardi
        p[gidiyor] += fark[gidiyor] / mesafe[gidiyor, None] * self.hiz[gidiyor, None]
        if vardi.any():
            k = int(vardi.sum())
            p[vardi] = self.hedef[vardi]
            self.hedef[vardi] = self._yeni_hedef(k)
            self.bekle[vardi] = self.rng.uniform(*self.A["BEKLEME"], k)

    def yakin_ciftler(self):
        """Birbirinin menzilinde olan telefon çiftlerini (i < j) döndürür."""
        X = self.konum
        d2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=-1)
        if not hasattr(self, "_esik"):
            r = np.full(self.n, float(self.A["MENZIL"]))
            r[: self.A["N_AFETZEDE"]] = self.A.get("MENZIL_ENKAZ") or self.A["MENZIL"]
            self._esik = np.minimum(r[:, None], r[None, :]) ** 2
        i, j = np.nonzero(np.triu(d2 <= self._esik, k=1))
        return set(zip(i.tolist(), j.tolist()))



# ----- Simülasyonun kalbi -----
def mesajlari_olustur(A, rng):
    """Kim, ne zaman, hangi türde mesaj gönderecek? Hepsini baştan belirler."""
    mesajlar = []   # her eleman: (zaman, kaynak, durum, ham, gzip, anlamsal, yapisal)
    na, ny = A["N_AFETZEDE"], A["N_YAYA"]
    kisiler = [(i, A["AFETZEDE_ARALIK"], [ENKAZ, YARALI, IHTIYAC, GUVENDE], [0.3, 0.3, 0.25, 0.15])
               for i in range(na)]
    kisiler += [(i, A["YAYA_ARALIK"], [IHTIYAC, GUVENDE], [0.4, 0.6])
                for i in range(na, na + ny)]
    for kaynak, aralik, turler, olasilik in kisiler:
        t = rng.exponential(aralik)
        while t < A["SURE"]:
            durum = int(rng.choice(turler, p=olasilik))
            mesajlar.append((int(t), kaynak, durum, *mesaj_boyutlari(durum, rng)))
            t += rng.exponential(aralik)
    mesajlar.sort()
    return mesajlar


def simule_et(bicim, oncelikli, tohum, A=AYARLAR):
    """Tek bir simülasyon çalıştırır ve sonuçları sözlük olarak döndürür.

    bicim: "ham", "gzip", "anlamsal" veya "yapisal"   |   oncelikli: True ise acil mesajlar önce gider
    tohum: rastgelelik tohumu. Aynı tohum = aynı hareketler ve aynı mesajlar.
    """
    H = Hareket(A, np.random.default_rng(tohum))                  # hareket için ayrı zar
    mesajlar = mesajlari_olustur(A, np.random.default_rng(tohum + 1_000_000))  # mesajlar için ayrı zar
    sutun = {"ham": 3, "gzip": 4, "anlamsal": 5, "yapisal": 6}[bicim]
    boyut = [m[sutun] + A["EK_BAYT"] for m in mesajlar]
    durum = [m[2] for m in mesajlar]
    olusma = [m[0] for m in mesajlar]

    depo = [dict() for _ in range(H.n)]   # depo[telefon][mesaj_no] = (alındığı an, sıçrama)
    surum = [0] * H.n                     # depo her değiştiğinde artar (hız için)
    ulasma = {}                           # mesaj_no -> kurtarma ekibine ulaştığı an
    baglantilar = {}                      # (i, j) -> bağlantı bilgisi
    yon_butcesi = A["HIZ"] / 2
    k = 0

    def sira_anahtari(gon):
        if oncelikli:
            return lambda m: (-durum[m], depo[gon][m][0])   # önce en acil, sonra en eski
        return lambda m: depo[gon][m][0]                    # sadece geliş sırası

    for t in range(A["SURE"]):
        # 1) Bu saniyede oluşturulan mesajları sahiplerinin deposuna koy
        while k < len(mesajlar) and mesajlar[k][0] <= t:
            depo[mesajlar[k][1]][k] = (t, 0)
            surum[mesajlar[k][1]] += 1
            k += 1

        # 2) Herkes hareket etsin, kimin kimin yanında olduğuna bak
        H.adim()
        yakin = H.yakin_ciftler()
        for c in list(baglantilar):
            if c not in yakin:
                del baglantilar[c]                  # uzaklaştılar: bağlantı koptu, yarım paket kayboldu
        for c in yakin:
            if c not in baglantilar:
                baglantilar[c] = {"bas": t, "suren": {}, "bos": {}}

        # 3) Kurulumu bitmiş her bağlantıda iki yönde veri aktar
        for (a, b), bag in baglantilar.items():
            kur = (A.get("KURULUM_ENKAZ") or A["KURULUM"]) if a < A["N_AFETZEDE"] else A["KURULUM"]
            if t - bag["bas"] < kur:
                continue
            for gon, al in ((a, b), (b, a)):
                if gon in H.kurtarma:
                    continue                        # kurtarma ekibi mesaj toplar, dağıtmaz
                if bag["bos"].get(gon) == (surum[gon], surum[al]):
                    continue                        # son kontrolden beri değişen bir şey yok
                butce = yon_butcesi
                suren = bag["suren"].get(gon)       # yarım kalmış paket: [mesaj_no, kalan_bayt]
                if suren and suren[0] in depo[al]:
                    suren = None
                adaylar = None
                while butce > 0:
                    if suren is None:
                        if adaylar is None:
                            adaylar = sorted((m for m in depo[gon].keys() - depo[al].keys()
                                              if depo[gon][m][1] < A["MAKS_HOP"]),
                                             key=sira_anahtari(gon), reverse=True)
                        while adaylar and adaylar[-1] in depo[al]:
                            adaylar.pop()
                        if not adaylar:
                            bag["bos"][gon] = (surum[gon], surum[al])
                            break
                        m = adaylar.pop()
                        suren = [m, boyut[m]]
                    harcanan = min(butce, suren[1])
                    suren[1] -= harcanan
                    butce -= harcanan
                    if suren[1] <= 0:               # paket tamamen geçti
                        m = suren[0]
                        depo[al][m] = (t, depo[gon][m][1] + 1)
                        surum[al] += 1
                        if al in H.kurtarma and m not in ulasma:
                            ulasma[m] = t
                        suren = None
                bag["suren"][gon] = suren

    # 4) Sonuçları hesapla
    kritik = [m for m in range(len(mesajlar)) if durum[m] in KRITIK]
    kritik_ulasan = [m for m in kritik if m in ulasma]
    gecikme = [(ulasma[m] - olusma[m]) / 60 for m in kritik_ulasan]
    return dict(
        mesaj_sayisi=len(mesajlar),
        kritik_sayisi=len(kritik),
        kritik_ulasma=100 * len(kritik_ulasan) / max(1, len(kritik)),
        tum_ulasma=100 * len(ulasma) / max(1, len(mesajlar)),
        kritik_gecikme_dk=float(np.median(gecikme)) if gecikme else np.nan,
        ort_paket_bayt=float(np.mean(boyut)),
    )



