import assert from "node:assert/strict";
import { test } from "node:test";
import "../ecrans/noyau.js";
const N = globalThis.Noyau;

test("oui et non, comme on parle vraiment", () => {
  for (const x of ["Oui", "ouais", "Ouais grave", "carrément", "bien sûr", "c'est fait", "je les ai faites", "Oui mais pas tout", "pourquoi pas", "pas de problème", "ok", "d'accord", "tout à fait", "évidemment", "yes", "c'est bon", "si"]) assert.equal(N.ouiNon(x), true, x);
  for (const x of ["Non", "nan", "pas encore", "Pas aujourd'hui", "je l'ai pas fait", "je ne les ai pas faites", "j'ai oublié", "rien du tout", "jamais", "non c'est pas fait", "j'ai pas eu le temps", "la flemme"]) assert.equal(N.ouiNon(x), false, x);
  for (const x of ["presque", "à moitié", "je sais pas", "", "le chat dort", "un peu"]) assert.equal(N.ouiNon(x), null, x);
});
test("les nombres en chiffres et en lettres", () => {
  for (const [x, n] of [["20", 20], ["vingt", 20], ["vingt et un", 21], ["trente-deux pompes", 32], ["soixante-dix", 70], ["soixante et onze", 71], ["quatre-vingts", 80], ["quatre-vingt-dix-sept", 97], ["quatre-vingt-quatre", 84], ["cent", 100], ["deux cent cinquante", 250], ["mille deux cents", 1200], ["1 200", 1200], ["12,5", 12.5], ["sept et demi", 7.5], ["7 et demi", 7.5], ["une dizaine", 10], ["une vingtaine de pompes", 20], ["2k", 2000], ["zéro", 0], ["aucune", 0], ["j'en ai fait quinze", 15], ["dix-sept", 17], ["un", 1], ["trois mille quatre cents", 3400], ["huit sur dix", 8]]) assert.equal(N.nombre(x), n, x);
  assert.equal(N.nombre("j'ai vu une amie hier avec le chien"), null);
  assert.deepEqual(N.nombres("entre deux trois et 15").map((x) => x.n), [2, 3, 15]);
});
test("les dépenses", () => {
  for (const [x, m, q, c] of [["12 euros 50 de courses chez Lidl", 12.5, "Courses chez Lidl", "Courses"], ["j'ai dépensé 8 € au McDo", 8, "McDo", "Restos"], ["15 euros pour l'essence", 15, "Essence", "Transport"], ["J'ai payé Netflix 13,49 €", 13.49, "Netflix", "Abonnements"], ["trente euros de vêtements", 30, "Vêtements", "Vêtements"], ["douze euros cinquante de pizza", 12.5, "Pizza", "Restos"], ["4€", 4, "", "Autre"], ["1 200 euros de loyer", 1200, "Loyer", "Maison"], ["un café 2 euros 5", 2.05, "Un café", "Restos"], ["2 cafés à 3 euros", 3, "2 cafés", "Restos"], ["5 euros", 5, "", "Autre"], ["un cadeau à 25 euros", 25, "Un cadeau", "Cadeaux"], ["cinquante centimes de bonbons", 0.5, "Bonbons", "Autre"]]) {
    const r = N.somme(x); assert.equal(r.montant, m, x); assert.equal(r.quoi, q, x); assert.equal(r.categorie, c, x);
  }
  assert.equal(N.somme("rien du tout"), null);
});
test("piloter l'appel à la voix", () => {
  assert.equal(N.controle("Répète").quoi, "repeter"); assert.equal(N.controle("je passe").quoi, "passer"); assert.equal(N.controle("Raccroche.").quoi, "raccrocher");
  assert.deepEqual(N.controle("rappelle-moi dans 10 minutes"), { quoi: "plus-tard", minutes: 10 }); assert.deepEqual(N.controle("Rappelle-moi dans deux heures"), { quoi: "plus-tard", minutes: 120 });
  assert.deepEqual(N.controle("rappelle-moi dans une demi-heure"), { quoi: "plus-tard", minutes: 30 });
  for (const x of ["j'ai passé une bonne journée", "je me suis arrêté de travailler plus tôt", "oui", "au revoir à mes vieilles habitudes j'ai tout changé aujourd'hui", "rappelle-moi d'acheter du pain"]) assert.equal(N.controle(x), null, x);
});
test("les demandes de changement comprises sans IA", () => {
  const ok = [["Ajoute l'objectif boire deux litres d'eau", { type: "objectif_ajouter", nom: "Boire deux litres d'eau" }], ["Rajoute un nouvel objectif : lire 10 pages", { type: "objectif_ajouter", nom: "Lire 10 pages" }], ["supprime l'objectif pompes", { type: "objectif_retirer", nom: "Pompes" }],
    ["appelle-moi à 20h30", { type: "heure_appel", heure: "20:30" }], ["Appelle-moi plutôt à 21 heures", { type: "heure_appel", heure: "21:00" }], ["ajoute la question est-ce que tu as bien dormi", { type: "question_ajouter", question: "Est-ce que tu as bien dormi" }], ["crée un projet site de recettes", { type: "projet_ajouter", nom: "Site de recettes" }],
    ["note que j'ai trouvé un nouveau client", { type: "note", texte: "J'ai trouvé un nouveau client" }], ["il me reste 40 euros chez moi", { type: "solde", compte: "especes", montant: 40 }], ["rappelle-moi d'appeler la banque demain", { type: "rappel", texte: "Appeler la banque", jours: 1 }], ["Rappelle-moi dans trois jours de payer la facture", { type: "rappel", texte: "Payer la facture", jours: 3 }]];
  for (const [x, a] of ok) assert.deepEqual(N.commande(x), a, x);
  assert.equal(N.commande("J'ai dépensé 12 euros de courses").type, "depense"); assert.equal(N.commande("j'ai reçu 50 euros de mon frère").type, "recette"); assert.equal(N.commande("je voudrais changer la couleur du bouton").type, "modifier_application");
  for (const x of ["j'ai appelé ma mère à 18h", "aujourd'hui j'ai bien travaillé", "je dois appeler le dentiste à 10h", "oui", "c'était une bonne journée"]) assert.equal(N.commande(x), null, x);
});
test("la journée finit à 4 h du matin", () => {
  assert.equal(N.jourDe(new Date(2027, 0, 5, 0, 30)), "2027-01-04"); assert.equal(N.jourDe(new Date(2027, 0, 5, 4, 1)), "2027-01-05"); assert.equal(N.decaler("2027-03-01", -1), "2027-02-28"); assert.equal(N.decaler("2027-03-27", 2), "2027-03-29"); assert.equal(N.ecartJours("2027-03-27", "2027-03-29"), 2);
});
test("le prochain appel", () => {
  const p = { actif: true, heure: "19:00", jours: [1, 2, 3, 4, 5] }, v = new Date(2027, 0, 1, 20, 0).getTime(); // vendredi soir
  assert.equal(N.prochain(p, v), new Date(2027, 0, 4, 19, 0).getTime()); assert.equal(N.prochain({ ...p, jours: N.TOUS }, v), new Date(2027, 0, 2, 19, 0).getTime());
  assert.equal(N.prochain({ ...p, jours: [5] }, v), new Date(2027, 0, 8, 19, 0).getTime()); assert.equal(N.prochain({ ...p, actif: false }, v), null); assert.equal(N.prochain({ ...p, jours: [] }, v), null);
});
test("séries et bilan du jour", () => {
  const S = N.neuf(new Date(2027, 0, 1, 12)); S.objectifs = [{ id: "p", nom: "20 pompes", type: "ouinon", jours: [1, 2, 3, 4, 5], cree: "2027-01-01" }, { id: "e", nom: "Eau", type: "nombre", cible: 8, unite: "verres", jours: N.TOUS, cree: "2027-01-01" }];
  for (const j of ["2027-01-01", "2027-01-04", "2027-01-05"]) N.jour(S, j).faits.p = true; // le week-end ne casse pas la série
  assert.equal(N.serie(S, S.objectifs[0], "2027-01-06"), 3); N.jour(S, "2027-01-06").faits.p = false; assert.equal(N.serie(S, S.objectifs[0], "2027-01-06"), 0);
  N.jour(S, "2027-01-05").faits.e = 9; N.jour(S, "2027-01-06").faits.e = 4; assert.equal(N.serie(S, S.objectifs[1], "2027-01-06"), 0); assert.deepEqual(N.bilanJour(S, "2027-01-05"), { fait: 2, prevu: 2, repondu: 2 });
});
test("l'argent : comptes, dépenses, relevés en ligne", () => {
  const S = N.neuf(new Date(2027, 0, 1, 12)), L = { cours: { eur: { USD: 0.9, DOGE: 0.05, BTC: 40000 } }, faucetpay: { cle: true, soldes: { DOGE: 100, BTC: 0.001, FEY: 5 } }, adsterra: { cle: true, jours: { "2027-01-01": 1, "2027-01-02": 2, "2027-01-03": 3 } }, etrave: { total: 21000 } };
  S.comptes[0].solde = 50; N.appliquer(S, { type: "depense", montant: 12.5, quoi: "Pizza" }); assert.equal(S.comptes[0].solde, 37.5); assert.equal(S.mouvements[0].categorie, "Restos");
  S.adsterra = { base: 10, depuis: "2027-01-02", deja: 0.5 }; assert.equal(N.adsterra(S, L), 14.5);
  assert.ok(Math.abs(N.total(S, L) - (37.5 + 5 + 40 + 14.5 * 0.9)) < 1e-9); assert.equal(N.faucet(L).at(-1).eur, null);
  N.relever(S, L, "2027-01-03"); assert.equal(N.veille(S, "2027-01-04").reel, 95.55); N.annulerMouvement(S, S.mouvements[0].id); assert.equal(S.comptes[0].solde, 50);
});
test("une IA peut envoyer n'importe quoi, rien ne casse", () => {
  const S = N.neuf(); for (const a of [null, {}, { type: "constructor" }, { type: "objectif_ajouter" }, { type: "heure_appel", heure: "99:99" }, { type: "depense", montant: "beaucoup" }, { type: "rappel" }, { type: "__proto__" }]) assert.equal(N.appliquer(S, a), null, JSON.stringify(a));
  assert.deepEqual(N.reparer({ prenom: 3, jours: { "2027-01-01": {} }, objectifs: "x", reglages: { vitesse: 2 } }).jours["2027-01-01"].notes, []); assert.equal(N.reparer(null).v, 1);
});
test("la capsule s'ouvre au bon moment et raconte l'année", () => {
  const S = N.neuf(new Date(2026, 11, 31, 19)); assert.equal(N.anneeCapsule(S, "2026-12-31"), 2027); assert.equal(N.anneeCapsule(S, "2028-02-01"), 2028); assert.equal(N.ouverture(2027), "2027-12-31");
  S.objectifs = [{ id: "p", nom: "Pompes", type: "ouinon", jours: N.TOUS, cree: "2026-12-31" }]; N.jour(S, "2026-12-31").faits.p = true; N.jour(S, "2026-12-31").appels.push({ debut: 0, fin: 180000, lignes: [["fanal", "Q"], ["moi", "oui"]] });
  const r = N.recit(S, "2026-12-01", "2026-12-31"); assert.equal(r.taux, 1); assert.equal(r.minutes, 3); assert.equal(r.reponses, 1);
});
test("les montants se lisent bien", () => {
  assert.equal(N.montant(1284.5), "1\u202f284,50\u00a0€"); assert.equal(N.montant(-3, "USD"), "−3,00\u00a0$"); assert.equal(N.montant(2, "EUR", true), "+2,00\u00a0€"); assert.equal(N.montantDit(12.5), "12 euros 50"); assert.equal(N.montantDit(-1), "moins 1 euro"); assert.equal(N.heureDite("19:30"), "19 heures 30");
});
test("un téléphone déjà installé : ce qui envoyait la journée à l'IA disparaît, le reste est gardé", () => {
  const ancien = { ...N.neuf(), prenom: "Sam", bilansIA: { 2026: "x" }, file: [{ id: "a", genre: "resume", jour: "2027-01-01" }, { id: "b", genre: "bilan" }, { id: "c", genre: "discussion", sujet: "x", reponses: [] }], jours: { "2027-01-01": { notes: [{ t: 1, texte: "gardée" }], resume: "lu par l'IA" } },
    programmes: [{ id: "s", nom: "Appel du soir", blocs: [{ t: "dire", texte: "Salut" }, { t: "ouinon", q: "Ça va ?", oui: [{ t: "ia_resume" }, { t: "dire", texte: "Super" }], non: [] }, { t: "ia", sujet: "ma journée : ce qui a marché, mes problèmes, mes idées", minutes: 3 }, { t: "ia", sujet: "mon sujet à moi" }, { t: "ia_resume" }] }], projets: [{ id: "p", nom: "Site", blocs: [{ t: "ia_resume" }], notes: [] }] };
  const S = N.reparer(JSON.parse(JSON.stringify(ancien))), p = S.programmes[0]; assert.doesNotMatch(JSON.stringify(S), /ia_resume|bilansIA|lu par l'IA|ma journée/); assert.deepEqual(S.file.map((m) => m.id), ["c"]);
  assert.deepEqual(p.blocs.map((b) => b.t), ["dire", "ouinon", "ia", "ia"]); assert.deepEqual(p.blocs[1].oui, [{ t: "dire", texte: "Super" }]); assert.equal(p.blocs[2].sujet, N.SUJET_IA); assert.equal(p.blocs[2].minutes, 3); assert.equal(p.blocs[3].sujet, "mon sujet à moi"); assert.equal(S.jours["2027-01-01"].notes[0].texte, "gardée"); assert.equal(S.prenom, "Sam");
  assert.deepEqual(JSON.parse(JSON.stringify(N.reparer(JSON.parse(JSON.stringify(S))))), JSON.parse(JSON.stringify(S)), "rouvrir l'application ne change plus rien");
});
