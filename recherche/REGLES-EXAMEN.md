# Règles de l'examen, écrites avant le premier résultat

Écrites le 31/12/2026, avant d'avoir calculé quoi que ce soit. Elles ne changent plus ensuite : c'est ce qui empêche de
choisir, sans s'en rendre compte, les réglages qui rendent le passé joli.

*Modifiées une fois, le même soir et toujours avant le premier résultat : les cryptos sont abandonnées, donc les méthodes
crypto sont retirées et deux études faites pour les actions sont ajoutées. Précisées ensuite, toujours avant le premier
résultat : tailles des mises, réglages voisins, prix d'ouverture des vieux indices, mesure « à risque égal » du hasard.*

## Ce qu'on teste

Uniquement des méthodes déjà publiées, avec les réglages de leurs auteurs. Rien d'inventé.

| Méthode | Idée | Source | Jugée sur |
|---|---|---|---|
| Moyenne longue | Rester investi au-dessus de la moyenne des 10 derniers mois, sinon attendre | Faber, 2007 | indices |
| Tendance | Suivre le sens des 1, 3 et 12 derniers mois | Moskowitz, Ooi, Pedersen, 2012 ; Hurst, Ooi, Pedersen, 2017 | indices |
| Couloirs | Acheter un secteur qui sort de son couloir par le haut, sortir par un seuil qui ne fait que monter | Zarattini, Antonacci, 2024 | secteurs |
| Records | Acheter une action à son plus haut historique, sortir si elle recule de 10 fois son mouvement habituel | Wilcox, Crittenden, 2005 ; Zarattini, Pagani, Wilcox, 2025 | grandes actions |
| Élan | Garder les plus forts des 12 derniers mois, seulement s'ils montent | Jegadeesh, Titman, 1993 ; Antonacci, 2014 | secteurs |
| Formule prudente | Parmi les actions les plus calmes, garder celles qui montent | Blitz, van Vliet, 2007 et 2018 | grandes actions |
| Rebond | Acheter une petite baisse brutale dans un marché qui monte | Connors, Alvarez, 2008 | indices |
| Fin de mois | Être investi seulement autour du changement de mois | Lakonishok, Smidt, 1988 | indices |
| Volatilité maîtrisée | Miser moins quand le marché s'agite | Moreira, Muir, 2017 | indices |

La « formule prudente » est testée sans son critère sur les dividendes, faute de données gratuites fiables. « Élan » suit la
version de Faber (2010) et d'Antonacci pour les secteurs : les 3 meilleurs sur 9, revus chaque mois.

Toutes les méthodes sont jouées **à la hausse seulement** : quand le signal n'est pas bon, l'argent attend. Les réglages
exacts et leurs voisins sont écrits dans `examen.py`, enregistré avant d'être lancé.

## Les mises

Toutes les méthodes sont jugées avec le même profil, **Équilibré** : jamais plus de 100 % du capital. Le profil Prudent joue
la moitié de ces mises, le profil Agressif une fois et demie, avec un emprunt qui coûte 11 % par an.

## Sur quoi

- **Indices** : S&P 500 depuis 1970, Nasdaq 100 depuis 1985.
- **Secteurs** : les 9 secteurs de la bourse américaine, depuis fin 1998. Aucun n'a été choisi après coup.
- **Grandes actions** : environ 130 grandes entreprises du début des années 2000, gagnantes comme perdantes, suivies à
  partir de 2001. Il manque celles qui ont disparu depuis (Lehman, Enron...), ce qui embellit un peu les résultats.
- **Contrôle seulement** : les actions qu'on peut suivre en direct aujourd'hui (Nvidia, Tesla...). On sait déjà qu'elles ont
  gagné : un bon résultat sur elles ne prouve rien et ne compte pas.

## Les périodes

- **Étude** : jusqu'au 31/12/2015.
- **Examen** : depuis le 01/01/2016. Il contient le krach de 2020 et la baisse de 2022.

## Une simulation sévère

- Décision avec la clôture d'un jour, achat **le lendemain** à l'ouverture. Jamais au prix qui a donné le signal.
- Vieux indices : quand l'ouverture affichée n'est qu'une copie de la veille, l'achat se fait à la clôture du lendemain.
- Coût par ordre : 0,20 % (frais, change et écart achat/vente).
- Au-delà de 100 % du capital (levier) : 11 % d'intérêt par an sur la partie empruntée.
- Les dividendes ne sont pas comptés, ce qui défavorise les actions. L'argent qui attend ne rapporte rien.

## Pour être reçue, une méthode doit réussir les six épreuves

1. **Gagner** après frais dans l'étude **et** dans l'examen.
2. **Gagner souvent** : au moins 75 % des périodes de 12 mois positives sur toute l'histoire, et 65 % dans l'examen.
3. **Battre le hasard** : sur toute l'histoire et à risque égal (gain moyen divisé par l'agitation), faire mieux que 95 % de
   1 000 jumeaux qui ont les mêmes mises mais à d'autres dates.
4. **Ne pas dépendre d'un réglage** : au moins 80 % des réglages voisins gagnent aussi dans l'examen.
5. **Supporter des frais doublés** : rester positive sur toute l'histoire.
6. **Protéger** : sur toute l'histoire, pire baisse plus petite que celle du marché qu'elle suit (les mêmes titres, à parts
   égales, gardés sans rien faire).

