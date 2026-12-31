"use strict";
const NIVEAUX = {
  prudent: ["Prudent", "Mise deux fois moins. Le reste de son argent est à l'abri et rapporte des intérêts."],
  equilibre: ["Équilibré", "Suit sa méthode telle quelle, sans jamais emprunter."],
  offensif: ["Offensif", "Mise une fois et demie plus, et emprunte s'il le faut. Il gagne plus quand ça monte, et perd plus quand ça baisse."],
};
// bot : son nom, ce qu'il fait en quelques mots, l'explication complète, son rythme, d'où vient sa méthode
const BOTS = {
  ancre: ["Ancre", "Achète tout, puis attend", "Il achète au départ un peu de toutes les entreprises américaines, puis ne touche plus à rien. C'est aussi le témoin : un bot qui fait moins bien que lui n'a servi à rien.", "Il n'achète qu'une fois.", "« Acheter et garder », la façon la plus simple d'investir."],
  boussole: ["Boussole", "Sort de la bourse quand elle baisse", "Il possède les grandes entreprises américaines tant que leur prix dépasse sa moyenne des 10 derniers mois. En dessous, il vend et met l'argent à l'abri.", "Il décide à la fin de chaque mois.", "Méthode de Mebane Faber, publiée en 2007."],
  voile: ["Voile", "Réduit la voile quand ça secoue", "Il mise beaucoup quand la bourse est calme, et peu quand elle est agitée.", "Il règle sa voile à la fin de chaque mois.", "Méthode d'Alan Moreira et Tyler Muir, publiée en 2017."],
  sillage: ["Sillage", "Suit les longues tendances", "Il compare le prix moyen des 100 derniers jours à celui des 300 derniers jours. Si le plus récent est plus haut, la bourse monte et il est dedans. Sinon, il en sort.", "Il vérifie chaque soir.", "Vient de Zipline, un logiciel libre pour faire des bots."],
  radar: ["Radar", "Repère vite les retournements", "Il fait comme Sillage, mais sur 15 et 30 jours. Il réagit plus vite, et se trompe plus souvent.", "Il vérifie chaque soir.", "Vient de Lean, le logiciel libre de QuantConnect."],
  courant: ["Courant", "Suit les 3 secteurs les plus forts", "La bourse américaine est découpée en 11 secteurs, comme l'énergie ou la santé. Il achète les 3 qui ont le plus monté en un an.", "Il refait son classement à la fin de chaque mois.", "L'effet d'élan, décrit par Jegadeesh et Titman en 1993, puis appliqué aux secteurs par Faber et Antonacci."],
  equipage: ["Équipage", "13 grandes actions calmes qui montent", "Parmi les 120 plus grandes entreprises américaines, il garde la moitié la plus calme, puis choisit les 13 qui ont le plus monté en un an.", "Il refait son équipe tous les 3 mois.", "La « formule prudente » de Pim van Vliet et David Blitz, publiée en 2018."],
};
const TRACES = {
  accueil: "M3 11l9-7 9 7v8a2 2 0 0 1-2 2h-4v-6H9v6H5a2 2 0 0 1-2-2z", bots: "M5 20V10M12 20V4M19 20v-7", activite: "M4 7h13l-3-3M20 17H7l3 3", reglages: "M4 7h8M18 7h2M4 17h2M12 17h8M15 4.5v5M9 14.5v5", guide: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.6 9.2a2.5 2.5 0 1 1 3.4 2.6c-.7.3-1 .8-1 1.6M12 16.8v.1",
  retour: "M15 5l-7 7 7 7", fleche: "M6 9l6 6 6-6", alerte: "M12 4l9 16H3zM12 10v4M12 17v.1", cloche: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4", telephone: "M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM11 18h2", abri: "M12 3l8 3v6c0 4.5-3.3 7.7-8 9-4.7-1.3-8-4.5-8-9V6zM9 12l2.2 2.2L15.2 10", emprunt: "M4 9h16M4 15h16M8 5L4 9l4 4M16 11l4 4-4 4",
  ancre: "M12 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM12 8v13M8 11.5h8M4.5 14c.5 4 3.5 7 7.5 7s7-3 7.5-7", boussole: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM15.8 8.2l-2.3 5.3-5.3 2.3 2.3-5.3z", voile: "M11 3v13H4zM14 7c2.8 2.5 4.2 5.5 4.4 9H14zM3 20h18", sillage: "M3 7c3 0 3 2.5 6 2.5S12 7 15 7s3 2.5 6 2.5M3 14.5c3 0 3 2.5 6 2.5s3-2.5 6-2.5 3 2.5 6 2.5",
  radar: "M12 12l6.4-6.4M20.8 10a9 9 0 1 1-4.3-5.8M16.6 11.2a4.7 4.7 0 1 1-2.5-3.4", courant: "M3 8.5h10.5a2.5 2.5 0 1 0-2.5-2.5M3 12.5h15a2.5 2.5 0 1 1-2.5 2.5M3 16.5h7a2.250 2.250 0 1 1-2.250 2.250", equipage: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 19c.3-3 2.7-5 6-5s5.7 2 6 5M16 5.3a3 3 0 0 1 0 5.5M17.5 14.3c2 .7 3.3 2.4 3.5 4.7",
};
const ONGLETS = [["accueil", "Accueil"], ["bots", "Bots"], ["activite", "Activité"], ["reglages", "Réglages"], ["guide", "Guide"]];
const PLAGES = { jour: ["1 jour", 1], semaine: ["1 semaine", 7], mois: ["1 mois", 31], tout: ["Depuis le début", 0] };
const HAUSSE = "M6 1l5 9H1z", BAISSE = "M6 11L1 2h10z", SITE = "https://loscripts.github.io/arene-de-bots/", BASE = 1000; // l'argent de départ d'un bot dans les fichiers publiés
const reduit = matchMedia("(prefers-reduced-motion: reduce)"), ecran = document.getElementById("ecran"), racine = document.documentElement;
const TEL = window.Telephone || null, android = /Android/.test(navigator.userAgent), appareil = () => (TEL ? JSON.parse(TEL.lire()) : null);
const garder = (cle, v) => { try { localStorage.setItem(cle, v); } catch { /* mémoire bloquée : le choix ne sera pas retenu */ } };
const retrouver = (cle) => { try { return localStorage.getItem(cle); } catch { return null; } };
let D = null, horsLigne = false, panne = null, occupe = false, plage = "tout", route = "accueil", nouveau = true;
let niveau = NIVEAUX[retrouver("niveau")] ? retrouver("niveau") : "equilibre", montant = +(appareil()?.montant ?? retrouver("montant")) || BASE;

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
const pct = (x, d = 2) => nombre(net(x), d, "exceptZero") + "\u00a0%";
const rond = (x) => argent(x, Math.abs(x - Math.round(x)) < 0.005 ? 0 : 2);
const etat = (x) => (net(x) > 0 ? "gain" : net(x) < 0 ? "perte" : "nul");
const majuscule = (x) => x[0].toUpperCase() + x.slice(1);
const heure = (t) => new Date(t).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }).replace(":", "\u00a0h\u00a0");
const date = (t, forme) => new Date(t).toLocaleDateString("fr-FR", forme).replace(/(^| )1 /, "$11er ");
const jourLong = (t) => date(t, { weekday: "long", day: "numeric", month: "long" }), instant = (t) => date(t, { weekday: "short", day: "numeric", month: "short" }) + " à " + heure(t);
const minuit = (t) => new Date(t).setHours(0, 0, 0, 0), dansJours = (t) => Math.round((minuit(t) - minuit(Date.now())) / 864e5);
const bientot = (t) => { const j = dansJours(t); return (j === 0 ? "" : j === 1 ? "demain " : j < 7 ? date(t, { weekday: "long" }) + " " : "le " + date(t, { day: "numeric", month: "long" }) + " ") + "à " + heure(t); };
const somme = (l) => l.reduce((a, b) => a + b, 0);
const lister = (l) => (l.length < 2 ? l.join("") : l.slice(0, -1).join(", ") + " et " + l.at(-1));

/* Les noms : « courant-offensif » est le bot Courant au niveau Offensif. */
const quel = (n) => n.split("-")[0], nomBot = (n) => BOTS[quel(n)][0], titre = (t) => D.noms[t] || t;
const miens = (niv = niveau) => Object.keys(BOTS).map((b) => `${b}-${niv}`);

