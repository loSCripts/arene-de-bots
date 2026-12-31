# Résultats des deux examens (31/12/2026)

Règles : `REGLES-EXAMEN.md`, écrites avant chaque lancement. Chiffres complets : `resultats.json` et `confirmation.json`.

## Premier examen : 27 candidats, 1 reçu

9 méthodes publiées et 18 règles de bots open source. Seul OLMAR (Zipline) est reçu, et il gagne moins que garder les mêmes
actions sans rien faire. Notre liste d'entreprises ne contient pas celles qui ont disparu, ce qui l'avantageait.

## Contre-examen, sur des marchés jamais regardés : 11 candidats, 7 confirmés

- **Confirmés** : Moyenne longue, Volatilité maîtrisée, Élan, Formule prudente, et trois règles open source : Deux moyennes
  (Zipline), Croisement de moyennes (Lean), Rotation des secteurs (Quantpedia).
- **Refusés** : OLMAR, Records (de très peu), Actions calmes, Carver.

## L'équipe construite : 7 bots x 3 niveaux de risque

Rotation des secteurs est écartée après les résultats : c'est la jumelle d'Élan (lien de 0,91) sans son frein, avec une note un peu
plus basse. Restent « Patient », qui achète tout le marché et ne fait rien, et six méthodes. Leurs noms dans l'application :
Patient = Ancre, Moyenne longue = Boussole, Volatilité maîtrisée = Voile, Deux moyennes = Sillage, Croisement de moyennes = Radar,
Élan = Courant, Formule prudente = Équipage.

De janvier 1928 à octobre 2026, frais et dividendes compris :

| | Gain par an | Pire baisse | Périodes de 12 mois gagnantes | Pire période de 12 mois | Gain par an depuis 2016 |
|---|---|---|---|---|---|
| Équipe, prudent | 6,9 % | 31 % | 79 % | -16 % | 7,4 % |
| Équipe, équilibré | 10,1 % | 57 % | 73 % | -31 % | 12,0 % |
| Équipe, offensif | 11,8 % | 74 % | 71 % | -44 % | 15,5 % |
| Ancre | 9,6 % | 84 % | 74 % | -65 % | 14,8 % |
| Boussole | 8,8 % | 48 % | 74 % | -31 % | 9,8 % |
| Voile | 8,5 % | 62 % | 72 % | -35 % | 11,1 % |
| Sillage | 9,5 % | 49 % | 76 % | -33 % | 12,6 % |
| Radar | 8,0 % | 41 % | 71 % | -33 % | 8,8 % |
| Courant | 12,4 % | 67 % | 76 % | -38 % | 12,9 % |
| Équipage | 12,0 % | 77 % | 77 % | -55 % | 12,3 % |

Les bots sont montrés au niveau équilibré. Années gagnantes sur 99 : 73 en prudent, 69 en équilibré, 68 en offensif.

- L'équipe protège mieux que le marché, mais ne gagne pas plus souvent, et elle a fait moins bien que lui depuis 2016.
- Le chef qui apprend à partager l'argent donne 9,7 % par an, contre 10,1 % à parts égales (6,9 % contre 12,0 % depuis 2016). Il
  reste donc en observation : ses choix sont affichés, sans effet sur les bots.
- Offensif est gardé selon la règle fixée d'avance, mais de peu : beaucoup de risque pour 2 points de plus par an.

## Le moteur en direct

- Jour après jour, ordres au prix d'ouverture officiel, valeur puis décision à la clôture. Un passage manqué se rattrape sans rien
  changer. Mêmes règles que `recherche/moteur.py` : `tests/test_etrave.py` vérifie que les deux donnent le même résultat, au
  milliardième près.
- 0,20 % par ordre, tolérance de 20 % avant de retoucher une mise, dividendes comptés à 85 %, argent qui attend au taux ^IRX moins
  0,1 %, emprunt au taux ^IRX plus 1,5 %. Une action qui n'est plus cotée depuis 5 séances est vendue 10 % sous son dernier prix.
- Répétition sur toute l'année 2026 avec les prix de Yahoo : 18 bots sur 21 gagnants, 357 ordres. Les trois perdants sont les
  trois Boussole.
- Prix : Yahoo pour les ouvertures et clôtures officielles, CNBC pour le direct sur le téléphone.
