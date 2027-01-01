/* L'IA. Elle habite ta boîte privée sur GitHub : le téléphone y dépose un message, Claude y répond avec ton abonnement.
   Elle te pose des questions et modifie l'application, mais ne lit jamais ta journée.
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
  /* Le moment, et ce que tu lui réponds. Jamais tes notes, tes objectifs, tes projets, ton argent, ton prénom, ni le reste de l'appel : ta journée reste dans ton téléphone. */
  const puces = (titre, l) => (l.length ? `${titre} :\n${l.map((x) => "- " + x).join("\n")}` : ""), coller = (...l) => l.filter(Boolean).join("\n\n");
  const moment = () => { const j = N.jourDe(), h = N.horloge.maintenant(); return `Nous sommes le ${N.enLettres(j, true)} ${j.slice(0, 4)}, il est ${N.heureDite(`${h.getHours()}:${h.getMinutes()}`)}.`; };
  const echangeDit = (l) => l.map(([q, t]) => `${q === "fanal" ? "Toi" : q === "moi" ? "Réponse" : q} : ${t}`).join("\n");
  /* Pour une modification : le déroulé de tes appels, et seulement les noms dont ta demande parle (« mes objectifs » les donne tous). */
  const VIDES = new Set(["les", "des", "mes", "tes", "ses", "une", "aux", "par", "pour", "dans", "avec", "sur", "que", "qui", "pas", "est", "mon", "ton", "son", "tous", "tout", "plus", "fois", "jour", "jours", "faire"]);
  const utiles = (t) => N.simple(t).split(/[^a-z0-9]+/).filter((m) => m.length > 2 && !VIDES.has(m)).map((m) => m.replace(/[sx]$/, ""));
  function reglagesDits(demande) {
    const dits = new Set(utiles(demande)), cites = (l, nom) => (new RegExp(`\\b${nom}s\\b`).test(N.simple(demande)) ? l : l.filter((x) => utiles(x.nom).some((m) => dits.has(m)))).map((x) => `${nom} ${x.id} : ${x.nom}`);
    return coller(moment(), `Appels, en JSON :\n${JSON.stringify(S.programmes.map(({ nom, actif, heure, jours, blocs }) => ({ nom, actif, heure, jours, blocs })))}`, puces("Identifiants à utiliser dans les blocs", [...cites(N.actifs(S), "objectif"), ...cites(S.projets, "projet"), ...cites(S.comptes, "compte")]), B.notice());
  }
  const message = (x) => ({ id: x.id, ...(x.genre === "discussion" ? { genre: "discussion", donnees: coller(moment(), `Sujet : ${x.sujet}\n${echangeDit(x.reponses)}`) } : { genre: "demande", texte: x.texte, donnees: reglagesDits(x.texte), ecrans: S.demandes.findLast((d) => d.etat === "prete")?.version || E.ecrans || "" }) });

  // ---------- Parler pendant un appel ----------
  let session = null;
  const premierBloc = (blocs) => { for (const b of blocs || []) { if (b.t === "ia") return b; for (const [k] of B.branches(b)) { const x = premierBloc(b[k]); if (x) return x; } } return null; };
  function ouvrir(sujet) { const id = "a" + Date.now().toString(36), s = (session = { id, n: 1, t: Date.now(), sujet }); s.premiere = poster({ id: id + "-0", genre: "tour", sujet, contexte: moment() }, "reveil").then((ok) => (ok ? recevoir(id + "-0", 9e4, 900) : null)); }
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
    const id = `${session.id}-${session.n++}`;
    return verdict((await poster({ id, genre: "tour", sujet, historique, dernier, nouveau: !historique.length })) ? await recevoir(id, 45000) : null);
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
    if (x.genre === "discussion") N.jour(S, N.jourDe(new Date(x.t))).notes.push({ t: Date.now(), texte: r.texte, question: "L'IA a lu tes réponses" });
    finRange(d ? (d.etat === "prete" ? "Ta modification est prête à installer." : d.etat === "faite" ? "Ta demande est faite." : "") : "L'IA a lu tes réponses."); return "";
  }
  function finRange(mot) { enregistrer(); rafraichir(); if (mot && !Appel.ouvert()) bulle(mot); }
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
    const zone = el("textarea", { rows: 3, maxlength: 1500, oninput: (e) => { brouillon = e.target.value; }, "aria-label": "Ce que tu veux changer", placeholder: "Ajoute un appel le matin qui me demande ma priorité" }), l = [...S.demandes].reverse().slice(0, 20); zone.value = brouillon;
    return [tete("L'IA", { retour: true }),
      ...(reliee() ? [el("div", { class: "resume" }, icone("ia"), el("p", {}, limite() ? `Ton quota est atteint ${jusqua()}. Je garde tout, et je le traite dès qu'il revient.` : "Reliée. Je te pose des questions pendant l'appel, et je modifie l'application à ta demande."))]
        : [el("p", { class: "intro" }, "Sans elle, Fanal t'appelle et pose toutes tes questions. Avec elle, il discute avec toi et modifie l'application à ta demande."), bouton("Relier l'IA", relier, { classe: "bouton large" })]),
      section("Demander une modification", null, el("form", { class: "demander", onsubmit: (e) => { e.preventDefault(); const v = zone.value.trim(); if (v.length < 4) return zone.focus(); brouillon = ""; zone.blur(); modifier(v); bulle(reliee() ? "C'est parti. Je te préviens quand c'est prêt." : "C'est noté. Relie l'IA pour qu'elle s'en occupe."); } }, zone, el("button", { type: "submit", class: "bouton second large" }, "Envoyer"))),
      l.length ? section("Mes demandes", null, el("ul", { class: "demandes" }, l.map((d) => el("li", {}, el("p", {}, d.texte), el("small", { class: d.etat }, `${d.etat === "attente" && d.envoye ? "L'IA y travaille" : ETATS[d.etat] || ETATS.attente}, ${N.quandJour(N.jourDe(new Date(d.t)))}`), d.reponse ? el("p", { class: "doux" }, d.reponse) : null,
        d.etat === "prete" ? bouton("Installer", () => { enregistrer(); bulle("Installation…"); tel.installer("ia"); }) : null, d.etat === "panne" ? bouton("Réessayer", () => { Object.assign(d, { id: N.id(), etat: "attente", envoye: 0, reponse: "" }); sauver(); dessiner(); vider(); }, { classe: "bouton second" }) : null, d.avant && d.etat === "faite" ? annuler(d) : null)))) : null,
      E.ecransAvant ? bouton("Revenir aux écrans d'avant", () => tel.ecrans("avant"), { classe: "bouton second large" }) : null,
      section("Ta vie privée", null, el("p", { class: "doux" }, "L'IA ne lit pas ta journée. Tes notes, tes objectifs, tes projets et ton argent restent dans ton téléphone."),
        el("p", { class: "doux" }, "Elle reçoit seulement ce que tu réponds à ses questions, et tes demandes de modification, avec le déroulé de tes appels et les noms que tu cites. Ces messages passent par ta boîte privée sur GitHub, puis ils sont effacés."),
        reliee() ? bouton("Ne plus relier l'IA", () => confirmer("Ne plus relier l'IA ?", "La clé sera effacée de ton téléphone. Fanal continue de t'appeler, avec tes questions préparées.", "Effacer la clé", () => { tel.cle("github", ""); }), { icone: "poubelle", classe: "bouton lien rouge" }) : null)];
  }
  const reglages = () => section("L'IA", null, el("ul", { class: "liste" }, el("li", {}, el("button", { type: "button", class: "ligne", onclick: () => aller("ia") }, icone("ia"), el("span", { class: "ligne-corps" }, el("strong", {}, reliee() ? "Reliée" : "Pas encore reliée"), el("small", {}, S.demandes.some((d) => d.etat === "prete") ? "Une modification est prête" : "Poser des questions, modifier l'application")), icone("suite", "i fin")))));
  return { reliee, prete, limite, preparer, tour, reveiller, finir, vider, modifier, ecran, reglages };
})();
