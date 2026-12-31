/* Les pièces communes des écrans : éléments, icônes, feuilles qui montent, champs de saisie. */
const N = Noyau, B = Blocs;
const $ = (s, d = document) => d.querySelector(s);
/* Les espaces qui ne se coupent pas avant « ? », « ! », « : » et autour des guillemets. */
const typo = (t) => t.replace(/ ([?!:;»€$%])/g, "\u00a0$1").replace(/« /g, "«\u00a0");
const ajouter = (e, dedans) => { for (const x of dedans.flat(9)) if (x !== null && x !== undefined && x !== false) e.append(typeof x === "string" ? typo(x) : x); return e; };
function regler(e, o) { for (const [k, v] of Object.entries(o)) { if (v === null || v === undefined || v === false) continue; if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k in e && ["value", "checked", "disabled", "open"].includes(k)) e[k] = v; else e.setAttribute(k, v === true ? "" : v); } return e; }
const el = (nom, o = {}, ...dedans) => ajouter(regler(document.createElement(nom), o), dedans);
const svg = (nom, o = {}, ...dedans) => ajouter(regler(document.createElementNS("http://www.w3.org/2000/svg", nom), o), dedans);
const ICONES = {
  aujourdhui: "M10 3.5h4M8 8l1.8-2.500h4.400L16 8zM7 8.500 4.800 12.500 7 16.500M17 8.500l2.200 4-2.200 4M8 17h8l-1.500 3h-5zM12 10l1.700 2.500L12 15l-1.700-2.500z", argent: "M4 7.500h13.500A2.500 2.500 0 0 1 20 10v7.500a2.500 2.500 0 0 1-2.500 2.500H6a2 2 0 0 1-2-2zM4 7.500A2.500 2.500 0 0 1 6.500 4H16v3.500M16 13.800h.01",
  blocs: "M4 5h3.500L9 7h3l1.500-2H20v6h-6.500L12 13H9l-1.500-2H4zM4 11v8h16v-8", journal: "M5 4.500h11.500A2.500 2.500 0 0 1 19 7v13H7.500A2.500 2.500 0 0 1 5 17.500zM5 17.500A2.500 2.500 0 0 1 7.500 15H19M9 8.500h6", tel: "M6.300 3.500h2.900l1.500 4.300-2 1.700a11.500 11.500 0 0 0 5.800 5.800l1.700-2 4.300 1.500v2.900a2.300 2.300 0 0 1-2.500 2.300A16.300 16.300 0 0 1 4 6a2.300 2.300 0 0 1 2.300-2.500z",
  reglages: "M4 7h7M17 7h3M4 17h3M13 17h7M14 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM10 20a3 3 0 1 0 0-6 3 3 0 0 0 0 6z", plus: "M12 5v14M5 12h14", moins: "M5 12h14", coche: "M5 12.500 9.700 17 19 7.500", croix: "M6 6l12 12M18 6 6 18", micro: "M12 3a3 3 0 0 1 3 3v5.500a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3", clavier: "M3 6.500h18v11H3zM7 10h.01M10.300 10h.01M13.700 10h.01M17 10h.01M8 14h8",
  retour: "M15 5l-7 7 7 7", suite: "M9 5l7 7-7 7", poubelle: "M5 7h14M10 4h4M7 7l.9 13h8.200L17 7M10.200 11v5M13.800 11v5", copier: "M9 9h11v11H9zM15 5.500V4H4v11h1.500", monter: "M12 19V5M6 11l6-6 6 6", descendre: "M12 5v14M6 13l6 6 6-6", cadenas: "M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3M12 14.500v2", jouer: "M8 5l11 7-11 7z", crayon: "M4 20l1-4L16 5l3 3L8 19zM14 7l3 3",
  especes: "M3 7h18v10H3zM12 14.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM6 10v4M18 10v4", banque: "M4 10l8-5.500L20 10zM6 10v7M10 10v7M14 10v7M18 10v7M4 20h16", faucetpay: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.500 8v8M9.500 8H13a2 2 0 0 1 0 4H9.500h4a2 2 0 0 1 0 4h-4", adsterra: "M4 10v4h3l8 4V6l-8 4zM18.500 9a4.500 4.500 0 0 1 0 6M7 14l1.500 5H11", autre: "M4 8h16v11H4zM8 8V5h8v3M4 13h16", bots: "M4 17l5-6 4 3 7-8M15 6h5v5",
  capsule: "M7 3.500h10M7 20.500h10M8 3.500c0 4.500 8 5 8 8.500s-8 4-8 8.500M16 3.500c0 4.500-8 5-8 8.500s8 4 8 8.500", projet: "M6 21V4M6 5h11.500L15 9l2.500 4H6", cible: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12h.01", partage: "M12 15V4M8 7.500l4-4 4 4M5 13v6.500h14V13", horloge: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3.500 2", main: "M8 9h8M8 12h8M8 15h8", ia: "M12 3l1.800 7.200L21 12l-7.200 1.800L12 21l-1.800-7.200L3 12l7.200-1.800z", alerte: "M12 4 3 19.500h18zM12 10v4M12 17h.01",
};
const icone = (k, classe = "i") => svg("svg", { class: classe, viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: ICONES[k] || ICONES.autre }));
const etat = (n) => (n > 0.004 ? "gain" : n < -0.004 ? "perte" : "nul");
const bouton = (texte, onclick, o = {}) => el("button", { type: "button", class: o.classe || "bouton", onclick, disabled: o.disabled, "aria-label": o.label }, o.icone ? icone(o.icone) : null, texte ? el("span", {}, texte) : null);
const rond = (k, label, onclick, o = {}) => el("button", { type: "button", class: "rond " + (o.classe || ""), "aria-label": label, onclick }, icone(k));

