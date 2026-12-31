"use strict";
const NOMS = { regles: "Règles", opinion: "Opinion", copie: "Copie", ia_rapide: "IA rapide", ia_reflechie: "IA réfléchie", ia_memoire: "IA à mémoire", apprenti: "Apprenti", tranquille: "Le témoin" };
const PROFILS = { prudent: "Prudent", equilibre: "Équilibré", agressif: "Agressif" };
const ACTIFS = { BTC: "Bitcoin", ETH: "Ethereum", SOL: "Solana", NVDA: "Nvidia", AAPL: "Apple", GOOGL: "Google", AMZN: "Amazon", TSLA: "Tesla" };
const CERVEAUX = {
  regles: ["Regarde si le prix monte ou descend, puis suit le mouvement.", "très faible"],
  opinion: ["Regarde si les actualités sont bonnes ou mauvaises.", "faible"],
  copie: ["Imite 20 traders qui gagnent, observés sur Hyperliquid.", "faible"],
  ia_rapide: ["Claude donne son avis presque sans réfléchir.", "moyen"],
  ia_memoire: ["Comme l'IA rapide, avec des leçons tirées de ses erreurs.", "moyen à élevé"],
  ia_reflechie: ["Claude réfléchit longtemps avant de donner son avis.", "maximum"],
  apprenti: ["Écoute les autres et apprend à qui faire confiance.", "à part, car il apprend"],
  tranquille: ["Achète au départ, puis ne fait plus rien."],
};
const TRACES = {
  accueil: "M3 11l9-7 9 7v8a2 2 0 0 1-2 2h-4v-6H9v6H5a2 2 0 0 1-2-2z", bots: "M5 20V10M12 20V4M19 20v-7", activite: "M4 7h13l-3-3M20 17H7l3 3", guide: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.6 9.2a2.5 2.5 0 1 1 3.4 2.6c-.7.3-1 .8-1 1.6M12 16.8v.1",
  retour: "M15 5l-7 7 7 7", maj: "M20 11a8 8 0 1 0-2.3 6.2M20 5v6h-6", fleche: "M6 9l6 6 6-6", alerte: "M12 4l9 16H3zM12 10v4M12 17v.1", telephone: "M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM11 18h2",
  regles: "M3 17l6-6 4 4 8-9M15 6h6v6", opinion: "M4 5h12v14H6a2 2 0 0 1-2-2zM16 9h4v8a2 2 0 0 1-2 2h-2M7.5 9h5M7.5 12.5h5M7.5 16h3", copie: "M9 9h11v11H9zM5 15H4V4h11v1", ia_rapide: "M13 3L5 14h6l-1 7 8-11h-6z",
  ia_reflechie: "M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9", ia_memoire: "M5 4h5a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H5zM19 4h-5a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h5z", apprenti: "M2 9l10-5 10 5-10 5zM6 11v5c2 2 10 2 12 0v-5M22 9v6", tranquille: "M8 5v14M16 5v14",
};
const ONGLETS = [["accueil", "Accueil"], ["bots", "Bots"], ["activite", "Activité"], ["guide", "Guide"]];
const HAUSSE = "M6 1l5 9H1z", BAISSE = "M6 11L1 2h10z";
const reduit = matchMedia("(prefers-reduced-motion: reduce)"), ecran = document.getElementById("ecran"), racine = document.documentElement;
let D = null, horsLigne = false, panne = null, occupe = false, plage = "tout", risque = "equilibre", installer = null, route = "accueil", nouveau = true;

const $ = (s, dans = document) => dans.querySelector(s);
function el(nom, attributs = {}, ...enfants) {
  const e = document.createElement(nom);
  for (const [k, v] of Object.entries(attributs)) k.startsWith("on") ? e.addEventListener(k.slice(2), v) : v !== false && v != null && e.setAttribute(k, v);
  e.append(...enfants.flat().filter((x) => x != null && x !== false));
  return e;
}
function svg(nom, attributs, ...enfants) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", nom);
  for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
  e.append(...enfants);
  return e;
}
const icone = (n, classe = "i") => svg("svg", { class: classe, viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: TRACES[n] }));
const nombre = (x, d = 2, signe = "auto") => x.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d, signDisplay: signe }).replace("-", "−");
const net = (x) => (Math.abs(x) < 0.005 ? 0 : x);
const argent = (x, d = 2) => nombre(net(x), d) + "\u00a0$";
const ecart = (x, d = 2) => nombre(net(x), d, "exceptZero") + "\u00a0$";
const pct = (x) => nombre(net(x), 2, "exceptZero") + "\u00a0%";
const rond = (x) => argent(x, Number.isInteger(x) ? 0 : 2);
const etat = (x) => (net(x) > 0 ? "gain" : net(x) < 0 ? "perte" : "nul");
const symbole = (a) => a.split(":").pop();
const actif = (a) => ACTIFS[symbole(a)] || symbole(a);
const heure = (t) => new Date(t).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
const instant = (t) => new Date(t).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" }) + " à " + heure(t);
const depuis = (ms) => { const m = Math.max(0, Math.round(ms / 6e4)), h = Math.round(m / 60); return m < 1 ? "à l'instant" : m < 60 ? `${m} min` : h < 48 ? `${h} h` : `${Math.floor(h / 24)} jours`; };
const somme = (l) => l.reduce((a, b) => a + b, 0);
const nomBot = (n) => { const b = D.bots[n]; return b.cerveau === "tranquille" ? NOMS.tranquille : `${NOMS[b.cerveau]} ${PROFILS[b.profil].toLowerCase()}`; };
const miens = () => Object.entries(D.bots).filter(([, b]) => b.cerveau !== "tranquille");
const gain = (b) => b.valeur - b.capital;
const enCours = () => D.partie.statut === "en_cours";

