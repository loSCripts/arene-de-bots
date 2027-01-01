/* L'échange avec l'IA, contre une fausse boîte aux lettres : ce qui part, ce qui revient, et ce qui se passe quand rien ne marche. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
const lire = (f) => readFileSync(new URL("../ecrans/" + f, import.meta.url), "utf8");
const b64 = (t) => Buffer.from(t).toString("base64"), clair = (t) => Buffer.from(t, "base64").toString();
const calme = () => new Promise((ok) => setImmediate(ok));

/* Un téléphone d'essai. `ia(message)` répond comme le programme de la boîte : un objet, ou rien si elle dort. */
function telephone(ia, etat = {}) {
  const boite = { m: [], r: new Map() }, reveils = [], bulles = [], appels = { enCours: false };
  let temps = 0; // les attentes passent tout de suite
  const c = vm.createContext({ console, URLSearchParams, TextEncoder, TextDecoder, btoa, atob, structuredClone, setImmediate, scrollY: 0, scrollTo() {}, location: { search: "" }, document: { hidden: false, activeElement: null }, clearTimeout() {},
    setTimeout: (f, ms) => { temps += ms; if (ms < 20000) setImmediate(f); return 1; }, $: () => null, dessiner() {}, rafraichir() {}, bulle: (t) => bulles.push(t), sauver() {}, enregistrer() {}, resumeProgramme: (p) => p.heure, Appel: { enCours: () => appels.enCours, ouvert: () => false }, Recit: { annee: () => ({ marche: [], rate: [], jamais: [], fierte: [], suivi: [], jours: 1, appels: 1, fait: 1, prevu: 2 }) } });
  c.Date = class extends Date { constructor(...a) { a.length ? super(...a) : super(Date.now() + temps); } static now() { return Date.now() + temps; } };
  c.Telephone = { lire: () => "", releves: () => "{}", etat: () => "{}", voix: () => "[]", reveil: (t) => reveils.push(t), boite(id, methode, chemin, corps) {
    setImmediate(async () => {
      let code = 404, texte = "";
      if (methode === "PUT") { const d = JSON.parse(corps), m = JSON.parse(clair(d.content)); assert.equal(d.branch, "entree"); boite.m.push([chemin.split("/")[1], m]); code = 201; const r = await ia(m, boite); if (r) boite.r.set(m.id, r); }
      else if (boite.r.has(chemin.match(/r\/([\w-]+)\.json/)[1])) { code = 200; texte = JSON.stringify({ content: b64(JSON.stringify(boite.r.get(chemin.match(/r\/([\w-]+)\.json/)[1]))) }); }
      c.recevoir("boite", { id, code, texte });
    });
  } };
  for (const f of ["noyau.js", "blocs.js", "pont.js", "ia.js"]) vm.runInContext(f === "ia.js" ? "const N = Noyau, B = Blocs; let S = N.neuf(), L = {}, E = {};" + lire(f) + "\nglobalThis.api = { Ia, N, B, get S() { return S; }, set E(x) { E = x; } };" : lire(f), c);
  c.api.E = { ia: "prete", ...etat }; c.api.S.prenom = "Sam";
  return { ...c.api, S: c.api.S, api: c.api, boite, reveils, bulles, appels, plusTard: (ms) => (temps += ms) };
}
const jusqua = async (f, n = 4000) => { for (let i = 0; i < n; i++) { if (f()) return; await calme(); } assert.fail("trop long : " + f); };
const programme = (t) => ({ id: "p", nom: "Appel", blocs: [t.B.creer("ouinon", { q: "Ça va ?", oui: [t.B.creer("ia", { sujet: "mon site" })] })] });

