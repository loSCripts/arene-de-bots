"use strict";
const NOMS = { regles: "Règles", opinion: "Opinion", copie: "Copie", ia_rapide: "IA rapide", ia_reflechie: "IA réfléchie", ia_memoire: "IA à mémoire", apprenti: "Apprenti", tranquille: "Le témoin" };
const PANIERS = { crypto: "Crypto", actions: "Actions", mixte: "Mélange" }; // trois parties séparées, chacune avec ses bots et son argent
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
  retour: "M15 5l-7 7 7 7", maj: "M20 11a8 8 0 1 0-2.3 6.2M20 5v6h-6", fleche: "M6 9l6 6 6-6", alerte: "M12 4l9 16H3zM12 10v4M12 17v.1", alertes: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4", cloche: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4", telephone: "M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM11 18h2",
  regles: "M3 17l6-6 4 4 8-9M15 6h6v6", opinion: "M4 5h12v14H6a2 2 0 0 1-2-2zM16 9h4v8a2 2 0 0 1-2 2h-2M7.5 9h5M7.5 12.5h5M7.5 16h3", copie: "M9 9h11v11H9zM5 15H4V4h11v1", ia_rapide: "M13 3L5 14h6l-1 7 8-11h-6z",
  ia_reflechie: "M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9", ia_memoire: "M5 4h5a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H5zM19 4h-5a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h5z", apprenti: "M2 9l10-5 10 5-10 5zM6 11v5c2 2 10 2 12 0v-5M22 9v6", tranquille: "M8 5v14M16 5v14",
};
const ONGLETS = [["accueil", "Accueil"], ["bots", "Bots"], ["activite", "Activité"], ["alertes", "Alertes"], ["guide", "Guide"]];
const HAUSSE = "M6 1l5 9H1z", BAISSE = "M6 11L1 2h10z";
const reduit = matchMedia("(prefers-reduced-motion: reduce)"), ecran = document.getElementById("ecran"), racine = document.documentElement;
let D = null, horsLigne = false, panne = null, occupe = false, plage = "tout", risque = "equilibre", route = "accueil", nouveau = true, panier = "crypto";
try { panier = localStorage.getItem("panier") || panier; } catch { /* mémoire du navigateur bloquée : on commence par la crypto */ }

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
const miens = (p = panier) => Object.entries(D.bots).filter(([, b]) => b.cerveau !== "tranquille" && b.panier === p);
const nomDe = (cerveau, profil, p = panier) => `${cerveau}_${profil}${p === "mixte" ? "" : "_" + p}`;
const temoinDe = (b) => D.bots[nomDe("tranquille", b.profil, b.panier)];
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

/* ---------- Prix en direct ----------
   Entre deux passages des bots, l'application recalcule leur argent avec les prix publics d'Hyperliquid. */
let prise = null, cours = {}, passe = [], vivants = [], essais = 0, relance = 0;
const direct = () => prise?.readyState === 1 && Object.keys(cours).length > 0;
function brancher() {
  if (!D?.partie || !enCours() || document.visibilityState !== "visible" || prise) return;
  clearTimeout(relance);
  const p = prise = new WebSocket("wss://api.hyperliquid.xyz/ws");
  p.onopen = () => { for (const coin of D.actifs) p.send(JSON.stringify({ method: "subscribe", subscription: { type: "activeAssetCtx", coin } })); };
  p.onmessage = (e) => {
    const m = JSON.parse(e.data); if (m.channel !== "activeAssetCtx") return;
    const prix = +(m.data.ctx.midPx || m.data.ctx.markPx); if (prix > 0) { essais = 0; cours[m.data.coin] = { prix, veille: +m.data.ctx.prevDayPx }; }
  };
  p.onclose = () => { if (prise === p) { prise = null; relance = setTimeout(brancher, Math.min(30000, 1000 * 2 ** essais++)); } };
}
function debrancher() { clearTimeout(relance); const p = prise; prise = null; p?.close(); }

/* Les prix de la dernière minute, pour savoir ce que tu gagnes ou perds en ce moment. */
function retenir() {
  const t = Date.now();
  if (!direct() || !D.actifs.every((a) => cours[a])) return;
  passe.push([t, Object.fromEntries(D.actifs.map((a) => [a, cours[a].prix]))]);
  while (passe[0][0] < t - 60500) passe.shift();
}