/* Les raisons écrites par les bots, traduites en phrases simples. */
function clair(m) {
  let r;
  if (/^Prix moyen sur 20 h au-dessus/.test(m)) return "Le prix est plutôt en train de monter.";
  if (/^Prix moyen sur 20 h en dessous/.test(m)) return "Le prix est plutôt en train de baisser.";
  if ((r = m.match(/^Humeur ([+-][\d.]+)/))) return +r[1] > 0.1 ? "Les actualités sont plutôt bonnes." : +r[1] < -0.1 ? "Les actualités sont plutôt mauvaises." : "Les actualités sont partagées.";
  if ((r = m.match(/^(\d+) trader\(s\) à la hausse, (\d+) à la baisse/))) return `${r[1]} trader${r[1] > 1 ? "s" : ""} à la hausse, ${r[2]} à la baisse.`;
  if ((r = m.match(/^Suit surtout (.+?) \(confiance.*?\) et (.+?) \(/))) return `Suit surtout ${r[1]} et ${r[2]}.`;
  if (m === "coupure de perte") return "Vendu automatiquement pour limiter la perte.";
  return m[0].toUpperCase() + m.slice(1) + (/[.!?]$/.test(m) ? "" : ".");
}
const avisEnMots = (n) => (n === 0 ? "Attend" : (Math.abs(n) >= 1.5 ? "Très sûr de la " : "Penche pour la ") + (n > 0 ? "hausse" : "baisse"));

/* Le grand montant : chaque chiffre est une roue qui tourne jusqu'à sa valeur. */
function rouler(boite, texte, fige) {
  const c = [...texte], chiffre = (x) => /\d/.test(x), memes = boite.children.length === c.length && c.every((x, i) => chiffre(x) === boite.children[i].classList.contains("roue"));
  boite.setAttribute("aria-label", texte);
  boite.classList.toggle("fige", !!fige);
  boite.classList.toggle("long", c.length > 9 && c.length <= 12); boite.classList.toggle("tres-long", c.length > 12);
  if (!memes) boite.replaceChildren(...c.map((x) => chiffre(x)
    ? el("span", { class: "roue", "aria-hidden": "true" }, el("i", { style: `--n:${fige ? x : 0}` }, [..."0123456789"].map((n) => el("b", {}, n))))
    : el("span", { "aria-hidden": "true" }, x)));
  const poser = () => c.forEach((x, i) => chiffre(x) && boite.children[i].firstChild.style.setProperty("--n", x));
  if (memes || fige) poser(); else { boite.offsetWidth; poser(); }
}

/* Une série : l'argent au fil du temps, sur la plage choisie. */
function serie(valeurs, capital, temoin) {
  const t = D.t, h = { "6h": 6, "24h": 24 }[plage], debut = h ? Math.max(0, t.findIndex((x) => x >= t.at(-1) - h * 36e5)) : 0;
  const base = debut ? valeurs[debut] : capital, baseT = temoin && (debut ? temoin[debut] : capital);
  return { t: t.slice(debut), v: valeurs.slice(debut).map((x) => x - base), w: temoin?.slice(debut).map((x) => x - baseT), base, argent: valeurs.slice(debut) };
}
function plages() {
  const age = D.t.at(-1) - D.t[0], choix = [["6h", "6 h", 6], ["24h", "24 h", 24], ["tout", "Depuis le début", 0]].filter(([, , h]) => age > h * 36e5 * 1.1);
  if (!choix.some(([k]) => k === plage)) plage = "tout";
  return choix.length < 2 ? null : el("div", { class: "plages", role: "group", "aria-label": "Période" }, choix.map(([k, nom]) => el("button", { type: "button", "aria-pressed": String(k === plage), onclick: () => { plage = k; dessiner(); } }, nom)));
}

function champ({ titre, retour, valeurs, capital, temoin, sujet, legende }) {
  const s = serie(valeurs, capital, temoin), fin = s.v.length - 1;
  const mot = el("p", { class: "mot" }), chiffre = el("div", { class: "chiffre", role: "img" }), reste = el("p", { class: "reste" }), quand = el("span"), trace = el("div", { class: "trace", role: "slider", tabindex: "0", "aria-label": "Remonter dans le temps", "aria-valuemin": "0", "aria-valuemax": String(fin) });
  const boite = el("header", { class: "champ" },
    el("div", { class: "haut" }, retour
      ? el("button", { class: "rond retour", type: "button", "aria-label": "Retour", onclick: () => (history.state?.dedans ? history.back() : aller("bots")) }, icone("retour"))
      : el("span", {}, titre), retour ? el("span", {}, titre) : null,
    el("span", { class: "maj" }, el("span", { id: "age" }), el("button", { class: "rond", id: "rafraichir", type: "button", "aria-label": "Actualiser", onclick: () => charger(true) }, icone("maj")))),
    el("div", { class: "montant" }, mot, chiffre, reste), trace,
    el("div", { class: "sous-trace" }, el("span", {}, D.t.length > 1 ? instant(s.t[0]) : ""), temoin ? el("span", { class: "cle" }, legende) : null), plages());
  const poser = (i, fige, touche) => {
    const v = s.v[i], e = etat(v);
    boite.dataset.etat = e;
    mot.textContent = (e === "nul" ? `${sujet[0]} n'${sujet[1]} rien gagné ni perdu` : `${sujet[0]} ${sujet[1]} ${e === "gain" ? "gagné" : "perdu"}`) + (plage === "tout" ? "" : ` en ${plage.replace("h", "")} h`);
    rouler(chiffre, ecart(v), fige);
    reste.replaceChildren(el("span", { class: "pilule" }, e === "nul" ? null : svg("svg", { viewBox: "0 0 12 12", "aria-hidden": "true" }, svg("path", { d: e === "gain" ? HAUSSE : BAISSE })), pct((100 * v) / s.base)),
      touche ? quand : `${argent(s.argent[i])} sur ${rond(capital)}`);
    quand.textContent = instant(s.t[i]);
    trace.setAttribute("aria-valuenow", i); trace.setAttribute("aria-valuetext", `${instant(s.t[i])} : ${ecart(v)}`);
    $("meta[name=theme-color]").content = getComputedStyle(racine).getPropertyValue(`--${e}-haut`).trim();
  };
  poser(fin, !nouveau || reduit.matches);
  let large = 0;
  boite.tracer = () => {
    if (trace.clientWidth === large) return; // la barre d'adresse qui se cache ne change que la hauteur
    if (large) poser(fin, true);
    large = trace.clientWidth; courbe(trace, s, poser);
  };
  return boite;
}

function courbe(boite, s, poser) {
  const L = boite.clientWidth, H = boite.clientHeight, fin = s.v.length - 1, m = { h: 14, b: 14, d: 26 };
  const tout = [0, ...s.v, ...(s.w || [])], bas = Math.min(...tout), haut = Math.max(...tout), ampleur = haut - bas || 1, duree = s.t[fin] - s.t[0] || 1;
  const x = (i) => ((s.t[i] - s.t[0]) / duree) * (L - m.d), y = (v) => m.h + ((haut - v) / ampleur) * (H - m.h - m.b);
  const chemin = (l) => "M" + l.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("L"), id = "g" + Math.round(L);
  const fil = svg("line", { class: "fil", y1: 0, y2: H, visibility: "hidden" }), point = svg("circle", { r: 5, fill: "#fff", cx: x(fin), cy: y(s.v[fin]) }), vie = svg("circle", { class: "vie", r: 9, cx: x(fin), cy: y(s.v[fin]) });
  const degrade = svg("linearGradient", { id, x1: 0, y1: 0, x2: 0, y2: 1 }, svg("stop", { offset: 0, "stop-color": "#fff", "stop-opacity": .3 }), svg("stop", { offset: 1, "stop-color": "#fff", "stop-opacity": 0 }));
  const groupe = svg("g", nouveau && !reduit.matches ? { class: "entre" } : {},
    svg("path", { d: `${chemin(s.v)}L${x(fin)},${H}L0,${H}Z`, fill: `url(#${id})` }), ...(s.w ? [svg("path", { class: "temoin", d: chemin(s.w) })] : []), svg("path", { class: "ligne", d: chemin(s.v) }));
  boite.replaceChildren(svg("svg", { viewBox: `0 0 ${L} ${H}`, "aria-hidden": "true" }, svg("defs", {}, degrade), svg("line", { class: "zero", x1: 0, x2: L, y1: y(0), y2: y(0) }), groupe, fil, ...(D.partie.statut === "en_cours" ? [vie] : []), point));
  let ici = fin;
  const montrer = (i) => {
    i = Math.max(0, Math.min(fin, i));
    if (i !== ici && navigator.vibrate && navigator.userActivation?.hasBeenActive) navigator.vibrate(4);
    ici = i; poser(i, true, true);
    for (const [k, v] of [["x1", x(i)], ["x2", x(i)], ["visibility", "visible"]]) fil.setAttribute(k, v);
    point.setAttribute("cx", x(i)); point.setAttribute("cy", y(s.v[i])); vie.setAttribute("visibility", "hidden");
  };
  const lacher = () => { ici = fin; poser(fin, true); fil.setAttribute("visibility", "hidden"); vie.removeAttribute("visibility"); point.setAttribute("cx", x(fin)); point.setAttribute("cy", y(s.v[fin])); };
  const viser = (ev) => {
    const t = s.t[0] + ((ev.clientX - boite.getBoundingClientRect().left) / (L - m.d)) * duree;
    let i = s.t.findIndex((v) => v >= t); if (i < 0) i = fin;
    montrer(i > 0 && t - s.t[i - 1] < s.t[i] - t ? i - 1 : i);
  };
  boite.onpointerdown = (ev) => { boite.setPointerCapture(ev.pointerId); viser(ev); };
  boite.onpointermove = (ev) => { if (ev.pointerType === "mouse" || boite.hasPointerCapture(ev.pointerId)) viser(ev); };
  boite.onpointerup = boite.onpointercancel = boite.onpointerleave = boite.onblur = () => ici !== fin || fil.getAttribute("visibility") === "visible" ? lacher() : null;
  boite.onkeydown = (ev) => { const k = { ArrowLeft: -1, ArrowRight: 1 }[ev.key]; if (k) { ev.preventDefault(); montrer(ici + k * Math.max(1, Math.round(fin / 40))); } };
}

function mini(b) {
  const pas = Math.max(1, Math.floor(b.valeurs.length / 40)), l = b.valeurs.filter((_, i) => i % pas === 0 || i === b.valeurs.length - 1), bas = Math.min(...l, b.capital), haut = Math.max(...l, b.capital);
  return svg("svg", { class: "mini " + etat(gain(b)), viewBox: "0 0 56 28", "aria-hidden": "true" }, svg("path", { d: "M" + l.map((v, i) => `${((i / Math.max(1, l.length - 1)) * 56).toFixed(1)},${(2 + (24 * (haut - v)) / (haut - bas || 1)).toFixed(1)}`).join("L") }));
}
const medaillon = (c) => el("span", { class: "medaillon", style: `--c:var(--${c})` }, icone(c));
const piece = (a) => el("span", { class: "piece", "aria-hidden": "true" }, symbole(a));

/* Le même ordre passé par les trois niveaux de risque d'un bot ne fait qu'une ligne. */
function regrouper(l) {
  const g = new Map();
  for (const o of l) {
    const cle = [o[0], D.bots[o[1]].cerveau, o[2], o[3], o[7]].join("|"), deja = g.get(cle);
    if (deja) { deja[4] += o[4]; deja[6] += o[6]; deja.versions++; } else g.set(cle, Object.assign([...o], { versions: 1 }));
  }
  return [...g.values()];
}
function ordre(o) {
  const [t, bot, a, sens, montant, , g, m] = o, qui = o.versions > 1 ? `${NOMS[D.bots[bot].cerveau]}, ${o.versions} versions` : nomBot(bot);
  const titre = sens === "liquidation" ? "Tout perdu" : `${sens === "achat" ? "Achat" : "Vente"} ${actif(a)}`;
  return el("li", {}, el("div", { class: "rang sans-trace" }, a ? piece(a) : medaillon(D.bots[bot].cerveau),
    el("div", {}, el("strong", {}, titre), el("span", { class: "doux" }, `${qui}, ${heure(t)}`)),
    el("div", { class: "droite" }, el("strong", {}, argent(montant)), net(g) ? el("span", { class: etat(g) }, ecart(g)) : null),
    el("p", { class: "motif" }, clair(D.motifs[m]))));
}

/* ---------- Écrans ---------- */
function alertes() {
  const silence = Date.now() - D.partie.dernier_passage, l = [];
  if (horsLigne) l.push(["Tu es hors connexion", `Voici les derniers résultats reçus, de ${heure(D.maj)}.`]);
  else if (enCours() && silence > 36e5) l.push(["Les bots ne se réveillent plus", `Leur dernier passage date de ${depuis(silence)}. Dis-le à Claude.`]);
  return l.map(([titre, texte]) => el("div", { class: "avertir", role: "status" }, icone("alerte"), el("div", {}, el("strong", {}, titre), texte)));
}

function accueil() {
  const bots = miens(), n = D.t.length, capital = somme(bots.map(([, b]) => b.capital));
  const total = Array.from({ length: n }, (_, i) => somme(bots.map(([, b]) => b.valeurs[i])));
  const repos = Array.from({ length: n }, (_, i) => somme(bots.map(([, b]) => { const r = D.bots["tranquille_" + b.profil]; return (b.capital * r.valeurs[i]) / r.capital; })));
  const g = total.at(-1) - capital, gr = repos.at(-1) - capital, mieux = g - gr, max = Math.max(Math.abs(g), Math.abs(gr), 0.01), gagnants = bots.filter(([, b]) => net(gain(b)) > 0).length;
  const fort = Math.max(...bots.map(([, b]) => Math.abs(gain(b) / b.capital)), 0.002), sombre = matchMedia("(prefers-color-scheme: dark)").matches;
  const teinte = (b) => { const r = gain(b) / b.capital, e = etat(gain(b)), f = 18 + 62 * Math.min(1, Math.abs(r) / fort) ** 0.7; return e === "nul" ? "background:var(--appui)" : `background:color-mix(in oklab, var(--${e}-haut) ${f}%, var(--appui));color:${sombre || f > 58 ? "#fff" : "var(--encre)"}`; };
  const barre = (nom, v) => [el("span", {}, nom), el("div", { class: "barre", style: `--c:var(--${etat(v) === "nul" ? "encre-2" : etat(v)});width:${(100 * Math.abs(v)) / max}%` }), el("b", { class: etat(v) }, ecart(v))];
  return [
    champ({ titre: "Argent fictif", valeurs: total, capital, temoin: repos, sujet: ["Tu", "as"], legende: "Sans bots" }),
    el("div", { class: "feuille" }, alertes(), invitation(),
      el("section", {}, el("h2", {}, Math.abs(mieux) < 0.005 ? "Tes bots font comme si tu n'avais rien fait" : mieux > 0 ? `Tes bots font mieux que ne rien faire` : `Ne rien faire aurait été mieux`),
        el("p", { class: "phrase", style: "margin-top:6px" }, "Écart : ", el("strong", {}, argent(Math.abs(mieux))), mieux >= 0 ? " en faveur de tes bots." : " en leur défaveur."),
        el("div", { class: "duel" }, barre("Avec bots", g), barre("Sans bots", gr))),
      el("section", {}, el("div", { class: "titre" }, el("h2", {}, gagnants ? `${gagnants} bot${gagnants > 1 ? "s" : ""} sur ${bots.length} gagne${gagnants > 1 ? "nt" : ""}` : `Aucun des ${bots.length} bots ne gagne`)),
        el("table", { class: "carte-bots" }, el("colgroup", {}, el("col"), Object.keys(D.profils).map(() => el("col"))),
          el("thead", {}, el("tr", {}, el("td"), Object.keys(D.profils).map((p) => el("th", { scope: "col" }, PROFILS[p])))),
          el("tbody", {}, D.cerveaux.map((c) => el("tr", {}, el("th", { scope: "row" }, NOMS[c]), Object.keys(D.profils).map((p) => { const b = D.bots[`${c}_${p}`]; return el("td", {}, el("button", { type: "button", style: teinte(b), "aria-label": `${nomBot(`${c}_${p}`)} : ${ecart(gain(b))}`, onclick: () => aller(`bot/${c}_${p}`) }, nombre(net(gain(b)), 2, "exceptZero"))); }))))),
        el("p", { class: "doux", style: "margin-top:8px" }, "En dollars. Touche une case pour ouvrir le bot.")),
      D.ordres.length ? el("section", {}, el("div", { class: "titre" }, el("h2", {}, "Derniers ordres"), el("button", { class: "lien", type: "button", onclick: () => aller("activite") }, "Tout voir")), el("ul", { class: "liste" }, regrouper(D.ordres).slice(0, 3).map(ordre))) : null),
  ];
}

function bots() {
  const l = Object.entries(D.bots).filter(([, b]) => b.profil === risque).sort((a, b) => gain(b[1]) / b[1].capital - gain(a[1]) / a[1].capital), r = D.profils[risque], c = [...new Set(l.map(([, b]) => b.capital))];
  const part = (x) => (c.length === 1 ? rond(Math.round(c[0] * x * 100) / 100) : `${nombre(100 * x, 0)} % de son argent`);
  return [el("div", { class: "page" }, el("h1", {}, "Classement"), el("p", { class: "doux" }, "Un bot placé sous le témoin ne sert à rien."),
    el("div", { class: "segments", role: "group", "aria-label": "Niveau de risque" }, Object.keys(D.profils).map((p) => el("button", { type: "button", "aria-pressed": String(p === risque), onclick: () => { risque = p; dessiner(); } }, PROFILS[p]))),
    el("p", { class: "doux" }, `Mise au plus ${part(r.part_max)}${r.part_max > 1 ? ", en empruntant" : ""}. S'arrête s'il lui reste ${part(1 - r.arret)}.`),
    el("ol", { class: "liste", style: "margin-top:8px" }, l.map(([n, b]) => el("li", { class: b.cerveau === "tranquille" ? "temoin-ligne" : null }, el("button", { class: "rang", type: "button", onclick: () => aller("bot/" + n) }, medaillon(b.cerveau),
      el("span", {}, el("strong", {}, NOMS[b.cerveau]), el("span", { class: "doux" }, b.arret ? "Arrêté" : CERVEAUX[b.cerveau][1] ? `Effort ${CERVEAUX[b.cerveau][1].split(",")[0]}` : "Ne fait rien")), mini(b),
      el("span", { class: "droite" }, el("strong", {}, argent(b.valeur)), el("span", { class: etat(gain(b)) }, ecart(gain(b)))))))))];
}

function activite() {
  const jours = {};
  for (const o of regrouper(D.ordres.slice(0, 80))) (jours[new Date(o[0]).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })] ||= []).push(o);
  return [el("div", { class: "page" }, el("h1", {}, "Activité"), el("p", { class: "doux" }, "Ce que tes bots achètent et vendent, et pourquoi."),
    Object.entries(jours).map(([j, l]) => el("section", { style: "margin-top:0" }, el("h2", { class: "jour" }, j[0].toUpperCase() + j.slice(1)), el("ul", { class: "liste" }, l.map(ordre)))),
    D.ordres.length ? null : el("p", { class: "phrase", style: "margin-top:24px" }, "Aucun ordre pour l'instant. Les bots décident toutes les 4 heures."))];
}

