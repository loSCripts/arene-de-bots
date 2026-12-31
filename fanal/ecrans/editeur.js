/* L'éditeur de blocs : on empile, on glisse, on emboîte, comme dans Scratch. */
const Editeur = (() => {
  let blocs, changer, ici = null, passe = []; // `ici` : où tombera le prochain bloc { liste, i }
  const nommer = (liste) => { for (const b of liste) { b.i ||= N.id(); for (const [k] of B.branches(b)) nommer((b[k] ||= [])); } };
  /* Cherche un bloc par son nom : la liste qui le contient et sa place. */
  function trouver(i, liste = blocs) { for (let k = 0; k < liste.length; k++) { if (liste[k].i === i) return { liste, k, b: liste[k] }; for (const [n] of B.branches(liste[k])) { const r = trouver(i, liste[k][n] || []); if (r) return r; } } return null; }
  const garder = () => { passe.push(JSON.stringify(blocs)); if (passe.length > 40) passe.shift(); };
  const annuler = () => { $("#bulle")?.remove(); const x = passe.pop(); if (!x) return; blocs.splice(0, blocs.length, ...JSON.parse(x)); fait(); };
  const fait = () => { nommer(blocs); changer(); };

  // ---------- Ce qu'un bloc affiche ----------
  /* « Salut {prenom} » se lit « Salut mon prénom », avec l'info mise en valeur. */
  const magiques = (t) => String(t).split(/(\{[^{}]{1,40}\})/).filter(Boolean).map((m) => { const k = /^\{([^{}]+)\}$/.exec(m)?.[1]; return k ? el("b", {}, B.MAGIQUES[N.simple(k).trim()]?.[0] || k) : m; });
  const nomDe = (liste, i, vide) => liste.find((x) => x.id === i)?.nom || vide;
  function valeur(c, v) {
    switch (c.t) {
      case "choix": return c.options[v] ?? "…"; case "cases": return (v || []).map((k) => c.options[k]).filter(Boolean).join(", ") || "rien"; case "liste": return (v || []).filter(Boolean).join(" / ") || "…"; case "jours": return joursDits(v || []); case "heure": return N.heureDite(v || "00:00"); case "nombre": return N.nombreDit(v ?? 0);
      case "objectif": return nomDe(S.objectifs, v, c.vide || "à choisir"); case "projet": return nomDe(S.projets, v, "à choisir"); case "programme": return nomDe(S.programmes, v, "à choisir"); case "compte": return nomDe(S.comptes, v, "à choisir"); case "condition": return phrase(B.CONDITIONS[v?.k], v);
      default: return v ? magiques(v) : c.vide || "…";
    }
  }
  /* « Demander [la question] » : le texte, avec les cases à l'intérieur. */
  function phrase(d, v) {
    if (!d) return "…";
    return d.phrase.split(/(\[\w+\])/).filter(Boolean).map((m) => { const k = /^\[(\w+)\]$/.exec(m)?.[1]; if (!k) return m; const c = d.champs[k], t = valeur(c, v[k]); if (c.t === "objectif" && c.vide && !v[k]) return null; return el("span", { class: "case" + (c.t === "condition" ? " losangee" : "") }, t); });
  }
  const court = (b) => { const d = B.BLOCS[b.t]; return d.phrase.replace(/\[(\w+)\]/g, (m, k) => { const c = d.champs[k], x = c.t === "texte" ? String(b[k] || "…").replace(/\{([^{}]+)\}/g, (q, n) => (N.simple(n) === "prenom" && S.prenom) || B.MAGIQUES[N.simple(n)]?.[0] || n) : valeur(c, b[k]); return Array.isArray(x) ? "…" : x; }); };
  const manque = (d, v) => Object.entries(d.champs || {}).some(([k, c]) => ["objectif", "projet", "programme"].includes(c.t) && !c.vide && !valeurExiste(c.t, v[k])) || (v.c && B.CONDITIONS[v.c.k] && manque(B.CONDITIONS[v.c.k], v.c));
  const valeurExiste = (t, i) => ({ objectif: S.objectifs, projet: S.projets, programme: S.programmes })[t].some((x) => x.id === i);

  function dessinerBloc(b) {
    const d = B.BLOCS[b.t]; if (!d) return el("div", { class: "bloc f-note", "data-i": b.i }, el("div", { class: "tete" }, "Bloc inconnu"));
    const br = B.branches(b), e = el("div", { class: `bloc f-${d.f}${br.length ? " creux" : ""}`, "data-i": b.i }, el("button", { type: "button", class: "tete", onclick: () => regler(b) }, el("span", {}, phrase(d, b), br[0]?.[1] ? el("span", { class: "alors" }, " " + br[0][1]) : null), manque(d, b) ? el("span", { class: "a-remplir" }, icone("alerte"), "à compléter") : null));
    br.forEach(([k, nom], n) => { if (nom && n) e.append(el("div", { class: "branche-nom" }, nom)); e.append(el("div", { class: "bras" }, dessinerPile(b[k]))); });
    if (br.length) e.append(el("div", { class: "pied" }));
    return e;
  }
  function dessinerPile(liste) {
    const p = el("div", { class: "pile" }); p.liste = liste;
    for (const b of liste) p.append(dessinerBloc(b));
    p.append(el("button", { type: "button", class: "ajout", "aria-label": "Ajouter un bloc ici", onclick: () => palette({ liste, i: liste.length }) }, icone("plus"), liste.length ? null : el("span", {}, "Ajouter un bloc"))); return p;
  }
  /* L'atelier complet, à poser dans un écran. `auChange` est appelé après chaque modification. */
  function atelier(liste, auChange, chapeau) { blocs = liste; changer = auChange; nommer(blocs); const a = el("div", { class: "atelier" }, chapeau, dessinerPile(blocs)); glisser(a); return a; }

  // ---------- La boîte à blocs ----------
  let famille = "question";
  function palette(ou) {
    ici = ou;
    feuille("Ajouter un bloc", (fermer) => {
      const zone = el("div", { class: "palette-blocs" }), montrer = (f) => { famille = f; zone.replaceChildren(...Object.entries(B.BLOCS).filter(([, d]) => d.f === f).map(([t, d]) => { const v = B.creer(t), br = B.branches(v); return el("button", { type: "button", class: `bloc f-${d.f} a-prendre${br.length ? " creux" : ""}`, onclick: () => { fermer(); garder(); preparer(v); nommer([v]); ici.liste.splice(ici.i, 0, v); fait(); if (Object.keys(d.champs || {}).length) setTimeout(() => regler(v), 190); } }, el("span", { class: "tete" }, el("span", {}, phrase(d, v), br[0]?.[1] ? el("span", { class: "alors" }, " " + br[0][1]) : null)), br.map(([, nom], n) => [nom && n ? el("span", { class: "branche-nom" }, nom) : null, el("span", { class: "bras" })]), br.length ? el("span", { class: "pied" }) : null); })); };
      const g = pastilles(Object.entries(B.FAMILLES), famille, montrer, { classe: "familles", nom: "Familles de blocs" }); [...g.children].forEach((b, i) => b.classList.add("f-" + Object.keys(B.FAMILLES)[i])); montrer(famille); return [g, zone];
    }, { classe: "haute" });
  }
  /* Remplit tout seul ce qui est évident : le premier objectif, le premier projet… */
  function preparer(b) { for (const [k, c] of Object.entries(B.BLOCS[b.t].champs || {})) if (!b[k] && !c.vide) b[k] = { objectif: N.actifs(S)[0]?.id, projet: S.projets[0]?.id, programme: S.programmes[0]?.id }[c.t] ?? b[k]; }

  // ---------- Régler un bloc ----------
  function champs(d, v, change) {
    return Object.entries(d.champs || {}).map(([k, c]) => {
      const poser = (x) => { v[k] = x; change(); };
      const pris = (l, creer) => el("div", { class: "champ" }, el("span", { class: "etiquette" }, c.nom), l.length || c.vide ? pastilles([...(c.vide ? [["", c.vide]] : []), ...l], v[k] || "", poser, { nom: c.nom, classe: "larges" }) : el("p", { class: "doux" }, "Il n'y en a pas encore."), creer);
      switch (c.t) {
        case "nombre": return champ(c.nom, saisieNombre(v[k], { oninput: (e) => { const n = lireNombre(e.target); if (n !== null) poser(Math.min(c.max, Math.max(c.min, c.virgule ? n : Math.round(n)))); } }));
        case "heure": return champ(c.nom, el("input", { type: "time", value: v[k], oninput: (e) => e.target.value && poser(e.target.value) }));
        case "jours": return el("div", { class: "champ" }, el("span", { class: "etiquette" }, c.nom), choixJours(v[k] || [], poser));
        case "choix": return pris(Object.entries(c.options));
        case "cases": return el("div", { class: "champ" }, el("span", { class: "etiquette" }, c.nom), pastilles(Object.entries(c.options), v[k] || [], poser, { nom: c.nom, classe: "larges" }));
        case "liste": return champ(c.nom, el("textarea", { rows: 4, value: (v[k] || []).join("\n"), oninput: (e) => poser(e.target.value.split("\n").map((x) => x.trim()).filter(Boolean).slice(0, 12)) }));
        case "objectif": return pris(N.actifs(S).map((o) => [o.id, o.nom])); case "projet": return pris(S.projets.map((p) => [p.id, p.nom])); case "programme": return pris(S.programmes.map((p) => [p.id, p.nom])); case "compte": return pris(S.comptes.map((p) => [p.id, p.nom]));
        case "mesure": case "boite": { const deja = c.t === "boite" ? Object.keys(S.boites) : [...new Set(Object.values(S.jours).flatMap((j) => Object.keys(j.mesures)))], s = saisie({ value: v[k] || "", maxlength: 30, oninput: (e) => poser(e.target.value.trim()) }); return el("div", { class: "champ" }, champ(c.nom, s), deja.length ? pastilles(deja.slice(0, 8).map((x) => [x, x]), v[k], (x) => { s.value = x; poser(x); }, { nom: "Déjà utilisées" }) : null); }
        case "condition": { const zone = el("div", {}), montrer = () => zone.replaceChildren(...champs(B.CONDITIONS[v[k].k], v[k], change)); const l = el("select", { onchange: (e) => { const n = { k: e.target.value }; for (const [q, w] of Object.entries(B.CONDITIONS[n.k].champs || {})) n[q] = structuredClone(w.def) || { objectif: N.actifs(S)[0]?.id, projet: S.projets[0]?.id }[w.t] || w.def; v[k] = n; change(); montrer(); } }, Object.entries(B.CONDITIONS).map(([q, w]) => el("option", { value: q }, w.phrase.replace(/\[(\w+)\]/g, "…")))); l.value = v[k].k; montrer(); return [champ(c.nom, l), zone]; }
        default: {
          const t = el(c.court ? "input" : "textarea", { ...(c.court ? { type: c.url ? "url" : "text" } : { rows: 3 }), value: v[k] || "", maxlength: 400, autocomplete: "off", oninput: (e) => poser(e.target.value) });
          return el("div", { class: "champ" }, champ(c.nom, t), c.url ? null : el("details", { class: "magiques" }, el("summary", {}, "Glisser une info qui change toute seule"), el("div", { class: "pastilles" }, Object.entries(B.MAGIQUES).map(([m, [nom]]) => el("button", { type: "button", onclick: () => { t.setRangeText(`{${m}}`, t.selectionStart, t.selectionEnd, "end"); poser(t.value); t.focus(); } }, nom)))));
        }
      }
    });
  }
  function regler(b) {
    const d = B.BLOCS[b.t], avant = JSON.stringify(blocs); let touche = false;
    const apres = () => { if (touche) { passe.push(avant); fait(); } };
    feuille(B.FAMILLES[d.f], (fermer) => {
      const apercu = el("div", { class: `bloc f-${d.f} apercu` }), voir = () => apercu.replaceChildren(el("div", { class: "tete" }, el("span", {}, phrase(d, b)))), change = () => { touche = true; for (const [k] of B.branches(b)) b[k] ||= []; voir(); }; voir();
      const p = trouver(b.i), agir = (f) => () => { if (!touche) passe.push(avant); touche = false; f(trouver(b.i)); fermer(); fait(); };
      return [apercu, champs(d, b, change), el("div", { class: "outils" }, p.k > 0 ? rond("monter", "Monter", agir(({ liste, k }) => liste.splice(k - 1, 0, liste.splice(k, 1)[0]))) : null, p.k < p.liste.length - 1 ? rond("descendre", "Descendre", agir(({ liste, k }) => liste.splice(k + 1, 0, liste.splice(k, 1)[0]))) : null, rond("copier", "Dupliquer", agir(({ liste, k }) => { const c = JSON.parse(JSON.stringify(b)); (function neuf(l) { for (const x of l) { delete x.i; for (const [n] of B.branches(x)) neuf(x[n] || []); } })([c]); liste.splice(k + 1, 0, c); })),
        rond("poubelle", "Supprimer", agir(({ liste, k }) => { liste.splice(k, 1); setTimeout(() => bulle("Bloc supprimé.", annuler), 200); }), { classe: "rouge" }), bouton("C'est bon", fermer))];
    }, { classe: "haute", fermee: apres });
  }

  // ---------- Glisser un bloc avec le doigt ----------
  /* Un appui long prend le bloc et tout ce qu'il contient ; un trait montre où il tombera. */
  function glisser(atelier) {
    let depart = null, prise = null, fantome = null, trait = null, cible = null, defile = 0, corbeille = null, pointeur = null, sourd = 0;
    const lacher = () => { cancelAnimationFrame(defile); clearTimeout(depart?.m); fantome?.remove(); trait?.remove(); corbeille?.remove(); document.body.classList.remove("glisse"); $(".bloc.pris", atelier)?.classList.remove("pris"); depart = prise = fantome = trait = cible = corbeille = null; };
    function prendre(e) {
      const { x, y, bloc } = depart, r = bloc.getBoundingClientRect(); prise = { i: bloc.dataset.i, dx: x - r.left, dy: y - r.top }; navigator.vibrate?.(12);
      fantome = bloc.cloneNode(true); fantome.classList.add("fantome"); fantome.style.width = r.width + "px"; bloc.classList.add("pris");
      trait = el("div", { class: "trait" }); corbeille = el("div", { class: "corbeille" }, icone("poubelle"), el("span", {}, "Lâcher ici pour supprimer"));
      document.body.append(fantome, corbeille); document.body.classList.add("glisse"); bouger(e); bord();
    }
    function bouger(e) {
      pointeur = { clientX: e.clientX, clientY: e.clientY }; const x = e.clientX - prise.dx, y = e.clientY - prise.dy;
      fantome.style.transform = `translate(${x}px, ${y}px) rotate(-1.5deg)`;
      const jeter = e.clientY > corbeille.getBoundingClientRect().top; corbeille.classList.toggle("dessus", jeter);
      if (jeter) { cible = "corbeille"; trait.remove(); return; }
      let mieux = 1e9; cible = null; // l'emplacement le plus proche du haut du bloc tenu, sauf à l'intérieur de lui-même
      for (const p of atelier.querySelectorAll(".pile")) {
        if (p.closest(".pris")) continue;
        const g = p.getBoundingClientRect().left;
        for (const c of p.children) { if (c === trait) continue; const d = Math.abs(c.getBoundingClientRect().top - y) + Math.abs(g - x) * 0.6; if (d < mieux) { mieux = d; cible = { liste: p.liste, avant: c, pile: p }; } }
      }
      if (cible && cible.avant.previousSibling !== trait) cible.pile.insertBefore(trait, cible.avant);
    }
    const bord = () => { if (!prise) return; const y = pointeur.clientY, v = y < 130 ? (y - 130) / 7 : y > innerHeight - 190 && y < innerHeight - 90 ? (y - innerHeight + 190) / 7 : 0; if (v) { scrollBy(0, v); bouger(pointeur); } defile = requestAnimationFrame(bord); };
    function fin() {
      if (!prise) { lacher(); return; }
      const { liste, k, b } = trouver(prise.i), c = cible, voisin = c?.avant?.dataset?.i ? trouver(c.avant.dataset.i)?.b : null; sourd = Date.now() + 350; lacher();
      if (!c || voisin === b || (c.liste === liste && (voisin ? liste.indexOf(voisin) : liste.length) === k + 1)) return; // reposé au même endroit
      garder(); liste.splice(k, 1);
      if (c === "corbeille") { fait(); bulle("Bloc supprimé.", annuler); return; }
      c.liste.splice(voisin ? c.liste.indexOf(voisin) : c.liste.length, 0, b); fait();
    }
    atelier.addEventListener("pointerdown", (e) => { const bloc = e.target.closest(".tete")?.closest(".bloc[data-i]"); if (!bloc || e.button || depart) return; depart = { x: e.clientX, y: e.clientY, bloc, id: e.pointerId }; if (e.pointerType !== "mouse") depart.m = setTimeout(() => depart && prendre({ clientX: depart.x, clientY: depart.y }), 260); });
    addEventListener("pointermove", (e) => { if (!depart || e.pointerId !== depart.id) return; if (prise) return bouger(e); const loin = Math.hypot(e.clientX - depart.x, e.clientY - depart.y); if (e.pointerType === "mouse") { if (loin > 6) prendre(e); } else if (loin > 10) lacher(); }, { signal: vie(atelier) });
    addEventListener("pointerup", (e) => { if (depart && e.pointerId === depart.id) fin(); }, { signal: vie(atelier) });
    addEventListener("pointercancel", (e) => { if (depart && e.pointerId === depart.id) lacher(); }, { signal: vie(atelier) });
    atelier.addEventListener("touchmove", (e) => { if (prise) e.preventDefault(); }, { passive: false });
    atelier.addEventListener("contextmenu", (e) => e.preventDefault());
    atelier.addEventListener("click", (e) => { if (Date.now() < sourd) { e.stopPropagation(); e.preventDefault(); } }, true);
  }
  /* Les écoutes posées sur toute la page s'arrêtent avec l'atelier qui les a créées. */
  let arret; const vie = (atelier) => { if (arret?.atelier !== atelier) { arret?.c.abort(); arret = { atelier, c: new AbortController() }; } return arret.c.signal; };
  return { atelier, annuler, court, peutAnnuler: () => passe.length > 0, vider: () => { passe = []; } };
})();