/* ---------- La bourse et les prix en direct ----------
   Pendant les séances, l'application recalcule l'argent des bots avec les vrais prix, lus toutes les 5 secondes à l'adresse publique de CNBC. */
const COTES = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?requestMethod=itv&noform=1&partnerId=2&fund=0&exthrs=0&output=json&symbols=";
let cours = {}, recu = 0, passe = [], vivants = [], coupe = null, reveil = 0, retour = 0, rates = 0;
const enCours = () => { const s = D.seances.findLast(([, o]) => o <= Date.now()); return s && s[1] > D.t.at(-1) ? s : null; }; // la séance ouverte, ou finie mais pas encore comptée par les bots
const ouverte = () => { const s = enCours(); return !!s && Date.now() < s[2]; };
const prochaine = () => D.seances.find(([, o]) => o > Date.now());
const direct = () => ouverte() && Date.now() - recu < 25000;
async function coter() {
  clearTimeout(reveil);
  if (!D?.bots || document.visibilityState !== "visible" || coupe) return;
  if (enCours()) {
    coupe = new AbortController();
    const fin = setTimeout(() => coupe.abort(), 8000);
    try {
      const r = await fetch(COTES + Object.keys(D.prix).map(encodeURIComponent).join("%7C"), { signal: coupe.signal, credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" });
      const lu = (x) => +String(x).replace(/,/g, "");
      for (const q of (await r.json()).FormattedQuoteResult.FormattedQuote) {
        const connu = D.prix[q.symbol], prix = lu(q.last), veille = lu(q.previous_day_closing);
        if (!connu || !(prix > 0) || !(veille > 0)) continue;
        const k = connu.some((x) => Math.abs(x / veille - 1) < 0.2) ? 1 : connu[0] / veille; // une action divisée en deux coûte deux fois moins cher : on corrige jusqu'à la prochaine mise à jour
        if (Math.abs((prix * k) / connu[0] - 1) < 0.5) cours[q.symbol] = { prix: prix * k, veille: veille * k };
      }
      recu = Date.now(); rates = 0;
    } catch { rates++; } finally { clearTimeout(fin); coupe = null; }
  }
  reveil = setTimeout(coter, ouverte() ? Math.min(60000, 5000 * 2 ** rates) : 60000);
}
/* Les prix de la dernière minute, pour savoir ce que tu gagnes ou perds en ce moment. */
function retenir() {
  if (!direct()) { passe = []; return; }
  const t = Date.now();
  passe.push([t, Object.fromEntries(Object.entries(cours).map(([x, c]) => [x, c.prix]))]);
  while (passe[0][0] < t - 60500) passe.shift();
}
const prixDe = (t, avant) => (avant ? avant[t] : enCours() ? cours[t]?.prix : null) ?? D.prix[t]?.[0] ?? 0;
const valeurDe = (n, avant) => { const b = D.bots[n]; return enCours() ? b.argent + somme(b.positions.map(([t, q]) => q * prixDe(t, avant))) : b.valeurs.at(-1); };
const total = (l, avant) => somme(l.map((n) => valeurDe(n, avant))), gain = (n) => valeurDe(n) - D.capital;
/* Un morceau d'écran qui se remet à jour tout seul, chaque seconde. */
const suivre = (e, faire) => { faire(e); vivants.push(() => faire(e)); return e; };
const montantVif = (nom, lire, ecrire, classe = "") => suivre(el(nom), (e) => { const v = lire(); e.textContent = ecrire(v); e.className = `${classe} ${etat(v)}`; });

/* Le grand montant : chaque chiffre est une roue qui tourne jusqu'à sa valeur. Les centimes sont plus petits. */
function rouler(boite, texte, fige) {
  const c = [...texte], chiffre = (x) => /\d/.test(x), virgule = c.indexOf(","), memes = boite.children.length === c.length && c.every((x, i) => chiffre(x) === boite.children[i].classList.contains("roue"));
  boite.setAttribute("aria-label", texte);
  boite.classList.toggle("fige", !!fige);
  boite.classList.toggle("long", c.length > 11 && c.length <= 13); boite.classList.toggle("tres-long", c.length > 13);
  if (!memes) boite.replaceChildren(...c.map((x, i) => { const petit = virgule >= 0 && i >= virgule ? " petit" : ""; return chiffre(x)
    ? el("span", { class: "roue" + petit, "aria-hidden": "true" }, el("i", { style: `--n:${fige ? x : 0}` }, [..."0123456789"].map((n) => el("b", {}, n))))
    : el("span", { class: petit, "aria-hidden": "true" }, x); }));
  const poser = () => c.forEach((x, i) => (chiffre(x) ? boite.children[i].firstChild.style.setProperty("--n", x) : (boite.children[i].textContent = x)));
  if (!memes && !fige) boite.offsetWidth;
  poser();
}

/* L'argent d'un groupe de bots au fil du temps, sur la plage choisie, avec l'instant présent au bout. temoin : le bot auquel on le compare. */
function serie(noms, temoin) {
  const vif = enCours(), veille = (n) => { const v = D.bots[n].valeurs; return vif ? v.at(-1) : v.at(-2) ?? v[0]; };
  let t = D.t, lire = (n, i) => D.bots[n].valeurs[i];
  if (plage === "jour") {
    if (vif && !(D.minutes?.t[0] > vif[1])) { t = [vif[1]]; lire = veille; } // la séance vient d'ouvrir : pas encore de courbe
    else { t = D.minutes.t; lire = (n, i) => D.minutes.bots[n][i]; }
  }
  const instants = vif ? [...t, Math.max(Math.min(Date.now(), vif[2]), t.at(-1) + 1)] : t;
  const debut = plage === "semaine" || plage === "mois" ? Math.max(0, instants.findIndex((x) => x >= instants.at(-1) - PLAGES[plage][1] * 864e5)) : 0;
  const tracer = (l, k) => { const v = t.map((_, i) => k * somme(l.map((n) => lire(n, i)))); if (vif) v.push(k * total(l)); const base = plage === "jour" ? k * somme(l.map(veille)) : v[debut]; return { base, v: v.slice(debut) }; };
  const a = tracer(noms, 1), b = temoin ? tracer([temoin], noms.length) : null;
  return { t: instants.slice(debut), base: a.base, argent: a.v, v: a.v.map((x) => x - a.base), w: b?.v.map((x) => x - b.base) };
}
function plages() {
  const age = (D.t.at(-1) - D.t[0]) / 864e5, choix = Object.entries(PLAGES).filter(([k, [, j]]) => (k === "jour" ? D.ouverte && (D.minutes || enCours()) && D.t.length > 1 : age > j * 1.1));
  if (!choix.some(([k]) => k === plage)) plage = "tout";
  return choix.length < 2 ? null : el("div", { class: "plages", role: "group", "aria-label": "Période" }, choix.map(([k, [nom]]) => el("button", { type: "button", "aria-pressed": String(k === plage), onclick: () => { plage = k; const y = scrollY; dessiner(); scrollTo(0, y); } }, k === "tout" ? "Tout" : nom)));
}
/* « Tu as gagné aujourd'hui », « Tu as perdu jeudi », « Tu as gagné en 1 mois ». */
function periode() {
  if (plage === "tout") return "";
  if (plage !== "jour") return " en " + PLAGES[plage][0];
  const t = enCours()?.[1] ?? D.minutes.t[0], j = dansJours(t);
  return j === 0 ? " aujourd'hui" : j === -1 ? " hier" : " " + date(t, { weekday: "long" });
}
/* En haut à droite : ce que tu gagnes ou perds en ce moment, même si ton total dit le contraire. */
const fleche = (e) => (e === "nul" ? [] : [svg("svg", { viewBox: "0 0 12 12", "aria-hidden": "true" }, svg("path", { d: e === "gain" ? HAUSSE : BAISSE }))]);
const mouvement = (lire) => suivre(el("div", { class: "mouvement" }), (e) => {
  if (!ouverte()) { const p = prochaine(); return e.replaceChildren(el("strong", { class: "calme" }, "Bourse fermée"), el("span", {}, p ? "Ouvre " + bientot(p[1]) : "")); }
  const [t, prix] = passe[0] || [], s = t ? Math.round((Date.now() - t) / 1000) : 0;
  if (!direct() || s < 5) return e.replaceChildren(el("span", {}, direct() || !rates ? "Un instant…" : horsLigne ? "Hors connexion" : "Prix en retard"));
  const v = lire() - lire(prix), sens = etat(v);
  e.replaceChildren(el("strong", { class: sens }, fleche(sens), ecart(v)), el("span", {}, s >= 58 ? "en 1 minute" : `en ${s} secondes`));
});

/* Le décor : des éclats de verre bleu qui partent d'un point, dans tous les sens. Toujours les mêmes, pour ne pas distraire. */
function hasard(g) { return () => { g = (g * 1664525 + 1013904223) >>> 0; return g / 4294967296; }; }
function eclat(x, y, angle, long, large, [clair, sombre], force) {
  const g = svg("g", { transform: `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${angle.toFixed(0)})`, opacity: force.toFixed(2) }), t = long * 0.18;
  g.append(svg("path", { d: `M${-long / 2} 0L${t} ${-large}L${long / 2} 0Z`, fill: clair }), svg("path", { d: `M${-long / 2} 0L${t} ${large * 0.8}L${long / 2} 0Z`, fill: sombre })); // deux faces, comme du verre taillé
  return g;
}
const BLEUS = [["#7aabff", "#2f6bff"], ["#2f6bff", "#123a9e"], ["#1b4fd6", "#0b2468"], ["#123a9e", "#081a4c"]];
/* En haut de l'écran : une gerbe autour de (cx, cy). Les éclats sont sombres derrière les chiffres, vifs dans le vide. */
function gerbe(cx, cy, nombre, rayon, libre, anime) {
  const h = hasard(11), fond = svg("svg", { class: "eclats", "aria-hidden": "true" }), centre = svg("svg", { x: cx, y: cy }), proches = svg("g", {}), loin = svg("g", {});
  for (let i = 0; i < nombre; i++) {
    const a = (i / nombre) * 2 * Math.PI + (h() - 0.5) * 0.7, d = 22 + rayon * h() ** 0.8, x = Math.cos(a) * d * 1.05, y = Math.sin(a) * d, long = 7 + 52 * h() ** 2.4, vif = libre(x, y);
    if (vif < 0) continue;
    (d < rayon * 0.45 ? proches : loin).append(eclat(x, y, (a * 180) / Math.PI + (h() - 0.5) * 70, long, 1.2 + long * 0.1 * (0.6 + h()), BLEUS[vif ? Math.floor(h() * 3) : 3], vif ? 0.65 + 0.35 * h() : 0.8));
  }
  if (anime) for (const g of [proches, loin]) g.setAttribute("class", "part");
  centre.append(proches, loin); fond.append(centre);
  return fond;
}
/* Plus bas : quelques éclats posés sur les bords, loin des textes. */
function miettes() {
  const h = hasard(5), fond = svg("svg", { class: "eclats", "aria-hidden": "true" }), droite = svg("svg", { x: "100%" });
  for (let y = 40, i = 0; y < 3600; y += 150 + 170 * h(), i++) for (let k = 0; k < 2; k++) (i % 2 ? fond : droite).append(eclat((i % 2 ? 1 : -1) * (1 + 9 * h()), y + 26 * k * h(), h() * 180, 6 + 13 * h(), 1.1 + 1.4 * h(), BLEUS[Math.floor(h() * 3)], 0.8));
  fond.append(droite);
  return fond;
}
const feuille = (...dedans) => el("div", { class: "feuille" }, miettes(), ...dedans);

/* Le choix du niveau de risque. Sur la page d'un bot, on passe au même bot à l'autre niveau. */
function choisir(niv, bot) {
  niveau = niv; garder("niveau", niv);
  if (bot) { route = `bot/${bot}-${niv}`; history.replaceState(history.state, "", "#/" + route); }
  const y = scrollY; dessiner(); scrollTo(0, y); $('.paniers [aria-pressed="true"]')?.focus({ preventScroll: true });
}
const choixNiveau = (bot) => el("div", { class: "paniers", role: "group", "aria-label": "Niveau de risque" }, Object.entries(NIVEAUX).map(([k, [nom]]) => el("button", { type: "button", "aria-pressed": String(k === niveau), onclick: () => choisir(k, bot) },
  el("span", {}, nom), montantVif("strong", () => (bot ? gain(`${bot}-${k}`) : somme(miens(k).map(gain))), ecart))));
const entete = (nom, texte, avec) => el("header", { class: "entete" }, gerbe("82%", 58, 20, 150, (x, y) => (x < -120 ? -1 : y > 4 ? 0 : 1), nouveau), el("h1", {}, nom), texte ? el("p", {}, texte) : null, avec ? choixNiveau() : null);

function champ({ nom, bot, noms, temoin, sujet, legende, pied }) {
  const naissance = performance.now(), premier = nouveau && !reduit.matches, capital = D.capital * noms.length, choixPlage = plages(), mots = periode();
  let s, fin, large = 0;
  const calculer = () => { s = serie(noms, temoin); fin = s.v.length - 1; };
  calculer();
  const mot = el("p", { class: "mot" }), chiffre = el("div", { class: "chiffre", role: "img" }), reste = el("p", { class: "reste" }), quand = el("span");
  const pilule = el("span", { class: "pilule" }), sur = el("span"), trace = el("div", { class: "trace", role: "slider", tabindex: "0", "aria-label": "Remonter dans le temps", "aria-valuemin": "0" });
  reste.append(pilule, sur, quand);
  const boite = el("header", { class: "champ" }, gerbe("76%", 214, 54, 330, (x, y) => (y < -150 ? -1 : y > 300 ? -1 : (x < -40 && y > -84 && y < 56) || y > 70 ? 0 : 1), premier),
    el("div", { class: "haut" }, bot ? el("button", { class: "rond", type: "button", "aria-label": "Retour", onclick: () => (history.state?.dedans ? history.back() : aller("bots")) }, icone("retour")) : window.logo?.(), el("span", {}, nom), mouvement((avant) => total(noms, avant))), choixNiveau(bot),
    el("div", { class: "montant" }, mot, chiffre, reste), D.ouverte ? [trace, el("div", { class: "sous-trace" }, el("span", {}, instant(s.t[0])), temoin ? el("span", { class: "cle" }, legende) : null)] : el("div", { class: "calme-plat" }), choixPlage, pied);
  const poser = (i, fige, touche) => {
    const v = s.v[i], e = etat(v);
    boite.dataset.etat = e;
    mot.textContent = (e === "nul" ? `${sujet[0]} n'${sujet[1]} rien gagné ni perdu` : `${sujet[0]} ${sujet[1]} ${e === "gain" ? "gagné" : "perdu"}`) + mots;
    rouler(chiffre, ecart(v), fige);
    pilule.replaceChildren(...fleche(e), pct((100 * v) / s.base));
    sur.textContent = plage === "tout" ? `${argent(s.argent[i])} sur ${rond(capital)}` : argent(s.argent[i]); quand.textContent = instant(s.t[i]);
    sur.hidden = !!touche; quand.hidden = !touche;
    trace.setAttribute("aria-valuemax", fin); trace.setAttribute("aria-valuenow", i); trace.setAttribute("aria-valuetext", `${instant(s.t[i])} : ${ecart(v)}`);
  };
  const c = courbe(trace, poser, premier);
  poser(fin, !premier);
  if (!D.ouverte) return boite; // avant le premier achat, il n'y a rien à tracer
  boite.tracer = () => {
    if (trace.clientWidth === large) return; // la barre d'adresse qui se cache ne change que la hauteur
    const debut = !large; large = trace.clientWidth; c.tracer(s); poser(fin, !(debut && premier));
  };
  vivants.push(() => { if (c.occupe() || performance.now() - naissance < 1500) return; calculer(); c.tracer(s); poser(fin); });
  return boite;
}

function courbe(boite, poser, anime) {
  const m = { h: 14, b: 22, d: 26 }, a = (e, v) => { for (const k in v) e.setAttribute(k, v[k]); };
  let s, fin = 0, ici = 0, tenu = false, L = 1, H = 1, x, y, duree = 1;
  const zero = svg("line", { class: "zero", x1: 0 }), aire = svg("path", { fill: "url(#aire)" }), temoin = svg("path", { class: "temoin" }), ligne = svg("path", { class: "ligne" });
  const fil = svg("line", { class: "fil", y1: 0, visibility: "hidden" }), vie = svg("circle", { class: "vie", r: 9 }), point = svg("circle", { class: "point", r: 6 });
  const degrade = svg("linearGradient", { id: "aire", x1: 0, y1: 0, x2: 0, y2: 1 }, svg("stop", { offset: 0, style: "stop-color:var(--c);stop-opacity:.36" }), svg("stop", { offset: 1, style: "stop-color:var(--c);stop-opacity:0" }));
  const dessin = svg("svg", { "aria-hidden": "true" }, svg("defs", {}, degrade), zero, svg("g", anime ? { class: "entre" } : {}, aire, temoin, ligne), fil, ...(ouverte() ? [vie] : []), point);
  const placer = (i) => a(point, { cx: x(i), cy: y(s.v[i]) });
  const tracer = (nouvelle) => {
    s = nouvelle; fin = s.v.length - 1; L = boite.clientWidth; H = boite.clientHeight;
    const tout = [0, ...s.v, ...(s.w || [])], bas = Math.min(...tout), haut = Math.max(...tout), ampleur = haut - bas || 1; duree = s.t[fin] - s.t[0] || 1;
    x = (i) => ((s.t[i] - s.t[0]) / duree) * (L - m.d); y = (v) => m.h + ((haut - v) / ampleur) * (H - m.h - m.b);
    const chemin = (l) => "M" + l.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("L"), d = chemin(s.v);
    a(dessin, { viewBox: `0 0 ${L} ${H}` }); a(zero, { x2: L, y1: y(0), y2: y(0) }); a(ligne, { d }); a(aire, { d: `${d}L${x(fin)},${H}L0,${H}Z` }); if (s.w) a(temoin, { d: chemin(s.w) });
    a(vie, { cx: x(fin), cy: y(s.v[fin]) }); placer(fin); ici = fin;
  };
  const montrer = (i) => {
    i = Math.max(0, Math.min(fin, i));
    if (i !== ici && navigator.vibrate && navigator.userActivation?.hasBeenActive) navigator.vibrate(4);
    ici = i; tenu = true; poser(i, true, true); a(fil, { x1: x(i), x2: x(i), y2: H, visibility: "visible" }); placer(i); a(vie, { visibility: "hidden" });
  };
  const lacher = () => { if (!tenu) return; tenu = false; ici = fin; poser(fin, true); a(fil, { visibility: "hidden" }); vie.removeAttribute("visibility"); placer(fin); };
  const viser = (ev) => {
    const t = s.t[0] + ((ev.clientX - boite.getBoundingClientRect().left) / (L - m.d)) * duree;
    let i = s.t.findIndex((v) => v >= t); if (i < 0) i = fin;
    montrer(i > 0 && t - s.t[i - 1] < s.t[i] - t ? i - 1 : i);
  };
  boite.append(dessin);
  boite.onpointerdown = (ev) => { boite.setPointerCapture(ev.pointerId); viser(ev); };
  boite.onpointermove = (ev) => { if (ev.pointerType === "mouse" || boite.hasPointerCapture(ev.pointerId)) viser(ev); };
  boite.onpointerup = boite.onpointercancel = boite.onpointerleave = boite.onblur = lacher;
  boite.onkeydown = (ev) => { const k = { ArrowLeft: -1, ArrowRight: 1 }[ev.key]; if (k) { ev.preventDefault(); montrer(ici + k * Math.max(1, Math.round(fin / 40))); } };
  return { tracer, occupe: () => tenu };
}

function mini(n) {
  if (!D.ouverte) return null;
  const v = D.bots[n].valeurs, pas = Math.max(1, Math.floor(v.length / 40)), l = v.filter((_, i) => i % pas === 0 || i === v.length - 1).concat(valeurDe(n)), bas = Math.min(...l, D.capital), haut = Math.max(...l, D.capital);
  return svg("svg", { class: "mini " + etat(gain(n)), viewBox: "0 0 56 28", "aria-hidden": "true" }, svg("path", { d: "M" + l.map((x, i) => `${((i / Math.max(1, l.length - 1)) * 56).toFixed(1)},${(2 + (24 * (haut - x)) / (haut - bas || 1)).toFixed(1)}`).join("L") }));
}
const medaillon = (n, couleur = n) => el("span", { class: "medaillon", style: `--c:var(--${couleur})` }, icone(n));
const piece = (t) => el("span", { class: "piece", "aria-hidden": "true" }, t);

/* Un ordre passé ou à venir : [bot, titre, montant, raison, gain]. Un montant négatif est une vente. */
const ordre = ([bot, t, x, r, g], avecBot = true) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(t),
  el("div", {}, el("strong", {}, `${x > 0 ? "Achat" : "Vente"} ${titre(t)}`), avecBot ? el("span", { class: "doux" }, nomBot(bot)) : null),
  el("div", { class: "droite" }, el("strong", {}, argent(Math.abs(x))), g != null && net(g) ? el("span", { class: etat(g) }, ecart(g)) : null),
  el("p", { class: "motif" }, D.raisons[r] + ".")));