function fiche(nom) {
  const b = D.bots[nom], c = b.cerveau, avis = D.avis[c], ordres = D.ordres.filter((o) => o[1] === nom).slice(0, 8), temoin = c === "tranquille" ? null : D.bots["tranquille_" + b.profil];
  const fait = (t, d) => el("div", {}, el("dt", {}, t), el("dd", {}, d));
  return [champ({ titre: temoin ? nomBot(nom) : `Le témoin, ${PROFILS[b.profil].toLowerCase()}`, retour: true, valeurs: b.valeurs, capital: b.capital, temoin: temoin?.valeurs.map((v) => (v * b.capital) / temoin.capital), sujet: ["Il", "a"], legende: "Le témoin" }),
    el("div", { class: "feuille" }, alertes(),
      el("section", {}, el("p", { class: "phrase" }, CERVEAUX[c][0]), CERVEAUX[c][1] ? el("p", { class: "doux", style: "margin-top:4px" }, `Effort ${CERVEAUX[c][1]}.`) : null, b.arret ? el("p", { class: "phrase perte", style: "margin-top:8px" }, "Ce bot s'est arrêté pour limiter la perte.") : null),
      el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ce qu'il possède"),
        b.positions.length ? el("ul", { class: "liste" }, b.positions.map(([a, montant, g, , , coupure]) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(a),
          el("div", {}, el("strong", {}, actif(a)), el("span", { class: "doux" }, montant > 0 ? "Parie sur la hausse" : "Parie sur la baisse")), el("div", { class: "droite" }, el("strong", {}, argent(Math.abs(montant))), el("span", { class: etat(g) }, ecart(g)))))))
          : el("p", { class: "doux" }, b.arret ? "Plus rien : il a tout vendu en s'arrêtant." : "Rien en ce moment. Il attend.")),
      el("section", {}, el("h2", { style: "margin-bottom:12px" }, "En chiffres"), el("dl", { class: "faits" }, fait("Pire chute", nombre(b.pire_baisse_pct) + "\u00a0%"), fait("Frais payés", argent(b.frais)), fait("Argent misé", nombre(b.engage_pct, 0) + "\u00a0%"), fait("Ordres passés", String(b.ordres)))),
      avis ? el("section", {}, el("h2", {}, "Ce qu'il pense"), el("p", { class: "doux", style: "margin:2px 0 4px" }, `Avis du ${instant(avis.t)}.`), el("ul", { class: "liste" }, Object.entries(avis.niveaux).map(([a, n]) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(a), el("div", {}, el("strong", {}, actif(a)), el("span", { class: "doux" }, clair(avis.raisons[a] || "Pas de raison donnée"))), el("div", { class: "droite", style: "white-space:normal;max-width:104px" }, el("span", { class: n > 0 ? "gain" : n < 0 ? "perte" : "doux", style: "font-size:14px;font-weight:600" }, avisEnMots(n)))))))) : null,
      ordres.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ses derniers ordres"), el("ul", { class: "liste" }, ordres.map(ordre))) : null)];
}

