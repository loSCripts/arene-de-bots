/* La capsule de l'année et les bilans : tes chiffres et tes mots, racontés carte par carte. */
const Recit = (() => {
  const pct = (x) => `${Math.round(x * 100)} %`, un = (n, s, p = s + "s") => `${N.nombreDit(n)} ${n > 1 ? p : s}`, moisDit = (m) => N.MOIS[+m.slice(5) - 1];
  const grand = (chiffre, texte, classe = "") => el("div", { class: "carte-chiffre " + classe }, el("strong", {}, chiffre), el("p", {}, texte));
  const citations = (l) => el("ul", { class: "citations" }, [...l].sort((a, b) => b.texte.length - a.texte.length).slice(0, 5).sort((a, b) => a.t - b.t).map((c) => el("li", {}, el("p", {}, c.texte), el("span", {}, N.enLettres(N.jourDe(new Date(c.t)), true)))));
  /* Les cartes d'un récit. Une carte sans contenu n'est jamais montrée. */
  function cartes(r, titre, texteIA) {
    const l = [["", el("div", { class: "carte-titre" }, lanterne(1, "grande"), el("h2", {}, titre), el("p", {}, r.jours ? `${un(r.jours, "jour raconté", "jours racontés")}, ${un(r.appels, "appel")}` : "Rien n'a encore été raconté"))]];
    if (r.appels) l.push(["Nos appels", grand(N.nombreDit(r.appels), `appel${r.appels > 1 ? "s" : ""}, ${un(r.minutes, "minute")} à se parler et ${un(r.reponses, "réponse")} de toi.`)]);
    if (r.taux !== null) l.push(["Tes objectifs", [grand(pct(r.taux), `d'objectifs tenus : ${N.nombreDit(r.fait)} sur ${N.nombreDit(r.prevu)}.${r.meilleurMois ? ` Ton meilleur mois : ${moisDit(r.meilleurMois.mois)}, avec ${pct(r.meilleurMois.taux)}.` : ""}`), el("ul", { class: "barres" }, r.suivi.slice(0, 6).map((o) => el("li", {}, el("span", {}, o.nom), el("i", {}, el("b", { style: `width:${Math.round((o.fait / o.prevu) * 100)}%` })), el("em", {}, pct(o.fait / o.prevu)))))]]);
    const s = [...r.suivi].sort((a, b) => b.serieMax - a.serieMax)[0]; if (s?.serieMax > 2) l.push(["Ta plus longue série", grand(un(s.serieMax, "jour"), `d'affilée pour « ${s.nom} ».`)]);
    if (r.marche.length) l.push(["Ce qui a marché", citations(r.marche)]); if (r.fierte.length) l.push(["Tes fiertés", citations(r.fierte)]); if (r.rate.length) l.push(["Ce qui n'a pas marché", citations(r.rate)]); if (r.jamais.length) l.push(["À ne pas refaire", citations(r.jamais)]);
    if (r.argent && (r.depense || r.recu || r.argent.debut !== r.argent.fin)) { const d = r.argent.fin - r.argent.debut; l.push(["Ton argent réel", [grand(N.montant(d, "EUR", true), `Tu es passé de ${N.montant(r.argent.debut)} à ${N.montant(r.argent.fin)}.`, etat(d)), r.categories.length ? el("ul", { class: "barres" }, r.categories.slice(0, 5).map(([c, n]) => el("li", {}, el("span", {}, c), el("i", {}, el("b", { style: `width:${Math.round((n / r.categories[0][1]) * 100)}%` })), el("em", {}, N.montant(n))))) : null]]); }
    if (r.pub) l.push(["Tes sites", grand(N.montant(r.pub, "USD"), "rapportés par Adsterra.")]);
    if (r.projets.finis.length || r.projets.enCours.length) l.push(["Tes projets", el("div", { class: "carte-liste" }, r.projets.finis.length ? [el("h3", {}, "Finis"), el("ul", {}, r.projets.finis.map((p) => el("li", {}, losange(1), p)))] : null, r.projets.enCours.length ? [el("h3", {}, "En cours"), el("ul", {}, r.projets.enCours.map((p) => el("li", {}, losange(0.4), p)))] : null)]);
    if (r.message.length) l.push(["Tes messages à toi-même", citations(r.message)]); if (texteIA) l.push(["Le regard de l'IA", el("p", { class: "carte-ia" }, texteIA)]);
    l.push(["", el("div", { class: "carte-titre" }, lanterne(1, "grande"), el("h2", {}, "À toi d'écrire la suite"), el("p", {}, "Garde ce qui a marché. Laisse le reste ici."))]);
    return l;
  }
  /* Montre les cartes en plein écran : toucher à droite avance, à gauche recule. */
  function jouer(r, titre, o = {}) {
    const l = cartes(r, titre, o.ia); let k = 0; const zone = el("div", { class: "recit-carte" }), barre = el("div", { class: "recit-barre", "aria-hidden": "true" }, l.map(() => el("i")));
    const d = el("dialog", { class: "recit", "aria-label": titre }, gerbe("88%", "17%", 30, 190, (x, y) => (y < -40 || y > 120 || x < -190 ? -1 : 1), 23), barre, el("div", { class: "recit-haut" }, el("span", {}, o.exemple ? "Exemple, avec de fausses données" : titre), rond("croix", "Fermer", () => fermer())), zone, el("button", { type: "button", class: "recit-gauche", "aria-label": "Carte précédente", onclick: () => aller(-1) }), el("button", { type: "button", class: "recit-droite", "aria-label": "Carte suivante", onclick: () => aller(1) }));
    const fermer = () => { d.close(); d.remove(); }; d.fermer = fermer;
    const aller = (n) => { if (k + n >= l.length) return fermer(); k = Math.max(0, k + n); zone.replaceChildren(...[l[k][0] ? el("h2", {}, l[k][0]) : null, l[k][1]].flat().filter(Boolean)); zone.classList.remove("entre"); void zone.offsetWidth; zone.classList.add("entre"); [...barre.children].forEach((b, i) => b.classList.toggle("vu", i <= k)); };
    d.addEventListener("cancel", (e) => { e.preventDefault(); fermer(); }); d.addEventListener("keydown", (e) => { if (e.key === "ArrowRight") aller(1); if (e.key === "ArrowLeft") aller(-1); }); document.body.append(d); d.showModal(); aller(0);
  }
  /* Une année inventée, pour montrer à quoi ressemblera la capsule. Elle ne touche jamais tes données. */
  function exemple() {
    const X = N.neuf(new Date(2027, 0, 1, 12)), h = hasard(42); X.objectifs = [["p", "20 pompes", 0.82], ["l", "Lire 10 pages", 0.61], ["s", "Avancer sur mon site", 0.7]].map(([i, nom, t]) => ({ id: i, nom, type: "ouinon", jours: N.TOUS, cree: "2027-01-01", t }));
    let reel = 320; for (let j = "2027-01-01"; j <= "2027-12-31"; j = N.decaler(j, 1)) { const a = N.jour(X, j), m = +j.slice(5, 7); if (h() < 0.12) continue; for (const o of X.objectifs) a.faits[o.id] = h() < o.t - 0.15 + m * 0.02; a.appels.push({ debut: 0, fin: 1.2e5 + h() * 2e5, lignes: Array.from({ length: 6 }, () => ["moi", "oui"]) }); reel += (h() - 0.42) * 14; X.releves[j] = { reel: Math.round(reel * 100) / 100 }; if (h() < 0.5) X.mouvements.push({ id: j, jour: j, montant: -Math.round(400 + h() * 2600) / 100, categorie: ["Courses", "Restos", "Transport", "Business", "Loisirs"][Math.floor(h() ** 1.6 * 5)] }); }
    const c = (g, j, texte) => X.capsule.push({ genre: g, t: N.lire(j).getTime(), texte });
    c("marche", "2027-02-11", "Travailler le matin, téléphone dans une autre pièce."); c("marche", "2027-06-03", "Montrer mon site à dix personnes avant de coder la suite."); c("fierte", "2027-04-20", "Mon premier client."); c("fierte", "2027-09-14", "Trente jours de pompes sans en rater un."); c("rate", "2027-03-08", "Commencer trois projets en même temps."); c("jamais", "2027-07-19", "Payer un outil avant de l'avoir essayé."); c("message", "2027-01-02", "Si tu lis ça, c'est que tu as tenu un an.");
    X.projets = [{ id: "a", nom: "Site de recettes", etat: "fini", fini: "2027-05-30", notes: [] }, { id: "b", nom: "Chaîne de vidéos", etat: "actif", notes: [] }]; X.jours["2027-12-31"] ||= N.jour(X, "2027-12-31"); return X;
  }
  const annee = (S, a) => N.recit(S, `${a}-01-01`, `${a}-12-31`, L), mois = (S, m) => N.recit(S, m + "-01", m + "-31", L);
  const montrerExemple = () => { const X = exemple(), avant = N.horloge.maintenant; N.horloge.maintenant = () => new Date(2027, 11, 31, 20); const r = N.recit(X, "2027-01-01", "2027-12-31"); N.horloge.maintenant = avant; jouer(r, "Ton année 2027", { exemple: true }); };
  return { jouer, annee, mois, exemple, montrerExemple, moisDit };
})();
