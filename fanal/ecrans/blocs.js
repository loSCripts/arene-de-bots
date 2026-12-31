/* Les blocs, comme dans Scratch : ce qu'ils disent, leurs cases, et ce qu'ils font pendant l'appel. Aucun écran ici. */
((racine) => {
  const N = racine.Noyau;
  const FAMILLES = { parler: "Parler", question: "Questions", objectif: "Objectifs", si: "Si et répéter", argent: "Argent", projet: "Projets", note: "Notes", boite: "Mémoire", ia: "IA", tel: "Téléphone" };
  const RANGER = { journal: "mon journal", marche: "la capsule : ce qui a marché", rate: "la capsule : ce qui n'a pas marché", jamais: "la capsule : à ne pas refaire", fierte: "la capsule : mes fiertés", message: "la capsule : message à moi-même", demain: "un rappel pour demain", rien: "nulle part" };
  const texte = (nom, def = "", o) => ({ t: "texte", nom, def, ...o }), chiffre = (nom, def, min = 0, max = 9999, o) => ({ t: "nombre", nom, def, min, max, ...o }), choix = (nom, options, def = Object.keys(options)[0]) => ({ t: "choix", nom, options, def });
  const liste = (nom, def) => ({ t: "liste", nom, def }), parmi = (t, nom, o) => ({ t, nom, def: "", ...o });
  const OUI_NON = [["oui", "si oui"], ["non", "sinon"]];

  // ---------- Conditions du bloc « Si » ----------
  const obj = (x, i) => x.S.objectifs.find((o) => o.id === i), proj = (x, i) => x.S.projets.find((p) => p.id === i), auj = (x) => N.jourDe(x.maintenant());
  const heure = (x) => { const d = x.maintenant(); return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };
  const variation = (x) => { const v = N.veille(x.S, auj(x)); return v ? N.total(x.S, x.L()) - v.reel : 0; };
  const CONDITIONS = {
    oui: { phrase: "ma dernière réponse est oui", vrai: (c, x) => x.derniere.oui === true },
    contient: { phrase: "ma réponse contient [mot]", champs: { mot: texte("Le mot", "fatigué", { court: true }) }, vrai: (c, x) => N.simple(x.derniere.texte).includes(N.simple(c.mot).trim()) },
    sup: { phrase: "le nombre est plus grand que [n]", champs: { n: chiffre("Nombre", 5) }, vrai: (c, x) => x.derniere.n !== null && x.derniere.n > c.n },
    inf: { phrase: "le nombre est plus petit que [n]", champs: { n: chiffre("Nombre", 5) }, vrai: (c, x) => x.derniere.n !== null && x.derniere.n < c.n },
    jour: { phrase: "on est [jours]", champs: { jours: { t: "jours", nom: "Les jours", def: [0] } }, vrai: (c, x) => (c.jours || []).includes(N.semaine(auj(x))) },
    mois: { phrase: "on est le [n] du mois", champs: { n: chiffre("Le jour du mois", 1, 1, 31) }, vrai: (c, x) => N.lire(auj(x)).getDate() === c.n },
    apres: { phrase: "il est plus de [h]", champs: { h: { t: "heure", nom: "L'heure", def: "20:00" } }, vrai: (c, x) => heure(x) >= c.h },
    avant: { phrase: "il est moins de [h]", champs: { h: { t: "heure", nom: "L'heure", def: "12:00" } }, vrai: (c, x) => heure(x) < c.h },
    fait: { phrase: "l'objectif [objectif] est fait aujourd'hui", champs: { objectif: parmi("objectif", "L'objectif") }, vrai: (c, x) => { const o = obj(x, c.objectif); return !!o && N.estFait(x.S, o, auj(x)); } },
    tous: { phrase: "tous mes objectifs du jour sont faits", vrai: (c, x) => { const b = N.bilanJour(x.S, auj(x)); return b.prevu > 0 && b.fait === b.prevu; } },
    serie: { phrase: "[objectif] est fait depuis [n] jours d'affilée", champs: { objectif: parmi("objectif", "L'objectif"), n: chiffre("Combien de jours", 7, 1, 999) }, vrai: (c, x) => { const o = obj(x, c.objectif); return !!o && N.serie(x.S, o, auj(x)) >= c.n; } },
    rate: { phrase: "[objectif] est raté depuis [n] jours", champs: { objectif: parmi("objectif", "L'objectif"), n: chiffre("Combien de jours", 3, 1, 99) }, vrai: (c, x) => { const o = obj(x, c.objectif); if (!o) return false; let n = 0; for (let j = auj(x), i = 0; j >= o.cree && i < 200; j = N.decaler(j, -1), i++) { if (!(o.jours || N.TOUS).includes(N.semaine(j)) || (i === 0 && N.reponse(x.S, o, j) === undefined)) continue; if (N.estFait(x.S, o, j)) break; n++; } return n >= c.n; } },
    hausse: { phrase: "mon argent réel a monté depuis hier", vrai: (c, x) => variation(x) > 0.005 },
    baisse: { phrase: "mon argent réel a baissé depuis hier", vrai: (c, x) => variation(x) < -0.005 },
    riche: { phrase: "j'ai [sens] [n] €", champs: { sens: choix("Comparaison", { plus: "plus de", moins: "moins de" }), n: chiffre("Euros", 100, 0, 1e7) }, vrai: (c, x) => (c.sens === "moins" ? N.total(x.S, x.L()) < c.n : N.total(x.S, x.L()) > c.n) },
    depense: { phrase: "j'ai dépensé plus de [n] € ce mois-ci", champs: { n: chiffre("Euros", 300, 0, 1e6) }, vrai: (c, x) => N.depenses(x.S, auj(x).slice(0, 8) + "01", auj(x)) > c.n },
    silence: { phrase: "je n'ai rien dit sur [projet] depuis [n] jours", champs: { projet: parmi("projet", "Le projet"), n: chiffre("Combien de jours", 3, 1, 365) }, vrai: (c, x) => { const p = proj(x, c.projet); if (!p) return false; const d = p.notes.at(-1); return N.ecartJours(d ? N.jourDe(new Date(d.t)) : p.cree, auj(x)) >= c.n; } },
    mesure: { phrase: "[mesure] est [sens] [n]", champs: { mesure: parmi("mesure", "La mesure", { def: "journée" }), sens: choix("Comparaison", { plus: "au-dessus de", moins: "en dessous de" }), n: chiffre("Nombre", 5) }, vrai: (c, x) => { const v = x.S.jours[auj(x)]?.mesures[c.mesure]; return v !== undefined && (c.sens === "moins" ? v < c.n : v > c.n); } },
    boite: { phrase: "la boîte [boite] est [sens] [v]", champs: { boite: parmi("boite", "La boîte"), sens: choix("Comparaison", { egal: "égale à", plus: "plus grande que", moins: "plus petite que" }), v: texte("Valeur", "10", { court: true }) }, vrai: (c, x) => { const a = x.S.boites[c.boite] ?? 0, b = remplacer(c.v, x); return c.sens === "egal" ? N.simple(a) === N.simple(b) : c.sens === "plus" ? Number(a) > (N.nombre(b) ?? 0) : Number(a) < (N.nombre(b) ?? 0); } },
    ia: { phrase: "l'IA est disponible", vrai: (c, x) => x.ia.prete() },
    hasard: { phrase: "une fois sur [n], au hasard", champs: { n: chiffre("Une fois sur", 3, 1, 100) }, vrai: (c) => Math.random() < 1 / c.n },
  };

  // ---------- Les mots magiques, à glisser dans un texte ----------
  const MAGIQUES = {
    prenom: ["mon prénom", (x) => x.S.prenom], jour: ["la date", (x) => N.enLettres(auj(x), true)], heure: ["l'heure", (x) => N.heureDite(heure(x))], argent: ["mon argent réel", (x) => N.montantDit(N.total(x.S, x.L()))], "chez moi": ["l'argent chez moi", (x) => N.montantDit(x.S.comptes.find((c) => c.genre === "especes")?.solde || 0)],
    fictif: ["mon argent fictif", (x) => N.montantDit(x.L()?.etrave?.total || 0, "USD")], faits: ["mes objectifs faits", (x) => { const b = N.bilanJour(x.S, auj(x)); return `${b.fait} objectif${b.fait > 1 ? "s" : ""} sur ${b.prevu}`; }], serie: ["ma meilleure série", (x) => { const n = Math.max(0, ...N.actifs(x.S).map((o) => N.serie(x.S, o, auj(x)))); return `${n} jour${n > 1 ? "s" : ""}`; }],
    reponse: ["ma dernière réponse", (x) => x.derniere.texte], nombre: ["le dernier nombre", (x) => (x.derniere.n === null ? "" : N.nombreDit(x.derniere.n))],
  };
  function remplacer(t, x) {
    return String(t ?? "").replace(/( ?)\{([^{}]{1,40})\}/g, (tout, espace, k) => { const c = N.simple(k).trim(), v = MAGIQUES[c] ? MAGIQUES[c][1](x) : Object.entries(x.S.boites).find(([n]) => N.simple(n) === c)?.[1]; return v === undefined ? tout : v === "" ? "" : espace + v; }).replace(/ +([,.])/g, "$1").trim();
  }

  // ---------- Parler et écouter ----------
  const dire = async (x, t) => { const s = remplacer(t, x); if (!s || x.fini) return; x.lignes.push(["fanal", s]); await x.voix.dire(s); };
  const duree = (m) => (m >= 60 && m % 60 === 0 ? `${m / 60} heure${m > 60 ? "s" : ""}` : `${m} minute${m > 1 ? "s" : ""}`);
  const REPOSER = new Set(["objectif_ajouter", "objectif_retirer", "question_ajouter", "projet_ajouter", "heure_appel", "modifier_application", "rappel", "note"]);
  /* Applique un changement demandé en plein appel, et le dit. */
  async function changer(x, a) {
    const s = N.appliquer(x.S, a); if (!s) return false;
    x.changements.push({ action: a, texte: s }); x.sauver();
    await dire(x, a.type === "modifier_application" && x.ia.prete() ? "D'accord. Je m'en occupe après l'appel, et je te préviens quand c'est prêt." : s);
    return true;
  }
  /* Pose une question et attend une vraie réponse. Renvoie { texte, oui, n, i } ou null si on passe. */
  async function demander(x, q, genre = "texte", o = {}) {
    let ratees = 0, dite = o.muette ? "" : q;
    for (;;) {
      if (dite) await dire(x, dite); dite = "";
      if (x.fini) return null;
      const r = await x.voix.entendre({ genre, question: remplacer(q, x), choix: o.choix, long: o.long });
      if (x.fini) return null;
      if (!r) { if (++ratees > 1) { await dire(x, "Je n'entends rien, je passe à la suite."); return null; } dite = genre === "ouinon" ? "Je ne t'ai pas entendu. C'est oui, ou non ?" : "Je ne t'ai pas entendu. Tu peux redire ?"; continue; }
      if (r.passer) return null;
      if (r.repeter) { dite = q; continue; }
      x.lignes.push(["moi", r.texte]);
      if (!r.bouton) {
        const c = N.controle(r.texte);
        if (c?.quoi === "repeter") { dite = q; continue; }
        if (c?.quoi === "passer") return null;
        if (c?.quoi === "raccrocher") { await dire(x, "D'accord, à bientôt !"); x.fini = "raccroche"; return null; }
        if (c?.quoi === "plus-tard") { await dire(x, `D'accord, je te rappelle dans ${duree(c.minutes)}.`); x.fini = "plus-tard"; x.plusTard = c.minutes; return null; }
        const a = o.brut ? null : N.commande(r.texte);
        if (a && (genre !== "texte" || REPOSER.has(a.type)) && (await changer(x, a))) { dite = "On reprend. " + q; continue; }
        if (a && genre === "texte") await changer(x, a); // une dépense racontée au milieu d'une réponse : notée, et la réponse reste
      }
      const rep = { texte: r.texte, n: N.nombre(r.texte), oui: N.ouiNon(r.texte) };
      if (genre === "ouinon" && rep.oui === null) { if (++ratees > 2) return null; dite = "On compte ça comme oui, ou comme non ?"; continue; }
      if (genre === "nombre" && rep.n === null) { if (++ratees > 2) return null; dite = "Donne-moi juste un nombre."; continue; }
      if (genre === "choix") { const t = N.simple(r.texte), i = r.i ?? o.choix.findIndex((k) => t.includes(N.simple(k))); rep.i = i >= 0 ? i : rep.n >= 1 && rep.n <= o.choix.length ? rep.n - 1 : -1; if (rep.i < 0) { if (++ratees > 2) return null; dite = `Choisis : ${o.choix.join(", ou ")}.`; continue; } rep.texte = o.choix[rep.i]; }
      return (x.derniere = rep);
    }
  }
  function ranger(x, ou, t, question) {
    if (!t || ou === "rien") return;
    if (ou === "demain") N.appliquer(x.S, { type: "rappel", texte: t, jours: 1 });
    else if (ou === "journal" || !RANGER[ou]) N.jour(x.S, auj(x)).notes.push({ t: x.maintenant().getTime(), texte: N.nettoyer(t), question });
    else x.S.capsule.push({ t: x.maintenant().getTime(), genre: ou, texte: N.nettoyer(t) });
    x.sauver();
  }
  const cocher = (x, o, v) => { N.jour(x.S, auj(x)).faits[o.id] = v; x.sauver(); };
  const BRAVOS = ["Bravo !", "Bien joué !", "Parfait.", "Excellent.", "Beau travail !", "Ça, c'est fait !"];
  async function demanderObjectif(x, o) {
    const r = await demander(x, N.questionDe(o), o.type === "nombre" ? "nombre" : "ouinon");
    if (!r) return null;
    cocher(x, o, o.type === "nombre" ? r.n : r.oui);
    const fait = N.estFait(x.S, o, auj(x)), n = N.serie(x.S, o, auj(x));
    await dire(x, fait ? `${BRAVOS[Math.floor(Math.random() * BRAVOS.length)]}${n >= 3 ? ` ${n} jours d'affilée.` : ""}` : o.type === "nombre" ? `C'est noté : ${N.nombreDit(r.n)} sur ${N.nombreDit(o.cible)}.` : "C'est noté.");
    return fait;
  }
  async function pointProjet(x, p) {
    if (p.blocs?.length) return executer(p.blocs, x);
    if (p.etape) await dire(x, `Projet ${p.nom}. La dernière fois, la prochaine étape était : ${p.etape}.`);
    const r = await demander(x, `Où en est ${p.nom} ?`, "texte", { long: true });
    if (r) { p.notes.push({ t: x.maintenant().getTime(), texte: N.nettoyer(r.texte) }); x.sauver(); const e = await demander(x, "Et la prochaine étape, c'est quoi ?"); if (e && !/^(rien|aucune|je sais pas|je ne sais pas|non)\b/.test(N.simple(e.texte))) p.etape = N.nettoyer(e.texte); x.sauver(); }
  }
  /* L'argent reçu depuis le dernier appel, lu en ligne. */
  function recus(x) {
    const L = x.L(), depuis = x.S.dernierAppel || 0, p = (L?.faucetpay?.recus || []).filter((r) => r.t > depuis), eur = p.reduce((s, r) => s + N.enEuros(L, r.montant, r.coin), 0), h = L?.adsterra?.jours?.[N.decaler(auj(x), -1)];
    return [p.length ? `Tu as reçu ${p.length} paiement${p.length > 1 ? "s" : ""} sur FaucetPay, ${eur >= 0.01 ? "environ " + N.montantDit(eur) : "moins d'un centime"}.` : "", h ? `Tes sites ont rapporté ${N.montantDit(h, "USD")} hier.` : ""].filter(Boolean);
  }
  const BRIEFING = { argent: "mon argent réel", paiements: "mes paiements reçus", fictif: "mon argent fictif", hier: "mes objectifs d'hier", projets: "la prochaine étape de mes projets", rappels: "mes rappels" };
  const PARTIES = {
    argent: async (x, demande) => { if (!x.S.mouvements.length && !N.total(x.S, x.L())) return demande && dire(x, "Tu n'as encore rien noté dans ton argent."); const v = variation(x); await dire(x, `Ton argent réel : {argent}${Math.abs(v) >= 0.01 ? `, ${N.montantDit(Math.abs(v))} de ${v > 0 ? "plus" : "moins"} qu'hier` : ""}.`); },
    paiements: async (x) => { for (const s of recus(x)) await dire(x, s); },
    fictif: async (x) => { const e = x.L()?.etrave; if (e?.total) await dire(x, `Tes bots fictifs ${e.gain < 0 ? "perdent" : "gagnent"} ${N.montantDit(Math.abs(e.gain), "USD")} depuis le début.`); },
    hier: async (x) => { const b = N.bilanJour(x.S, N.decaler(auj(x), -1)); if (b.repondu) await dire(x, `Hier, tu as réussi ${b.fait} objectif${b.fait > 1 ? "s" : ""} sur ${b.prevu}.`); },
    projets: async (x) => { for (const p of x.S.projets) if (p.etat === "actif" && p.etape) await dire(x, `${p.nom} : ${p.etape}.`); },
    rappels: async (x) => { const l = x.S.rappels.filter((r) => !r.dit && r.jour <= auj(x)); for (const r of l) { const v = await demander(x, `Rappel : ${r.texte}. C'est fait ?`, "ouinon"); if (v?.oui) r.dit = true; else r.jour = N.decaler(auj(x), 1); x.sauver(); } },
  };
  /* Sans IA (pas reliée, en panne, ou quota atteint) : tes questions préparées, et les réponses gardées pour plus tard. */
  async function secours(b, x, e) {
    if (e?.raison === "limite") await dire(x, `Ton quota d'IA est atteint${e.reprise ? ` jusqu'à ${N.heureDite(`${new Date(e.reprise).getHours()}:${new Date(e.reprise).getMinutes()}`)}` : ""}. Je te pose les questions préparées, et l'IA lira tes réponses dès que possible.`);
    else if (e?.raison === "panne") await dire(x, "L'IA ne répond pas. Je te pose les questions préparées, elle lira tes réponses plus tard.");
    const l = [];
    for (const q of b.secours || []) { const r = await demander(x, q, "texte", { long: true }); if (x.fini) break; if (r) { l.push([remplacer(q, x), r.texte]); ranger(x, "journal", r.texte, remplacer(q, x)); } }
    if (l.length && x.ia.reliee()) { x.S.file.push({ id: N.id(), t: x.maintenant().getTime(), genre: "discussion", sujet: b.sujet, reponses: l }); x.sauver(); }
  }

  // ---------- Tous les blocs ----------
  const BLOCS = {
    dire: { f: "parler", phrase: "Dire [texte]", champs: { texte: texte("Ce que je dis", "Salut {prenom} !") }, faire: (b, x) => dire(x, b.texte) },
    hasard: { f: "parler", phrase: "Dire une phrase au hasard [phrases]", champs: { phrases: liste("Une phrase par ligne", ["Allez, on ne lâche rien !", "Chaque jour compte.", "Un petit pas de plus."]) }, faire: (b, x) => dire(x, b.phrases[Math.floor(Math.random() * b.phrases.length)] || "") },
    briefing: { f: "parler", phrase: "Faire le briefing : [quoi]", champs: { quoi: { t: "cases", nom: "Ce que je raconte", options: BRIEFING, def: ["argent", "paiements", "hier", "rappels"] } }, faire: async (b, x) => { for (const k of Object.keys(BRIEFING)) if ((b.quoi || []).includes(k) && !x.fini) await PARTIES[k](x); } },
    pause: { f: "parler", phrase: "Attendre [n] secondes", champs: { n: chiffre("Secondes", 2, 1, 600) }, faire: (b, x) => x.voix.pause(b.n * 1000) },

    ouinon: { f: "question", phrase: "Demander [q]", champs: { q: texte("La question (réponse oui ou non)", "Est-ce que tu as fait tes 20 pompes ?"), objectif: parmi("objectif", "Cocher en même temps un objectif", { vide: "aucun" }) }, branches: OUI_NON, faire: async (b, x) => { const r = await demander(x, b.q, "ouinon"); if (!r) return; const o = obj(x, b.objectif); if (o) cocher(x, o, o.type === "nombre" ? (r.oui ? o.cible : 0) : r.oui); await executer(r.oui ? b.oui : b.non, x); } },
    ouverte: { f: "question", phrase: "Demander [q] et ranger dans [ou]", champs: { q: texte("La question", "Qu'est-ce que tu as fait de bien aujourd'hui ?"), ou: choix("Où ranger la réponse", RANGER) }, faire: async (b, x) => { const r = await demander(x, b.q, "texte", { long: true, brut: b.ou === "demain" }); if (r && !(b.ou !== "journal" && /^(non|rien|aucune?|nan)\W*$/.test(N.simple(r.texte)))) { ranger(x, b.ou, r.texte, remplacer(b.q, x)); if (b.ou === "demain") await dire(x, "Je te le rappellerai demain."); } } },
    nombre: { f: "question", phrase: "Demander un nombre [q] et le suivre dans [mesure]", champs: { q: texte("La question", "Ta journée, tu la notes combien sur 10 ?"), mesure: parmi("mesure", "Nom de la mesure", { def: "journée" }) }, faire: async (b, x) => { const r = await demander(x, b.q, "nombre"); if (r && b.mesure) { N.jour(x.S, auj(x)).mesures[b.mesure] = r.n; x.sauver(); } } },
    choix: { f: "question", phrase: "Donner le choix [q] [options]", champs: { q: texte("La question", "Tu te sens comment ?"), options: liste("Une réponse possible par ligne", ["En forme", "Moyen", "Fatigué"]) }, branches: (b) => (b.options || []).map((o, i) => ["c" + i, `si « ${o} »`]), faire: async (b, x) => { const r = await demander(x, b.q, "choix", { choix: b.options }); if (!r) return; N.jour(x.S, auj(x)).notes.push({ t: x.maintenant().getTime(), texte: r.texte, question: remplacer(b.q, x) }); x.sauver(); await executer(b["c" + r.i], x); } },

    objectifs: { f: "objectif", phrase: "Passer en revue mes objectifs du jour [pourquoi]", champs: { pourquoi: choix("Si un objectif n'est pas fait", { non: "sans insister", oui: "et demander pourquoi" }) }, faire: async (b, x) => {
      const l = N.prevus(x.S, auj(x)).filter((o) => N.reponse(x.S, o, auj(x)) === undefined);
      for (const o of l) { if (x.fini) return; if ((await demanderObjectif(x, o)) === false && b.pourquoi === "oui") { const r = await demander(x, "Qu'est-ce qui a bloqué ?", "texte", { long: true }); if (r) ranger(x, "journal", r.texte, `Pourquoi pas « ${o.nom} » ?`); } }
      const s = N.bilanJour(x.S, auj(x)); if (s.prevu && !x.fini) await dire(x, s.fait === s.prevu ? "Tous tes objectifs du jour sont faits !" : `Aujourd'hui : ${s.fait} sur ${s.prevu}.`);
    } },
    objectif: { f: "objectif", phrase: "Demander l'objectif [objectif]", champs: { objectif: parmi("objectif", "L'objectif") }, branches: [["oui", "si c'est fait"], ["non", "sinon"]], faire: async (b, x) => { const o = obj(x, b.objectif); if (!o) return; const r = await demanderObjectif(x, o); if (r !== null) await executer(r ? b.oui : b.non, x); } },
    cocher: { f: "objectif", phrase: "Marquer l'objectif [objectif] comme [etat]", champs: { objectif: parmi("objectif", "L'objectif"), etat: choix("État", { fait: "fait", rate: "pas fait" }) }, faire: (b, x) => { const o = obj(x, b.objectif); if (o) cocher(x, o, o.type === "nombre" ? (b.etat === "fait" ? o.cible : 0) : b.etat === "fait"); } },

    si: { f: "si", phrase: "Si [c]", champs: { c: { t: "condition", nom: "La condition", def: { k: "oui" } } }, branches: [["oui", "alors"], ["non", "sinon"]], faire: (b, x) => executer(CONDITIONS[b.c?.k]?.vrai(b.c, x) ? b.oui : b.non, x) },
    repeter: { f: "si", phrase: "Répéter [n] fois", champs: { n: chiffre("Combien de fois", 3, 1, 50) }, branches: [["corps", ""]], faire: async (b, x) => { for (let i = 0; i < Math.min(50, b.n) && !x.fini; i++) await executer(b.corps, x); } },
    programme: { f: "si", phrase: "Continuer avec le programme [programme]", champs: { programme: parmi("programme", "Le programme") }, faire: async (b, x) => { const p = x.S.programmes.find((k) => k.id === b.programme); if (!p || (x.profondeur = (x.profondeur || 0) + 1) > 6) return; await executer(p.blocs, x); x.profondeur--; } },
    stop: { f: "si", phrase: "Terminer l'appel", faire: (b, x) => { x.fini ||= "fin"; } },

    argent: { f: "argent", phrase: "Annoncer [quoi]", champs: { quoi: choix("Quoi", { argent: "mon argent réel", fictif: "mon argent fictif", tout: "mon argent réel et fictif" }) }, faire: async (b, x) => { if (b.quoi !== "fictif") await PARTIES.argent(x, true); if (b.quoi !== "argent") await PARTIES.fictif(x); } },
    paiements: { f: "argent", phrase: "Annoncer les paiements reçus", faire: async (b, x) => { const l = recus(x); if (!l.length) await dire(x, "Aucun nouveau paiement depuis le dernier appel."); for (const s of l) await dire(x, s); } },
    depenses: { f: "argent", phrase: "Noter mes dépenses du jour", faire: async (b, x) => {
      let q = "Tu as dépensé de l'argent aujourd'hui ?";
      for (let i = 0; i < 12 && !x.fini; i++) {
        const r = await demander(x, q, i ? "texte" : "ouinon-ou-somme", { brut: true }); if (!r) return;
        let s = N.somme(r.texte); if (!s) { if (r.oui === false || /^(non|rien|c'est tout|plus rien)/.test(N.simple(r.texte))) { if (i) await dire(x, `Total du jour : ${N.montantDit(N.depenses(x.S, auj(x)))}.`); return; } const d = await demander(x, "Combien, et pour quoi ?", "texte", { brut: true }); if (!d) return; s = N.somme(d.texte); if (!s) { q = "Je n'ai pas compris le montant. Redis-moi, par exemple : douze euros de courses."; continue; } }
        await changer(x, { type: "depense", ...s }); q = "Autre chose ?";
      }
    } },
    solde: { f: "argent", phrase: "Demander combien il y a dans [compte]", champs: { compte: parmi("compte", "Le compte", { def: "especes" }) }, faire: async (b, x) => { const c = x.S.comptes.find((k) => k.id === b.compte); if (!c) return; const r = await demander(x, c.genre === "especes" ? "Combien d'argent as-tu chez toi ?" : `Combien y a-t-il sur ${c.nom} ?`, "nombre", { brut: true }); if (r) await changer(x, { type: "solde", compte: c.id, montant: N.somme(r.texte)?.montant ?? r.n }); } },
    fixe: { f: "argent", phrase: "Noter une dépense de [montant] € pour [quoi]", champs: { montant: chiffre("Montant", 10, 0.01, 1e6, { virgule: true }), quoi: texte("Pour quoi", "Abonnement", { court: true }), compte: parmi("compte", "Payée avec", { def: "especes" }) }, faire: (b, x) => changer(x, { type: "depense", montant: b.montant, quoi: b.quoi, compte: b.compte }) },

    projets: { f: "projet", phrase: "Faire le point sur tous mes projets", faire: async (b, x) => { for (const p of x.S.projets.filter((k) => k.etat === "actif")) { if (x.fini) return; await pointProjet(x, p); } } },
    projet: { f: "projet", phrase: "Faire le point sur [projet]", champs: { projet: parmi("projet", "Le projet") }, faire: async (b, x) => { const p = proj(x, b.projet); if (p) await pointProjet(x, p); } },
    etape: { f: "projet", phrase: "Rappeler la prochaine étape de [projet]", champs: { projet: parmi("projet", "Le projet") }, faire: async (b, x) => { const p = proj(x, b.projet); if (p) await dire(x, p.etape ? `Prochaine étape de ${p.nom} : ${p.etape}.` : `${p.nom} n'a pas encore de prochaine étape.`); } },
    projet_note: { f: "projet", phrase: "Ranger ma dernière réponse dans [projet]", champs: { projet: parmi("projet", "Le projet") }, faire: (b, x) => { const p = proj(x, b.projet); if (p && x.derniere.texte) { p.notes.push({ t: x.maintenant().getTime(), texte: N.nettoyer(x.derniere.texte) }); x.sauver(); } } },

    noter: { f: "note", phrase: "Écrire dans mon journal [texte]", champs: { texte: texte("Le texte", "Réponse du soir : {reponse}") }, faire: (b, x) => ranger(x, "journal", remplacer(b.texte, x)) },
    capsule: { f: "note", phrase: "Mettre ma dernière réponse dans [ou]", champs: { ou: choix("Où", Object.fromEntries(Object.entries(RANGER).filter(([k]) => !["demain", "rien"].includes(k))), "marche") }, faire: (b, x) => ranger(x, b.ou, x.derniere.texte) },
    rappel: { f: "note", phrase: "Me rappeler [texte] dans [n] jours", champs: { texte: texte("Quoi", "Appeler la banque", { court: true }), n: chiffre("Dans combien de jours", 1, 0, 365) }, faire: (b, x) => changer(x, { type: "rappel", texte: remplacer(b.texte, x), jours: b.n }) },
    rappels: { f: "note", phrase: "Dire mes rappels du jour", faire: (b, x) => PARTIES.rappels(x) },

    boite: { f: "boite", phrase: "Mettre [v] dans la boîte [boite]", champs: { v: texte("Quoi", "0", { court: true }), boite: parmi("boite", "La boîte", { def: "compteur" }) }, faire: (b, x) => { x.S.boites[b.boite] = remplacer(b.v, x); x.sauver(); } },
    boite_plus: { f: "boite", phrase: "Ajouter [n] à la boîte [boite]", champs: { n: chiffre("Combien", 1, -9999, 9999), boite: parmi("boite", "La boîte", { def: "compteur" }) }, faire: (b, x) => { x.S.boites[b.boite] = (N.nombre(String(x.S.boites[b.boite] ?? 0)) || 0) + b.n; x.sauver(); } },
    boite_reponse: { f: "boite", phrase: "Garder ma dernière réponse dans la boîte [boite]", champs: { boite: parmi("boite", "La boîte", { def: "réponse" }) }, faire: (b, x) => { x.S.boites[b.boite] = x.derniere.n ?? x.derniere.texte; x.sauver(); } },

    ia: { f: "ia", phrase: "Discuter avec l'IA de [sujet] pendant [minutes] minutes", champs: { sujet: texte("Le sujet", "ma journée : ce qui a marché, mes problèmes, mes idées"), minutes: chiffre("Minutes au maximum", 3, 1, 30), secours: liste("Questions préparées, si l'IA n'est pas disponible", ["Est-ce que tu as eu un problème aujourd'hui ?", "Qu'est-ce qu'on pourrait améliorer ?"]) }, faire: async (b, x) => {
      const e = await x.ia.preparer(remplacer(b.sujet, x)); if (x.fini) return; if (!e.ok) return secours(b, x, e);
      const h = [], fin = x.maintenant().getTime() + b.minutes * 6e4;
      for (;;) {
        const dernier = x.maintenant().getTime() > fin; let r; try { r = await x.ia.tour({ sujet: remplacer(b.sujet, x), historique: h, dernier }); } catch (err) { return x.fini ? undefined : h.some(([q]) => q === "moi") ? (x.S.file.push({ id: N.id(), t: x.maintenant().getTime(), genre: "discussion", sujet: b.sujet, reponses: h }), x.sauver(), secours({ ...b, secours: b.secours.slice(0, 1) }, x, err)) : secours(b, x, err); }
        if (x.fini) return;
        h.push(["fanal", r.texte]); for (const a of r.actions || []) await changer(x, a);
        if (r.fin || dernier) { await dire(x, r.texte); return; }
        const q = await demander(x, r.texte, "texte", { long: true, brut: true }); if (x.fini) return; // brut : ici, c'est l'IA qui comprend les demandes
        if (!q) return; h.push(["moi", q.texte]);
      }
    } },
    ia_resume: { f: "ia", phrase: "Faire résumer ma journée par l'IA après l'appel", faire: (b, x) => { x.resume = true; } },
    modification: { f: "ia", phrase: "Demander ce qu'il faut changer dans l'application", faire: async (b, x) => { const r = await demander(x, "Tu veux changer quelque chose dans l'application ?", "texte", { brut: true, long: true }); if (!r || (r.oui === false && N.mots(r.texte).length < 5)) return; let t = r.texte; if (r.oui && N.mots(t).length < 4) { const d = await demander(x, "Dis-moi quoi.", "texte", { brut: true, long: true }); if (!d) return; t = d.texte; } await changer(x, N.commande(t) || { type: "modifier_application", demande: t }); } },

    vibrer: { f: "tel", phrase: "Faire vibrer le téléphone", faire: (b, x) => x.tel.vibrer() },
    son: { f: "tel", phrase: "Jouer le son [son]", champs: { son: choix("Le son", { gong: "gong", bravo: "bravo", signal: "signal" }) }, faire: (b, x) => x.tel.son(b.son) },
    ouvrir: { f: "tel", phrase: "Ouvrir le site [url] à la fin", champs: { url: texte("L'adresse", "https://", { court: true, url: true }) }, faire: (b, x) => { if (/^https:\/\/[^\s]+\.[^\s]+$/.test(b.url)) x.aOuvrir = b.url; } },
    prevenir: { f: "tel", phrase: "M'envoyer [texte] dans [n] minutes", champs: { texte: texte("Le message", "C'est l'heure de tes pompes !", { court: true }), n: chiffre("Minutes", 30, 1, 1440) }, faire: (b, x) => x.tel.prevenir(remplacer(b.texte, x), b.n) },
    rappeler: { f: "tel", phrase: "Me rappeler au téléphone dans [n] minutes", champs: { n: chiffre("Minutes", 60, 1, 1440) }, faire: (b, x) => { x.plusTard = b.n; } },
  };

  async function executer(blocs, x) { for (const b of blocs || []) { if (x.fini) return; const d = BLOCS[b.t]; if (!d) continue; x.bloc?.(b); await d.faire(b, x); } }
  const branches = (b) => { const d = BLOCS[b.t]; return !d?.branches ? [] : typeof d.branches === "function" ? d.branches(b) : d.branches; };
  /* Un bloc neuf, avec ses valeurs de départ. */
  function creer(t, v = {}) { const b = { t }, d = BLOCS[t]; for (const [k, c] of Object.entries(d.champs || {})) b[k] = structuredClone(v[k] ?? c.def); for (const [k] of branches(b)) b[k] = v[k] || []; return b; }

  // ---------- Un appel complet ----------
  /* Lance un programme. `voix`, `ia`, `tel` et `L` viennent de l'application ; les contrôles en donnent des faux. */
  async function appeler(S, programme, { voix, ia, tel, L = () => null, sauver = () => {}, maintenant = () => N.horloge.maintenant(), bloc, essai }) {
    const x = { S, voix, ia, tel, L, sauver, maintenant, bloc, lignes: [], changements: [], derniere: { texte: "", n: null, oui: null }, fini: null }, debut = maintenant().getTime();
    const a = { id: N.id(), programme: programme.id, nom: programme.nom, debut, fin: debut, lignes: x.lignes, changements: x.changements, etat: "coupe" };
    if (!essai) N.jour(S, N.jourDe(maintenant())).appels.push(a);
    appeler.arreter = (raison = "raccroche") => { x.fini ||= raison; voix.taire?.(); };
    try { await executer(programme.blocs, x); } finally {
      a.fin = maintenant().getTime(); a.etat = x.fini === "plus-tard" ? "reporte" : x.fini === "raccroche" ? "raccroche" : "fini"; if (!essai) { S.dernierAppel = debut; if (x.resume && ia.reliee()) S.file.push({ id: N.id(), t: a.fin, genre: "resume", jour: N.jourDe(maintenant()) }); } sauver();
    }
    return { ...a, plusTard: x.plusTard, aOuvrir: x.aOuvrir };
  }

  // ---------- Des blocs venus d'ailleurs : l'IA peut en écrire ----------
  /* Une valeur acceptable pour cette case, ou undefined. */
  function valable(c, v, S) {
    const parmiEux = (l) => (l.find((o) => o.id === v) || (v && N.trouver(l, String(v))))?.id;
    switch (c.t) {
      case "texte": return typeof v === "string" || typeof v === "number" ? String(v).slice(0, 400) : undefined;
      case "nombre": return Number.isFinite(+v) && v !== "" && v !== null ? Math.min(c.max, Math.max(c.min, +v)) : undefined;
      case "choix": return Object.hasOwn(c.options, v) ? v : undefined;
      case "cases": return Array.isArray(v) ? v.filter((k) => Object.hasOwn(c.options, k)) : undefined;
      case "liste": { const l = Array.isArray(v) ? v.filter((k) => typeof k === "string" && k.trim()).map((k) => k.trim().slice(0, 200)).slice(0, 30) : []; return l.length ? l : undefined; }
      case "jours": return Array.isArray(v) ? [...new Set(v.map(Number).filter((k) => Number.isInteger(k) && k >= 0 && k < 7))] : undefined;
      case "heure": return /^([01]\d|2[0-3]):[0-5]\d$/.test(v) ? v : undefined;
      case "condition": return v && Object.hasOwn(CONDITIONS, v.k) ? { k: v.k, ...cases(CONDITIONS[v.k].champs, v, S) } : undefined;
      case "objectif": return parmiEux(S.objectifs); case "projet": return parmiEux(S.projets); case "compte": return parmiEux(S.comptes); case "programme": return parmiEux(S.programmes);
      default: return typeof v === "string" ? v.slice(0, 40) : undefined;
    }
  }
  const cases = (champs, v, S) => Object.fromEntries(Object.entries(champs || {}).map(([k, c]) => [k, valable(c, v[k], S) ?? structuredClone(c.def)]));
  /* Garde seulement les blocs qui existent, avec des cases valables. */
  function propre(l, S, niveau = 0) {
    if (!Array.isArray(l) || niveau > 8) return [];
    return l.filter((b) => b && Object.hasOwn(BLOCS, b.t)).slice(0, 80).map((b) => { const n = { t: b.t, ...cases(BLOCS[b.t].champs, b, S) }; for (const [k] of branches(n)) n[k] = propre(b[k], S, niveau + 1); return n; });
  }
  N.ACTIONS.programme_ecrire = (S, a) => {
    const l = propre(typeof a.blocs === "string" ? JSON.parse(a.blocs) : a.blocs, S), nom = N.nettoyer(a.programme || "").slice(0, 40); if (!l.length || !nom) return null;
    let p = S.programmes.find((x) => N.simple(x.nom) === N.simple(nom)); const neuf = !p; if (neuf) S.programmes.push((p = { id: N.id(), nom, actif: false, heure: "12:00", jours: [...N.TOUS], blocs: [] }));
    p.blocs = l; if (/^([01]\d|2[0-3]):[0-5]\d$/.test(a.heure || "")) { p.heure = a.heure; p.actif = true; } if (a.jours?.length) p.jours = valable({ t: "jours" }, a.jours);
    return neuf ? `J'ai créé l'appel « ${p.nom} ».` : `J'ai réécrit l'appel « ${p.nom} ».`;
  };
  /* Le mode d'emploi des blocs, pour l'IA. */
  function notice() {
    const champ = ([k, c]) => `${k} (${c.t === "choix" || c.t === "cases" ? `${c.t === "cases" ? "liste parmi" : "parmi"} ${Object.keys(c.options).join(", ")}` : { texte: "texte", nombre: `nombre de ${c.min} à ${c.max}`, liste: "liste de textes", jours: "liste, 0 = dimanche", heure: "HH:MM", condition: "condition", mesure: "nom libre", boite: "nom libre" }[c.t] || `identifiant d'un ${c.t}, ou ""`})`;
    const ligne = (nom, d, k) => `- ${nom} : ${d.phrase}${d.champs ? `. Cases : ${Object.entries(d.champs).map(champ).join(" ; ")}` : ""}${k?.length ? `. Listes de blocs : ${k.map(([n, t]) => `${n}${t ? ` (${t})` : ""}`).join(", ")}` : ""}`;
    return `Notice des blocs. Un bloc est un objet { "t": son nom, …ses cases, …ses listes de blocs }. Dans un texte, {prenom}, {jour}, {heure}, {argent}, {fictif}, {faits}, {serie}, {reponse}, {nombre} ou {nom d'une boîte} sont remplacés.\n${Object.entries(BLOCS).map(([t, d]) => ligne(t, d, t === "choix" ? [["c0", "si la première option est choisie"], ["c1", "la deuxième"], ["c2", "et ainsi de suite"]] : branches({ t }))).join("\n")}\n\nConditions du bloc « si », écrites { "k": son nom, …ses cases } :\n${Object.entries(CONDITIONS).map(([k, d]) => ligne(k, d)).join("\n")}`;
  }

  // ---------- Programmes tout faits ----------
  const c = creer;
  const MODELES = {
    soir: { nom: "Appel du soir", heure: "19:00", jours: N.TOUS, aide: "Tes objectifs, tes dépenses, ta journée", blocs: () => [c("dire", { texte: "Salut {prenom}, c'est Fanal. On fait le point sur ta journée." }), c("briefing"), c("objectifs"), c("depenses"), c("nombre"), c("si", { c: { k: "inf", n: 5 }, oui: [c("ouverte", { q: "Qu'est-ce qui n'a pas marché ?", ou: "rate" })], non: [c("ouverte", { q: "Qu'est-ce qui a bien marché ?", ou: "marche" })] }), c("projets"), c("ia"), c("ouverte", { q: "Une chose à ne pas oublier demain ?", ou: "demain" }), c("dire", { texte: "C'est noté. Bonne soirée {prenom} !" }), c("ia_resume")] },
    matin: { nom: "Appel du matin", heure: "08:00", jours: [1, 2, 3, 4, 5], aide: "Court : rappels et priorité du jour", blocs: () => [c("dire", { texte: "Bonjour {prenom}. On est {jour}." }), c("briefing", { quoi: ["hier", "projets", "rappels"] }), c("ouverte", { q: "C'est quoi ta priorité aujourd'hui ?", ou: "journal" }), c("hasard")] },
    dimanche: { nom: "Bilan du dimanche", heure: "18:00", jours: [0], aide: "La semaine, ce qui marche, ce qu'on arrête", blocs: () => [c("dire", { texte: "C'est l'heure du bilan de la semaine {prenom}." }), c("argent", { quoi: "tout" }), c("solde"), c("ouverte", { q: "De quoi es-tu fier cette semaine ?", ou: "fierte" }), c("ouverte", { q: "Qu'est-ce que tu ne referas pas ?", ou: "jamais" }), c("projets"), c("modification"), c("dire", { texte: "Bonne semaine !" })] },
    vide: { nom: "Nouveau programme", heure: "12:00", jours: N.TOUS, aide: "Tu pars de zéro", blocs: () => [c("dire", { texte: "Salut {prenom} !" })] },
  };
  const programme = (m) => { const { nom, heure: h, jours, blocs } = MODELES[m]; return { id: N.id(), nom, actif: m !== "vide", heure: h, jours: [...jours], blocs: blocs() }; };

  racine.Blocs = { FAMILLES, RANGER, CONDITIONS, BLOCS, MAGIQUES, MODELES, creer, branches, propre, notice, executer, appeler, programme, remplacer, demander };
})(globalThis);