const installee = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone;
const iphone = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const boutonInstaller = () => (installer ? el("button", { class: "principal", type: "button", onclick: async () => { const i = installer; installer = null; await i.prompt(); dessiner(); } }, "Installer l'application") : null);
function invitation() {
  if (!installer || installee()) return null;
  return el("div", { class: "avertir" }, icone("telephone"), el("div", {}, el("strong", {}, "Mets l'application sur ton téléphone"), el("p", { style: "margin:2px 0 12px" }, "Elle s'ouvrira comme une vraie application, en plein écran."), boutonInstaller()));
}
function guide() {
  const p = D.partie, bloc = (titre, ...dedans) => el("details", {}, el("summary", {}, el("span", {}, titre), icone("fleche", "i fleche")), el("div", { class: "dedans" }, dedans));
  const groupe = (v) => D.verdicts.filter((x) => x.verdict === v).map((x) => NOMS[x.cerveau]).join(", "), phrase = (t, v) => (groupe(v) ? el("p", {}, el("strong", {}, t + " : "), groupe(v) + ".") : null);
  const jour = Math.min(D.duree_jours, Math.floor((Date.now() - p.debut) / 864e5) + 1), a = D.appris;
  return [el("div", { class: "page" }, el("h1", {}, "Guide"),
    el("p", { class: "phrase", style: "margin:8px 0 24px" }, !enCours() ? "La partie est finie. Ces résultats sont définitifs." : p.genre === "officielle" ? `C'est la vraie semaine : jour ${jour} sur ${D.duree_jours}.` : "C'est une répétition, pour vérifier que tout marche.", ` Les bots ont déjà pris ${D.decisions} décision${D.decisions > 1 ? "s" : ""}. L'argent est fictif : rien n'est acheté en vrai.`),
    bloc("Est-ce que ça marche ?", D.verdicts.every((v) => v.verdict === "Trop tôt") ? el("p", {}, "Trop tôt pour le dire. La première tendance arrive après 24 heures.") : [phrase("Ne marche pas", "Éliminé"), phrase("Gagne, peut-être par chance", "À prolonger"), phrase("Gagne bien mieux que le hasard", "Prometteur"), phrase("Trop tôt pour le dire", "Trop tôt"), el("p", { class: "doux" }, "Jugé sur la version équilibrée de chaque bot." + (enCours() ? " Ça peut encore changer." : ""))]),
    bloc("Les 7 façons de décider", el("ul", { class: "liste", style: "padding:0;list-style:none;gap:0" }, D.cerveaux.map((c) => el("li", {}, el("div", { class: "rang sans-trace" }, medaillon(c), el("div", {}, el("strong", {}, NOMS[c]), el("span", { class: "doux" }, `${CERVEAUX[c][0]} Effort ${CERVEAUX[c][1]}.`))))))),
    bloc("Les 3 niveaux de risque", Object.entries(D.profils).map(([k, r]) => el("p", {}, el("strong", {}, PROFILS[k] + " : "), `mise jusqu'à ${nombre(100 * r.part_max, 0)} % de son argent${r.part_max > 1 ? ", en empruntant une partie" : ""}, et s'arrête à ${nombre(100 * r.arret, 0)} % de perte.`))),
    bloc("Le témoin, ou « sans bots »", el("p", {}, "Il achète un peu de tout au départ, puis ne fait plus rien. Il montre ce que tu aurais sans tes bots : la ligne en pointillés sur les courbes.")),
    a.apprenti || a.lecons ? bloc("Ce que les bots ont appris", a.apprenti ? el("p", {}, el("strong", {}, "Apprenti : "), a.apprenti.utilise ? "il utilise ce qu'il a appris, car ça marche nettement mieux." : `il écoute tout le monde pareil. Il a réuni ${nombre(100 * a.apprenti.preuve, 0)} % des preuves qu'il lui faut pour changer.`) : null,
      a.lecons ? el("p", {}, el("strong", {}, "IA à mémoire : "), a.lecons.length ? "elle suit ces leçons." : "pas encore de leçon.") : null, a.lecons?.length ? el("ul", {}, a.lecons.map((l) => el("li", {}, l))) : null) : null,
    installee() ? null : bloc("Installer l'application", installer ? boutonInstaller() : iphone()
      ? el("ol", {}, el("li", {}, "Ouvre cette page dans Safari."), el("li", {}, "Touche le bouton Partager, un carré avec une flèche vers le haut."), el("li", {}, "Choisis « Sur l'écran d'accueil », puis « Ajouter »."))
      : el("ol", {}, el("li", {}, "Ouvre cette page dans Chrome, sur ton téléphone."), el("li", {}, "Touche les trois points en haut à droite."), el("li", {}, "Choisis « Ajouter à l'écran d'accueil » ou « Installer »."))),
    el("p", { class: "doux", style: "margin-top:20px" }, `Résultats reçus ${instant(D.maj)}.`))];
}