/* Les éclats de verre bleu, les mêmes que dans Étrave. */
function hasard(g) { return () => { g = (g * 1664525 + 1013904223) >>> 0; return g / 4294967296; }; }
const BLEUS = [["#7aabff", "#2f6bff"], ["#2f6bff", "#123a9e"], ["#1b4fd6", "#0b2468"], ["#123a9e", "#081a4c"]];
function eclat(x, y, angle, long, large, [clair, sombre], force) { const t = long * 0.18; return svg("g", { transform: `translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${angle.toFixed(0)})`, opacity: force.toFixed(2) }, svg("path", { d: `M${-long / 2} 0L${t} ${-large}L${long / 2} 0Z`, fill: clair }), svg("path", { d: `M${-long / 2} 0L${t} ${large * 0.8}L${long / 2} 0Z`, fill: sombre })); }
function gerbe(cx, cy, nombre, rayon, libre, graine = 11) {
  const h = hasard(graine), centre = svg("svg", { x: cx, y: cy });
  for (let i = 0; i < nombre; i++) { const a = (i / nombre) * 2 * Math.PI + (h() - 0.5) * 0.7, d = 40 + rayon * h() ** 0.8, x = Math.cos(a) * d, y = Math.sin(a) * d, long = 7 + 46 * h() ** 2.4, vif = libre(x, y); if (vif >= 0) centre.append(eclat(x, y, (a * 180) / Math.PI + (h() - 0.5) * 70, long, 1.2 + long * 0.1 * (0.6 + h()), BLEUS[vif ? Math.floor(h() * 3) : 3], vif ? 0.6 + 0.35 * h() : 0.75)); }
  return svg("svg", { class: "eclats", "aria-hidden": "true" }, centre);
}
/* La lanterne : sa flamme grandit avec tes objectifs du jour. */
function lanterne(force = 1, classe = "") {
  const l = logo("lanterne " + classe); l.style.setProperty("--force", force.toFixed(2));
  const [a, b, c, d, e, flamme] = [...l.children]; d.classList.add("verre", "g"); e.classList.add("verre", "d"); flamme.classList.add("flamme"); [a, b, c].forEach((x) => x.classList.add("corps"));
  return el("div", { class: "halo " + classe, style: `--force:${force.toFixed(2)}` }, l);
}
const losange = (plein, classe = "") => svg("svg", { class: "losange " + classe, viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { class: "bord", d: "M12 1.800 20.500 12 12 22.200 3.500 12z" }), svg("path", { class: "plein", d: "M12 5 17.900 12 12 19 6.100 12z", style: `--p:${plein}` }));

