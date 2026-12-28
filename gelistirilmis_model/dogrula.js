// JavaScript simülasyon çekirdeğini Python not defterinin sonuçlarıyla karşılaştırır.
// Kullanım (afet_simulasyon klasöründen):  node uygulama/dogrula.js
// index.html içindeki <script id="fflate"> ve <script id="cekirdek"> bloklarını aynen çalıştırır,
// yani tarayıcıdaki kodun kendisi test edilir. Python sonuçları not defterinin yazdığı CSV'lerden okunur:
// sonuclar.csv (varsayılan, 30 tekrar), sonuclar_eski.csv (eski model, 30 tekrar), duyarlilik.csv (hız, 10 tekrar).
//
// Not: Rastgele sayı üreteçleri farklı olduğu için aynı tohum iki dilde farklı bir afet gününe karşılık gelir.
// Bu yüzden tek tek tohumlar değil, ortalamalar karşılaştırılır. 10 tekrarlık satırlarda birkaç puanlık fark normaldir.
const fs = require("fs"), path = require("path"), vm = require("vm");
const kok = path.join(__dirname, "..");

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
const { Sim, gunuHazirla } = vm.runInContext("({ Sim, gunuHazirla })", ctx);

// Python AYARLAR'ın karşılığı
const VARSAYILAN = {
  alan: 2000, sureDk: 120, ekSureDk: 30, nAfetzede: 40, nYaya: 150, menzil: 40, kurulum: 8, hiz: 1000,
  paylasimliBant: true, maksBaglanti: 4, bostaKapat: true, ekBayt: 30, maksHop: 10,
  sabitDurum: true, enkazMenzil: true, enkazMenzilMin: 5, enkazMenzilMax: 10,
  yayaHizMin: 0.5, yayaHizMax: 1.5, beklemeMaks: 120, toplanmaOlasilik: 0.3,
  afetzedeAralikDk: 15, yayaAralikDk: 60, zamanSiniriDk: 30,
};
const ESKI = { ...VARSAYILAN, ekSureDk: 0, maksBaglanti: 0, paylasimliBant: false, sabitDurum: false, enkazMenzil: false };

function csvOku(dosya) {
  const satirlar = fs.readFileSync(path.join(kok, dosya), "utf8").replace(/^﻿/, "").trim().split(/\r?\n/);
  const bas = satirlar[0].split(",");
  return satirlar.slice(1).map(s => Object.fromEntries(s.split(",").map((v, i) => [bas[i], v])));
}
function pythonOrtalama(satirlar, filtre = () => true) {
  const o = {};
  for (const k of "ABCD") {
    const r = satirlar.filter(s => s.senaryo.startsWith(k + ":") && filtre(s));
    o[k] = ["kritik_ulasma", "kritik_zamaninda", "ort_paket_bayt"].map(c => r.reduce((a, s) => a + +s[c], 0) / r.length);
  }
  return o;
}
function jsOrtalama(P, tekrar) {
  const o = {};
  for (const k of "ABCD") o[k] = [0, 0, 0];
  for (let tohum = 1; tohum <= tekrar; tohum++) {
    const gun = gunuHazirla(P, tohum);   // dört senaryo aynı afet gününü paylaşır
    for (const k of "ABCD") {
      const s = new Sim(P, k, tohum, gun).calistir();
      o[k][0] += s.kritik_ulasma / tekrar; o[k][1] += s.kritik_zamaninda / tekrar; o[k][2] += s.ort_paket_bayt / tekrar;
    }
  }
  return o;
}

const sonuclar = csvOku("sonuclar.csv"), eski = csvOku("sonuclar_eski.csv"), duy = csvOku("duyarlilik.csv");
const DENEMELER = [
  ["Varsayılan (1000 B/sn), 30 tekrar", VARSAYILAN, 30, pythonOrtalama(sonuclar)],
  ["Eski model, 30 tekrar", ESKI, 30, pythonOrtalama(eski)],
  ...[25, 50, 100, 400].map(h => [`HIZ = ${h} B/sn, 10 tekrar`, { ...VARSAYILAN, hiz: h }, 10, pythonOrtalama(duy, s => +s.HIZ === h)]),
];

const f = v => v.toFixed(1).padStart(6);
for (const [ad, P, tekrar, py] of DENEMELER) {
  const bas = Date.now(), js = jsOrtalama(P, tekrar);
  console.log(`\n=== ${ad}  (${((Date.now() - bas) / 1000).toFixed(1)} sn) ===`);
  console.log("senaryo   ulaşma JS / Py     30dk JS / Py     paket JS / Py");
  for (const k of "ABCD")
    console.log(`   ${k}     ${f(js[k][0])} /${f(py[k][0])}   ${f(js[k][1])} /${f(py[k][1])}   ${f(js[k][2])} /${f(py[k][2])}`);
}