/* ---------- Navigation et chargement ---------- */
const lire = () => decodeURIComponent(location.hash.replace(/^#\/?/, "")) || "accueil";
function aller(r) { history.pushState({ dedans: true }, "", "#/" + r); changer(r, "avant"); }
function changer(r, sens) {
  const fiches = r.startsWith("bot/") || route.startsWith("bot/");
  const faire = () => { route = r; nouveau = true; dessiner(); scrollTo(0, 0); ecran.focus({ preventScroll: true }); };
  if (!document.startViewTransition || reduit.matches) return faire();
  racine.dataset.sens = fiches ? sens : "";
  document.startViewTransition(faire);
}
addEventListener("popstate", () => changer(lire(), "arriere"));

function age() {
  const e = $("#age");
  if (e && D?.partie) { const s = Date.now() - D.partie.dernier_passage; e.textContent = enCours() ? (s < 6e4 ? "à l'instant" : `il y a ${depuis(s)}`) : "Partie finie"; }
}
function dessiner() {
  const nom = route.split("/")[1], fait = { accueil, bots, activite, guide }[route];
  document.getElementById("onglets").replaceChildren(...ONGLETS.map(([k, t]) => el("a", { href: "#/" + k, "aria-current": k === route || (k === "bots" && nom) ? "page" : null, onclick: (e) => { e.preventDefault(); k === route ? scrollTo({ top: 0, behavior: "smooth" }) : aller(k); } }, icone(k), t)));
  if (!D) {
    if (panne) ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Impossible de charger les résultats"), el("p", {}, "Vérifie ta connexion, puis réessaie."), el("button", { class: "principal", type: "button", onclick: () => charger(true) }, "Réessayer")));
    else ecran.replaceChildren(el("header", { class: "champ", "data-etat": "nul", style: "height:470px", "aria-busy": "true", "aria-label": "Chargement" }, el("div", { class: "montant", style: "padding-top:58px;display:grid;gap:14px" }, el("span", { class: "os", style: "width:120px;height:20px" }), el("span", { class: "os", style: "width:240px;height:58px" }), el("span", { class: "os", style: "width:190px;height:20px" }))));
    return;
  }
  if (!D.partie) return ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Aucune partie pour l'instant"), el("p", {}, "Demande à Claude d'en lancer une. Les résultats apparaîtront ici tout seuls.")));
  ecran.replaceChildren(...(nom && D.bots[nom] ? fiche(nom) : (fait || accueil)()).filter(Boolean));
  const c = $(".champ", ecran);
  if (c) c.tracer(); else $("meta[name=theme-color]").content = getComputedStyle(racine).getPropertyValue("--fond").trim();
  nouveau = false; age();
}
async function charger(visible) {
  if (occupe) return;
  occupe = true;
  $("#rafraichir")?.classList.toggle("tourne", !!visible);
  try {
    const [r] = await Promise.all([fetch("donnees.json", { cache: "no-store" }), visible && D ? new Promise((f) => setTimeout(f, 500)) : 0]);
    if (!r.ok) throw new Error(r.status);
    const d = await r.json(), avant = horsLigne; horsLigne = r.headers.get("X-Hors-Ligne") === "1"; panne = null;
    if (!D || d.maj !== D.maj || avant !== horsLigne || visible) { const premier = !D; D = d; nouveau = premier; dessiner(); }
  } catch (e) {
    panne = e; if (!D) dessiner(); else if (!horsLigne) { horsLigne = true; dessiner(); }
  } finally { occupe = false; $("#rafraichir")?.classList.remove("tourne"); }
}
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); installer = e; if (D) dessiner(); });
addEventListener("appinstalled", () => { installer = null; if (D) dessiner(); });
addEventListener("resize", () => $(".champ", ecran)?.tracer?.());
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => D && dessiner());
document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && charger());
setInterval(() => { age(); if (document.visibilityState === "visible") charger(); }, 60000);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
route = lire(); dessiner(); charger();