const passes = (l) => D.ordres.filter((o) => l.includes(o[1])).map(([j, bot, t, x, , g, r]) => Object.assign([bot, t, x, r, g], { jour: j }));
const prevus = (l) => D.avenir.filter((a) => l.includes(a[0])).sort((a, b) => Math.abs(b[2]) - Math.abs(a[2]));
const leJour = (j) => { const t = Date.parse(j + "T12:00"), n = dansJours(t); return n === 0 ? "Aujourd'hui" : n === -1 ? "Hier" : majuscule(jourLong(t)); };

/* ---------- Écrans ---------- */
function messages() {
  const l = [], retard = D.seances.filter(([, , f]) => f > D.t.at(-1) && f < Date.now() - 14 * 36e5);
  if (horsLigne) l.push(["Tu es hors connexion", `Voici les derniers résultats reçus, ${instant(D.maj)}.`]);
  else if (retard.length) l.push(["Les bots ne se réveillent plus", `Ils n'ont pas compté la séance de ${jourLong(retard[0][2])}. Rien n'est perdu : ils la rattraperont. Si ça dure, dis-le à Claude.`]);
  const blocs = l.map(([a, b]) => el("div", { class: "avertir", role: "status" }, icone("alerte"), el("div", {}, el("strong", {}, a), b)));
  if (TEL && D.apk > appareil().version) blocs.push(el("div", { class: "avertir" }, icone("telephone"), el("div", {}, el("strong", {}, "Une nouvelle version est prête"), el("p", { style: "margin:2px 0 12px" }, "Installe-la pour que tes notifications suivent les nouveaux bots. Télécharge-la, puis ouvre le fichier."), el("button", { class: "principal", type: "button", onclick: () => TEL.telecharger() }, "Mettre à jour"))));
  if (!TEL && android) blocs.push(el("div", { class: "avertir" }, icone("cloche"), el("div", {}, el("strong", {}, "Reçois tes gains en notification"), el("p", { style: "margin:2px 0 12px" }, "Avec l'application Android, ils s'affichent en direct, même quand elle est fermée."), el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application"))));
  return blocs;
}

/* Les prix des titres les plus présents chez tes bots, à ce niveau. */
function bandeau() {
  const poids = {};
  for (const n of miens()) for (const [t, q] of D.bots[n].positions) poids[t] = (poids[t] || 0) + q * D.prix[t][0];
  for (const [, t, x] of prevus(miens())) poids[t] = (poids[t] || 0) + Math.max(0, x);
  const l = [...new Set([...Object.entries(poids).sort((a, b) => b[1] - a[1]).map(([t]) => t).slice(0, 10), "SPY"])].filter((t) => D.prix[t]);
  const varie = (t) => { const c = enCours() ? cours[t] : null, [p, v] = c ? [c.prix, c.veille] : D.prix[t]; return 100 * (p / v - 1); };
  return el("ul", { class: "cours", "aria-label": "Prix des actions" }, l.map((t) => el("li", {}, el("span", {}, titre(t)), suivre(el("strong"), (e) => { e.textContent = argent(prixDe(t)); }), montantVif("span", () => varie(t), pct))));
}

/* Avant la toute première ouverture : ce que chaque bot a décidé d'acheter. */
function premiers() {
  const p = prochaine(), frais = 0.002 * somme(prevus(miens()).map((a) => Math.abs(a[2])));
  return el("section", {}, el("h2", {}, `Premiers achats ${p ? bientot(p[1]) : "bientôt"}`), el("p", { class: "phrase", style: "margin:6px 0 8px" }, `Tes bots ont déjà choisi. Leurs ordres partiront à l'ouverture de la bourse de New York. Au début, tu verras une petite perte, environ ${argent(frais, frais < 1 ? 2 : 0)} : ce sont les frais d'achat.`),
    el("ul", { class: "liste" }, miens().map((n) => { const l = prevus([n]), noms = l.map((a) => titre(a[1])); return el("li", {}, el("button", { class: "rang sans-trace", type: "button", onclick: () => aller("bot/" + n) }, medaillon(quel(n)),
      el("span", {}, el("strong", {}, nomBot(n)), el("span", { class: "doux" }, noms.length > 4 ? `${noms.slice(0, 3).join(", ")} et ${noms.length - 3} autres` : lister(noms) || "Reste à l'abri pour l'instant")), el("span", { class: "droite" }, el("strong", {}, argent(somme(l.map((a) => a[2])), 0))))); })));
}

function accueil() {
  const l = miens(), seul = "ancre-" + niveau, prevu = prevus(l), fait = passes(l), capital = D.capital * l.length;
  const avec = () => total(l) - capital, sans = () => l.length * gain(seul), fort = Math.max(...Object.keys(D.bots).map((n) => Math.abs(gain(n) / D.capital)), 0.002);
  const barre = (nom, lire) => [el("span", {}, nom), suivre(el("div", { class: "barre" }), (e) => { const v = lire(); e.style.cssText = `--c:var(--${etat(v) === "nul" ? "encre-2" : etat(v)});width:${(100 * Math.abs(v)) / Math.max(Math.abs(avec()), Math.abs(sans()), 0.01)}%`; }), montantVif("b", lire, ecart)];
  const caseBot = (n) => el("td", {}, suivre(el("button", { type: "button", onclick: () => { choisirSans(n); aller("bot/" + n); } }), (e) => { const g = gain(n); e.textContent = nombre(net(g), Math.abs(g) >= 1000 ? 0 : 2, "exceptZero"); e.className = etat(g); e.style.setProperty("--f", `${Math.round(6 + 26 * Math.min(1, Math.abs(g / D.capital) / fort) ** 0.7)}%`); e.setAttribute("aria-label", `${nomBot(n)}, ${NIVEAUX[n.split("-")[1]][0]} : ${ecart(g)}`); }));
  const tete = champ({ nom: "Argent fictif", noms: l, temoin: seul, sujet: ["Tu", "as"], legende: "Sans rien faire", pied: bandeau() });
  if (!D.ouverte) return [tete, feuille(messages(), premiers())];
  return [tete, feuille(messages(),
    el("section", {}, suivre(el("h2"), (e) => { const d = avec() - sans(); e.textContent = Math.abs(d) < 0.005 ? "Tes bots font pareil que ne rien faire" : d > 0 ? "Tes bots font mieux que ne rien faire" : "Pour l'instant, ne rien faire rapporte plus"; }),
      suivre(el("p", { class: "phrase", style: "margin-top:6px" }), (e) => { const d = avec() - sans(); e.replaceChildren("Écart : ", el("strong", {}, argent(Math.abs(d))), d >= 0 ? " en faveur de tes bots." : " en leur défaveur."); }),
      el("div", { class: "duel" }, barre("Avec les bots", avec), barre("Sans rien faire", sans))),
    prevu.length ? el("section", {}, el("div", { class: "titre" }, el("h2", {}, `À venir ${prochaine() ? bientot(prochaine()[1]) : ""}`), el("button", { class: "lien", type: "button", onclick: () => aller("activite") }, "Tout voir")), el("ul", { class: "liste" }, prevu.slice(0, 3).map((a) => ordre(a)))) : null,
    el("section", {}, el("div", { class: "titre" }, suivre(el("h2"), (e) => { const n = Object.keys(D.bots), g = n.filter((x) => net(gain(x)) > 0).length; e.textContent = g ? `${g} bot${g > 1 ? "s" : ""} sur ${n.length} gagne${g > 1 ? "nt" : ""}` : `Aucun des ${n.length} bots ne gagne pour l'instant`; })),
      el("table", { class: "carte-bots" }, el("colgroup", {}, el("col"), Object.keys(NIVEAUX).map(() => el("col"))),
        el("thead", {}, el("tr", {}, el("td"), Object.entries(NIVEAUX).map(([k, [nom]]) => el("th", { scope: "col", class: k === niveau ? "ici" : null }, nom)))),
        el("tbody", {}, Object.keys(BOTS).map((b) => el("tr", {}, el("th", { scope: "row" }, BOTS[b][0]), Object.keys(NIVEAUX).map((k) => caseBot(`${b}-${k}`)))))),
      el("p", { class: "doux", style: "margin-top:8px" }, "En dollars, depuis le début. Touche une case pour ouvrir le bot.")),
    fait.length ? el("section", {}, el("div", { class: "titre" }, el("h2", {}, "Derniers ordres"), el("button", { class: "lien", type: "button", onclick: () => aller("activite") }, "Tout voir")), el("ul", { class: "liste" }, fait.slice(0, 3).map((o) => ordre(o)))) : null)];
}
const choisirSans = (n) => { niveau = n.split("-")[1]; garder("niveau", niveau); };

/* La preuve par le passé : une barre par année depuis 1928. Touche une barre pour lire son année. */
function passeLong([an, baisse, , pire, recent, annees], qui) {
  const bien = annees.filter((x) => x > 0).length, fort = Math.max(...annees.map(Math.abs)), haut = Math.max(...annees), H = 72, z = (haut / (haut - Math.min(...annees))) * H, k = H / (haut - Math.min(...annees)), repos = `Chaque barre est une année, de ${D.preuves.depuis} à 2026.`;
  const legende = el("p", { class: "doux", role: "status" }, repos), barres = annees.map((x, i) => svg("rect", { class: x > 0 ? "gain" : "perte", x: i + 0.14, width: 0.72, y: x > 0 ? z - x * k : z, height: Math.max(0.6, Math.abs(x) * k) }));
  const dessin = svg("svg", { class: "annees", viewBox: `0 0 ${annees.length} ${H}`, preserveAspectRatio: "none", role: "img", "aria-label": `${bien} années gagnantes et ${annees.length - bien} perdantes` }, ...barres);
  const viser = (e) => { const r = dessin.getBoundingClientRect(), i = Math.max(0, Math.min(annees.length - 1, Math.floor(((e.clientX - r.left) / r.width) * annees.length))); dessin.classList.add("vise"); barres.forEach((b, j) => b.classList.toggle("la", j === i)); const annee = D.preuves.depuis + i; legende.replaceChildren(`En ${annee}${annee === 2026 ? ", jusqu'en octobre" : ""} : `, el("strong", { class: etat(annees[i]) }, pct(100 * annees[i], 1))); };
  const lacher = () => { dessin.classList.remove("vise"); legende.textContent = repos; };
  dessin.onpointerdown = (e) => { dessin.setPointerCapture(e.pointerId); viser(e); }; dessin.onpointermove = (e) => { if (e.pointerType === "mouse" || dessin.hasPointerCapture(e.pointerId)) viser(e); };
  dessin.onpointerup = dessin.onpointercancel = dessin.onpointerleave = lacher;
  return el("section", {}, el("h2", {}, `Et depuis ${D.preuves.depuis} ?`), el("p", { class: "phrase", style: "margin:6px 0 14px" }, `${qui} aurait gagné de l'argent `, el("strong", {}, `${bien} années sur ${annees.length}`), "."), dessin, legende,
    el("dl", { class: "faits", style: "margin-top:12px" }, [["Gain moyen par an", pct(100 * an, 1)], ["Par an depuis 2016", pct(100 * recent, 1)], ["Pire baisse", pct(-100 * baisse, 0)], ["Pires 12 mois", pct(100 * pire, 0)]].map(([a, b]) => el("div", {}, el("dt", {}, a), el("dd", {}, b)))),
    el("p", { class: "doux", style: "margin-top:10px" }, "Calculé sur l'histoire de la bourse américaine, frais et dividendes compris. Ce n'est pas une promesse pour la suite."));
}

/* Le chef apprend des résultats. Tant qu'il n'a pas fait ses preuves, il ne touche à rien. */
function chef() {
  const c = D.chef, k = montant / BASE, avec = k * (c.avec - BASE), sans = k * (c.sans - BASE), oui = Object.keys(BOTS).filter((b) => c.parts[b] > 0).map((b) => BOTS[b][0]), non = Object.keys(BOTS).filter((b) => !c.parts[b]).map((b) => BOTS[b][0]);
  const barre = (nom, v) => [el("span", {}, nom), el("div", { class: "barre", style: `--c:var(--${etat(v) === "nul" ? "encre-2" : etat(v)});width:${(100 * Math.abs(v)) / Math.max(Math.abs(avec), Math.abs(sans), 0.01)}%` }), el("b", { class: etat(v) }, ecart(v))];
  return el("section", {}, el("h2", {}, "Le chef d'équipe s'entraîne"), el("p", { class: "phrase", style: "margin-top:6px" }, "À chaque fin de mois, il regarde les résultats de l'année et retire l'argent aux bots qui rapportent moins que l'argent à l'abri."),
    el("p", { style: "margin-top:10px" }, non.length ? `En ce moment, il garderait ${lister(oui) || "tout l'argent à l'abri"} et se passerait de ${lister(non)}.` : "En ce moment, il garderait les 7 bots."),
    net(avec) || net(sans) ? el("div", { class: "duel" }, barre("Avec ses choix", avec), barre("Parts égales", sans)) : null,
    el("p", { class: "doux", style: "margin-top:12px" }, `Pour ${rond(montant)} partagés entre les 7 bots équilibrés. Il prendra les commandes à la fin de l'année seulement s'il a fait mieux que les parts égales.`));
}

function bots() {
  const l = miens().sort((a, b) => gain(b) - gain(a));
  return [entete("Bots", NIVEAUX[niveau][1], true), feuille(
    el("ol", { class: "liste" }, l.map((n) => el("li", {}, el("button", { class: D.ouverte ? "rang" : "rang sans-trace", type: "button", onclick: () => aller("bot/" + n) }, medaillon(quel(n)), el("span", {}, el("strong", {}, nomBot(n)), el("span", { class: "doux" }, BOTS[quel(n)][1])), mini(n),
      el("span", { class: "droite" }, suivre(el("strong"), (e) => { e.textContent = argent(valeurDe(n)); }), montantVif("span", () => gain(n), ecart)))))),
    passeLong(D.preuves.niveaux[niveau], `L'équipe au niveau ${NIVEAUX[niveau][0].toLowerCase()}`), D.chef ? chef() : null)];
}

function activite() {
  const l = miens(), prevu = prevus(l), jours = Map.groupBy ? Map.groupBy(passes(l), (o) => o.jour) : passes(l).reduce((m, o) => m.set(o.jour, [...(m.get(o.jour) || []), o]), new Map());
  const bloc = (nom, liste) => el("section", { style: "margin-top:0" }, el("h2", { class: "jour" }, nom), el("ul", { class: "liste" }, liste.map((o) => ordre(o))));
  return [entete("Activité", "Ce que tes bots achètent et vendent, et pourquoi.", true), feuille(
    prevu.length ? bloc(`À venir ${prochaine() ? bientot(prochaine()[1]) : ""}`, prevu) : null, [...jours].map(([j, x]) => bloc(leJour(j), x)),
    prevu.length || jours.size ? null : el("p", { class: "phrase" }, "Aucun ordre pour l'instant."))];
}

function fiche(n) {
  const b = D.bots[n], q = quel(n), [nom, , long, rythme, source] = BOTS[q], prevu = prevus([n]), fait = passes([n]).slice(0, 10), pourquoi = Object.fromEntries(b.avis.map((a) => [a[0], a])), tient = [...b.positions].sort((x, y) => y[1] * D.prix[y[0]][0] - x[1] * D.prix[x[0]][0]);
  const chiffre = (t, d) => el("div", {}, el("dt", {}, t), el("dd", {}, d)), part = (v) => `${nombre((100 * v) / valeurDe(n), 0)} % de son argent`, evite = b.avis.filter(([t, p]) => !p && !b.positions.some((x) => x[0] === t));
  const taux = (x) => nombre(100 * (D.taux + x), 1) + " % par an";
  return [champ({ nom, bot: q, noms: [n], temoin: q === "ancre" ? null : "ancre-" + niveau, sujet: ["Il", "a"], legende: "Ancre, sans rien faire" }), feuille(messages(),
    el("section", {}, el("p", { class: "phrase" }, long), el("p", { class: "doux", style: "margin-top:8px" }, `${rythme} ${source}`), el("p", { class: "doux", style: "margin-top:8px" }, el("strong", { style: "color:var(--encre)" }, NIVEAUX[niveau][0] + " : "), NIVEAUX[niveau][1][0].toLowerCase() + NIVEAUX[niveau][1].slice(1))),
    prevu.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, `À venir ${prochaine() ? bientot(prochaine()[1]) : ""}`), el("ul", { class: "liste" }, prevu.map((a) => ordre(a, false)))) : null,
    D.ouverte ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ce qu'il possède"), el("ul", { class: "liste" },
      tient.map(([t, x, mise]) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(t), el("div", {}, el("strong", {}, titre(t)), suivre(el("span", { class: "doux" }), (e) => { e.textContent = part(x * prixDe(t)); })), el("div", { class: "droite" }, suivre(el("strong"), (e) => { e.textContent = argent(x * prixDe(t)); }), montantVif("span", () => x * prixDe(t) - mise, ecart)), pourquoi[t]?.[1] ? el("p", { class: "motif" }, D.raisons[pourquoi[t][2]] + ".") : null))),
      Math.abs(b.argent) >= 0.005 * D.capital ? el("li", {}, el("div", { class: "rang sans-trace" }, b.argent > 0 ? medaillon("abri", "encre-2") : medaillon("emprunt", "encre-2"), el("div", {}, el("strong", {}, b.argent > 0 ? "Argent à l'abri" : "Argent emprunté"), el("span", { class: "doux" }, b.argent > 0 ? `Rapporte environ ${taux(-0.001)}` : `Coûte environ ${taux(0.015)}`)), el("div", { class: "droite" }, el("strong", {}, argent(b.argent))))) : null)) : null,
    evite.length && D.ouverte ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ce qu'il évite"), el("ul", { class: "liste" }, evite.map(([t, , r]) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(t), el("div", {}, el("strong", {}, titre(t)), el("span", { class: "doux" }, D.raisons[r] + "."))))))) : null,
    passeLong(D.preuves.bots[n], `${nom}, au niveau ${NIVEAUX[niveau][0].toLowerCase()},`),
    D.ouverte ? el("section", {}, el("h2", { style: "margin-bottom:12px" }, "Cette année"), el("dl", { class: "faits" }, chiffre("Pire baisse", pct(-100 * b.pire_baisse, 1)), chiffre("Frais payés", argent(b.frais)), chiffre("Dividendes reçus", argent(b.dividendes)), chiffre(b.interets < 0 ? "Intérêts payés" : "Intérêts reçus", argent(Math.abs(b.interets))), chiffre("Ordres passés", String(b.ordres)))) : null,
    fait.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ses derniers ordres"), [...new Set(fait.map((o) => o.jour))].map((j) => [el("h3", { class: "jour", style: "margin-top:14px" }, leJour(j)), el("ul", { class: "liste" }, fait.filter((o) => o.jour === j).map((o) => ordre(o, false)))])) : null)];
}

