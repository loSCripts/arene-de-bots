# Étrave et Fanal

Deux applications Android, et le programme qui les fait vivre.

- **Étrave** : 21 bots achètent des actions américaines aux vrais prix, avec de l'argent **fictif**, toute l'année 2027.
  <https://loscripts.github.io/arene-de-bots/>
- **Fanal** : l'application qui t'appelle chaque jour, suit tes objectifs, tes notes et ton argent.
  <https://loscripts.github.io/arene-de-bots/fanal/>

Aucun vrai ordre n'est possible : les bots n'ont ni compte, ni portefeuille, ni clé. Ils lisent seulement des prix publics.

## Les bots

Sept méthodes, à trois niveaux de risque : prudent (mises divisées par deux), équilibré, offensif (mises multipliées par 1,5, en
empruntant s'il le faut). Chaque bot part avec la même somme, que tu choisis dans les réglages de l'application.

| Bot | Ce qu'il fait | D'où vient sa méthode |
|---|---|---|
| Ancre | Achète toute la bourse américaine et attend. C'est le témoin | « Acheter et garder » |
| Boussole | Sort de la bourse quand elle passe sous sa moyenne de 10 mois | Mebane Faber, 2007 |
| Voile | Mise moins quand la bourse est agitée | Alan Moreira et Tyler Muir, 2017 |
| Sillage | Compare les moyennes de 100 et 300 jours | Zipline, logiciel libre |
| Radar | Compare les moyennes de 15 et 30 jours | Lean (QuantConnect), logiciel libre |
| Courant | Achète les 3 secteurs qui ont le plus monté en un an | Jegadeesh et Titman, 1993 ; Faber ; Antonacci |
| Équipage | Achète 13 grandes actions calmes qui montent | Pim van Vliet et David Blitz, 2018 |

- **Le soir**, après la fermeture de New York, chaque bot relit les prix et décide.
- **Le lendemain à l'ouverture** (15 h 30 à Paris), ses ordres partent au prix officiel. Chaque ordre coûte 0,20 %.
- Les dividendes comptent, moins 15 % d'impôt. L'argent qui attend rapporte des intérêts, l'argent emprunté en coûte.
- **Le chef d'équipe** apprend des résultats, mais il ne touche à rien : il doit d'abord faire mieux que des parts égales.

Personne ne peut promettre que tous les bots gagneront. Ce que chaque méthode a donné depuis 1928 est dans l'application, et
l'examen complet dans `recherche/RESULTATS-EXAMEN.md`.

## Où ça tourne

GitHub réveille le programme (`.github/workflows/passage.yml`), même quand ton PC est éteint. Un réveil raté ne change rien : le
passage suivant rattrape chaque séance avec les prix de ce jour-là. Pour repartir de zéro : onglet Actions, « Passage des bots »,
Run workflow, « nouvelle partie ». L'ancienne est rangée dans `etat/archives`, jamais effacée.

## Les dossiers

| Dossier | Contenu |
|---|---|
| `etrave/` | Le moteur : calendrier de la bourse, prix, bots, ordres, publication |
| `etat/` | La partie en cours : argent, positions, ordres, valeur de chaque soir |
| `recherche/` | L'examen des méthodes, avec ses règles écrites avant les résultats |
| `appli/`, `android/` | Les écrans d'Étrave, et son application Android |
| `fanal/` | Fanal : écrans, application Android, partie qui parle à l'IA |
| `marque/`, `outils/` | Les logos, et la fabrication des applications |
| `tests/` | Les contrôles : `python -m tests.test_etrave`, `test_recherche`, `test_fanal` |

Pour fabriquer les applications Android : `python android/construire.py` et `python fanal/android/construire.py`. Les clés de
signature restent sur le PC, dans `android/cle` et `fanal/android/cle`. **Sans elles, plus aucune mise à jour n'est possible** :
garde une copie de ces deux dossiers en lieu sûr, et ne les publie jamais.
