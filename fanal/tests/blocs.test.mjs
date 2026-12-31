import assert from "node:assert/strict";
import { test } from "node:test";
import "../ecrans/noyau.js";
import "../ecrans/blocs.js";
const N = globalThis.Noyau, B = globalThis.Blocs, c = B.creer;
const SOIR = () => new Date(2027, 0, 4, 19, 0); // lundi
N.horloge.maintenant = SOIR;

/* Un faux téléphone : il lit les réponses dans l'ordre, et garde tout ce qui a été dit. */
function faux(reponses, o = {}) {
  const dit = [], pile = [...reponses];
  const ia = o.ia || { reliee: () => false, prete: () => false, preparer: async () => ({ ok: false, raison: "absente" }) };
  return { dit, pile, ia, tel: { vibrer() { dit.push("(vibre)"); }, son(s) { dit.push(`(${s})`); }, prevenir(t, n) { dit.push(`(${n} min : ${t})`); } }, voix: { dire: async (t) => void dit.push(t), pause: async () => {}, entendre: async (q) => { dit.push("?" + q.genre); assert.ok(pile.length, "question en trop : " + q.question); const r = pile.shift(); return r === null ? null : typeof r === "string" ? { texte: r } : r; } }, L: () => o.L, maintenant: o.maintenant || SOIR, essai: o.essai };
}
const base = () => { const S = N.neuf(new Date(2027, 0, 1, 12)); S.prenom = "Sam"; S.objectifs = [{ id: "p", nom: "20 pompes", type: "ouinon", jours: N.TOUS, cree: "2027-01-01" }, { id: "e", nom: "Eau", type: "nombre", cible: 8, unite: "verres d'eau", jours: N.TOUS, cree: "2027-01-01" }]; return S; };
const jouer = async (S, blocs, reponses, o) => { const f = faux(reponses, o), r = await B.appeler(S, { id: "t", nom: "Test", blocs }, f); assert.equal(f.pile.length, 0, "réponses non demandées : " + f.pile); return { ...f, r, texte: f.dit.join(" | ") }; };