/* ---------- Réglages : le montant par bot, et les notifications de l'application Android ---------- */
const SENSIBILITES = { calme: ["Calme", 0.01, 0.03], normal: ["Normal", 0.005, 0.015], vif: ["Vif", 0.002, 0.007] }; // les mêmes valeurs sont dans android/…/Calcul.java
const etapesApk = () => el("ol", { class: "etapes" }, el("li", {}, "Touche « Télécharger l'application »."), el("li", {}, "Ouvre le fichier « arene.apk »."), el("li", {}, "Si Android bloque, autorise ton navigateur à installer des applications, puis reviens."), el("li", {}, "Touche « Installer », puis ouvre l'application et accepte les notifications."));
const redessiner = () => { const y = scrollY; dessiner(); scrollTo(0, y); };
/* Les frais et les gains sont proportionnels : changer le montant revient à tout multiplier. */
function echelle(d, k) {
  if (!d.bots || k === 1) return d;
  d.capital *= k;
  for (const b of Object.values(d.bots)) { for (const c of ["argent", "frais", "dividendes", "interets"]) b[c] *= k; b.valeurs = b.valeurs.map((x) => x * k); for (const p of b.positions) { p[1] *= k; p[2] *= k; } }
  if (d.minutes) for (const n in d.minutes.bots) d.minutes.bots[n] = d.minutes.bots[n].map((x) => x * k);
  for (const o of d.ordres) { o[3] *= k; if (o[5] != null) o[5] *= k; }
  for (const a of d.avenir) a[2] *= k;
  return d;
}
function choisirMontant(x) {
  x = Math.round(x);
  if (!(x >= 10 && x <= 1e6)) return false;
  echelle(D, x / montant); montant = x; garder("montant", x); TEL?.regler("montant", String(x)); passe = []; redessiner();
  return true;
}
function reglages() {
  const r = appareil(), ancien = TEL && r.version < 3, capital = D.capital * Object.keys(BOTS).length, [, sTotal, sBot] = SENSIBILITES[r?.sensibilite || "normal"];
  const regler = (cle, v) => { TEL.regler(cle, String(v)); redessiner(); };
  const bascule = (cle, nom, texte) => el("button", { class: "reglage", type: "button", role: "switch", "aria-checked": String(r[cle]), onclick: () => regler(cle, !r[cle]) }, el("span", {}, el("strong", {}, nom), el("span", { class: "doux" }, texte)), el("span", { class: "bascule", "aria-hidden": "true" }));
  const demande = (nom, texte, bouton, action) => el("div", { class: "avertir" }, icone("cloche"), el("div", {}, el("strong", {}, nom), el("p", { style: "margin:2px 0 12px" }, texte), el("button", { class: "principal", type: "button", onclick: action }, bouton)));
  const libre = el("input", { type: "number", inputmode: "numeric", min: "10", max: "1000000", step: "1", id: "libre", value: String(montant) }), refus = el("p", { class: "doux perte", role: "alert", hidden: "" }, "Choisis un montant entre 10 $ et 1 000 000 $.");
  const mise = ancien ? null : el("section", {}, el("h2", {}, "Argent fictif par bot"), el("p", { class: "phrase", style: "margin-top:6px" }, el("strong", {}, rond(montant)), ` pour chacun des 21 bots, soit ${rond(21 * montant)} en tout.`),
    el("div", { class: "montants", role: "group", "aria-label": "Montants proposés" }, [100, 500, 1000, 5000, 10000].map((x) => el("button", { type: "button", "aria-pressed": String(x === montant), onclick: () => choisirMontant(x) }, nombre(x, 0)))),
    el("form", { class: "libre", onsubmit: (e) => { e.preventDefault(); refus.hidden = choisirMontant(+libre.value); } }, el("label", { for: "libre" }, "Autre montant, en dollars"), el("div", {}, libre, el("button", { class: "second", type: "submit" }, "Choisir"))), refus,
    el("p", { class: "doux", style: "margin-top:10px" }, "Tout est recalculé depuis le début, comme si tu avais choisi ce montant le premier jour."));
  if (!TEL) return [entete("Réglages"), feuille(mise, el("section", {}, el("h2", { style: "margin-bottom:10px" }, "Notifications"), el("p", { style: "margin-bottom:14px" }, "Elles existent dans l'application Android : tes gains restent affichés, et ton téléphone te prévient quand ça bouge."), etapesApk(), el("p", { style: "margin-top:20px" }, el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application"))))];
  return [entete("Réglages"), feuille(ancien ? messages() : null, mise, el("section", {}, el("h2", { style: "margin-bottom:12px" }, "Notifications"),
    !r.autorise ? demande("Les notifications sont bloquées", "Autorise-les pour voir tes gains sans ouvrir l'application.", "Autoriser", () => TEL.autoriser()) : null,
    r.autorise && !r.batterie ? demande("Android peut endormir l'application", "Laisse-la active pour recevoir les alertes même écran éteint.", "La laisser active", () => TEL.batterie()) : null,
    bascule("direct", "Suivi en direct", "Une notification qui reste affichée, avec tes trois niveaux en vert ou en rouge."),
    bascule("alertes", "Me prévenir quand ça bouge", "Une alerte avec un son, seulement quand il se passe quelque chose.")),
    r.alertes ? el("section", {}, el("h2", {}, "Quand te prévenir ?"),
      el("div", { class: "segments", role: "group", "aria-label": "Sensibilité" }, Object.entries(SENSIBILITES).map(([k, [nom]]) => el("button", { type: "button", "aria-pressed": String(k === r.sensibilite), onclick: () => regler("sensibilite", k) }, nom))),
      el("ul", { class: "liste" }, [`Un de tes niveaux gagne ou perd encore ${rond(Math.round(capital * sTotal))}`, `Un bot gagne ou perd encore ${rond(Math.round(D.capital * sBot))}`, "Un niveau passe de la perte au gain, ou l'inverse", "Un autre bot prend la tête", "Tes bots achètent ou vendent", "La bourse ferme : ton bilan du jour"].map((x) => el("li", { style: "padding:12px 0" }, x)))) : null,
    el("p", { style: "margin-top:24px" }, el("button", { class: "second", type: "button", onclick: () => TEL.essai() }, "Envoyer une alerte d'essai")),
    r.historique.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Dernières alertes"), el("ul", { class: "liste" }, r.historique.map((h) => el("li", { style: "padding:12px 0" }, el("strong", { style: "display:block;font-weight:650" }, h.titre), el("span", { class: "doux" }, `${h.texte} ${majuscule(instant(h.t))}.`))))) : null)];
}
window.poserMarges = () => TEL.marges().split(",").forEach((x, i) => racine.style.setProperty(["--haut", "--bas"][i], x + "px")); // la place de la barre d'état et des boutons du téléphone
if (TEL) poserMarges();
window.reglagesChanges = () => { if (D?.bots && route === "reglages") redessiner(); };

function guide() {
  const bloc = (nom, ...dedans) => el("details", {}, el("summary", {}, el("span", {}, nom), icone("fleche", "i fleche")), el("div", { class: "dedans" }, dedans)), P = D.preuves.niveaux, seul = D.preuves.bots["ancre-equilibre"], bien = (p) => p[5].filter((x) => x > 0).length, [s] = D.seances, h = s ? heure(s[1]) : "15 h 30", f = s ? heure(s[2]) : "22 h 00";
  return [entete("Guide"), feuille(
    el("p", { class: "phrase", style: "margin-bottom:24px" }, "Tes 21 bots achètent de vraies actions américaines, aux vrais prix, avec de l'argent fictif. Rien n'est acheté en vrai."),
    bloc("Une journée de tes bots", el("p", {}, `La bourse de New York ouvre à ${h} et ferme à ${f}, heure de chez toi, du lundi au vendredi.`), el("p", {}, "Après la fermeture, chaque bot relit les prix et décide. Ses ordres partent le lendemain, à l'ouverture. Le reste du temps, il ne fait rien : c'est normal, et ça évite des frais.")),
    bloc("Les 7 bots", el("ul", { class: "liste", style: "padding:0;list-style:none;gap:0" }, Object.entries(BOTS).map(([k, [nom, , long, rythme]]) => el("li", {}, el("div", { class: "rang sans-trace" }, medaillon(k), el("div", {}, el("strong", {}, nom), el("span", { class: "doux" }, `${long} ${rythme}`))))))),
    bloc("Les 3 niveaux", Object.values(NIVEAUX).map(([nom, texte]) => el("p", {}, el("strong", {}, nom + " : "), texte[0].toLowerCase() + texte.slice(1))), el("p", {}, "Les 7 bots existent à chaque niveau, avec le même argent au départ.")),
    bloc("S&P 500, Nasdaq 100, c'est quoi ?", el("p", {}, "Des paniers d'actions tout prêts, qui s'achètent comme une seule action."), el("p", {}, el("strong", {}, "S&P 500 : "), "les 500 plus grandes entreprises américaines."), el("p", {}, el("strong", {}, "Nasdaq 100 : "), "100 grandes entreprises, surtout dans la technologie."), el("p", {}, el("strong", {}, "Bourse américaine : "), "plus de 3 000 entreprises, des géants aux petites."), el("p", {}, el("strong", {}, "Énergie, Santé, Finance… : "), "les entreprises du S&P 500, rangées par secteur.")),
    bloc("Vont-ils tous gagner ?", el("p", {}, el("strong", {}, "Personne ne peut le promettre."), " Mais ils ne jouent pas au hasard. Chaque méthode vient d'une étude publiée ou d'un bot libre connu."),
      el("p", {}, "27 méthodes ont passé un examen sur les prix du passé, avec des règles fixées avant de voir les résultats. Les meilleures ont été revérifiées sur des marchés jamais regardés. Il en reste 6, plus Ancre qui sert de témoin."),
      el("p", {}, `Depuis ${D.preuves.depuis}, l'équipe aurait gagné ${bien(P.prudent)} années sur ${P.prudent[5].length} au niveau prudent, ${bien(P.equilibre)} au niveau équilibré et ${bien(P.offensif)} au niveau offensif. Il faut donc t'attendre à une année perdante sur trois ou quatre.`),
      el("p", {}, `Depuis 2016, l'équipe équilibrée a même gagné moins qu'Ancre : ${pct(100 * P.equilibre[4], 1)} par an contre ${pct(100 * seul[4], 1)}, car la bourse a beaucoup monté. Sa force, c'est de moins s'effondrer dans les grands krachs : ${pct(-100 * P.equilibre[1], 0)} au pire, contre ${pct(-100 * seul[1], 0)}.`)),
    bloc("Ancre, ou « sans rien faire »", el("p", {}, "Ancre achète toute la bourse américaine au départ, puis attend. Il montre ce que tu aurais eu sans tes autres bots : c'est la ligne en pointillés sur les courbes.")),
    bloc("Le chiffre en haut à droite", el("p", {}, "Quand la bourse est ouverte, c'est ce que tu as gagné ou perdu pendant la dernière minute. Il peut être vert alors que ton total est rouge : tu perds depuis le début, mais tu es en train de remonter."), el("p", {}, "Quand la bourse est fermée, les prix ne bougent plus.")),
    bloc("Les frais et les dividendes", el("p", {}, "Chaque achat ou vente coûte 0,20 % : la commission, le change et l'écart entre le prix d'achat et le prix de vente. Un vrai courtier te coûterait à peu près pareil."), el("p", {}, "Les dividendes, l'argent que les entreprises versent à leurs actionnaires, sont comptés, moins 15 % d'impôt américain.")),
    D.avant ? bloc("La première partie, avec les cryptos", el("p", {}, `Elle s'est arrêtée le 31 décembre 2026, quand tu as choisi de garder seulement les actions. Ses 63 bots ont fini à `, el("strong", { class: etat(D.avant[0]) }, ecart(D.avant[0])), ` pour ${rond(D.avant[1])} au départ. Les nouveaux bots repartent de zéro.`)) : null,
    TEL ? null : bloc("Installer l'application Android", etapesApk(), el("p", {}, el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application"))),
    el("p", { class: "doux", style: "margin-top:20px" }, `Dernière séance comptée : ${jourLong(D.t.at(-1))}. Prix : CNBC et Yahoo.`))];
}

/* ---------- Navigation et chargement ---------- */
const lire = () => decodeURIComponent(location.hash.replace(/^#\/?/, "")) || "accueil";
function aller(r) { history.pushState({ dedans: true }, "", "#/" + r); changer(r, "avant"); }
function changer(r, sens) {
  const fiches = r.startsWith("bot/") || route.startsWith("bot/");
  const faire = () => { route = r; nouveau = true; dessiner(); scrollTo(0, 0); ecran.focus({ preventScroll: true }); };
  if (!document.startViewTransition || reduit.matches) return faire();
  racine.dataset.sens = fiches ? sens : "";
  document.startViewTransition(faire).ready.catch(() => {}); // deux touches rapprochées : la première animation est abandonnée
}
addEventListener("popstate", () => changer(lire(), "arriere"));
window.ouvrir = (r) => {
  const [quoi, n] = r.split("/");
  if (quoi === "niveau") { if (NIVEAUX[n]) { niveau = n; garder("niveau", n); } r = "accueil"; }
  if (quoi === "partie") r = "accueil"; // une notification de l'ancienne version
  if (r === "alertes") r = "reglages";
  if (r !== route) aller(r); else if (D) dessiner();
}; // une notification touchée ouvre le bon écran

function dessiner() {
  const nom = route.split("/")[1], fait = { accueil, bots, activite, reglages, guide }[route];
  if (nom && D?.bots?.[nom]) niveau = nom.split("-")[1];
  vivants = [];
  document.getElementById("onglets").replaceChildren(...ONGLETS.map(([k, t]) => el("a", { href: "#/" + k, "aria-current": k === route || (k === "bots" && nom) ? "page" : null, onclick: (e) => { e.preventDefault(); k === route ? scrollTo({ top: 0, behavior: "smooth" }) : aller(k); } }, icone(k), t)));
  if (!D) {
    if (panne) ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Impossible de charger les résultats"), el("p", {}, "Vérifie ta connexion, puis réessaie."), el("button", { class: "principal", type: "button", onclick: () => charger() }, "Réessayer")));
    else ecran.replaceChildren(el("header", { class: "champ", style: "height:560px", "aria-busy": "true", "aria-label": "Chargement" }, el("div", { class: "montant", style: "padding-top:140px;display:grid;gap:14px" }, el("span", { class: "os", style: "width:120px;height:20px" }), el("span", { class: "os", style: "width:240px;height:62px" }), el("span", { class: "os", style: "width:190px;height:20px" }))));
    return;
  }
  if (!D.bots) return ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Tes bots se préparent"), el("p", {}, "Les résultats apparaîtront ici tout seuls.")));
  ecran.replaceChildren(...(nom && D.bots[nom] ? fiche(nom) : (fait || accueil)()).filter(Boolean));
  $(".champ", ecran)?.tracer?.();
  nouveau = false;
}
async function charger() {
  if (occupe) return;
  occupe = true;
  try {
    const r = await fetch((TEL && appareil().version < 3 ? SITE : "") + "bourse.json", { cache: "no-store" }); // l'ancienne application ne connaît pas ce fichier : on le lit sur le site
    if (!r.ok) throw new Error(r.status);
    const d = echelle(await r.json(), montant / BASE), avant = horsLigne; horsLigne = r.headers.get("X-Hors-Ligne") === "1"; panne = null;
    if (!D || d.maj !== D.maj || avant !== horsLigne) { const y = scrollY; nouveau = !D; D = d; dessiner(); if (!nouveau) scrollTo(0, y); }
  } catch (e) {
    panne = e; if (!D) dessiner(); else if (!horsLigne) { horsLigne = true; dessiner(); }
  } finally { occupe = false; coter(); clearTimeout(retour); if (horsLigne || panne) retour = setTimeout(relire, 10000); }
}
const relire = () => { if (document.visibilityState === "visible" && document.activeElement?.id !== "libre") charger(); }; // jamais pendant qu'on tape un montant
addEventListener("resize", () => $(".champ", ecran)?.tracer?.());
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") charger(); else { clearTimeout(reveil); passe = []; } });
setInterval(() => { if (document.visibilityState !== "visible" || !D?.bots) return; retenir(); vivants.forEach((f) => f()); }, 1000);
setInterval(relire, 60000);
addEventListener("online", relire);
if (!TEL && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {}); // sans lui, il manque seulement la copie hors ligne
route = lire(); dessiner(); charger();