// ---------- Feuille qui monte du bas ----------
function feuille(titre, dedans, o = {}) {
  const d = el("dialog", { class: "feuille " + (o.classe || ""), "aria-label": titre }), fermer = () => { if (!d.open) return; d.classList.add("part"); setTimeout(() => { d.close(); d.remove(); o.fermee?.(); }, matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 170); };
  ajouter(d, [el("div", { class: "feuille-tete" }, el("h2", {}, titre), rond("croix", "Fermer", fermer)), el("div", { class: "feuille-corps" }, dedans instanceof Function ? dedans(fermer) : dedans)]);
  d.addEventListener("cancel", (e) => { e.preventDefault(); fermer(); }); d.addEventListener("click", (e) => { if (e.target === d) fermer(); });
  d.fermer = fermer; document.body.append(d); d.showModal(); if (!o.focus) d.focus(); return d;
}
let bulleMinuterie;
/* Un message court en bas, avec « Annuler » si on peut revenir en arrière. */
function bulle(texte, annuler) {
  $("#bulle")?.remove(); clearTimeout(bulleMinuterie);
  const b = el("div", { id: "bulle", role: "status" }, el("span", {}, texte), annuler ? el("button", { type: "button", onclick: () => { b.remove(); annuler(); } }, "Annuler") : null);
  ($("dialog[open]") || document.body).append(b); bulleMinuterie = setTimeout(() => b.remove(), annuler ? 6000 : 3200);
}
/* Demande confirmation avant quelque chose de définitif. */
const confirmer = (titre, texte, oui, faire) => feuille(titre, (fermer) => [el("p", { class: "doux" }, texte), el("div", { class: "rangee" }, bouton("Annuler", fermer, { classe: "bouton second" }), bouton(oui, () => { fermer(); faire(); }, { classe: "bouton danger" }))]);

// ---------- Champs ----------
let numero = 0;
function champ(nom, controle, aide) { const i = "c" + numero++; controle.id = i; return el("div", { class: "champ" }, el("label", { for: i }, nom), controle, aide ? el("p", { class: "doux" }, aide) : null); }
const saisie = (o) => el("input", { type: "text", autocomplete: "off", ...o });
const saisieNombre = (v, o = {}) => el("input", { type: "text", inputmode: "decimal", autocomplete: "off", value: v === null || v === undefined ? "" : String(v).replace(".", ","), ...o });
const lireNombre = (e) => { const n = parseFloat(e.value.replace(/[\s\u202f\u00a0]/g, "").replace(",", ".")); return Number.isFinite(n) ? n : null; };
/* Des pastilles à toucher : une seule, ou plusieurs. */
function pastilles(options, choisi, change, o = {}) {
  const plusieurs = Array.isArray(choisi); let v = plusieurs ? [...choisi] : choisi;
  const g = el("div", { class: "pastilles " + (o.classe || ""), role: "group", "aria-label": o.nom });
  for (const [k, nom] of options) { const b = el("button", { type: "button", "aria-pressed": String(plusieurs ? v.includes(k) : v === k), onclick: () => { if (plusieurs) v = v.includes(k) ? v.filter((x) => x !== k) : [...v, k]; else v = o.vide && v === k ? "" : k; [...g.children].forEach((c, i) => c.setAttribute("aria-pressed", String(plusieurs ? v.includes(options[i][0]) : v === options[i][0]))); change(v); } }, nom); g.append(b); }
  return g;
}
const JOURS_COURTS = [[1, "L"], [2, "M"], [3, "M"], [4, "J"], [5, "V"], [6, "S"], [0, "D"]];
function choixJours(jours, change) { const g = pastilles(JOURS_COURTS, jours, (v) => change([1, 2, 3, 4, 5, 6, 0].filter((j) => v.includes(j))), { classe: "jours", nom: "Jours" }); [...g.children].forEach((b, i) => b.setAttribute("aria-label", N.JOURS[JOURS_COURTS[i][0]])); return g; }
const joursDits = (l) => (l.length === 7 ? "tous les jours" : l.length === 5 && ![0, 6].some((j) => l.includes(j)) ? "en semaine" : l.length === 2 && l.includes(0) && l.includes(6) ? "le week-end" : l.length === 1 ? `le ${N.JOURS[l[0]]}` : l.length ? l.map((j) => N.JOURS[j].slice(0, 3)).join(", ") : "aucun jour");
const interrupteur = (actif, change, label) => el("button", { type: "button", role: "switch", class: "interrupteur", "aria-checked": String(!!actif), "aria-label": label, onclick: (e) => { const b = e.currentTarget, v = b.getAttribute("aria-checked") !== "true"; b.setAttribute("aria-checked", String(v)); change(v); } }, el("i"));
const dureeCourte = (ms) => { const m = Math.max(0, Math.round(ms / 6e4)); return m < 1 ? "moins d'une minute" : m < 60 ? `${m} min` : m < 1440 ? `${Math.floor(m / 60)} h${m % 60 ? " " + String(m % 60).padStart(2, "0") : ""}` : `${Math.round(m / 1440)} jour${m >= 2160 ? "s" : ""}`; };
const ilYA = (t) => { const s = (Date.now() - t) / 1000; return !t ? "jamais" : s < 50 ? "à l'instant" : `il y a ${dureeCourte(s * 1000)}`; };
