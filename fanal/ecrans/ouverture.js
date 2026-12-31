/* Le logo et l'animation d'ouverture. Fichier fabriqué par marque/dessiner.py : à modifier là-bas. Une touche sur l'écran la passe. */
(() => {
  const LOGO = {"genre":"fanal","corps":["M110 12 L146 12 L159.86 36 L142.86 36 L137.08 26 L118.92 26 L113.14 36 L96.14 36 Z","M88 48 L168 48 L186.48 80 L69.52 80 Z","M69.52 200 L186.48 200 L168 232 L88 232 Z","M34 140 L58.25 98 L82.25 98 L58 140 L82.25 182 L58.25 182 Z","M197.75 182 L173.75 182 L198 140 L173.75 98 L197.75 98 L222 140 Z"],"eclat":"M128 96 L153.4 140 L128 184 L102.6 140 Z","lettres":["M0 0 L86 0 L73.64 21.4 L24 21.4 L24 52.3 L78 52.3 L65.64 73.7 L24 73.7 L24 120 L0 120 Z","M84 120 L127.68 0 L151.68 0 L195.35 120 L169.81 120 L159.35 91.26 L120 91.26 L109.54 120 Z M139.68 37.2 L152.34 72 L127.01 72 Z","M206.35 0 L233.23 0 L280.35 74.4 L280.35 0 L304.35 0 L304.35 120 L277.47 120 L230.35 45.6 L230.35 120 L206.35 120 Z","M315.35 120 L359.03 0 L383.03 0 L426.71 120 L401.17 120 L390.7 91.26 L351.35 91.26 L340.89 120 Z M371.03 37.2 L383.69 72 L358.36 72 Z","M437.71 0 L461.71 0 L461.71 98.6 L519.71 98.6 L507.35 120 L437.71 120 Z"],"large":519.7};
  const NS = "http://www.w3.org/2000/svg", calme = matchMedia("(prefers-reduced-motion: reduce)");
  const n = (nom, attributs = {}, ...dedans) => { const e = document.createElementNS(NS, nom); for (const k in attributs) e.setAttribute(k, attributs[k]); e.append(...dedans); return e; };
  const VIF = "cubic-bezier(.16, 1, .3, 1)", ENCRE = "#f5f6f8", BLEU = "#2f6bff";

  /* Le symbole seul, pour le poser dans un écran. */
  window.logo = (classe = "logo") => n("svg", { class: classe, viewBox: "0 0 256 256", "aria-hidden": "true" }, ...LOGO.corps.map((d) => n("path", { d, fill: ENCRE })), n("path", { d: LOGO.eclat, fill: BLEU }));

  let enCours = null;
  function jouer(court) {
    if (enCours) return;
    const v = court ? 0.62 : 1, corps = LOGO.corps.map((d) => n("path", { d, fill: ENCRE })), eclat = n("path", { d: LOGO.eclat, fill: BLEU });
    const k = 236 / LOGO.large, lettres = LOGO.lettres.map((d) => n("path", { d, fill: ENCRE, "fill-rule": "evenodd" }));
    const derriere = n("g"), devant = n("g"), dessin = n("svg", { viewBox: "-100 -70 456 500", "aria-hidden": "true" }, derriere, ...corps, eclat, devant, n("g", { transform: `translate(${128 - 118} 336) scale(${k})` }, ...lettres));
    const voile = document.createElement("div");
    voile.id = "ouverture"; voile.setAttribute("aria-hidden", "true"); voile.append(dessin);
    voile.style.cssText = "position:fixed;inset:0;z-index:99;background:#000;display:grid;place-items:center;overflow:hidden";
    dessin.style.cssText = "width:min(78vw,360px);overflow:visible";
    document.body.append(voile);

    const mouvements = [];
    const bouge = (e, images, duree, depart = 0, courbe = VIF) => { e.style.transformBox = "fill-box"; e.style.transformOrigin = "center"; mouvements.push(e.animate(images, { duration: duree * v, delay: depart * v, easing: courbe, fill: "both" })); };
    const fin = () => { if (enCours !== voile) return; enCours = null; voile.remove(); };
    const sortir = (duree) => { voile.animate([{ opacity: 1 }, { opacity: 0 }], { duration: duree, easing: "ease-out", fill: "forwards" }).finished.then(fin, fin); dessin.animate([{ transform: "none" }, { transform: "scale(1.07)" }], { duration: duree, easing: "ease-out", fill: "forwards" }); };
    enCours = voile;
    if (calme.matches) { setTimeout(() => sortir(200), 500); return; }

    const eclats = (nombre, cx, cy, vers, large, depart) => { // du verre bleu, comme dans l'application
      for (let i = 0; i < nombre; i++) {
        const a = vers + (Math.random() - 0.5) * large, loin = 80 + 210 * Math.random(), long = 16 + 62 * Math.random() ** 1.8, e = 2 + long * 0.12;
        const g = n("g", {}, n("path", { d: `M${-long / 2} 0L${long * 0.18} ${-e}L${long / 2} 0Z`, fill: ["#7aabff", "#2f6bff", "#1b4fd6"][i % 3] }), n("path", { d: `M${-long / 2} 0L${long * 0.18} ${e * 0.8}L${long / 2} 0Z`, fill: ["#2f6bff", "#123a9e", "#0b2468"][i % 3] }));
        const ou = (d, z) => `translate(${cx + Math.cos(a) * d}px,${cy + Math.sin(a) * d}px) rotate(${(a * 180) / Math.PI + (Math.random() - 0.5) * 60}deg) scale(${z})`;
        derriere.append(g);
        mouvements.push(g.animate([{ transform: ou(6, 0.2), opacity: 0 }, { opacity: 1, offset: 0.1 }, { opacity: 0.95, offset: 0.55 }, { transform: ou(loin, 1), opacity: 0 }], { duration: (850 + 550 * Math.random()) * v, delay: depart * v, easing: VIF, fill: "both" }));
      }
    };
    if (LOGO.genre === "etrave") {
      corps.forEach((e, i) => bouge(e, [{ transform: `translateX(${-210 - 50 * i}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], 520, 70 * i));
      bouge(eclat, [{ transform: "translate(-94px, 162px)", opacity: 0 }, { opacity: 1, offset: 0.12 }, { transform: "none", opacity: 1 }], 420, 330);
      eclats(26, 222, 44, -Math.PI / 3, Math.PI * 1.5, 470);
    } else {
      [[0, -46], [0, -28], [0, 28], [-40, 0], [40, 0]].forEach(([x, y], i) => bouge(corps[i], [{ transform: `translate(${x}px, ${y}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], 480, 45 * i));
      const lueur = n("circle", { cx: 128, cy: 140, r: 170, fill: "url(#lueur)" });
      derriere.append(n("defs", {}, n("radialGradient", { id: "lueur" }, n("stop", { offset: 0, "stop-color": BLEU, "stop-opacity": 0.75 }), n("stop", { offset: 1, "stop-color": BLEU, "stop-opacity": 0 }))), lueur);
      bouge(lueur, [{ transform: "scale(.2)", opacity: 0 }, { transform: "scale(1.15)", opacity: 1, offset: 0.35 }, { transform: "scale(1)", opacity: 0.5 }], 900, 380);
      bouge(eclat, [{ transform: "scale(0)" }, { transform: "scale(1)" }], 460, 360);
      for (let i = 0; i < 2; i++) for (const c of [3, 4]) { const o = n("path", { d: LOGO.corps[c], fill: BLEU }); devant.append(o); bouge(o, [{ transform: "none", opacity: 0 }, { opacity: 0.9, offset: 0.15 }, { transform: `translateX(${(c === 3 ? -1 : 1) * 96}px) scale(1.7)`, opacity: 0 }], 850, 520 + 260 * i, "ease-out"); }
      eclats(12, 128, 140, 0, Math.PI * 2, 460);
    }
    lettres.forEach((e, i) => bouge(e, [{ transform: "translateY(46px)", opacity: 0 }, { transform: "none", opacity: 1 }], 460, 620 + 42 * i));
    const sortie = setTimeout(() => sortir(320), 1420 * v);
    voile.addEventListener("pointerdown", () => { clearTimeout(sortie); sortir(140); }, { once: true });
  }
  window.ouverture = jouer;
  const appele = () => { try { return !!JSON.parse(window.Telephone?.etat?.() || "{}").appel; } catch { return false; } }; // le téléphone sonne : rien ne doit passer devant
  if (!appele()) jouer(false);
  let parti = 0; // de retour après plus d'une minute : la version courte
  document.addEventListener("visibilitychange", () => { if (document.hidden) parti = Date.now(); else if (parti && Date.now() - parti > 60000 && !appele()) jouer(true); });
})();
