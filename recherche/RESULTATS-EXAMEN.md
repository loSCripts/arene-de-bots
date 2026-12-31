# Résultats des deux examens (31/12/2026)

Règles : `REGLES-EXAMEN.md`, écrites avant chaque lancement. Chiffres complets : `resultats.json` et `confirmation.json`.

## Premier examen : 27 candidats, 1 reçu

9 méthodes publiées et 18 règles de bots open source. Seul OLMAR (Zipline) est reçu, et il gagne moins que garder les mêmes
actions sans rien faire. Notre liste d'entreprises ne contient pas celles qui ont disparu, ce qui l'avantageait.

## Contre-examen, sur des marchés jamais regardés : 11 candidats, 7 confirmés

- **Confirmés** : Moyenne longue, Volatilité maîtrisée, Élan, Formule prudente, et trois règles open source : Deux moyennes
  (Zipline), Croisement de moyennes (Lean), Rotation des secteurs (Quantpedia).
- **Refusés** : OLMAR, Records (de très peu), Actions calmes, Carver.

## L'équipe : les 7 confirmés et « Patient », qui achète tout le marché et ne fait rien

De janvier 1928 à octobre 2026, frais et dividendes compris :

| | Gain par an | Pire baisse | Périodes de 12 mois gagnantes | Pire période de 12 mois | Gain par an depuis 2016 |
|---|---|---|---|---|---|
| Le marché seul (Patient) | 9,6 % | 84 % | 74 % | -65 % | 14,8 % |
| Prudent | 7,1 % | 34 % | 80 % | -18 % | 7,6 % |
| Équilibré | 10,4 % | 60 % | 74 % | -35 % | 12,4 % |
| Offensif | 12,3 % | 77 % | 71 % | -49 % | 16,0 % |

- L'équipe protège mieux que le marché, mais ne gagne pas plus souvent, et elle a fait moins bien que lui depuis 2016.
- Les deux façons d'apprendre à partager l'argent n'ont pas battu les parts égales : l'apprentissage reste en observation.
- Offensif est gardé selon la règle fixée d'avance, mais de peu : beaucoup de risque pour 2 points de plus par an.

## Décidé pour la suite, pas encore construit

- **7 bots x 3 niveaux de risque = 21 bots**, 1 000 $ fictifs chacun, les niveaux deviennent les trois onglets de l'application :
  Patient (VTI) ; Moyenne longue, Volatilité maîtrisée, Deux moyennes, Croisement (SPY et QQQ) ; Élan (3 des 11 secteurs) ;
  Formule prudente (13 des 120 plus grandes entreprises). Décidé après les résultats : Rotation des secteurs est écartée, car
  c'est la jumelle d'Élan (lien de 0,91) sans son frein, avec une note un peu plus basse.
- **Moteur** : jour après jour, ordres au prix d'ouverture officiel, valeur puis décision à la clôture ; un passage manqué se
  rattrape sans rien changer. Mêmes règles que `recherche/moteur.py` (0,20 % par ordre, tolérance de 20 %). Dividendes comptés
  à 85 %, divisions d'actions gérées, argent qui attend au taux ^IRX moins 0,1 %, emprunt au taux ^IRX plus 1,5 %.
- **Prix** : Yahoo répond depuis GitHub (123 titres sur 125, 5 ans, 3,7 s ; FI et MMC ont changé de symbole). Pour le direct sur le
  téléphone : l'adresse de cotation de CNBC, en temps réel, plusieurs titres à la fois, lisible aussi par une page web. Yahoo
  « spark » a jusqu'à 5 minutes de retard. Les listes iShares ne se téléchargent pas ainsi : trouver une autre source.
- La bourse américaine rouvre le lundi 4 janvier 2027 à 15 h 30, heure de Paris.