Une méthode refusée n'est pas utilisée, même si elle a beaucoup gagné. Tout ce qui a été essayé est listé dans le
rapport, réussites et échecs.

## Les bots open source passent le même examen

*Ajouté le 31/12/2026 à la demande de l'utilisateur, toujours avant le premier résultat.*

18 règles de 7 projets connus : pysystemtrade (Rob Carver), Lean (QuantConnect), Zipline, awesome-systematic-trading
(d'après Quantpedia), quant-trading (je-suis-tm), QuantResearch (letianzj) et Qlib (Microsoft). Leurs règles sont recopiées
dans `libres.py` avec les réglages trouvés dans leur code. Certains parient aussi à la baisse : on les joue comme leurs auteurs.

- **Mêmes épreuves, mêmes frais, mêmes périodes.** Pour les bots qui mélangent actions et obligations, les dividendes sont
  comptés des deux côtés (bot et marché), sinon les obligations seraient défavorisées.
- **Meilleur que nous** veut dire : reçu à l'examen, et plus de gain pour le même risque (gain moyen divisé par l'agitation)
  que notre meilleure méthode reçue, sur la période d'examen.
- **Beaucoup d'essais** : avec 27 candidats, le hasard seul peut en faire passer un ou deux à l'épreuve 3. Le rapport le dit.

**Non testés, et pourquoi** : freqtrade, Jesse, Hummingbot et OctoBot sont faits pour les cryptos. Les bots pilotés par une IA
qui discute (TradingAgents, ai-hedge-fund, Vibe-Trading...) ne peuvent pas être testés honnêtement sur le passé : l'IA a déjà
lu la suite de l'histoire. FinRL demande un entraînement lourd dont le résultat change d'une fois à l'autre.

# Contre-examen, écrit après le premier examen et avant d'avoir regardé les nouveaux marchés

*Écrit le 31/12/2026 à 19 h. Le premier examen a reçu un seul candidat sur 27 : OLMAR.*

**Pourquoi un deuxième examen**

- OLMAR achète ce qui vient de baisser. Or, dans notre liste de grandes entreprises, aucune n'a fait faillite : celles qui ont
  disparu manquent. Le test lui fait donc un cadeau. De plus, il gagne moins que garder simplement les mêmes actions.
- Dix autres n'échouent qu'aux épreuves 2 et 3 (« souvent » et « hasard ») : elles gagnent, protègent, supportent les frais
  et ne dépendent pas d'un réglage. La vraie question est : servent-elles à quelque chose, comparées à ne rien faire ?

**Candidats** : les 11 méthodes sur actions qui ont réussi les épreuves 1, 4, 5 et 6. Mêmes réglages, rien n'est retouché.

**Marchés jamais regardés jusqu'ici**, deux par méthode :

| Famille | Méthodes | Terrain A | Terrain B |
|---|---|---|---|
| Entrer et sortir du marché | Moyenne longue, Volatilité maîtrisée, Deux moyennes, Croisement de moyennes, Carver | toute la bourse américaine, 1926 à 1969 | 23 bourses étrangères depuis 1970 |
| Choisir les titres | Élan, Rotation des secteurs (10 secteurs) ; Records, Formule prudente, Actions calmes, OLMAR (49 secteurs) | 1926 à 1969 | 1970 à 2026 |

Les données américaines viennent de Kenneth French (université de Dartmouth) : elles **contiennent les entreprises disparues**
et les dividendes. Les bourses étrangères sont comptées sans dividendes. Le Brésil commence en 1995 : avant, l'inflation
folle fausse tout.

**Simulation** : décision à la clôture, exécution à la clôture du lendemain, 0,20 % par ordre. L'argent qui attend rapporte le
taux des bons du Trésor dans les données américaines, rien ailleurs. Avec 49 secteurs au lieu de 121 actions, la Formule
prudente en garde 5 au lieu de 13. Faute de plus haut et plus bas du jour, le mouvement quotidien vaut 1,4 fois l'écart entre
deux clôtures, comme dans l'étude de Zarattini et Antonacci.

**Une méthode est confirmée si, sur ses deux terrains :**

1. elle gagne après frais, et au moins 65 % des périodes de 12 mois sont positives ;
2. à risque égal, elle gagne au moins autant que les mêmes titres gardés à parts égales (gain au-dessus des bons du Trésor,
   divisé par l'agitation) ;
3. sa pire baisse est plus petite.

**L'équipe** : les méthodes confirmées, à parts égales, avec « Patient », qui achète tout le marché et ne fait rien. Patient est la
référence : c'est la méthode la plus prouvée de toutes, elle ne passe pas d'examen.

**Le chef d'équipe** (l'apprentissage) peut partager l'argent autrement : selon l'agitation de chacun sur un an, ou seulement
entre ceux qui ont battu les bons du Trésor sur les 12 derniers mois (Ehsani et Linnainmaa, 2022). Il remplace les parts égales
seulement si, à risque égal, il fait mieux de 10 % jusqu'en 2015 **et** encore mieux ensuite.

**Les niveaux de risque** : Prudent mise la moitié, Équilibré la totalité, Offensif une fois et demie grâce à des fonds à levier,
qui coûtent le taux des bons du Trésor plus 1,5 % par an sur la partie en plus. Offensif n'est gardé que s'il gagne au moins un
point par an de plus qu'Équilibré, avec une pire baisse plus petite que celle du marché.
