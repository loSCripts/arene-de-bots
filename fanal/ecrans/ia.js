/* L'IA. Elle habite ta boîte privée sur GitHub : le téléphone y dépose un message, Claude y répond avec ton abonnement.
   Pas reliée, en panne ou quota atteint : les blocs posent tes questions préparées, et tes réponses attendent ici qu'elle revienne. */
const Ia = (() => {
  const tel = Pont.tel, ENTREE = "entree", SORTIE = "reponses", attendre = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const reliee = () => E.ia === "prete", limite = () => (S.ia.reprise > Date.now() ? S.ia.reprise : 0), prete = () => reliee() && !limite();

  // ---------- La boîte aux lettres ----------
  let numero = 0, signe = 0, ecriture = Promise.resolve();
  const appeler = (methode, chemin, corps) => new Promise((ok) => { const id = "b" + ++numero, fin = (d) => { clearTimeout(m); off(); ok(d); }, m = setTimeout(() => fin({ code: 0, texte: "" }), 25000), off = Pont.quand("boite", (d) => d.id === id && fin(d)); tel.boite(id, methode, chemin, corps ? JSON.stringify(corps) : ""); });
  const coder = (t) => { let s = ""; for (const o of new TextEncoder().encode(t)) s += String.fromCharCode(o); return btoa(s); };
  const decoder = (t) => new TextDecoder().decode(Uint8Array.from(atob(t.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
  /* Un message à la fois : deux écritures en même temps se gêneraient. « reveil » fait aussi démarrer l'IA. */
  const poster = (m, dossier = "m") => (ecriture = ecriture.then(async () => {
    for (let i = 0; i < 4; i++) {
      const { code } = await appeler("PUT", `contents/${dossier}/${m.id}.json`, { message: m.genre, branch: ENTREE, content: coder(JSON.stringify({ t: Date.now(), ...m })) });
      if ([200, 201, 422].includes(code)) return true; // 422 : il y est déjà
      if ([400, 401, 403, 404].includes(code)) return false;
      await attendre(700 * (i + 1));
    }
    return false;
  }));
  async function lire(id) { const r = await appeler("GET", `contents/r/${id}.json?ref=${SORTIE}`); if (r.code !== 200) return null; try { const x = JSON.parse(decoder(JSON.parse(r.texte).content)); signe = Date.now(); return x; } catch { return null; } }
  async function recevoir(id, ms, pas = 400) { for (const fin = Date.now() + ms; Date.now() < fin; await attendre(pas)) { const r = await lire(id); if (r) return r; } return null; }
  const noterLimite = (r) => { S.ia.reprise = r.reprise; sauver(); tel.reveil(r.reprise + 6e4); return { raison: "limite", reprise: r.reprise }; };
  const traduire = ({ jours_semaine: js, dans_jours: dj, ...a }) => ({ ...a, ...(js?.length ? { jours: js } : dj !== undefined ? { jours: dj } : {}) });

  // ---------- Ce que l'IA reçoit ----------
  const puces = (titre, l) => (l.length ? `${titre} :\n${l.map((x) => "- " + x).join("\n")}` : ""), coller = (...l) => l.filter(Boolean).join("\n\n");
  const objectifDit = (o, j) => { const r = N.reponse(S, o, j), n = N.serie(S, o, j); return `${o.nom} : ${r === undefined ? "pas encore demandé" : o.type === "nombre" ? `${r} sur ${o.cible} ${o.unite}` : r ? "fait" : "pas fait"}${n > 1 ? `, ${n} jours d'affilée` : ""}`; };
  const notesDites = (d) => d.notes.map((n) => (n.question ? `${n.question} ${n.texte}` : n.texte));
  function contexte() {
    const j = N.jourDe(), d = N.jour(S, j), avant = Object.keys(S.jours).filter((k) => k < j && k >= N.decaler(j, -7)).sort(), h = N.horloge.maintenant();
    return coller(`Prénom : ${S.prenom || "inconnu"}. Nous sommes le ${N.enLettres(j, true)} ${j.slice(0, 4)}, il est ${N.heureDite(`${h.getHours()}:${h.getMinutes()}`)}.`,
      puces("Objectifs du jour", N.prevus(S, j).map((o) => objectifDit(o, j))),
      puces("Projets", S.projets.filter((p) => p.etat !== "fini").map((p) => `${p.nom}${p.etat === "pause" ? " (en pause)" : ""}${p.but ? `, but : ${p.but}` : ""}${p.etape ? `, prochaine étape : ${p.etape}` : ""}${p.notes.length ? `, dernière nouvelle : ${p.notes.at(-1).texte.slice(0, 300)}` : ""}`)),
      puces("Rappels en attente", S.rappels.filter((r) => !r.dit).map((r) => `${r.texte} (${N.quandJour(r.jour)})`)), puces("Notes d'aujourd'hui", notesDites(d)),
      puces("Les jours d'avant", avant.map((k) => `${N.enLettres(k, true)}, ${N.bilanJour(S, k).fait} objectifs sur ${N.bilanJour(S, k).prevu}. ${(S.jours[k].resume || notesDites(S.jours[k]).join(" / ")).slice(0, 400)}`)),
      `Argent réel : ${N.montant(N.total(S, L))}. Dépensé aujourd'hui : ${N.montant(N.depenses(S, j))}.${L.etrave?.total ? ` Argent fictif de ses bots de bourse : ${N.montant(L.etrave.gain, "USD", true)} depuis le début.` : ""}`,
      puces("Appels programmés", S.programmes.map((p) => `${p.nom}, ${resumeProgramme(p)}`)));
  }
  const echangeDit = (l) => l.map(([q, t]) => `${q === "fanal" ? "Toi" : q === "moi" ? "Réponse" : q} : ${t}`).join("\n");
  function journee(j) {
    const d = N.jour(S, j), mv = S.mouvements.filter((m) => m.jour === j);
    return coller(`Prénom : ${S.prenom || "inconnu"}. Journée du ${N.enLettres(j, true)}.`, puces("Objectifs", N.prevus(S, j).map((o) => objectifDit(o, j))), puces("Mesures", Object.entries(d.mesures).map(([k, v]) => `${k} : ${v}`)), puces("Notes", notesDites(d)), puces("Argent", mv.map((m) => `${m.quoi} : ${N.montant(m.montant, "EUR", true)}`)), ...d.appels.map((a) => `Appel « ${a.nom} » :\n${echangeDit(a.lignes)}`));
  }
  function annee(a) {
    const r = Recit.annee(S, a), l = (g) => r[g].map((c) => `${N.enLettres(N.jourDe(new Date(c.t)))} : ${c.texte}`);
    return coller(`Prénom : ${S.prenom || "inconnu"}. Année ${a}. ${r.jours} jours racontés, ${r.appels} appels, ${r.fait} objectifs tenus sur ${r.prevu}.`, puces("Objectifs", r.suivi.map((o) => `${o.nom} : ${o.fait} sur ${o.prevu}, plus longue série ${o.serieMax} jours`)), puces("Ce qui a marché", l("marche")), puces("Ce qui n'a pas marché", l("rate")), puces("À ne pas refaire", l("jamais")), puces("Fiertés", l("fierte")),
      puces("Projets", S.projets.map((p) => `${p.nom}, ${p.etat} : ${p.notes.slice(-6).map((n) => n.texte).join(" / ")}`)), r.argent ? `Argent réel : de ${N.montant(r.argent.debut)} à ${N.montant(r.argent.fin)}.` : "", puces("Résumés des journées", Object.keys(S.jours).filter((k) => k.startsWith(String(a)) && S.jours[k].resume).sort().map((k) => `${k} : ${S.jours[k].resume}`))).slice(0, 120000);
  }
  const reglagesDits = () => coller(contexte(), `Appels, en JSON :\n${JSON.stringify(S.programmes.map(({ nom, actif, heure, jours, blocs }) => ({ nom, actif, heure, jours, blocs })))}`, puces("Identifiants à utiliser dans les blocs", [...N.actifs(S).map((o) => `objectif ${o.id} : ${o.nom}`), ...S.projets.map((p) => `projet ${p.id} : ${p.nom}`), ...S.comptes.map((c) => `compte ${c.id} : ${c.nom}`)]), B.notice());
  const message = (x) => ({ id: x.id, ...(x.genre === "resume" ? { genre: "resume", donnees: journee(x.jour) } : x.genre === "bilan" ? { genre: "bilan", donnees: annee(x.annee) } : x.genre === "discussion" ? { genre: "discussion", donnees: coller(contexte(), `Sujet : ${x.sujet}\n${echangeDit(x.reponses)}`) } : { genre: "demande", texte: x.texte, donnees: reglagesDits(), ecrans: S.demandes.findLast((d) => d.etat === "prete")?.version || E.ecrans || "" }) });

  // ---------- Parler pendant un appel ----------
  let session = null;
  const premierBloc = (blocs) => { for (const b of blocs || []) { if (b.t === "ia") return b; for (const [k] of B.branches(b)) { const x = premierBloc(b[k]); if (x) return x; } } return null; };
  function ouvrir(sujet) { const id = "a" + Date.now().toString(36), s = (session = { id, n: 1, t: Date.now(), sujet }); s.premiere = poster({ id: id + "-0", genre: "tour", sujet, contexte: contexte() }, "reveil").then((ok) => (ok ? recevoir(id + "-0", 9e4, 900) : null)); }
  /* Dès que ça sonne : l'IA met une trentaine de secondes à se réveiller, autant que ce soit pendant les premières questions. */
  function reveiller(p) { const b = premierBloc(p.blocs); if (b && prete() && !(session && Date.now() - session.t < 6e5)) ouvrir(b.sujet); }
  /* L'appel est fini ou refusé : elle peut se rendormir. */
  function finir() { if (session) poster({ id: session.id + "-fin", genre: "fin" }); session = null; }
  function verdict(r) { if (r?.etat === "ok") return { texte: r.texte, fin: !!r.fin, actions: (r.actions || []).map(traduire) }; throw r?.etat === "limite" ? noterLimite(r) : { raison: "panne" }; }
  async function preparer(sujet) {
    if (!reliee()) return { ok: false, raison: "absente" };
    if (limite()) return { ok: false, raison: "limite", reprise: limite() };
    if (!session) ouvrir(sujet);
    try { verdict(await session.premiere); return { ok: true }; } catch (e) { return { ok: false, ...e }; }
  }
  async function tour({ sujet, historique, dernier }) {
    if (!session) throw { raison: "panne" };
    if (session.n === 1 && !historique.length && session.sujet === sujet) { session.n++; return verdict(await session.premiere); } // sa première question est déjà prête
    const id = `${session.id}-${session.n++}`, dits = S.jours[N.jourDe()]?.appels.at(-1)?.lignes || [], avant = session.dits ? "" : echangeDit(dits.slice(0, Math.max(0, dits.length - historique.length))); session.dits = true;
    return verdict((await poster({ id, genre: "tour", sujet, historique, dernier, nouveau: !historique.length, appel: avant })) ? await recevoir(id, 45000) : null);
  }

  // ---------- Ce qui attend l'IA, et ce qui en revient ----------
  const attente = () => [...S.file, ...S.demandes.filter((d) => d.etat === "attente")], envoyes = () => attente().filter((x) => x.envoye), JOUR = 864e5;
  let enRoute = false;
  /* Un message sans réponse repart le lendemain, et s'arrête au bout d'une semaine : rien ne reste bloqué. */
  function trier() {
    for (const x of attente()) if (Date.now() - x.t > 7 * JOUR && x.envoye) { if (x.texte) Object.assign(x, { etat: "panne", reponse: "L'IA n'a pas répondu. Tu peux réessayer." }); else S.file.splice(S.file.indexOf(x), 1); } else if (Date.now() - x.envoye > JOUR) x.envoye = 0;
    const i = S.demandes.findLastIndex((d) => d.etat === "prete" && d.version && d.version === E.ecrans); // ces écrans sont en place, avec tout ce qui avait été demandé avant
    S.demandes.forEach((d, k) => { if (k <= i && d.etat === "prete") d.etat = "faite"; });
  }
  /* Envoie ce qui attend, puis range chaque réponse. Si l'application se ferme, la suite se fait à la prochaine ouverture. */
  async function vider() {
    trier(); if (enRoute || !reliee()) return; enRoute = true;
    try {
      for (const x of envoyes()) await ramasser(x);
      if (limite() || !attente().length) return;
      let reveil = 0; const debut = Date.now(), reveiller = async () => { reveil = Date.now(); await poster({ id: "r" + reveil.toString(36), genre: "reprise" }, "reveil"); };
      for (const x of attente()) if (!x.envoye && (await poster(message(x)))) x.envoye = Date.now();
      sauver(); if (Date.now() - signe > 20000) await reveiller(); // sinon, elle vient de répondre : elle est encore là
      while (envoyes().length && Date.now() - debut < 12 * 6e4 && !document.hidden) {
        await attendre(Appel.enCours() ? 9000 : 3000);
        for (const x of envoyes()) if ((await ramasser(x)) === "limite") return;
        if (Date.now() - Math.max(signe, reveil, debut) > (reveil ? 24e4 : 6e4)) await reveiller(); // elle s'était rendormie juste avant
      }
    } finally { enRoute = false; }
  }
  async function ramasser(x) {
    const r = await lire(x.id); if (!r) return "";
    if (r.etat === "limite") { if (r.reprise > Date.now()) { noterLimite(r); return "limite"; } return ""; }
    const d = S.demandes.includes(x) ? x : null, k = S.file.indexOf(x), actions = (r.actions || []).map(traduire); if (k >= 0) S.file.splice(k, 1);
    if (r.etat !== "ok") { if (d) Object.assign(d, { etat: "panne", reponse: "Ça n'a pas marché cette fois. Tu peux réessayer." }); finRange(); return ""; }
    if (d) { d.avant = structuredClone(S.programmes); Object.assign(d, { reponse: r.texte, version: r.version, etat: r.genre === "ecrans" ? "prete" : r.genre === "donnees" ? "faite" : "refusee" }); }
    const faits = actions.filter((a) => !d || a.type !== "modifier_application").map((a) => N.appliquer(S, a)).filter(Boolean); if (d && !faits.length) delete d.avant;
    if (x.genre === "resume") N.jour(S, x.jour).resume = r.texte;
    if (x.genre === "bilan") S.bilansIA[x.annee] = r.texte;
    if (x.genre === "discussion") N.jour(S, N.jourDe(new Date(x.t))).notes.push({ t: Date.now(), texte: r.texte, question: "L'IA a lu tes réponses" });
    finRange(d ? (d.etat === "prete" ? "Ta modification est prête à installer." : d.etat === "faite" ? "Ta demande est faite." : "") : { resume: "L'IA a résumé ta journée.", bilan: "L'IA a écrit son bilan de l'année.", discussion: "L'IA a lu tes réponses." }[x.genre]); return "";
  }
  function finRange(mot) { enregistrer(); rafraichir(); if (mot && !Appel.ouvert()) bulle(mot); }
  /* Le regard de l'IA sur l'année, demandé une seule fois, quand la capsule peut s'ouvrir. */
  function bilan(a) { if (reliee() && !S.bilansIA[a] && !S.file.some((x) => x.genre === "bilan" && x.annee === a)) { S.file.push({ id: N.id(), t: Date.now(), genre: "bilan", annee: a }); sauver(); vider(); } }
  function modifier(texte) { S.demandes.push({ id: N.id(), t: Date.now(), texte: N.nettoyer(texte), etat: "attente" }); sauver(); dessiner(); vider(); }

  // ---------- L'écran ----------
  const CLE = "https://github.com/settings/personal-access-tokens/new?name=Fanal&description=La+boite+aux+lettres+de+Fanal&expires_in=366&contents=write";
  const jusqua = () => { const d = new Date(limite()), q = N.quandJour(N.jourDe(d)), h = N.heureDite(`${d.getHours()}:${d.getMinutes()}`); return q === "aujourd'hui" ? `jusqu'à ${h}` : q === "demain" ? `jusqu'à demain, ${h}` : `jusqu'au ${q} à ${h}`; };
  const ETATS = { attente: "En attente", prete: "Prête à installer", faite: "Faite", refusee: "Impossible", panne: "Pas réussie" };
  function relier() {
    let off; feuille("Relier l'IA", (fermer) => {
      const s = el("input", { type: "password", autocomplete: "off", placeholder: "github_pat_…" }), dit = el("p", { class: "doux", role: "status" }), b = el("button", { type: "submit", class: "bouton large" }, "Relier");
      off = Pont.quand("boite-reliee", (erreur) => { b.disabled = false; if (erreur) { dit.textContent = erreur; return; } fermer(); E = Pont.etat(); dessiner(); bulle("L'IA est reliée."); vider(); });
      return [el("ol", { class: "etapes" }, ["Ouvre GitHub avec le bouton : le nom et le droit sont déjà remplis.", "Dans « Repository access », choisis « Only select repositories », puis « fanal-boite ».", "Appuie sur « Generate token » et copie la clé.", "Colle-la ici."].map((x) => el("li", {}, x))), bouton("Ouvrir GitHub", () => tel.ouvrir(CLE), { classe: "bouton second large" }),
        el("form", { onsubmit: (e) => { e.preventDefault(); const v = s.value.trim(); if (!/^github_pat_\w{20,}$/.test(v)) { dit.textContent = "La clé commence par « github_pat_ »."; return; } b.disabled = true; dit.textContent = "Je vérifie…"; tel.cle("github", v); s.value = ""; } }, champ("Ta clé", s, "Elle est chiffrée dans ton téléphone. Elle n'ouvre que cette boîte."), dit, b)];
    }, { classe: "haute", fermee: () => off() });
  }
  const annuler = (d) => bouton("Annuler ce changement", () => { for (const a of d.avant) { const p = S.programmes.find((x) => x.id === a.id); if (p) Object.assign(p, structuredClone(a)); else S.programmes.push(structuredClone(a)); } S.programmes = S.programmes.filter((p) => d.avant.some((a) => a.id === p.id)); delete d.avant; d.reponse = "Annulé."; sauver(); dessiner(); bulle("Tes appels sont comme avant."); }, { classe: "bouton lien" });
  let brouillon = ""; // la demande en cours d'écriture, gardée si l'écran est redessiné
  function ecran() {
    const zone = el("textarea", { rows: 3, maxlength: 1500, oninput: (e) => { brouillon = e.target.value; }, "aria-label": "Ce que tu veux changer", placeholder: "Ajoute un appel le matin qui me demande ma priorité" }), l = [...S.demandes].reverse().slice(0, 20), deja = S.jours[N.jourDe()]; zone.value = brouillon;
    return [tete("L'IA", { retour: true }),
      ...(reliee() ? [el("div", { class: "resume" }, icone("ia"), el("p", {}, limite() ? `Ton quota est atteint ${jusqua()}. Je garde tout, et je le traite dès qu'il revient.` : "Reliée. Je discute avec toi pendant l'appel, je résume tes journées et je modifie l'application à ta demande."))]
        : [el("p", { class: "intro" }, "Sans elle, Fanal t'appelle et pose toutes tes questions. Avec elle, il discute, résume tes journées et modifie l'application à ta demande."), bouton("Relier l'IA", relier, { classe: "bouton large" })]),
      section("Demander une modification", null, el("form", { class: "demander", onsubmit: (e) => { e.preventDefault(); const v = zone.value.trim(); if (v.length < 4) return zone.focus(); brouillon = ""; zone.blur(); modifier(v); bulle(reliee() ? "C'est parti. Je te préviens quand c'est prêt." : "C'est noté. Relie l'IA pour qu'elle s'en occupe."); } }, zone, el("button", { type: "submit", class: "bouton second large" }, "Envoyer"))),
      l.length ? section("Mes demandes", null, el("ul", { class: "demandes" }, l.map((d) => el("li", {}, el("p", {}, d.texte), el("small", { class: d.etat }, `${d.etat === "attente" && d.envoye ? "L'IA y travaille" : ETATS[d.etat] || ETATS.attente}, ${N.quandJour(N.jourDe(new Date(d.t)))}`), d.reponse ? el("p", { class: "doux" }, d.reponse) : null,
        d.etat === "prete" ? bouton("Installer", () => { enregistrer(); bulle("Installation…"); tel.installer("ia"); }) : null, d.etat === "panne" ? bouton("Réessayer", () => { Object.assign(d, { id: N.id(), etat: "attente", envoye: 0, reponse: "" }); sauver(); dessiner(); vider(); }, { classe: "bouton second" }) : null, d.avant && d.etat === "faite" ? annuler(d) : null)))) : null,
      E.ecransAvant ? bouton("Revenir aux écrans d'avant", () => tel.ecrans("avant"), { classe: "bouton second large" }) : null,
      !reliee() && deja?.notes.length ? section("En attendant", null, el("p", { class: "doux" }, "Tu peux envoyer ta journée à l'application Claude toi-même."), bouton("Envoyer ma journée", () => tel.partager(`Voici ma journée. Dis-moi ce que tu en retiens, et propose-moi une seule chose à améliorer.\n\n${journee(N.jourDe())}`), { icone: "partage", classe: "bouton second" })) : null,
      reliee() ? section("Ce qu'elle reçoit", null, el("p", { class: "doux" }, "Ta journée, tes objectifs, tes projets, tes notes de la semaine et le total de ton argent. Ils passent par ta boîte privée sur GitHub, sont lus par Claude, puis effacés de la boîte."), bouton("Ne plus relier l'IA", () => confirmer("Ne plus relier l'IA ?", "La clé sera effacée de ton téléphone. Fanal continue de t'appeler, avec tes questions préparées.", "Effacer la clé", () => { tel.cle("github", ""); }), { icone: "poubelle", classe: "bouton lien rouge" })) : null];
  }
  const reglages = () => section("L'IA", null, el("ul", { class: "liste" }, el("li", {}, el("button", { type: "button", class: "ligne", onclick: () => aller("ia") }, icone("ia"), el("span", { class: "ligne-corps" }, el("strong", {}, reliee() ? "Reliée" : "Pas encore reliée"), el("small", {}, S.demandes.some((d) => d.etat === "prete") ? "Une modification est prête" : "Discuter, résumer, modifier l'application")), icone("suite", "i fin")))));
  return { reliee, prete, limite, preparer, tour, reveiller, finir, vider, bilan, modifier, ecran, reglages };
})();
