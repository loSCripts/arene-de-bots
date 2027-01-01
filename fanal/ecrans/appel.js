/* L'écran d'appel : il sonne, il parle, il écoute, et il montre toujours des boutons au cas où la voix ne passe pas. */
const Appel = (() => {
  const tel = Pont.tel, minutes = (ms) => { const s = Math.floor(ms / 1000); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
  let ecran = null, couper = null, relancer = null, micro = true, horloge = 0, pause = null, enCours = null;

  const mode = (m) => { if (ecran) ecran.dataset.mode = m; };
  function ouvrir(p) {
    fermer(); $("dialog[open]")?.fermer?.();
    ecran = el("section", { id: "appel", role: "dialog", "aria-modal": "true", "aria-label": "Appel de Fanal", tabindex: "-1" }, gerbe("50%", "34%", 46, 300, (x, y) => (Math.hypot(x, y) < 120 ? -1 : y > 90 ? 0 : 1), 7),
      el("header", { class: "appel-haut" }, el("span", {}, p.nom), el("time", {})),
      el("button", { class: "appel-lanterne", type: "button", "aria-label": "Couper la parole", onclick: () => ecran.dataset.mode === "parle" && voix.taire() }, lanterne(1, "grande"), el("span", { class: "onde" }), el("span", { class: "onde" })),
      el("div", { class: "appel-dit" }, el("p", { class: "appel-texte", "aria-live": "polite" }), el("p", { class: "appel-moi" })), el("div", { class: "appel-reponses" }), el("div", { class: "appel-bas" }));
    document.body.append(ecran); document.body.classList.add("en-appel"); ecran.focus();
  }
  function fermer() { clearInterval(horloge); if (ecran) tel.appel("range"); ecran?.remove(); ecran = null; document.body.classList.remove("en-appel"); }
  const texte = (t) => { const p = $(".appel-texte", ecran); p.textContent = typo(t); p.classList.toggle("long", t.length > 90); };
  const moi = (t) => { $(".appel-moi", ecran).textContent = t ? `« ${t} »` : ""; };
  const reponses = (...x) => $(".appel-reponses", ecran).replaceChildren(...x.flat().filter(Boolean));
  const bas = (...x) => $(".appel-bas", ecran).replaceChildren(...x.filter(Boolean));
  const gros = (k, nom, classe, f) => el("button", { type: "button", class: "gros " + classe, onclick: f }, el("span", { class: "gros-rond" }, icone(k)), el("span", {}, nom));

  // ---------- Il sonne ----------
  function sonner(p) {
    Ia.reveiller(p); ouvrir(p); mode("sonne"); texte("Fanal t'appelle"); moi(""); $(".appel-moi", ecran).textContent = p.nom;
    bas(gros("tel", "Refuser", "rouge raccroche", () => { tel.appel("refuse"); Ia.finir(); fermer(); }), gros("horloge", "Dans 10 min", "gris", () => { tel.rappeler(p.id, 10); tel.appel("refuse"); Ia.finir(); fermer(); bulle("Je te rappelle dans 10 minutes."); }), gros("tel", "Répondre", "bleu", () => commencer(p)));
  }

  // ---------- Parler et écouter ----------
  let phrase = 0;
  const voix = {
    async dire(t) {
      if (pause) await pause;
      if (!ecran) return;
      mode("parle"); texte(t); moi(""); reponses(); const n = "p" + phrase++;
      await new Promise((ok) => { let off; const fin = () => { off(); clearTimeout(m); couper = null; ok(); }, m = setTimeout(fin, E.parole ? 5000 + t.length * 130 : 700 + t.length * 48); off = Pont.quand("dit", (i) => i === n && fin()); couper = relancer = fin; if (E.parole) tel.dire(n, t); });
    },
    pause: (ms) => new Promise((ok) => { mode("attend"); const m = setTimeout(ok, ms); couper = relancer = () => { clearTimeout(m); couper = null; ok(); }; }),
    taire() { tel.taire(); tel.silence(); couper?.(); },
    async entendre(q) {
      if (pause) await pause;
      if (!ecran) return null;
      const r = await new Promise((ok) => {
        let fini = false, vides = 0, attente, fin; const morceaux = [], off = [], ecoute = micro && E.micro && E.ecoute;
        const rendre = (x) => { if (fini) return; fini = true; clearTimeout(attente); clearTimeout(fin); off.forEach((f) => f()); tel.silence(); couper = null; ok(x); };
        couper = () => rendre(null); relancer = () => rendre({ repeter: true });
        const ecouter = () => { if (!fini) { mode("ecoute"); tel.ecouter(q.genre); } };
        poser(q, rendre, () => { vides = -99; clearTimeout(attente); clearTimeout(fin); tel.silence(); mode("attend"); });
        fin = setTimeout(() => rendre(null), ecoute ? 45000 : 120000); // personne : on continue sans bloquer
        if (!ecoute) { mode("attend"); return; }
        off.push(Pont.quand("entendu", (d) => {
          if (fini || vides < 0) return;
          if (d.partiel) { clearTimeout(attente); clearTimeout(fin); moi([...morceaux, d.texte].join(" ")); return; }
          if (d.texte) { morceaux.push(d.texte); moi(morceaux.join(" ")); if (!q.long || N.controle(morceaux.join(" "))) return rendre({ texte: morceaux.join(" ") }); attente = setTimeout(() => rendre({ texte: morceaux.join(" ") }), 1700); return ecouter(); }
          if (morceaux.length) return rendre({ texte: morceaux.join(" ") });
          if (d.erreur === "micro" || d.erreur === "service") { E = Pont.etat(); mode("attend"); vides = -99; return; } // pas d'écoute possible : les boutons restent
          if (++vides >= 2) rendre(null); else ecouter();
        }));
        ecouter();
      });
      reponses(); if (r?.texte) moi(r.texte); return r;
    },
  };
  /* Les boutons de réponse, selon la question. */
  function poser(q, rendre, ecrire) {
    const dit = (t, i) => () => { moi(t); rendre({ texte: t, i, bouton: true }); };
    const zone = el("form", { class: "appel-ecrire", onsubmit: (e) => { e.preventDefault(); const v = $("input", zone).value.trim(); if (v) rendre({ texte: v }); } }, el("input", { type: "text", inputmode: q.genre === "nombre" ? "decimal" : "text", placeholder: q.genre === "nombre" ? "Un nombre" : "Écris ta réponse", "aria-label": "Ta réponse écrite", autocomplete: "off", onfocus: ecrire }), el("button", { type: "submit", class: "rond plein", "aria-label": "Envoyer" }, icone("suite")));
    const libre = q.genre === "texte" || q.genre === "nombre" || q.genre === "ouinon-ou-somme"; zone.hidden = libre && E.micro && E.ecoute && micro && q.genre !== "nombre";
    if (!libre) zone.hidden = true;
    reponses(q.genre.startsWith("ouinon") ? el("div", { class: "oui-non" }, el("button", { type: "button", class: "non", onclick: dit("Non") }, "Non"), el("button", { type: "button", class: "oui", onclick: dit("Oui") }, "Oui")) : null,
      q.genre === "choix" ? el("div", { class: "appel-choix" }, q.choix.map((c, i) => el("button", { type: "button", onclick: dit(c, i) }, c))) : null, zone);
    bas(rond("clavier", "Écrire ma réponse", () => { zone.hidden = false; $("input", zone).focus(); }), el("button", { type: "button", class: "passer", onclick: () => rendre({ passer: true }) }, "Passer"),
      E.micro && E.ecoute ? el("button", { type: "button", class: "rond", "aria-label": "Micro", "aria-pressed": String(micro), onclick: () => { micro = !micro; rendre({ repeter: true }); } }, icone("micro")) : null, rond("tel", "Raccrocher", () => raccrocher(), { classe: "rouge raccroche" }));
  }

  /* Pendant que l'IA réfléchit : un petit mot, et la flamme respire. Raccrocher coupe l'attente. */
  let abandonner = null, dernierMot = 0; const MOTS = ["D'accord.", "Je vois.", "Hmm.", "Ok.", "Je réfléchis."];
  async function patienter(travail, mot) {
    if (!ecran) throw { raison: "arret" };
    mode("pense"); reponses(); const arret = new Promise((_, non) => (abandonner = () => non({ raison: "arret" }))), fini = Promise.race([travail, arret]); let la = false; fini.then(() => (la = true), () => (la = true));
    await Promise.race([fini.catch(() => {}), new Promise((ok) => setTimeout(ok, 700))]);
    if (!la && ecran && !pause) { await voix.dire(mot || MOTS[(dernierMot = (dernierMot + 1 + Math.floor(Math.random() * (MOTS.length - 1))) % MOTS.length)]); if (!la) mode("pense"); }
    try { return await fini; } finally { abandonner = null; }
  }
  const ia = { ...Ia, preparer: (s) => (Ia.prete() ? patienter(Ia.preparer(s), "Une seconde, je me connecte.").catch(() => ({ ok: false, raison: "panne" })) : Ia.preparer(s)), tour: (o) => patienter(Ia.tour(o)) };

  // ---------- L'appel ----------
  const raccrocher = () => { B.appeler.arreter?.("raccroche"); abandonner?.(); };
  async function commencer(p, o = {}) {
    if (enCours) return; E = Pont.etat(); Ia.reveiller(p); ouvrir(p); tel.appel(o.essai ? "essai" : "decroche"); const debut = Date.now(); micro = true;
    horloge = setInterval(() => { if (ecran) $("time", ecran).textContent = minutes(Date.now() - debut); }, 500);
    bas(rond("tel", "Raccrocher", raccrocher, { classe: "rouge raccroche" }));
    let r; enCours = p; const avant = JSON.stringify(S);
    try { r = await B.appeler(S, p, { voix, ia, tel: { vibrer: () => tel.vibrer(), son: (s) => tel.son(s), prevenir: (t, n) => tel.prevenir(t, n) }, L: () => L, sauver: o.essai ? () => {} : sauver, essai: o.essai }); }
    finally { enCours = null; tel.taire(); tel.silence(); tel.appel("fin"); Ia.finir(); }
    if (o.essai) { S = N.reparer(JSON.parse(avant)); }
    if (r.plusTard && !o.essai) tel.rappeler(p.id, r.plusTard);
    if (r.aOuvrir && !o.essai && r.etat === "fini") tel.ouvrir(r.aOuvrir);
    if (!o.essai) Ia.vider();
    if (o.essai || r.etat === "reporte" || !r.lignes.length) { fermer(); dessiner(); if (r.plusTard) bulle(`Je te rappelle dans ${r.plusTard} minutes.`); else if (o.essai) bulle("Essai fini. Rien n'a été enregistré."); return; }
    resume(r, Date.now() - debut);
  }
  function resume(r, ms) {
    const b = N.bilanJour(S), j = N.jourDe(), notes = r.lignes.filter((l) => l[0] === "moi").length;
    clearInterval(horloge); mode("fini"); $("time", ecran).textContent = ""; texte(b.prevu && b.fait === b.prevu ? "Journée parfaite" : "C'est noté"); moi(""); $(".appel-moi", ecran).textContent = `Appel de ${minutes(ms)}, ${notes} réponse${notes > 1 ? "s" : ""}`;
    reponses(el("ul", { class: "appel-bilan" }, b.prevu ? el("li", {}, losange(b.fait / b.prevu), el("span", {}, `${b.fait} objectif${b.fait > 1 ? "s" : ""} sur ${b.prevu}`)) : null, r.changements.slice(0, 6).map((c) => el("li", {}, icone("coche"), el("span", {}, c.texte))), S.file.length && Ia.reliee() ? el("li", {}, icone("ia"), el("span", {}, "L'IA lira seulement tes réponses à ses questions.")) : null));
    bas(bouton("Voir ma journée", () => { fermer(); aller("jour/" + j); }, { classe: "bouton second" }), bouton("Terminé", () => { fermer(); aller("accueil"); }));
  }
  /* Un vrai appel téléphonique arrive, ou l'application passe derrière : on attend. */
  Pont.quand("pause", () => {
    if (!enCours || pause || !ecran) return;
    let reprendre; pause = new Promise((ok) => (reprendre = ok)); const suite = relancer;
    const finir = (oui) => { v.remove(); pause = null; reprendre(); if (oui) suite?.(); else raccrocher(); };
    const v = el("div", { class: "en-pause" }, el("p", {}, "Appel en pause"), bouton("Reprendre", () => finir(true)), bouton("Raccrocher", () => finir(false), { classe: "bouton second" }));
    tel.taire(); tel.silence(); ecran.append(v);
  });
  Pont.quand("fini", () => { if (!enCours) { Ia.finir(); fermer(); } }); // plus personne au bout du fil : refusé dans la notification, ou sonnerie finie
  Pont.quand("raccroche", () => enCours && raccrocher());
  Pont.quand("volume", (v) => ecran?.style.setProperty("--volume", v));
  return { sonner, commencer, enCours: () => !!enCours, ouvert: () => !!ecran, fermer: () => { if (!enCours) fermer(); }, raccrocher };
})();
