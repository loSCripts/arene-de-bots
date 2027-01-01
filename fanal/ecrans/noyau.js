/* Le cerveau de Fanal qui marche sans IA : dates, objectifs, argent, et compréhension de ce que tu dis. Aucun écran ici. */
((racine) => {
  const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
  const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  const TOUS = [1, 2, 3, 4, 5, 6, 0];

  // ---------- Dates : la journée finit à 4 h du matin, un appel à minuit et demi compte donc pour la veille ----------
  const deux = (n) => String(n).padStart(2, "0");
  const cle = (d) => `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
  const horloge = { maintenant: () => new Date() }; // les contrôles la remplacent
  const jourDe = (d = horloge.maintenant()) => cle(new Date(d.getTime() - 4 * 36e5));
  const lire = (j) => { const [a, m, q] = j.split("-").map(Number); return new Date(a, m - 1, q, 12); };
  const decaler = (j, n) => { const d = lire(j); d.setDate(d.getDate() + n); return cle(d); };
  const semaine = (j) => lire(j).getDay();
  const ecartJours = (a, b) => Math.round((lire(b) - lire(a)) / 864e5);
  const enLettres = (j, court) => { const d = lire(j); return `${JOURS[d.getDay()]} ${d.getDate() === 1 ? "1er" : d.getDate()} ${MOIS[d.getMonth()]}${court ? "" : " " + d.getFullYear()}`; };
  const quandJour = (j, auj = jourDe()) => ({ 0: "aujourd'hui", 1: "hier", "-1": "demain" })[ecartJours(j, auj)] || enLettres(j, true);
  const heureDite = (h) => { const [a, b] = h.split(":").map(Number); return a === 0 && !b ? "minuit" : a === 12 && !b ? "midi" : `${a} heure${a > 1 ? "s" : ""}${b ? " " + b : ""}`; };
  /* Le prochain appel d'un programme : même calcul que dans le téléphone (Calcul.java). */
  function prochain(p, t = horloge.maintenant().getTime()) {
    if (!p.actif || !p.heure || !p.jours?.length) return null;
    const [h, m] = p.heure.split(":").map(Number), d = new Date(t);
    for (let i = 0; i < 8; i++) { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i, h, m); if (x.getTime() > t && p.jours.includes(x.getDay())) return x.getTime(); }
    return null;
  }

  // ---------- Textes ----------
  let compteur = 0;
  const id = () => Date.now().toString(36) + (compteur++ % 1296).toString(36).padStart(2, "0") + Math.floor(Math.random() * 1296).toString(36).padStart(2, "0");
  const ACCENTS = { à: "a", â: "a", ä: "a", á: "a", ç: "c", é: "e", è: "e", ê: "e", ë: "e", î: "i", ï: "i", í: "i", ô: "o", ö: "o", ó: "o", ù: "u", û: "u", ü: "u", ú: "u", ÿ: "y", ñ: "n", œ: "o", æ: "a", "’": "'", "\u00a0": " ", "\u202f": " " };
  /* Sans accents ni majuscules, lettre pour lettre : une position trouvée ici est la même dans le texte d'origine. */
  const simple = (t) => [...String(t ?? "").normalize("NFC").toLowerCase()].map((c) => ACCENTS[c] || c).join("");
  const mots = (t) => simple(t).replace(/[^a-z0-9' -]/g, " ").trim().split(/[\s]+/).filter(Boolean);
  const majuscule = (t) => (t ? t[0].toUpperCase() + t.slice(1) : t);
  const nettoyer = (t) => majuscule(t.replace(/^[\s:,.'«"]+|[\s.,»"]+$/g, ""));
  const nf = (n, o) => new Intl.NumberFormat("fr-FR", o).format(n);
  const nombreDit = (n) => nf(n, { maximumFractionDigits: 2 });
  const SIGNES = { EUR: "€", USD: "$" };
  /* « 1 284,50 € ». Les centimes disparaissent à voix haute quand ils valent zéro. */
  const montant = (n, devise = "EUR", signe) => { const p = Math.abs(n) > 0 && Math.abs(n) < 0.01 ? 4 : 2; return (signe && n > 0 ? "+" : n < 0 ? "−" : "") + nf(Math.abs(n), { minimumFractionDigits: p, maximumFractionDigits: p }) + "\u00a0" + (SIGNES[devise] || devise); };
  const montantDit = (n, devise = "EUR") => { const a = Math.round(Math.abs(n) * 100) / 100, e = Math.floor(a), c = Math.round((a - e) * 100), nom = { EUR: "euro", USD: "dollar" }[devise] || devise; return `${n < 0 ? "moins " : ""}${e} ${nom}${e > 1 ? "s" : ""}${c ? " " + c : ""}`; };

  // ---------- Les nombres, en chiffres ou en lettres ----------
  const UNITES = { zero: 0, un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, onze: 11, douze: 12, treize: 13, quatorze: 14, quinze: 15, seize: 16 };
  const DIZAINES = { vingt: 20, vingts: 20, trente: 30, quarante: 40, cinquante: 50, soixante: 60, septante: 70, huitante: 80, octante: 80, nonante: 90 };
  const PAQUETS = { dizaine: 10, douzaine: 12, quinzaine: 15, vingtaine: 20, trentaine: 30, quarantaine: 40, cinquantaine: 50, soixantaine: 60, centaine: 100, millier: 1000 };
  /* Tous les nombres d'une phrase, avec leur place : [{ n, de, a }]. */
  function nombres(texte) {
    const t = simple(texte), sortie = [], re = /(\d{1,3}(?: \d{3})+|\d+)(?:[.,](\d+))?(?: ?(k|mille|millions?)\b)?|[a-z]+/g;
    let m, cours = null;
    const fermer = () => { if (cours && cours.vu) sortie.push({ n: cours.total + cours.bloc, de: cours.de, a: cours.a }); cours = null; };
    while ((m = re.exec(t))) {
      if (m[1]) { fermer(); let n = parseFloat(m[1].replace(/ /g, "") + (m[2] ? "." + m[2] : "")); if (m[3]) n *= m[3][0] === "k" || m[3] === "mille" ? 1000 : 1e6; sortie.push({ n, de: m.index, a: re.lastIndex }); continue; }
      const x = m[0], entre = cours ? t.slice(cours.a, m.index) : "";
      if (cours && !/^[ -]*(?:et )?[ -]*$/.test(entre)) fermer();
      const ajoute = (f) => { if (!cours) cours = { total: 0, bloc: 0, vu: false, de: m.index, a: 0 }; f(cours); cours.vu = true; cours.a = re.lastIndex; };
      if (x in UNITES) {
        const u = UNITES[x];
        if (cours && u < 10 && cours.bloc % 10 !== 0 && !(u === 4)) fermer(); // « deux trois » : deux nombres
        if (cours && u >= 10 && ![60, 80].includes(cours.bloc % 100) && cours.bloc % 100 !== 0) fermer();
        ajoute((c) => (c.bloc += u));
      } else if (x in DIZAINES) {
        if (cours && cours.bloc % 100 === 4 && DIZAINES[x] === 20) ajoute((c) => (c.bloc += 76)); // quatre-vingts
        else { if (cours && cours.bloc % 100 !== 0) fermer(); ajoute((c) => (c.bloc += DIZAINES[x])); }
      } else if (x === "cent" || x === "cents") ajoute((c) => (c.bloc = (c.bloc || 1) * 100));
      else if (x === "mille") ajoute((c) => { c.total += (c.bloc || 1) * 1000; c.bloc = 0; });
      else if (x in PAQUETS || x.replace(/s$/, "") in PAQUETS) { const p = PAQUETS[x] || PAQUETS[x.replace(/s$/, "")]; ajoute((c) => (c.bloc = (c.bloc || 1) * p)); }
      else if (x === "et" && cours) continue; // « vingt et un », « deux et demi »
      else if ((x === "demi" || x === "demie") && (cours || sortie.length)) { if (cours) ajoute((c) => (c.bloc += 0.5)); else { sortie.at(-1).n += 0.5; sortie.at(-1).a = re.lastIndex; } }
      else fermer();
    }
    fermer();
    return sortie;
  }
  /* Le nombre principal d'une réponse. « un », « une » tout seuls dans une phrase ne comptent pas. */
  function nombre(texte) {
    const l = nombres(texte), seul = mots(texte).length <= 3;
    const x = l.find((k) => seul || k.n !== 1 || /\d/.test(texte.slice(k.de, k.a))) || (seul ? l[0] : null);
    return x ? x.n : /\b(aucune?|rien|zero|pas du tout)\b/.test(simple(texte)) ? 0 : null;
  }

  // ---------- Oui ou non ----------
  const OUI = /\b(oui+|ouais+|ouai|ouep|ouaip|wai|yes|yep|yeah|carrement|evidemment|exactement|exact|absolument|affirmatif|parfaitement|completement|totalement|volontiers|grave|fait|faite|faits|faites|fini|finie|termine|reussi|accompli|respecte|tenu|ok|okay|d'accord|vas[- ]y|go|valide|nickel|impeccable|bien sur|bien entendu|tout a fait|c'est bon|avec plaisir|pourquoi pas|pas de probleme|sans probleme)\b/;
  const NON = /\b(non+|nan+|nop|nope|no|negatif|jamais|aucun|aucune|rien|pas|oublie|zappe|rate|loupe|impossible|flemme)\b/;
  function ouiNon(texte) {
    const t = simple(texte).trim(), o = OUI.exec(t), n = NON.exec(t);
    if (/\b(presque|a moitie|moitie|un peu|plus ou moins|bof|en partie|ca depend|je sais pas|je ne sais pas)\b/.test(t) && !/^(oui|non|nan|ouais)\b/.test(t)) return null; // à redemander
    if (!o && !n) return /^si\b/.test(t) ? true : null;
    if (/\b(pourquoi pas|pas de probleme|pas de souci|sans probleme)\b/.test(t)) return true;
    const net = /\b(oui+|ouais+|ouai|ouep|yes|yep|non+|nan+|nope|nop)\b/.exec(t);
    if (net) return /^(o|y)/.test(net[1]);
    return n ? false : true;
  }

  // ---------- Les ordres dits pendant l'appel ----------
  /* Ceux qui pilotent l'appel : répéter, passer, raccrocher, rappeler plus tard. Seulement des phrases courtes, pour ne pas couper une vraie réponse. */
  function controle(texte) {
    const t = simple(texte).replace(/[.!?]/g, "").trim(), n = mots(texte).length;
    if (/\brappelle/.test(t) && /\bdans une demi[- ]heure\b/.test(t)) return { quoi: "plus-tard", minutes: 30 };
    const r = /\brappelle[- ]?(?:moi )?(?:dans )(.+?) ?(minutes?|min|heures?|h)\b/.exec(t);
    if (r) { const x = nombre(r[1]) ?? (/demi/.test(r[1]) ? 0.5 : 1); return { quoi: "plus-tard", minutes: Math.round(x * (/^h/.test(r[2]) ? 60 : 1)) }; }
    if (n <= 6 && /\b(rappelle[- ]?moi plus tard|pas maintenant|plus tard)\b/.test(t)) return { quoi: "plus-tard", minutes: 30 };
    if (n <= 5 && /^(repete|tu peux repeter|peux tu repeter|redis|pardon|quoi|comment|hein|j'ai pas (entendu|compris)|je n'ai pas (entendu|compris))/.test(t)) return { quoi: "repeter" };
    if (n <= 5 && /^((je |on )?passe|suivante?|question suivante|la suite|on continue)\b/.test(t)) return { quoi: "passer" };
    if (n <= 6 && /^(stop|raccroche|au revoir|arrete l'appel|fin de l'appel|termine l'appel|on arrete la|c'est tout pour (aujourd'hui|ce soir))/.test(t)) return { quoi: "raccrocher" };
    return null;
  }

  const CATEGORIES = [
    ["Courses", /\b(course|courses|supermarche|carrefour|lidl|leclerc|auchan|intermarche|aldi|monoprix|franprix|epicerie|boulangerie|pain|marche)\b/],
    ["Restos", /\b(resto|restaurant|mcdo|macdo|mcdonald|burger|kebab|tacos|pizza|sushi|cafe|bar|uber eats|deliveroo|manger|midi|diner|dejeuner|gouter|boisson)\b/],
    ["Transport", /\b(essence|carburant|gasoil|train|sncf|metro|bus|navigo|taxi|uber|bolt|peage|parking|avion|billet|voiture|velo|trottinette)\b/],
    ["Maison", /\b(loyer|electricite|edf|gaz|eau|meuble|ikea|bricolage|menage|maison|appart|appartement|assurance)\b/],
    ["Abonnements", /\b(abonnement|netflix|spotify|deezer|disney|prime|forfait|telephone|internet|box|claude|chatgpt|icloud|youtube)\b/],
    ["Business", /\b(domaine|hebergement|serveur|pub|publicite|logiciel|hosting|ads|formation|materiel|ordinateur|micro|site)\b/],
    ["Loisirs", /\b(cinema|cine|jeu|jeux|steam|playstation|xbox|concert|sortie|sport|salle|livre|musee|vacances|hotel)\b/],
    ["Santé", /\b(pharmacie|medecin|docteur|dentiste|medicament|medicaments|lunettes|coiffeur|sante)\b/],
    ["Vêtements", /\b(vetement|vetements|chaussure|chaussures|basket|baskets|pull|jean|veste|zara|nike|adidas|vinted)\b/],
    ["Cadeaux", /\b(cadeau|cadeaux|anniversaire|noel|don)\b/],
  ];
  const categorie = (quoi) => { const t = simple(quoi), u = t.replace(/s\b/g, ""); return (CATEGORIES.find(([, r]) => r.test(t) || r.test(u)) || ["Autre"])[0]; };
  /* « 12 euros 50 de courses chez Lidl » : combien, et pour quoi. */
  function somme(texte) {
    const t = simple(texte), l = nombres(texte);
    if (!l.length) return null;
    // le nombre suivi d'une devise d'abord, puis un nombre en chiffres : « un café 2 euros »
    let { n, de, a } = l.find((x) => /^ ?(?:€|euros?|balles?|eur|\$|dollars?|centimes?)/.test(t.slice(x.a))) || l.find((x) => /\d/.test(t.slice(x.de, x.a))) || l[0];
    const suite = /^ ?(?:€|euros?|balles?|eur|\$|dollars?)(?: ?(?:et )?(\d{1,2})(?!\d| ?(?:€|euros?))(?: ?centimes?)?)?/.exec(t.slice(a));
    if (suite) { a += suite[0].length; if (suite[1] && Number.isInteger(n)) n += Number(suite[1]) / 100; else { const c = l.find((x) => x.de >= a && x.de <= a + 1); if (c && !suite[1] && Number.isInteger(n) && c.n < 100) { n += c.n / 100; a = c.a; } } }
    const centimes = /^ ?centimes?/.exec(t.slice(a)); if (centimes && !suite) { n /= 100; a += centimes[0].length; }
    const o = String(texte).normalize("NFC"), reste = (o.slice(0, de) + " " + o.slice(a)).replace(/\s+/g, " ").trim();
    const quoi = reste.replace(/^(?:alors|bah|ben|euh|oui|ouais|donc)[ ,]+/i, "").replace(/^(?:j['’]ai|je|on a|il y a eu)\s+(?:encore |aussi )?(?:d[ée]pens[ée]|pay[ée]|achet[ée]|claqu[ée]|mis|re[çc]u|gagn[ée]|touch[ée]|eu|encaiss[ée])?\s*/i, "")
      .replace(/^(?:pour|de|du|des|d['’]|en|au|aux|à|a|dans|sur|chez|les?|la|l['’])\s*(?:les? |la |l['’]|des |du |une? )?/i, "").replace(/\s+(?:pour|de|à|en)$/i, "").trim();
    return { montant: Math.round(n * 100) / 100, quoi: nettoyer(quoi) || "", categorie: categorie(reste) };
  }

  const heureDans = (t) => { const m = /\b(\d{1,2}) ?(?:h|:|heures?)(?: ?(\d{2}))?\b/.exec(t); if (m && +m[1] < 24) return `${deux(+m[1])}:${m[2] && +m[2] < 60 ? m[2] : "00"}`; if (/\bmidi\b/.test(t)) return "12:00"; if (/\bminuit\b/.test(t)) return "00:00"; const l = nombres(t)[0]; return l && l.n < 24 && /heure/.test(t.slice(l.a, l.a + 8)) ? `${deux(Math.floor(l.n))}:${l.n % 1 ? "30" : "00"}` : null; };
  /* Une demande de changement, ou une chose à noter, comprise sans IA. Renvoie une action (voir `appliquer`), ou null. */
  function commande(texte) {
    const o = String(texte).normalize("NFC").trim(), t = simple(o), prendre = (r, g = 1) => { const m = r.exec(t); if (!m) return null; const i = m.index + m[0].lastIndexOf(m[g]); return nettoyer(o.slice(i, i + m[g].length)); };
    let x;
    if ((x = prendre(/\b(?:r?ajoute|cree|mets|met|nouveau|nouvel)[- ]*(?:moi )?(?:un |une |comme |l')?(?:nouvel |nouveau )?objectif *(?:de |d'|:|c'est )?(.{2,})$/))) return { type: "objectif_ajouter", nom: x };
    if ((x = prendre(/\b(?:supprime|enleve|retire|efface|vire)[- ]*(?:moi )?(?:l'|mon |cet )?objectif *(?:de |d'|:)?(.{2,})$/))) return { type: "objectif_retirer", nom: x };
    if ((x = prendre(/\b(?:r?ajoute|cree|mets|pose)[- ]*(?:moi )?(?:une |la |cette |comme )?(?:nouvelle )?question *(?:de |:|c'est )?(.{3,})$/))) return { type: "question_ajouter", question: x };
    if ((x = prendre(/\b(?:r?ajoute|cree|nouveau)[- ]*(?:moi )?(?:un |le |mon )?(?:nouveau )?projet *(?:de |:|qui s'appelle )?(.{2,})$/))) return { type: "projet_ajouter", nom: x };
    if (/\b(appelle|appeler|appel)\b/.test(t) && /\b(a|vers|pour)\b/.test(t) && heureDans(t) && !/\b(demain|j'ai|avec|dois|faut)\b/.test(t)) return { type: "heure_appel", heure: heureDans(t) };
    if (/\b(j'ai (?:encore )?(?:recu|gagne|touche|encaisse)|on m'a (?:donne|paye))\b/.test(t) && somme(o)) return { type: "recette", ...somme(o) };
    if (/\b(il me reste|j'ai)\b/.test(t) && /\b(chez moi|en liquide|en especes|en cash|a la maison)\b/.test(t) && somme(o)) return { type: "solde", compte: "especes", montant: somme(o).montant };
    if (/\bj'ai (?:encore |aussi )?(?:depense|paye|achete|claque)\b/.test(t) && somme(o)) return { type: "depense", ...somme(o) };
    const dans = /\bdans (\w+) jours?\b/.exec(t), jours = dans ? nombre(dans[1]) ?? 1 : /\bapres[- ]demain\b/.test(t) ? 2 : 1;
    if ((x = prendre(/\b(?:rappelle[- ]moi|fais[- ]moi penser|pense a me rappeler)(?: demain| apres[- ]demain| dans \w+ jours?)? *(?:de |d'|a |que |qu')?(.{3,})$/))) return { type: "rappel", texte: nettoyer(x.replace(/\s*(?:après[- ]demain|apres[- ]demain|demain|dans \S+ jours?)\s*$/i, "")), jours };
    if ((x = prendre(/^(?:note|notes|noter|ecris|retiens|marque)[- ]*(?:moi |bien )?(?:que |qu'|ca |:|dans le journal)? *(.{3,})$/))) return { type: "note", texte: x };
    if ((x = prendre(/\b((?:j'aimerais|je voudrais|je veux|il faudrait|faudrait)[^.]{0,30}(?:change|modifie|ajoute|enleve|supprime|ameliore|application|appli|bouton|ecran|couleur).*)$/))) return { type: "modifier_application", demande: x };
    if ((x = prendre(/^((?:change|modifie|ameliore|ajoute|rajoute|enleve|supprime|deplace|agrandis|mets)\b.{4,})$/))) return { type: "modifier_application", demande: x };
    return null;
  }

  // ---------- Les données ----------
  const jourVide = () => ({ faits: {}, notes: [], mesures: {}, appels: [] });
  function neuf(t = horloge.maintenant()) {
    return { v: 1, prenom: "", cree: jourDe(t), pret: false, objectifs: [], projets: [], programmes: [], jours: {}, comptes: [{ id: "especes", nom: "Chez moi", genre: "especes", solde: 0 }, { id: "banque", nom: "Banque", genre: "banque", solde: 0 }],
      mouvements: [], releves: {}, rappels: [], capsule: [], ouvertes: [], demandes: [], file: [], boites: {}, adsterra: { base: 0, depuis: null, deja: 0 }, ia: { reprise: 0 },
      reglages: { voix: "", vitesse: 1, sonnerie: "fanal", force: false, vibrer: true, rappels: 2, ecoute: true } };
  }
  /* Accepte une ancienne sauvegarde ou un fichier abîmé : ce qui manque est remis à neuf, ce qui est là est gardé. */
  function reparer(x) {
    const n = neuf();
    if (!x || typeof x !== "object") return n;
    for (const k in n) if (x[k] === undefined || x[k] === null || Array.isArray(n[k]) !== Array.isArray(x[k]) || typeof n[k] !== typeof x[k]) x[k] = n[k];
    x.reglages = { ...n.reglages, ...x.reglages };
    for (const j in x.jours) { x.jours[j] = { ...jourVide(), ...x.jours[j] }; delete x.jours[j].resume; }
    /* L'IA ne lit plus tes journées : ce qui les lui envoyait s'en va des anciennes données. */
    delete x.bilansIA; x.file = x.file.filter((m) => m?.genre === "discussion"); for (const p of [...x.programmes, ...x.projets]) if (Array.isArray(p?.blocs)) p.blocs = sansJournee(p.blocs);
    return x;
  }
  const SUJET_IA = "ce qui me bloque, et ce que je pourrais améliorer";
  const sansJournee = (l) => l.filter((b) => b?.t !== "ia_resume").map((b) => { if (b?.t === "ia" && b.sujet === "ma journée : ce qui a marché, mes problèmes, mes idées") b.sujet = SUJET_IA; for (const k in b) if (Array.isArray(b[k]) && b[k].some((y) => y?.t)) b[k] = sansJournee(b[k]); return b; });
  const jour = (S, j = jourDe()) => (S.jours[j] ||= jourVide());

  // ---------- Objectifs ----------
  const actifs = (S) => S.objectifs.filter((o) => !o.archive);
  const prevus = (S, j = jourDe()) => S.objectifs.filter((o) => o.cree <= j && (!o.archive || o.archive > j) && (o.jours || TOUS).includes(semaine(j)));
  const reponse = (S, o, j) => S.jours[j]?.faits[o.id];
  const estFait = (S, o, j = jourDe()) => { const r = reponse(S, o, j); return typeof r === "number" ? r >= (o.cible || 1) : r === true; };
  const questionDe = (o) => o.question || (o.type === "nombre" ? `${o.nom} : combien de ${o.unite || "fois"} ?` : `${o.nom} : c'est fait ?`);
  /* Les jours réussis d'affilée. Un jour non prévu ne casse rien, et aujourd'hui ne compte pas contre toi tant que tu n'as pas répondu. */
  function serie(S, o, j = jourDe()) {
    let n = 0;
    for (let k = j, i = 0; k >= o.cree && i < 800; k = decaler(k, -1), i++) {
      if (!(o.jours || TOUS).includes(semaine(k))) continue;
      if (estFait(S, o, k)) n++; else if (k === j && reponse(S, o, k) === undefined) continue; else break;
    }
    return n;
  }
  const bilanJour = (S, j = jourDe()) => { const l = prevus(S, j); return { fait: l.filter((o) => estFait(S, o, j)).length, prevu: l.length, repondu: l.filter((o) => reponse(S, o, j) !== undefined).length }; };
  /* Trouve un objectif, un projet… d'après ce qui a été dit. */
  function trouver(liste, dit) {
    const m = new Set(mots(dit).filter((x) => x.length > 2)); let mieux = null, note = 0;
    for (const x of liste) { const l = mots(x.nom).filter((y) => y.length > 2), n = simple(x.nom) === simple(dit) ? 9 : l.filter((y) => m.has(y) || m.has(y + "s") || m.has(y.replace(/s$/, ""))).length / Math.max(1, l.length); if (n > note) { mieux = x; note = n; } }
    return note >= 0.5 ? mieux : null;
  }

  // ---------- Argent ----------
  /* Ce que vaut un compte, en euros. `L` : les relevés lus en ligne par le téléphone. */
  const coursDe = (L, m) => (m === "EUR" ? 1 : L?.cours?.eur?.[m] ?? null);
  const enEuros = (L, n, m) => { const c = coursDe(L, m); return c === null ? 0 : n * c; };
  const faucet = (L) => Object.entries(L?.faucetpay?.soldes || {}).filter(([, n]) => n > 0).map(([m, n]) => ({ m, n, eur: coursDe(L, m) === null ? null : n * coursDe(L, m) })).sort((a, b) => (b.eur ?? -1) - (a.eur ?? -1));
  /* Adsterra ne donne que les revenus de chaque jour : le solde est celui que tu as indiqué, plus tout ce qui est tombé depuis. */
  const revenus = (L, de, a = "9999") => Object.entries(L?.adsterra?.jours || {}).filter(([j]) => j >= de && j <= a).reduce((s, [, n]) => s + n, 0);
  const adsterra = (S, L) => { const a = S.adsterra; return Math.max(0, a.base + (a.depuis ? revenus(L, a.depuis) - a.deja : revenus(L, "0"))); };
  const valeur = (S, L, c) => (c.genre === "faucetpay" ? faucet(L).reduce((s, x) => s + (x.eur || 0), 0) : c.genre === "adsterra" ? enEuros(L, adsterra(S, L), "USD") : c.solde || 0);
  function comptes(S, L) {
    const l = [...S.comptes];
    if (L?.faucetpay?.cle) l.push({ id: "faucetpay", nom: "FaucetPay", genre: "faucetpay" });
    if (L?.adsterra?.cle) l.push({ id: "adsterra", nom: "Adsterra", genre: "adsterra" });
    return l.map((c) => ({ ...c, eur: valeur(S, L, c) }));
  }
  const total = (S, L) => comptes(S, L).reduce((s, c) => s + c.eur, 0);
  /* Garde la valeur du jour, pour la courbe et le « depuis hier ». */
  function relever(S, L, j = jourDe()) { const r = { reel: Math.round(total(S, L) * 100) / 100 }; if (L?.etrave?.total) r.fictif = L.etrave.total; const a = S.releves[j]; S.releves[j] = r; return !a || a.reel !== r.reel || a.fictif !== r.fictif; }
  const veille = (S, j = jourDe()) => { const k = Object.keys(S.releves).filter((x) => x < j).sort().at(-1); return k ? { jour: k, ...S.releves[k] } : null; };
  function bouger(S, { compte = "especes", montant: n, quoi = "", categorie: c, t = horloge.maintenant().getTime(), jour: j }) {
    const m = { id: id(), t, jour: j || jourDe(new Date(t)), compte, montant: Math.round(n * 100) / 100, quoi: quoi || (n < 0 ? "Dépense" : "Argent reçu"), categorie: c || (n < 0 ? categorie(quoi) : "Reçu") };
    S.mouvements.push(m);
    const k = S.comptes.find((x) => x.id === compte); if (k) k.solde = Math.round((k.solde + m.montant) * 100) / 100;
    return m;
  }
  function annulerMouvement(S, i) { const k = S.mouvements.findIndex((m) => m.id === i); if (k < 0) return; const [m] = S.mouvements.splice(k, 1), c = S.comptes.find((x) => x.id === m.compte); if (c) c.solde = Math.round((c.solde - m.montant) * 100) / 100; }
  const depenses = (S, de, a = de) => S.mouvements.filter((m) => m.montant < 0 && m.jour >= de && m.jour <= a && m.categorie !== "Transfert").reduce((s, m) => s - m.montant, 0);
  function parCategorie(S, mois) { const r = {}; for (const m of S.mouvements) if (m.montant < 0 && m.jour.startsWith(mois) && m.categorie !== "Transfert") r[m.categorie] = (r[m.categorie] || 0) - m.montant; return Object.entries(r).sort((a, b) => b[1] - a[1]); }

  // ---------- Appliquer un changement, demandé à la voix, par un bouton ou par l'IA ----------
  const DEFAUT = (S) => S.programmes.find((p) => p.actif) || S.programmes[0];
  const ACTIONS = {
    objectif_ajouter: (S, a) => { const o = { id: id(), nom: nettoyer(a.nom), type: a.cible ? "nombre" : "ouinon", jours: a.jours?.length ? a.jours : TOUS, cree: jourDe() }; if (a.cible) Object.assign(o, { cible: +a.cible, unite: a.unite || "fois" }); if (a.question) o.question = a.question; S.objectifs.push(o); return `J'ai ajouté l'objectif « ${o.nom} ».`; },
    objectif_retirer: (S, a) => { const o = trouver(actifs(S), a.nom); if (!o) return null; o.archive = jourDe(); return `J'ai retiré l'objectif « ${o.nom} ». Son historique est gardé.`; },
    question_ajouter: (S, a) => { const p = trouver(S.programmes, a.programme || "") || DEFAUT(S); if (!p) return null; const q = nettoyer(a.question).replace(/ *\?*$/, " ?"), b = a.genre === "nombre" ? { t: "nombre", q, mesure: a.mesure || q.slice(0, 24) } : a.genre === "ouverte" || !/^(est-ce que|as-tu|tu as|es-tu|t'as|avez)/i.test(q) ? { t: "ouverte", q, ou: "journal" } : { t: "ouinon", q, oui: [], non: [] }; const f = p.blocs.findLastIndex((x) => x.t !== "dire"); p.blocs.splice(f + 1, 0, b); return `J'ai ajouté la question « ${q} » à « ${p.nom} ».`; },
    projet_ajouter: (S, a) => { const p = { id: id(), nom: nettoyer(a.nom), but: a.but || "", etape: a.etape || "", etat: "actif", notes: [], blocs: [], cree: jourDe() }; S.projets.push(p); return `J'ai créé le projet « ${p.nom} ».`; },
    projet_etape: (S, a) => { const p = trouver(S.projets, a.projet || a.nom || ""); if (!p) return null; p.etape = nettoyer(a.etape); return `Prochaine étape de « ${p.nom} » : ${p.etape}.`; },
    projet_note: (S, a) => { const p = trouver(S.projets, a.projet || a.nom || ""); if (!p) return null; p.notes.push({ t: horloge.maintenant().getTime(), texte: nettoyer(a.texte) }); return `C'est noté dans « ${p.nom} ».`; },
    heure_appel: (S, a) => { const p = trouver(S.programmes, a.programme || "") || DEFAUT(S); if (!p || !/^([01]\d|2[0-3]):[0-5]\d$/.test(a.heure)) return null; p.heure = a.heure; p.actif = true; return `Je t'appellerai à ${heureDite(a.heure)}.`; },
    note: (S, a) => { jour(S).notes.push({ t: horloge.maintenant().getTime(), texte: nettoyer(a.texte) }); return "C'est noté."; },
    capsule: (S, a) => { S.capsule.push({ t: horloge.maintenant().getTime(), genre: ["marche", "rate", "jamais", "fierte", "message"].includes(a.genre) ? a.genre : "message", texte: nettoyer(a.texte) }); return "C'est dans la capsule."; },
    rappel: (S, a) => { const n = Math.max(0, Math.round(a.jours ?? 1)); S.rappels.push({ id: id(), jour: decaler(jourDe(), n), texte: nettoyer(a.texte) }); return `Je te le rappellerai ${n === 0 ? "aujourd'hui" : n === 1 ? "demain" : `dans ${n} jours`}.`; },
    depense: (S, a) => { if (!(a.montant > 0)) return null; const m = bouger(S, { compte: a.compte || "especes", montant: -a.montant, quoi: a.quoi, categorie: a.categorie }); return `J'ai noté ${montantDit(a.montant)} de dépense${a.quoi ? `, ${m.quoi}` : ""}.`; },
    recette: (S, a) => { if (!(a.montant > 0)) return null; bouger(S, { compte: a.compte || "especes", montant: a.montant, quoi: a.quoi, categorie: "Reçu" }); return `J'ai ajouté ${montantDit(a.montant)}.`; },
    solde: (S, a) => { const c = S.comptes.find((x) => x.id === a.compte) || trouver(S.comptes, a.compte || ""); if (!c || !(a.montant >= 0)) return null; c.solde = +a.montant; return `${c.nom} : ${montantDit(c.solde)}.`; },
    modifier_application: (S, a) => { S.demandes.push({ id: id(), t: horloge.maintenant().getTime(), texte: nettoyer(a.demande), etat: "attente" }); return "J'ai noté ta demande de modification."; },
  };
  /* Renvoie la phrase à dire, ou null si l'action est impossible. Ne lève jamais d'erreur : une IA peut envoyer n'importe quoi. */
  function appliquer(S, a) { try { const f = Object.hasOwn(ACTIONS, a?.type) ? ACTIONS[a.type] : null; return f ? f(S, a) : null; } catch { return null; } }

  // ---------- La capsule de l'année ----------
  const anneeCapsule = (S, j = jourDe()) => { const c = lire(S.cree), premiere = c.getMonth() === 11 && c.getDate() >= 15 ? c.getFullYear() + 1 : c.getFullYear(); return Math.max(premiere, lire(j).getFullYear()); };
  const ouverture = (annee) => `${annee}-12-31`;
  /* Tout ce qu'une période raconte, calculé sans IA. */
  function recit(S, de, a, L) {
    const js = Object.keys(S.jours).filter((j) => j >= de && j <= a).sort(), appels = js.flatMap((j) => S.jours[j].appels), t = (x) => { const j = jourDe(new Date(x.t)); return j >= de && j <= a; };
    const suivi = S.objectifs.map((o) => { let fait = 0, prevu = 0, serieMax = 0, n = 0; for (let j = o.cree > de ? o.cree : de; j <= a && j <= jourDe() && (!o.archive || j < o.archive); j = decaler(j, 1)) { if (!(o.jours || TOUS).includes(semaine(j))) continue; const r = reponse(S, o, j); if (r === undefined) continue; prevu++; if (estFait(S, o, j)) { fait++; n++; serieMax = Math.max(serieMax, n); } else n = 0; } return { nom: o.nom, fait, prevu, serieMax }; }).filter((x) => x.prevu).sort((x, y) => y.fait / y.prevu - x.fait / x.prevu);
    const fait = suivi.reduce((s, x) => s + x.fait, 0), prevu = suivi.reduce((s, x) => s + x.prevu, 0), rel = Object.keys(S.releves).filter((j) => j >= de && j <= a).sort();
    const mv = S.mouvements.filter((m) => m.jour >= de && m.jour <= a && m.categorie !== "Transfert"), cat = {}; for (const m of mv) if (m.montant < 0) cat[m.categorie] = (cat[m.categorie] || 0) - m.montant;
    const mois = {}; for (const j of js) { const b = bilanJour(S, j); if (!b.repondu) continue; const m = (mois[j.slice(0, 7)] ||= [0, 0]); m[0] += b.fait; m[1] += b.prevu; }
    const meilleur = Object.entries(mois).filter(([, [, p]]) => p >= 5).sort((x, y) => y[1][0] / y[1][1] - x[1][0] / x[1][1])[0], capsule = (g) => S.capsule.filter((c) => c.genre === g && t(c));
    return { de, a, jours: js.length, appels: appels.length, minutes: Math.round(appels.reduce((s, x) => s + Math.max(0, (x.fin || x.debut) - x.debut), 0) / 6e4), reponses: appels.reduce((s, x) => s + (x.lignes || []).filter((l) => l[0] === "moi").length, 0),
      suivi, fait, prevu, taux: prevu ? fait / prevu : null, meilleurMois: meilleur && { mois: meilleur[0], taux: meilleur[1][0] / meilleur[1][1] }, notes: js.reduce((s, j) => s + S.jours[j].notes.length, 0),
      argent: rel.length ? { debut: S.releves[rel[0]].reel, fin: S.releves[rel.at(-1)].reel, fictifDebut: rel.map((j) => S.releves[j].fictif).find((x) => x), fictifFin: rel.map((j) => S.releves[j].fictif).findLast((x) => x) } : null,
      depense: mv.reduce((s, m) => s - Math.min(0, m.montant), 0), recu: mv.reduce((s, m) => s + Math.max(0, m.montant), 0), pub: revenus(L, de, a), categories: Object.entries(cat).sort((x, y) => y[1] - x[1]),
      projets: { finis: S.projets.filter((p) => p.etat === "fini" && p.fini >= de && p.fini <= a).map((p) => p.nom), enCours: S.projets.filter((p) => p.etat === "actif").map((p) => p.nom) },
      marche: capsule("marche"), rate: capsule("rate"), jamais: capsule("jamais"), fierte: capsule("fierte"), message: capsule("message") };
  }

  racine.Noyau = { horloge, JOURS, MOIS, TOUS, CATEGORIES, cle, jourDe, lire, decaler, semaine, ecartJours, enLettres, quandJour, heureDite, prochain, id, simple, mots, majuscule, nettoyer, nombreDit, montant, montantDit, nombres, nombre, ouiNon, controle, categorie, somme, heureDans, commande,
    SUJET_IA, neuf, reparer, jour, actifs, prevus, reponse, estFait, questionDe, serie, bilanJour, trouver, coursDe, enEuros, faucet, revenus, adsterra, valeur, comptes, total, relever, veille, bouger, annulerMouvement, depenses, parCategorie, ACTIONS, appliquer, anneeCapsule, ouverture, recit };
})(globalThis);
