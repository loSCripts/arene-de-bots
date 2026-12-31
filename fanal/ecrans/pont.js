/* Le lien avec le téléphone. Dans un simple navigateur, un faux téléphone prend sa place pour essayer les écrans. */
((racine) => {
  const vrai = racine.Telephone, attentes = {};
  const N = racine.Noyau;
  /* Le téléphone prévient la page par ici : recevoir("entendu", {...}). */
  racine.recevoir = (type, d) => { for (const f of [...(attentes[type] || [])]) f(d); };
  const quand = (type, f) => { (attentes[type] ||= []).push(f); return () => { attentes[type] = attentes[type].filter((x) => x !== f); }; };

  function faux() {
    const demo = new URLSearchParams(location.search).get("demo"), garde = {}, plus = (f, ms) => setTimeout(f, ms), jour = N.jourDe();
    const jours = Object.fromEntries(Array.from({ length: 30 }, (_, i) => [N.decaler(jour, i - 29), Math.round((0.4 + Math.abs(Math.sin(i * 1.7)) * 0.9) * 1000) / 1000]));
    return {
      faux: true, marges: () => "0,0", lire: () => (demo !== null ? "" : localStorage.getItem("fanal") || ""), ecrire: (x) => { if (demo === null) localStorage.setItem("fanal", x); },
      releves: () => JSON.stringify(demo === "vide" ? {} : { cours: { maj: Date.now(), eur: { USD: 0.948, BTC: 46576, DOGE: 0.0438, LTC: 37.9, TRX: 0.2715 } }, faucetpay: { cle: true, maj: Date.now() - 24000, soldes: { DOGE: 412.5, TRX: 38.2, LTC: 0.114, BTC: 0.00021 }, recus: [{ t: Date.now() - 9e5, coin: "DOGE", montant: 3.2 }, { t: Date.now() - 5e7, coin: "TRX", montant: 1.1 }] }, adsterra: { cle: true, maj: Date.now() - 6e5, jours }, etrave: { maj: Date.now() - 4e5, total: 21034.9, capital: 21000, gain: 34.9, jour: 4.9 } }),
      etat: () => JSON.stringify({ version: 1, notifications: true, micro: demo !== "vide", ecran: true, alarme: true, batterie: demo !== "vide", ecoute: true, parole: true, ia: garde.github ? "prete" : "absente", sauve: Date.now(), appel: null }),
      relever: () => plus(() => racine.recevoir("releves"), 300), cle: (k, v) => { garde[k] = v; plus(() => racine.recevoir("etat"), 50); }, planning() {}, demander: () => plus(() => racine.recevoir("etat"), 300),
      dire: (id, t) => { console.log("dit :", t); plus(() => racine.recevoir("dit", id), 250 + t.length * 12); }, taire() {}, ecouter: () => {}, silence() {}, voix: () => JSON.stringify([{ nom: "fr-voix-1", titre: "Voix 1" }, { nom: "fr-voix-2", titre: "Voix 2" }]),
      appel() {}, rappeler() {}, prevenir() {}, vibrer: () => navigator.vibrate?.(200), son() {}, partager: (t) => navigator.share?.({ text: t }), exporter() {}, importer() {}, ouvrir: (u) => open(u, "_blank", "noopener"), boite: (id) => plus(() => racine.recevoir("boite", { id, code: 0, texte: "" }), 100), installer() {}, ecrans() {}, pret() {}, reveil() {},
    };
  }
  const tel = vrai || faux(), json = (t, d) => { try { return JSON.parse(t) || d; } catch { return d; } };
  racine.Pont = { tel, quand, lire: () => json(tel.lire(), null), releves: () => json(tel.releves(), {}), etat: () => json(tel.etat(), {}), voix: () => json(tel.voix(), []) };
})(globalThis);