/* Le prix d'une position : celui du marché, arrêté à la coupure de perte. Un prix absurde est ignoré. */
function prixDe([a, , , , connu, coupure, qte], avant) {
  const p = avant ? avant[a] : cours[a]?.prix;
  if (!p || Math.abs(p / connu - 1) > 0.4) return connu;
  return coupure == null ? p : qte > 0 ? Math.max(p, coupure) : Math.min(p, coupure);
}
const valeurDe = (b, avant) => (enCours() && b.positions.length ? b.especes + somme(b.positions.map((p) => p[6] * (prixDe(p, avant) - p[3]))) : b.valeur);
const gain = (b) => valeurDe(b) - b.capital;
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

/* Une série : l'argent au fil du temps, sur la plage choisie, avec l'instant présent au bout. */
function serie(valeurs, capital, temoin, v, w) {
  const vif = enCours() && Object.keys(cours).length > 0, t = vif ? [...D.t, Math.max(Date.now(), D.t.at(-1) + 1)] : D.t, a = vif ? [...valeurs, v] : valeurs, b = temoin && (vif ? [...temoin, w] : temoin);
  const h = { "6h": 6, "24h": 24 }[plage], debut = h ? Math.max(0, t.findIndex((x) => x >= t.at(-1) - h * 36e5)) : 0, base = debut ? a[debut] : capital, baseT = b && (debut ? b[debut] : capital);
  return { t: t.slice(debut), v: a.slice(debut).map((x) => x - base), w: b?.slice(debut).map((x) => x - baseT), base, argent: a.slice(debut) };
}
function plages() {
  const age = D.t.at(-1) - D.t[0], choix = [["6h", "6 h", 6], ["24h", "24 h", 24], ["tout", "Depuis le début", 0]].filter(([, , h]) => age > h * 36e5 * 1.1);
  if (!choix.some(([k]) => k === plage)) plage = "tout";
  return choix.length < 2 ? null : el("div", { class: "plages", role: "group", "aria-label": "Période" }, choix.map(([k, nom]) => el("button", { type: "button", "aria-pressed": String(k === plage), onclick: () => { plage = k; dessiner(); } }, nom)));
}
/* En haut à droite : ce que tu gagnes ou perds en ce moment, même si ton total dit le contraire. */
const fleche = (e) => (e === "nul" ? [] : [svg("svg", { viewBox: "0 0 12 12", "aria-hidden": "true" }, svg("path", { d: e === "gain" ? HAUSSE : BAISSE }))]);
const mouvement = (lire) => suivre(el("div", { class: "mouvement" }), (e) => {
  if (!enCours()) return e.replaceChildren(el("span", {}, "Partie finie"));
  const [t, prix] = passe[0] || [], s = t ? Math.round((Date.now() - t) / 1000) : 0;
  if (!direct() || s < 2) return e.replaceChildren(el("span", {}, horsLigne && !direct() ? "Hors connexion" : "Un instant…"));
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

/* Le choix de la partie : crypto, actions, ou les deux ensemble. Sur la page d'un bot, on passe au même bot dans l'autre partie. */
function choisir(p, bot) {
  panier = p;
  try { localStorage.setItem("panier", p); } catch { /* le choix ne sera pas retenu */ }
  if (bot) { route = "bot/" + bot; history.replaceState(history.state, "", "#/" + route); }
  const y = scrollY; dessiner(); scrollTo(0, y); $('.paniers [aria-pressed="true"]')?.focus({ preventScroll: true });
}
function choixPanier(bot) {
  const l = Object.keys(D.paniers), dans = (p) => bot && nomDe(bot.cerveau, bot.profil, p);
  return l.length < 2 ? null : el("div", { class: "paniers", role: "group", "aria-label": "Partie" }, l.map((p) => el("button", { type: "button", "aria-pressed": String(p === panier), onclick: () => choisir(p, dans(p)) },
    el("span", {}, PANIERS[p]), montantVif("strong", () => (bot ? gain(D.bots[dans(p)]) : somme(miens(p).map(([, b]) => gain(b)))), ecart))));
}
const entete = (titre, texte, avec) => el("header", { class: "entete" }, gerbe("82%", 58, 20, 150, (x, y) => (x < -120 ? -1 : y > 4 ? 0 : 1), nouveau), el("h1", {}, titre), texte ? el("p", {}, texte) : null, avec ? choixPanier() : null);

function champ({ titre, bot, valeurs, capital, temoin, vif, sujet, legende, pied }) {
  const naissance = performance.now(), premier = nouveau && !reduit.matches;
  let s, fin, large = 0;
  const calculer = () => { s = serie(valeurs, capital, temoin, ...vif()); fin = s.v.length - 1; };
  calculer();
  const mot = el("p", { class: "mot" }), chiffre = el("div", { class: "chiffre", role: "img" }), reste = el("p", { class: "reste" }), quand = el("span");
  const pilule = el("span", { class: "pilule" }), total = el("span"), trace = el("div", { class: "trace", role: "slider", tabindex: "0", "aria-label": "Remonter dans le temps", "aria-valuemin": "0" });
  reste.append(pilule, total, quand);
  const boite = el("header", { class: "champ" }, gerbe("76%", 214, 54, 330, (x, y) => (y < -150 ? -1 : y > 300 ? -1 : (x < -40 && y > -84 && y < 56) || y > 70 ? 0 : 1), premier),
    el("div", { class: "haut" }, bot ? el("button", { class: "rond", type: "button", "aria-label": "Retour", onclick: () => (history.state?.dedans ? history.back() : aller("bots")) }, icone("retour")) : window.logo?.(), el("span", {}, titre),
      mouvement((avant) => vif(avant)[0])), choixPanier(bot),
    el("div", { class: "montant" }, mot, chiffre, reste), trace,
    el("div", { class: "sous-trace" }, el("span", {}, D.t.length > 1 ? instant(s.t[0]) : ""), temoin ? el("span", { class: "cle" }, legende) : null), plages(), pied);
  const poser = (i, fige, touche) => {
    const v = s.v[i], e = etat(v);
    boite.dataset.etat = e;
    mot.textContent = (e === "nul" ? `${sujet[0]} n'${sujet[1]} rien gagné ni perdu` : `${sujet[0]} ${sujet[1]} ${e === "gain" ? "gagné" : "perdu"}`) + (plage === "tout" ? "" : ` en ${plage.replace("h", "")} h`);
    rouler(chiffre, ecart(v), fige);
    pilule.replaceChildren(...fleche(e), pct((100 * v) / s.base));
    total.textContent = `${argent(s.argent[i])} sur ${rond(capital)}`; quand.textContent = instant(s.t[i]);
    total.hidden = !!touche; quand.hidden = !touche;
    trace.setAttribute("aria-valuemax", fin); trace.setAttribute("aria-valuenow", i); trace.setAttribute("aria-valuetext", `${instant(s.t[i])} : ${ecart(v)}`);
  };
  const c = courbe(trace, poser, premier);
  poser(fin, !premier);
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
  const dessin = svg("svg", { "aria-hidden": "true" }, svg("defs", {}, degrade), zero, svg("g", anime ? { class: "entre" } : {}, aire, temoin, ligne), fil, ...(enCours() ? [vie] : []), point);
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

function mini(b) {
  const pas = Math.max(1, Math.floor(b.valeurs.length / 40)), l = b.valeurs.filter((_, i) => i % pas === 0 || i === b.valeurs.length - 1).concat(valeurDe(b)), bas = Math.min(...l, b.capital), haut = Math.max(...l, b.capital);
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
const TEL = window.Telephone || null, android = /Android/.test(navigator.userAgent);
function messages() {
  const silence = Date.now() - D.partie.dernier_passage, l = [];
  if (horsLigne && !direct()) l.push(["Tu es hors connexion", `Voici les derniers résultats reçus, de ${heure(D.maj)}.`]);
  else if (enCours() && silence > 72e5) l.push(["Les bots ne se réveillent plus", `Leur dernier passage date de ${depuis(silence)}. Tes gains suivent toujours les prix, mais les bots n'achètent et ne vendent plus. Dis-le à Claude.`]);
  const blocs = l.map(([titre, texte]) => el("div", { class: "avertir", role: "status" }, icone("alerte"), el("div", {}, el("strong", {}, titre), texte)));
  if (TEL && D.apk > JSON.parse(TEL.lire()).version) blocs.push(el("div", { class: "avertir" }, icone("telephone"), el("div", {}, el("strong", {}, "Une nouvelle version est prête"), el("p", { style: "margin:2px 0 12px" }, "Télécharge-la, puis ouvre le fichier pour la mettre à jour."), el("button", { class: "principal", type: "button", onclick: () => TEL.telecharger() }, "Mettre à jour"))));
  if (!TEL && android) blocs.push(el("div", { class: "avertir" }, icone("cloche"), el("div", {}, el("strong", {}, "Reçois tes gains en notification"), el("p", { style: "margin:2px 0 12px" }, "Avec l'application Android, ils s'affichent en direct, même quand elle est fermée."), el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application"))));
  return blocs;
}

function bandeau() {
  if (!enCours()) return null;
  return el("ul", { class: "cours", "aria-label": "Prix en direct" }, D.paniers[panier].map((a) => el("li", {}, el("span", {}, actif(a)),
    suivre(el("strong"), (e) => { const p = cours[a]?.prix ?? D.prix[a]; e.textContent = p ? argent(p, p >= 1000 ? 0 : 2) : "…"; }),
    suivre(el("span"), (e) => { const c = cours[a], v = c?.veille ? 100 * (c.prix / c.veille - 1) : null; e.textContent = v == null ? "\u00a0" : pct(v); e.className = v == null ? "" : etat(v); }))));
}

const lesOrdres = () => D.ordres.filter((o) => D.bots[o[1]].panier === panier);
function accueil() {
  const bots = miens(), n = D.t.length, capital = somme(bots.map(([, b]) => b.capital)), t = temoinDe, ordres = lesOrdres();
  const total = Array.from({ length: n }, (_, i) => somme(bots.map(([, b]) => b.valeurs[i]))), repos = Array.from({ length: n }, (_, i) => somme(bots.map(([, b]) => (b.capital * t(b).valeurs[i]) / t(b).capital)));
  const vif = (avant) => [somme(bots.map(([, b]) => valeurDe(b, avant))), somme(bots.map(([, b]) => (b.capital * valeurDe(t(b), avant)) / t(b).capital))];
  const avec = () => vif()[0] - capital, sans = () => vif()[1] - capital, fort = () => Math.max(...bots.map(([, b]) => Math.abs(gain(b) / b.capital)), 0.002);
  const barre = (nom, lire) => [el("span", {}, nom), suivre(el("div", { class: "barre" }), (e) => { const v = lire(); e.style.cssText = `--c:var(--${etat(v) === "nul" ? "encre-2" : etat(v)});width:${(100 * Math.abs(v)) / Math.max(Math.abs(avec()), Math.abs(sans()), 0.01)}%`; }), montantVif("b", lire, ecart)];
  const caseBot = (nom) => { const b = D.bots[nom]; return el("td", {}, suivre(el("button", { type: "button", onclick: () => aller("bot/" + nom) }), (e) => { const g = gain(b); e.textContent = nombre(net(g), 2, "exceptZero"); e.className = etat(g); e.style.setProperty("--f", `${Math.round(6 + 26 * Math.min(1, Math.abs(g / b.capital) / fort()) ** 0.7)}%`); e.setAttribute("aria-label", `${nomBot(nom)} : ${ecart(g)}`); })); };
  return [
    champ({ titre: "Argent fictif", valeurs: total, capital, temoin: repos, vif, sujet: ["Tu", "as"], legende: "Sans bots", pied: bandeau() }),
    feuille(messages(),
      el("section", {}, suivre(el("h2"), (e) => { const d = avec() - sans(); e.textContent = Math.abs(d) < 0.005 ? "Tes bots font comme si tu n'avais rien fait" : d > 0 ? "Tes bots font mieux que ne rien faire" : "Ne rien faire aurait été mieux"; }),
        suivre(el("p", { class: "phrase", style: "margin-top:6px" }), (e) => { const d = avec() - sans(); e.replaceChildren("Écart : ", el("strong", {}, argent(Math.abs(d))), d >= 0 ? " en faveur de tes bots." : " en leur défaveur."); }),
        el("div", { class: "duel" }, barre("Avec bots", avec), barre("Sans bots", sans))),
      el("section", {}, el("div", { class: "titre" }, suivre(el("h2"), (e) => { const g = bots.filter(([, b]) => net(gain(b)) > 0).length; e.textContent = g ? `${g} bot${g > 1 ? "s" : ""} sur ${bots.length} gagne${g > 1 ? "nt" : ""}` : `Aucun des ${bots.length} bots ne gagne`; })),
        el("table", { class: "carte-bots" }, el("colgroup", {}, el("col"), Object.keys(D.profils).map(() => el("col"))),
          el("thead", {}, el("tr", {}, el("td"), Object.keys(D.profils).map((p) => el("th", { scope: "col" }, PROFILS[p])))),
          el("tbody", {}, D.cerveaux.map((c) => el("tr", {}, el("th", { scope: "row" }, NOMS[c]), Object.keys(D.profils).map((p) => caseBot(nomDe(c, p))))))),
        el("p", { class: "doux", style: "margin-top:8px" }, "En dollars. Touche une case pour ouvrir le bot.")),
      ordres.length ? el("section", {}, el("div", { class: "titre" }, el("h2", {}, "Derniers ordres"), el("button", { class: "lien", type: "button", onclick: () => aller("activite") }, "Tout voir")), el("ul", { class: "liste" }, regrouper(ordres).slice(0, 3).map(ordre))) : null),
  ];
}

function bots() {
  const l = Object.entries(D.bots).filter(([, b]) => b.profil === risque && b.panier === panier).sort((a, b) => gain(b[1]) / b[1].capital - gain(a[1]) / a[1].capital), r = D.profils[risque], c = [...new Set(l.map(([, b]) => b.capital))];
  const part = (x) => (c.length === 1 ? rond(Math.round(c[0] * x * 100) / 100) : `${nombre(100 * x, 0)} % de son argent`);
  return [entete("Classement", "Un bot placé sous le témoin ne sert à rien.", true), feuille(
    el("div", { class: "segments", role: "group", "aria-label": "Niveau de risque" }, Object.keys(D.profils).map((p) => el("button", { type: "button", "aria-pressed": String(p === risque), onclick: () => { risque = p; dessiner(); } }, PROFILS[p]))),
    el("p", { class: "doux" }, `Mise au plus ${part(r.part_max)}${r.part_max > 1 ? ", en empruntant" : ""}. S'arrête s'il lui reste ${part(1 - r.arret)}.`),
    el("ol", { class: "liste", style: "margin-top:8px" }, l.map(([n, b]) => el("li", { class: b.cerveau === "tranquille" ? "temoin-ligne" : null }, el("button", { class: "rang", type: "button", onclick: () => aller("bot/" + n) }, medaillon(b.cerveau),
      el("span", {}, el("strong", {}, NOMS[b.cerveau]), el("span", { class: "doux" }, b.arret ? "Arrêté" : CERVEAUX[b.cerveau][1] ? `Effort ${CERVEAUX[b.cerveau][1].split(",")[0]}` : "Ne fait rien")), mini(b),
      el("span", { class: "droite" }, suivre(el("strong"), (e) => { e.textContent = argent(valeurDe(b)); }), montantVif("span", () => gain(b), ecart)))))))];
}

function activite() {
  const jours = {}, ordres = lesOrdres().slice(0, 80);
  for (const o of regrouper(ordres)) (jours[new Date(o[0]).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })] ||= []).push(o);
  return [entete("Activité", "Ce que tes bots achètent et vendent, et pourquoi.", true), feuille(
    Object.entries(jours).map(([j, l]) => el("section", { style: "margin-top:0" }, el("h2", { class: "jour" }, j[0].toUpperCase() + j.slice(1)), el("ul", { class: "liste" }, l.map(ordre)))),
    ordres.length ? null : el("p", { class: "phrase" }, "Aucun ordre pour l'instant. Les bots décident toutes les 4 heures."))];
}

function fiche(nom) {
  const b = D.bots[nom], c = b.cerveau, avis = D.avis[c], ordres = D.ordres.filter((o) => o[1] === nom).slice(0, 8), t = c === "tranquille" ? null : temoinDe(b);
  const fait = (t, d) => el("div", {}, el("dt", {}, t), el("dd", {}, d));
  return [champ({ titre: t ? nomBot(nom) : `Le témoin, ${PROFILS[b.profil].toLowerCase()}`, bot: b, valeurs: b.valeurs, capital: b.capital, temoin: t?.valeurs.map((v) => (v * b.capital) / t.capital), vif: (avant) => [valeurDe(b, avant), t && (valeurDe(t, avant) * b.capital) / t.capital], sujet: ["Il", "a"], legende: "Le témoin" }),
    feuille(messages(),
      el("section", {}, el("p", { class: "phrase" }, CERVEAUX[c][0]), CERVEAUX[c][1] ? el("p", { class: "doux", style: "margin-top:4px" }, `Effort ${CERVEAUX[c][1]}.`) : null, b.arret ? el("p", { class: "phrase perte", style: "margin-top:8px" }, "Ce bot s'est arrêté pour limiter la perte.") : null),
      el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ce qu'il possède"),
        b.positions.length ? el("ul", { class: "liste" }, b.positions.map((p) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(p[0]),
          el("div", {}, el("strong", {}, actif(p[0])), el("span", { class: "doux" }, p[6] > 0 ? "Parie sur la hausse" : "Parie sur la baisse")), el("div", { class: "droite" }, suivre(el("strong"), (e) => { e.textContent = argent(Math.abs(p[6] * prixDe(p))); }), montantVif("span", () => p[6] * (prixDe(p) - p[3]), ecart))))))
          : el("p", { class: "doux" }, b.arret ? "Plus rien : il a tout vendu en s'arrêtant." : "Rien en ce moment. Il attend.")),
      el("section", {}, el("h2", { style: "margin-bottom:12px" }, "En chiffres"), el("dl", { class: "faits" }, fait("Pire chute", nombre(b.pire_baisse_pct) + "\u00a0%"), fait("Frais payés", argent(b.frais)), fait("Argent misé", nombre(b.engage_pct, 0) + "\u00a0%"), fait("Ordres passés", String(b.ordres)))),
      avis ? el("section", {}, el("h2", {}, "Ce qu'il pense"), el("p", { class: "doux", style: "margin:2px 0 4px" }, `Avis du ${instant(avis.t)}.`), el("ul", { class: "liste" }, Object.entries(avis.niveaux).filter(([a]) => D.paniers[b.panier].includes(a)).map(([a, n]) => el("li", {}, el("div", { class: "rang sans-trace" }, piece(a), el("div", {}, el("strong", {}, actif(a)), el("span", { class: "doux" }, clair(avis.raisons[a] || "Pas de raison donnée"))), el("div", { class: "droite", style: "white-space:normal;max-width:104px" }, el("span", { class: n > 0 ? "gain" : n < 0 ? "perte" : "doux", style: "font-size:14px;font-weight:600" }, avisEnMots(n)))))))) : null,
      ordres.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Ses derniers ordres"), el("ul", { class: "liste" }, ordres.map(ordre))) : null)];
}

/* Les réglages des notifications. Ils n'existent que dans l'application Android. */
const SENSIBILITES = { calme: ["Calme", 0.01, 0.03], normal: ["Normal", 0.005, 0.015], vif: ["Vif", 0.002, 0.007] };
const etapesApk = () => el("ol", { class: "etapes" }, el("li", {}, "Touche « Télécharger l'application »."), el("li", {}, "Ouvre le fichier « arene.apk »."), el("li", {}, "Si Android bloque, autorise ton navigateur à installer des applications, puis reviens."), el("li", {}, "Touche « Installer », puis ouvre l'application et accepte les notifications."));
function alertes() {
  if (!TEL) return [entete("Alertes", "Les notifications en direct existent dans l'application Android."), feuille(etapesApk(), el("p", { style: "margin-top:24px" }, el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application")))];
  const r = JSON.parse(TEL.lire()), capital = somme(miens().map(([, b]) => b.capital)), un = miens()[0][1].capital, [, sTotal, sBot] = SENSIBILITES[r.sensibilite];
  const regler = (cle, v) => { TEL.regler(cle, String(v)); const y = scrollY; dessiner(); scrollTo(0, y); };
  const bascule = (cle, titre, texte) => el("button", { class: "reglage", type: "button", role: "switch", "aria-checked": String(r[cle]), onclick: () => regler(cle, !r[cle]) }, el("span", {}, el("strong", {}, titre), el("span", { class: "doux" }, texte)), el("span", { class: "bascule", "aria-hidden": "true" }));
  const demande = (titre, texte, bouton, action) => el("div", { class: "avertir" }, icone("cloche"), el("div", {}, el("strong", {}, titre), el("p", { style: "margin:2px 0 12px" }, texte), el("button", { class: "principal", type: "button", onclick: action }, bouton)));
  return [entete("Alertes", "Ce que ton téléphone affiche quand l'application est fermée."), feuille(
    !r.autorise ? demande("Les notifications sont bloquées", "Autorise-les pour voir tes gains sans ouvrir l'application.", "Autoriser", () => TEL.autoriser()) : null,
    r.autorise && !r.batterie ? demande("Android peut endormir l'application", "Laisse-la active pour recevoir les alertes même écran éteint.", "La laisser active", () => TEL.batterie()) : null,
    bascule("direct", "Suivi en direct", "Une notification qui reste affichée, avec tes trois parties en vert ou en rouge."),
    bascule("alertes", "Me prévenir quand ça bouge", "Une alerte avec un son, seulement quand il se passe quelque chose."),
    r.alertes ? el("section", { style: "margin-top:20px" }, el("h2", {}, "Quand te prévenir ?"),
      el("div", { class: "segments", role: "group", "aria-label": "Sensibilité" }, Object.entries(SENSIBILITES).map(([k, [nom]]) => el("button", { type: "button", "aria-pressed": String(k === r.sensibilite), onclick: () => regler("sensibilite", k) }, nom))),
      el("ul", { class: "liste" }, [`Une de tes parties gagne ou perd encore ${rond(Math.round(capital * sTotal))}`, `Un bot gagne ou perd encore ${rond(Math.round(un * sBot))}`, "Une partie passe de la perte au gain, ou l'inverse", "Un autre bot prend la tête", "Un bot s'arrête", "Tes bots achètent ou vendent"].map((x) => el("li", { style: "padding:12px 0" }, x)))) : null,
    el("p", { style: "margin-top:24px" }, el("button", { class: "second", type: "button", onclick: () => TEL.essai() }, "Envoyer une alerte d'essai")),
    r.historique.length ? el("section", {}, el("h2", { style: "margin-bottom:4px" }, "Dernières alertes"), el("ul", { class: "liste" }, r.historique.map((h) => el("li", { style: "padding:12px 0" }, el("strong", { style: "display:block;font-weight:650" }, h.titre), el("span", { class: "doux" }, `${h.texte} ${instant(h.t)}.`))))) : null)];
}
window.poserMarges = () => TEL.marges().split(",").forEach((x, i) => racine.style.setProperty(["--haut", "--bas"][i], x + "px")); // la place de la barre d'état et des boutons du téléphone
if (TEL) poserMarges();
window.reglagesChanges = () => { if (D && route === "alertes") dessiner(); };

function guide() {
  const p = D.partie, bloc = (titre, ...dedans) => el("details", {}, el("summary", {}, el("span", {}, titre), icone("fleche", "i fleche")), el("div", { class: "dedans" }, dedans));
  const verdicts = (q) => {
    const groupe = (v) => D.verdicts.filter((x) => x.panier === q && x.verdict === v).map((x) => NOMS[x.cerveau]).join(", "), phrase = (t, v) => (groupe(v) ? el("p", {}, el("strong", {}, t + " : "), groupe(v) + ".") : null);
    return [el("h3", {}, PANIERS[q]), phrase("Ne marche pas", "Éliminé"), phrase("Gagne, peut-être par chance", "À prolonger"), phrase("Gagne bien mieux que le hasard", "Prometteur"), phrase("Trop tôt pour le dire", "Trop tôt")];
  };
  const jour = Math.min(D.duree_jours, Math.floor((Date.now() - p.debut) / 864e5) + 1), a = D.appris;
  return [entete("Guide"), feuille(
    el("p", { class: "phrase", style: "margin-bottom:24px" }, !enCours() ? "La partie est finie. Ces résultats sont définitifs." : p.genre === "officielle" ? `C'est la vraie semaine : jour ${jour} sur ${D.duree_jours}.` : "C'est une répétition, pour vérifier que tout marche.", ` Les bots ont déjà pris ${D.decisions} décision${D.decisions > 1 ? "s" : ""}. L'argent est fictif : rien n'est acheté en vrai.`),
    bloc("Est-ce que ça marche ?", D.verdicts.every((v) => v.verdict === "Trop tôt") ? el("p", {}, "Trop tôt pour le dire. La première tendance arrive après 24 heures.") : [Object.keys(D.paniers).map(verdicts), el("p", { class: "doux" }, "Jugé sur la version équilibrée de chaque bot." + (enCours() ? " Ça peut encore changer." : ""))]),
    Object.keys(D.paniers).length > 1 ? bloc("Les 3 parties séparées", el("p", {}, el("strong", {}, "Crypto : "), "les bots n'achètent que du Bitcoin, de l'Ethereum et du Solana."), el("p", {}, el("strong", {}, "Actions : "), "ils n'achètent que Nvidia, Apple, Google, Amazon et Tesla."), el("p", {}, el("strong", {}, "Mélange : "), "ils ont les deux, moitié-moitié."),
      el("p", {}, `Chaque partie a ses ${miens().length} bots et son propre argent. Ce qui se passe dans l'une ne change rien aux autres.`)) : null,
    bloc("Hausse ou baisse", el("p", {}, "Un bot qui parie sur la hausse gagne quand le prix monte. Un bot qui parie sur la baisse gagne quand le prix descend. Chaque bot choisit pour chaque crypto ou action. Son pari est écrit sur sa page.")),
    bloc("Le chiffre en haut à droite", el("p", {}, "C'est ce que tu as gagné ou perdu pendant la dernière minute. Il peut être vert alors que ton total est rouge : tu perds depuis le début, mais tu es en train de remonter. L'inverse est possible aussi.")),
    bloc("Pourquoi mes gains bougent tout le temps", el("p", {}, "L'application lit les vrais prix chaque seconde et recalcule l'argent de tes bots. Les bots, eux, n'achètent et ne vendent qu'à leurs passages. Le résultat officiel est celui du dernier passage.")),
    bloc("Les 7 façons de décider", el("ul", { class: "liste", style: "padding:0;list-style:none;gap:0" }, D.cerveaux.map((c) => el("li", {}, el("div", { class: "rang sans-trace" }, medaillon(c), el("div", {}, el("strong", {}, NOMS[c]), el("span", { class: "doux" }, `${CERVEAUX[c][0]} Effort ${CERVEAUX[c][1]}.`))))))),
    bloc("Les 3 niveaux de risque", Object.entries(D.profils).map(([k, r]) => el("p", {}, el("strong", {}, PROFILS[k] + " : "), `mise jusqu'à ${nombre(100 * r.part_max, 0)} % de son argent${r.part_max > 1 ? ", en empruntant une partie" : ""}, et s'arrête à ${nombre(100 * r.arret, 0)} % de perte.`))),
    bloc("Le témoin, ou « sans bots »", el("p", {}, "Il achète au départ les mêmes cryptos ou les mêmes actions que tes bots, puis ne fait plus rien. Il montre ce que tu aurais sans tes bots : la ligne en pointillés sur les courbes.")),
    a.apprenti || a.lecons ? bloc("Ce que les bots ont appris", a.apprenti ? el("p", {}, el("strong", {}, "Apprenti : "), a.apprenti.utilise ? "il utilise ce qu'il a appris, car ça marche nettement mieux." : `il écoute tout le monde pareil. Il a réuni ${nombre(100 * a.apprenti.preuve, 0)} % des preuves qu'il lui faut pour changer.`) : null,
      a.lecons ? el("p", {}, el("strong", {}, "IA à mémoire : "), a.lecons.length ? "elle suit ces leçons." : "pas encore de leçon.") : null, a.lecons?.length ? el("ul", {}, a.lecons.map((l) => el("li", {}, l))) : null) : null,
    TEL ? null : bloc("Installer l'application Android", etapesApk(), el("p", {}, el("a", { class: "principal", href: "arene.apk", download: "arene.apk" }, "Télécharger l'application"))),
    el("p", { class: "doux", style: "margin-top:20px" }, `Dernier passage des bots : ${instant(D.partie.dernier_passage)}.`))];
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
  const [quoi, p] = r.split("/");
  if (quoi === "partie") { if (PANIERS[p]) panier = p; r = "accueil"; }
  if (r !== route) aller(r); else if (D) dessiner();
}; // une notification touchée ouvre le bon écran

function dessiner() {
  const nom = route.split("/")[1], fait = { accueil, bots, activite, alertes, guide }[route];
  if (D?.partie) { if (nom && D.bots[nom]) panier = D.bots[nom].panier; else if (!D.paniers[panier]) panier = Object.keys(D.paniers)[0]; }
  vivants = [];
  document.getElementById("onglets").replaceChildren(...ONGLETS.map(([k, t]) => el("a", { href: "#/" + k, "aria-current": k === route || (k === "bots" && nom) ? "page" : null, onclick: (e) => { e.preventDefault(); k === route ? scrollTo({ top: 0, behavior: "smooth" }) : aller(k); } }, icone(k), t)));
  if (!D) {
    if (panne) ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Impossible de charger les résultats"), el("p", {}, "Vérifie ta connexion, puis réessaie."), el("button", { class: "principal", type: "button", onclick: () => charger() }, "Réessayer")));
    else ecran.replaceChildren(el("header", { class: "champ", style: "height:560px", "aria-busy": "true", "aria-label": "Chargement" }, el("div", { class: "montant", style: "padding-top:140px;display:grid;gap:14px" }, el("span", { class: "os", style: "width:120px;height:20px" }), el("span", { class: "os", style: "width:240px;height:62px" }), el("span", { class: "os", style: "width:190px;height:20px" }))));
    return;
  }
  if (!D.partie) return ecran.replaceChildren(el("div", { class: "vide" }, el("h1", {}, "Aucune partie pour l'instant"), el("p", {}, "Demande à Claude d'en lancer une. Les résultats apparaîtront ici tout seuls.")));
  ecran.replaceChildren(...(nom && D.bots[nom] ? fiche(nom) : (fait || accueil)()).filter(Boolean));
  $(".champ", ecran)?.tracer();
  nouveau = false;
}
async function charger() {
  if (occupe) return;
  occupe = true;
  try {
    const r = await fetch("donnees.json", { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json(), avant = horsLigne; horsLigne = r.headers.get("X-Hors-Ligne") === "1"; panne = null;
    if (d.partie && !d.paniers) { d.paniers = { mixte: d.actifs }; Object.values(d.bots).forEach((b) => { b.panier = "mixte"; }); } // résultats gardés d'avant la séparation
    if (!D || d.maj !== D.maj || avant !== horsLigne) { const y = scrollY; nouveau = !D; D = d; dessiner(); if (!nouveau) scrollTo(0, y); }
  } catch (e) {
    panne = e; if (!D) dessiner(); else if (!horsLigne) { horsLigne = true; dessiner(); }
  } finally { occupe = false; brancher(); }
}
addEventListener("resize", () => $(".champ", ecran)?.tracer?.());
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") charger(); else debrancher(); });
setInterval(() => { if (document.visibilityState !== "visible" || !D?.partie || !enCours()) return; retenir(); vivants.forEach((f) => f()); }, 1000);
setInterval(() => { if (document.visibilityState === "visible") charger(); }, 60000);
if (!TEL && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {}); // sans lui, il manque seulement la copie hors ligne
route = lire(); dessiner(); charger();