test("chaque bloc se crée, a une phrase et des cases connues", () => {
  const types = new Set(["texte", "liste", "nombre", "choix", "cases", "jours", "heure", "condition", "objectif", "projet", "programme", "compte", "mesure", "boite"]);
  const verifier = (k, d) => { const vus = [...d.phrase.matchAll(/\[(\w+)\]/g)].map((m) => m[1]); for (const v of vus) assert.ok(d.champs?.[v], `${k} : case ${v}`); for (const [n, x] of Object.entries(d.champs || {})) { assert.ok(types.has(x.t), `${k}.${n}`); assert.ok(x.nom && x.def !== undefined, `${k}.${n}`); } };
  for (const [k, d] of Object.entries(B.BLOCS)) { assert.ok(B.FAMILLES[d.f], k); verifier(k, d); assert.equal(c(k).t, k); assert.equal(typeof d.faire, "function"); }
  for (const [k, d] of Object.entries(B.CONDITIONS)) { verifier(k, d); assert.equal(typeof d.vrai, "function"); }
  assert.ok(Object.keys(B.BLOCS).length >= 35);
});
test("si oui, alors… sinon…", async () => {
  const S = base(), blocs = [c("ouinon", { q: "Tes 20 pompes ?", objectif: "p", oui: [c("dire", { texte: "Bravo {prenom}" })], non: [c("ouverte", { q: "Pourquoi ?", ou: "journal" })] })];
  let r = await jouer(S, blocs, ["ouais"]); assert.match(r.texte, /Bravo Sam/); assert.equal(S.jours["2027-01-04"].faits.p, true);
  r = await jouer(S, blocs, ["presque", "non", "trop de travail"]); assert.equal(S.jours["2027-01-04"].faits.p, false); assert.equal(S.jours["2027-01-04"].notes[0].texte, "Trop de travail"); assert.match(r.texte, /comme oui, ou comme non/);
});
test("répéter, passer, silence, raccrocher, plus tard", async () => {
  const S = base(), q = [c("ouinon", { q: "Ça va ?", oui: [c("dire", { texte: "Super" })] }), c("dire", { texte: "Fin" })];
  assert.equal((await jouer(S, q, ["répète", "oui"])).dit.filter((x) => x === "Ça va ?").length, 2);
  assert.match((await jouer(S, q, ["je passe"])).texte, /Ça va \? \| \?ouinon \| Fin$/); assert.match((await jouer(S, q, [null, null])).texte, /Je n'entends rien.*Fin$/);
  let r = await jouer(S, q, ["raccroche"]); assert.equal(r.r.etat, "raccroche"); assert.doesNotMatch(r.texte, /Fin/);
  r = await jouer(S, q, ["rappelle-moi dans 20 minutes"]); assert.equal(r.r.etat, "reporte"); assert.equal(r.r.plusTard, 20);
});
test("demander un changement en plein appel", async () => {
  const S = base(), q = [c("ouinon", { q: "Ça va ?" })];
  const r = await jouer(S, q, ["ajoute l'objectif lire 10 pages", "oui"]); assert.equal(S.objectifs.at(-1).nom, "Lire 10 pages"); assert.match(r.texte, /J'ai ajouté l'objectif « Lire 10 pages »\. \| On reprend\. Ça va \?/); assert.equal(r.r.changements.length, 1);
  S.programmes = [B.programme("soir")]; await jouer(S, q, ["appelle-moi à 20h15", "oui"]); assert.equal(S.programmes[0].heure, "20:15");
  const n = S.programmes[0].blocs.length; await jouer(S, q, ["ajoute la question est-ce que tu as bien dormi", "oui"]); assert.equal(S.programmes[0].blocs.length, n + 1); assert.ok(S.programmes[0].blocs.some((b) => b.t === "ouinon" && b.q === "Est-ce que tu as bien dormi ?"));
});
test("les objectifs, un par un, avec les séries", async () => {
  const S = base(); for (const j of ["2027-01-01", "2027-01-02", "2027-01-03"]) N.jour(S, j).faits = { p: true, e: 9 };
  const r = await jouer(S, [c("objectifs", { pourquoi: "oui" })], ["c'est fait", "cinq", "j'ai oublié ma gourde"]);
  assert.match(r.texte, /4 jours d'affilée/); assert.match(r.texte, /5 sur 8/); assert.match(r.texte, /Aujourd'hui : 1 sur 2/); assert.equal(S.jours["2027-01-04"].notes[0].question, "Pourquoi pas « Eau » ?");
  assert.doesNotMatch((await jouer(S, [c("objectifs")], [])).texte, /\?/, "déjà répondu : on ne redemande pas");
});
test("les dépenses, dites d'un coup ou en plusieurs fois", async () => {
  const S = base(); S.comptes[0].solde = 100;
  let r = await jouer(S, [c("depenses")], ["oui", "12 euros 50 de courses", "8 euros de kebab", "non"]); assert.equal(S.comptes[0].solde, 79.5); assert.match(r.texte, /Total du jour : 20 euros 50/);
  r = await jouer(base(), [c("depenses")], ["non"]); assert.doesNotMatch(r.texte, /Total/);
  const T = base(); await jouer(T, [c("depenses")], ["J'ai dépensé 5 euros de pain", "c'est tout"]); assert.equal(T.mouvements[0].montant, -5); assert.equal(T.mouvements[0].categorie, "Courses");
  const U = base(); await jouer(U, [c("solde")], ["il me reste 40 euros 20"]); assert.equal(U.comptes[0].solde, 40.2);
});
test("les conditions", async () => {
  const S = base(), L = { cours: { eur: {} } }, vrai = async (k, o = {}, rep = []) => { const r = await jouer(S, [...rep.map((q) => c("nombre", { q: "n", mesure: "note" })), c("si", { c: { k, ...o }, oui: [c("dire", { texte: "VRAI" })], non: [c("dire", { texte: "FAUX" })] })], rep, { L }); return r.dit.at(-1) === "VRAI"; };
  assert.equal(await vrai("jour", { jours: [1] }), true); assert.equal(await vrai("jour", { jours: [0, 6] }), false); assert.equal(await vrai("mois", { n: 4 }), true); assert.equal(await vrai("apres", { h: "18:30" }), true); assert.equal(await vrai("avant", { h: "12:00" }), false);
  assert.equal(await vrai("inf", { n: 5 }, ["trois"]), true); assert.equal(await vrai("sup", { n: 5 }, ["3"]), false); assert.equal(await vrai("mesure", { mesure: "note", sens: "moins", n: 4 }), true);
  N.jour(S, "2027-01-04").faits = { p: true, e: 8 }; assert.equal(await vrai("tous"), true); assert.equal(await vrai("fait", { objectif: "p" }), true); assert.equal(await vrai("serie", { objectif: "p", n: 1 }), true); assert.equal(await vrai("rate", { objectif: "p", n: 1 }), false);
  S.jours["2027-01-04"].faits.p = false; S.jours["2027-01-03"] = { faits: { p: false }, notes: [], mesures: {}, appels: [] }; assert.equal(await vrai("rate", { objectif: "p", n: 2 }), true);
  S.comptes[0].solde = 50; S.releves["2027-01-03"] = { reel: 40 }; assert.equal(await vrai("hausse"), true); assert.equal(await vrai("baisse"), false); assert.equal(await vrai("riche", { sens: "plus", n: 45 }), true);
  S.projets = [{ id: "x", nom: "Site", etat: "actif", notes: [], blocs: [], cree: "2027-01-01", etape: "" }]; assert.equal(await vrai("silence", { projet: "x", n: 3 }), true); assert.equal(await vrai("silence", { projet: "x", n: 4 }), false); assert.equal(await vrai("ia"), false);
});
test("répéter, mémoire, choix, programme dans un programme", async () => {
  const S = base(); S.programmes = [{ id: "b", nom: "B", blocs: [c("dire", { texte: "Je suis B" }), c("programme", { programme: "b" })] }];
  const r = await jouer(S, [c("boite", { v: "2", boite: "tours" }), c("repeter", { n: 3, corps: [c("boite_plus", { n: 2, boite: "tours" })] }), c("dire", { texte: "Il y a {tours} tours" }), c("choix", { q: "Forme ?", options: ["Bien", "Fatigué"], c1: [c("dire", { texte: "Repose-toi" })] }), c("programme", { programme: "b" })], ["plutôt fatigué"]);
  assert.match(r.texte, /Il y a 8 tours/); assert.match(r.texte, /Repose-toi/); assert.equal(r.dit.filter((x) => x === "Je suis B").length, 6, "un programme qui se lance lui-même s'arrête tout seul");
});
test("sans IA : questions préparées, puis file d'attente si elle est reliée", async () => {
  const S = base(), limite = { reliee: () => true, prete: () => false, preparer: async () => ({ ok: false, raison: "limite", reprise: new Date(2027, 0, 4, 21, 0).getTime() }) };
  const r = await jouer(S, [c("ia"), c("ia_resume")], ["un bug sur mon site", "plus de couleurs"], { ia: limite }); assert.match(r.texte, /quota d'IA est atteint jusqu'à 21 heures/); assert.equal(S.file[0].reponses.length, 2); assert.equal(S.file[1].genre, "resume"); assert.equal(S.jours["2027-01-04"].notes.length, 2);
  const T = base(); await jouer(T, [c("ia")], ["non", "non"]); assert.equal(T.file.length, 0);
});
test("avec l'IA : une vraie discussion, et ses changements s'appliquent", async () => {
  const S = base(); let tours = 0; const ia = { reliee: () => true, prete: () => true, preparer: async () => ({ ok: true }), tour: async ({ historique }) => { tours++; return tours === 1 ? { texte: "Raconte-moi ta journée ?", actions: [] } : { texte: "Je t'ajoute ça. Bonne soirée !", actions: [{ type: "objectif_ajouter", nom: "Dormir avant minuit" }, { type: "pirate" }], fin: true, vu: historique }; } };
  const r = await jouer(S, [c("ia")], ["j'ai mal dormi"], { ia }); assert.equal(S.objectifs.at(-1).nom, "Dormir avant minuit"); assert.match(r.texte, /Bonne soirée/); assert.equal(r.r.changements.length, 1);
  const T = base(); let n = 0; const casse = { ...ia, tour: async () => { if (n++) throw { raison: "limite", reprise: 0 }; return { texte: "Alors ?", actions: [] }; } }; await jouer(T, [c("ia")], ["super journée", "aucun souci"], { ia: casse }); assert.equal(T.file[0].reponses[1][1], "super journée", "ce qui a été dit avant la coupure n'est pas perdu");
});
test("les programmes tout faits se jouent en entier", async () => {
  for (const [m, reponses] of [["soir", ["oui", "8", "non", "7", "j'ai fini la page d'accueil", "la maquette est prête", "coder le menu", "aucun", "rien", "appeler Paul"]], ["matin", ["finir le site"]], ["dimanche", ["cinquante euros", "d'avoir tenu", "me coucher tard", "ça avance", "le logo", "non"]], ["vide", []]]) {
    const S = base(); S.projets = [{ id: "x", nom: "Mon site", etat: "actif", notes: [], blocs: [], cree: "2027-01-01", etape: "" }]; const p = B.programme(m); assert.ok(p.blocs.length);
    const r = await jouer(S, p.blocs, reponses, { L: { etrave: { total: 21000, gain: 12 }, faucetpay: { recus: [{ t: 1, coin: "DOGE", montant: 3 }] }, cours: { eur: { DOGE: 0.05 } } } }); assert.equal(r.r.etat, "fini", m); assert.doesNotMatch(r.texte, /undefined|NaN|\{|null/, r.texte); assert.equal(S.jours["2027-01-04"].appels.length, 1);
    if (m === "soir") { assert.equal(S.capsule[0].genre, "marche"); assert.equal(S.rappels[0].jour, "2027-01-05"); assert.equal(S.projets[0].etape, "Coder le menu"); assert.match(r.texte, /reçu 1 paiement sur FaucetPay, environ 0 euro 15/); }
  }
});
test("un essai ne laisse pas de trace d'appel, et couper marche tout de suite", async () => {
  const S = base(); await jouer(S, [c("dire", { texte: "a" })], [], { essai: true }); assert.equal(S.jours["2027-01-04"], undefined);
  const f = faux([]); f.voix.entendre = () => new Promise((r) => { f.voix.taire = () => r(null); setTimeout(() => B.appeler.arreter(), 5); }); const r = await B.appeler(S, { id: "t", nom: "T", blocs: [c("ouinon"), c("dire", { texte: "non" })] }, f); assert.equal(r.etat, "raccroche");
});
