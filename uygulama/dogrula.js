// JavaScript simülasyon çekirdeğini Python not defterinin sonuçlarıyla karşılaştırır.
// Kullanım (afet_simulasyon klasöründen):  node uygulama/dogrula.js
// index.html içindeki <script id="fflate"> ve <script id="cekirdek"> bloklarını aynen çalıştırır,
// yani tarayıcıdaki kodun kendisi test edilir.
const fs = require("fs"), path = require("path"), vm = require("vm");

const html = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
const blok = id => {
  const m = html.match(new RegExp(`<script id="${id}">([\\s\\S]*?)</script>`));
  if (!m) throw new Error(`<script id="${id}"> bulunamadı`);
  return m[1];
};
const ctx = vm.createContext({ TextEncoder, console });
ctx.self = ctx;
vm.runInContext(blok("fflate"), ctx);
vm.runInContext(blok("cekirdek"), ctx);
const { Sim, Zar, mesajlariOlustur } = vm.runInContext("({ Sim, Zar, mesajlariOlustur })", ctx);

// Python AYARLAR'ın karşılığı
const VARSAYILAN = {
  alan: 2000, sureDk: 120, ekSureDk: 30, nAfetzede: 40, nYaya: 150, menzil: 40, kurulum: 8, hiz: 1000,
  paylasimliBant: true, maksBaglanti: 4, bostaKapat: true, ekBayt: 30, maksHop: 10,
  yayaHizMin: 0.5, yayaHizMax: 1.5, beklemeMaks: 120, toplanmaOlasilik: 0.3,
  afetzedeAralikDk: 15, yayaAralikDk: 60, zamanSiniriDk: 30,
};
const ESKI = { ...VARSAYILAN, ekSureDk: 0, maksBaglanti: 0, paylasimliBant: false };

function calistir(P, tekrar) {
  const top = {}, bas = Date.now();
  for (const k of "ABCD") top[k] = { kritik_ulasma: 0, kritik_zamaninda: 0, ort_paket_bayt: 0 };
  for (let tohum = 1; tohum <= tekrar; tohum++) {
    const M = mesajlariOlustur(P, new Zar(tohum + 1000000));   // dört senaryo aynı mesajları paylaşır
    for (const k of "ABCD") {
      const s = new Sim(P, k, tohum, M).calistir();
      for (const c in top[k]) top[k][c] += s[c] / tekrar;
    }
  }
  return { top, sn: (Date.now() - bas) / 1000 };
}

// Python sonuçları: sonuclar.csv (30 tekrar) ve duyarlilik.csv (10 tekrar), not defterinin çıktısından
const PYTHON = [
  ["Varsayılan (1000 B/sn), 30 tekrar", VARSAYILAN, 30,
    { A: [92.1, 74.6, 148.3], B: [92.1, 74.6, 160.3], C: [92.1, 74.7, 78.0], D: [92.1, 74.7, 78.0] }],
  ["Eski model, 30 tekrar", ESKI, 30,
    { A: [78.2, 66.7], B: [78.2, 66.7], C: [78.2, 66.9], D: [78.2, 66.9] }],
  ["HIZ = 25 B/sn, 10 tekrar", { ...VARSAYILAN, hiz: 25 }, 10,
    { A: [52.9, 18.7], B: [49.5, 17.3], C: [75.0, 35.7], D: [92.1, 68.6] }],
  ["HIZ = 50 B/sn, 10 tekrar", { ...VARSAYILAN, hiz: 50 }, 10,
    { A: [76.1, 38.0], B: [74.3, 35.2], C: [91.0, 65.8], D: [94.1, 75.4] }],
  ["HIZ = 100 B/sn, 10 tekrar", { ...VARSAYILAN, hiz: 100 }, 10,
    { A: [91.5, 67.4], B: [90.4, 65.1], C: [94.3, 75.0], D: [94.4, 76.5] }],
];

const f = v => v.toFixed(1).padStart(6);
for (const [ad, P, tekrar, py] of PYTHON) {
  const { top, sn } = calistir(P, tekrar);
  console.log(`\n=== ${ad}  (${sn.toFixed(1)} sn) ===`);
  console.log("senaryo   ulaşma JS / Py     30dk JS / Py     paket JS / Py");
  for (const k of "ABCD") {
    const j = top[k], p = py[k];
    console.log(`   ${k}     ${f(j.kritik_ulasma)} /${f(p[0])}   ${f(j.kritik_zamaninda)} /${f(p[1])}` +
      (p[2] ? `   ${f(j.ort_paket_bayt)} /${f(p[2])}` : ""));
  }
}