test("elle se réveille dès que ça sonne, et sa première question est prête d'avance", async () => {
  const t = telephone((m) => (m.genre === "tour" ? { etat: "ok", texte: m.id.endsWith("-0") ? "Alors, ce site ?" : "Et demain ?", actions: [], fin: false } : null));
  t.Ia.reveiller(programme(t)); await jusqua(() => t.boite.m.length === 1);
  const [ou, m] = t.boite.m[0]; assert.equal(ou, "reveil"); assert.equal(m.sujet, "mon site"); assert.match(m.contexte, /^Nous sommes le [^.]+, il est [^.]+\.$/);
  assert.equal((await t.Ia.preparer("mon site")).ok, true);
  assert.equal((await t.Ia.tour({ sujet: "mon site", historique: [], dernier: false })).texte, "Alors, ce site ?");
  assert.equal((await t.Ia.tour({ sujet: "mon site", historique: [["fanal", "Alors, ce site ?"], ["moi", "il avance"]], dernier: false })).texte, "Et demain ?");
  assert.equal(t.boite.m.length, 2); assert.deepEqual(t.boite.m[1][1].historique.at(-1), ["moi", "il avance"]);
  t.Ia.finir(); await jusqua(() => t.boite.m.length === 3); assert.equal(t.boite.m[2][1].genre, "fin");
});
test("un appel sans bloc IA ne la réveille pas", async () => { const t = telephone(() => null); t.Ia.reveiller({ blocs: [t.B.creer("objectifs")] }); await calme(); await calme(); assert.equal(t.boite.m.length, 0); });
test("les actions reviennent dans la forme de l'application", async () => {
  const t = telephone(() => ({ etat: "ok", texte: "Noté.", fin: true, actions: [{ type: "rappel", texte: "facture", dans_jours: 1 }, { type: "objectif_ajouter", nom: "Lire", jours_semaine: [1, 2] }] }));
  await t.Ia.preparer("x"); const r = await t.Ia.tour({ sujet: "x", historique: [], dernier: false });
  assert.equal(JSON.stringify(r.actions), JSON.stringify([{ type: "rappel", texte: "facture", jours: 1 }, { type: "objectif_ajouter", nom: "Lire", jours: [1, 2] }]));
});
test("quota atteint : on le sait, on n'insiste pas, et le téléphone la réveillera", async () => {
  const fin = Date.now() + 36e5, t = telephone(() => ({ etat: "limite", reprise: fin }));
  assert.deepEqual({ ...(await t.Ia.preparer("x")) }, { ok: false, raison: "limite", reprise: fin }); assert.equal(t.S.ia.reprise, fin); assert.equal(t.reveils[0], fin + 6e4);
  const n = t.boite.m.length; assert.equal(t.Ia.prete(), false); assert.equal((await t.Ia.preparer("x")).raison, "limite"); t.Ia.reveiller(programme(t)); await calme(); assert.equal(t.boite.m.length, n);
});
test("elle ne répond pas : l'appel continue sans elle", async () => { const t = telephone(() => null); assert.equal((await t.Ia.preparer("x")).raison, "panne"); });
test("pas reliée : rien ne part", async () => { const t = telephone(() => assert.fail("message envoyé"), { ia: "absente" }); assert.equal((await t.Ia.preparer("x")).raison, "absente"); t.S.file.push({ id: "f1", t: Date.now(), genre: "discussion", sujet: "x", reponses: [] }); await t.Ia.vider(); assert.equal(t.S.file.length, 1); });
test("après l'appel, elle réagit seulement aux réponses gardées pour elle", async () => {
  const t = telephone((m) => (m.genre === "reprise" ? null : { etat: "ok", texte: "Texte de " + m.genre, actions: [{ type: "rappel", texte: "Payer", dans_jours: 1 }] })), j = t.N.jourDe();
  t.S.file.push({ id: "f2", t: Date.now(), genre: "discussion", sujet: "mon site", reponses: [["fanal", "Un souci ?"], ["moi", "le formulaire bloque"]] });
  await t.Ia.vider(); assert.equal(t.S.file.length, 0); assert.equal(t.S.jours[j].notes.at(-1).texte, "Texte de discussion"); assert.equal(t.S.rappels.length, 1);
  assert.ok(t.boite.m.some(([ou, m]) => ou === "reveil" && m.genre === "reprise")); assert.match(t.boite.m.find(([, m]) => m.id === "f2")[1].donnees, /le formulaire bloque/);
});
test("une demande : appels réécrits, annulables, écrans prêts à installer, puis en place", async () => {
  let genre = "donnees"; const t = telephone((m) => (m.genre === "demande" ? (genre === "donnees" ? { etat: "ok", genre, texte: "Fait.", actions: [{ type: "programme_ecrire", programme: "Matin", heure: "08:00", jours_semaine: [1, 2, 3, 4, 5], blocs: JSON.stringify([{ t: "dire", texte: "Bonjour" }, { t: "inconnu" }]) }] } : { etat: "ok", genre: "ecrans", texte: "Prêt.", actions: [], version: "abc" }) : null));
  const avant = t.S.programmes.length; t.Ia.modifier("un appel le matin"); await jusqua(() => t.S.demandes[0].etat === "faite");
  const p = t.S.programmes.at(-1); assert.equal(t.S.programmes.length, avant + 1); assert.equal(p.heure, "08:00"); assert.equal(p.blocs.length, 1); assert.equal(t.S.demandes[0].avant.length, avant);
  genre = "ecrans"; await calme(); t.Ia.modifier("un bouton rouge"); await jusqua(() => t.S.demandes[1].etat === "prete"); assert.equal(t.S.demandes[1].version, "abc"); assert.match(t.bulles.at(-1), /prête à installer/);
  t.api.E = { ia: "prete", ecrans: "abc" }; await t.Ia.vider(); assert.equal(t.S.demandes[1].etat, "faite");
});
test("un message perdu repart le lendemain, et s'arrête au bout d'une semaine", async () => {
  const t = telephone(() => null), jour = 864e5; t.S.demandes.push({ id: "d1", t: Date.now() - 2 * jour, texte: "x", etat: "attente", envoye: Date.now() - 1.5 * jour }, { id: "d2", t: Date.now() - 8 * jour, texte: "y", etat: "attente", envoye: Date.now() - jour / 2 });
  const fin = t.Ia.vider(); await jusqua(() => t.boite.m.some(([, m]) => m.id === "d1")); assert.equal(t.S.demandes[1].etat, "panne"); await fin;
});
/* La règle de l'utilisateur : « il peut me poser les questions, mais il est pas obligé de lire toute ma journée ». */
test("vie privée : rien de la journée ne part, quel que soit le message", async () => {
  const t = telephone((m) => (m.genre === "tour" ? { etat: "ok", texte: "Et après ?", actions: [], fin: false } : m.genre === "demande" ? { etat: "ok", genre: "donnees", texte: "Fait.", actions: [] } : { etat: "ok", texte: "Je t'ai lu.", actions: [] })), { S, N, B } = t, j = N.jourDe(), hier = N.plusJours ? N.plusJours(j, -1) : j;
  S.prenom = "PRIVEprenom"; S.objectifs = [{ id: "o1", nom: "PRIVEpompes", type: "nombre", cible: 20, unite: "PRIVEunite", jours: [0, 1, 2, 3, 4, 5, 6], cree: "2026-12-01" }, { id: "o2", nom: "Lecture du soir", type: "ouinon", jours: [0, 1, 2, 3, 4, 5, 6], cree: "2026-12-01" }];
  S.projets = [{ id: "p1", nom: "PRIVEprojet", but: "PRIVEbut", etape: "PRIVEetape", etat: "actif", notes: [{ t: 1, texte: "PRIVEnoteprojet" }], blocs: [], cree: j }]; S.comptes = [{ id: "especes", nom: "PRIVEcompte", genre: "especes", solde: 987654 }];
  for (const k of [j, hier]) S.jours[k] = { faits: { o1: 54321, o2: true }, mesures: { PRIVEmesure: 7 }, notes: [{ t: 1, texte: "PRIVEnote", question: "PRIVEquestion" }], appels: [{ nom: "Appel", debut: 1, fin: 2, lignes: [["fanal", "PRIVEdit"], ["moi", "PRIVEreponse"]] }] };
  S.mouvements = [{ jour: j, sens: "depense", montant: 76543, quoi: "PRIVEachat", compte: "especes", categorie: "PRIVEcategorie" }]; S.rappels = [{ jour: j, texte: "PRIVErappel" }]; S.capsule = [{ t: 1, genre: "fierte", texte: "PRIVEfierte" }]; S.boites = { PRIVEboite: "PRIVEvaleur" }; S.programmes = [B.programme("soir")];
  const p = S.programmes[0]; t.Ia.reveiller(p); assert.equal((await t.Ia.preparer(N.SUJET_IA)).ok, true);
  await t.Ia.tour({ sujet: N.SUJET_IA, historique: [], dernier: false }); await t.Ia.tour({ sujet: N.SUJET_IA, historique: [["fanal", "Et après ?"], ["moi", "mon site rame"]], dernier: true }); t.Ia.finir();
  S.file.push({ id: "f9", t: Date.now(), genre: "discussion", sujet: "mon site", reponses: [["fanal", "Un souci ?"], ["moi", "il rame"]] }); await t.Ia.vider();
  t.Ia.modifier("mets le titre en plus gros"); await jusqua(() => S.demandes[0].etat === "faite"); t.Ia.modifier("renomme mon objectif lecture"); await jusqua(() => S.demandes[1].etat === "faite");
  const partis = t.boite.m.map(([, m]) => m); assert.deepEqual([...new Set(partis.map((m) => m.genre))].sort(), ["demande", "discussion", "fin", "reprise", "tour"].filter((g) => partis.some((m) => m.genre === g)));
  assert.ok(["tour", "discussion", "demande"].every((g) => partis.some((m) => m.genre === g)));
  for (const m of partis) { const dit = JSON.stringify(m); assert.doesNotMatch(dit, /PRIVE|987654|54321|76543/, m.genre + " : " + (dit.match(/.{30}(?:PRIVE|987654|54321|76543).{30}/) || [""])[0]); }
  const [titre, nom] = partis.filter((m) => m.genre === "demande"); assert.doesNotMatch(titre.donnees, /Lecture du soir/); assert.match(nom.donnees, /objectif o2 : Lecture du soir/, "le nom cité dans la demande, et lui seul"); assert.match(nom.donnees, /Appels, en JSON/);
  assert.match(partis.find((m) => m.genre === "tour" && m.historique?.length)?.historique.at(-1)[1] || "", /mon site rame/);
  assert.ok(partis.every((m) => ["tour", "discussion", "demande", "fin", "reprise"].includes(m.genre)), "ni résumé, ni bilan");
});
