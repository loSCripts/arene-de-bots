# Étrave : des bots de trading en argent fictif

Des bots de trading s'affrontent pendant une semaine sur les vrais prix, avec de l'argent **fictif**. À la fin, tu vois lequel a gagné le plus, et si c'était du talent ou de la chance.

Aucun vrai ordre n'est possible : le programme n'a ni portefeuille, ni clé, ni compte sur une plateforme. Il lit seulement des informations publiques.

## 1. Les bots

Le jeu a **3 parties séparées**, chacune avec son propre argent :

- **Crypto** : les bots n'achètent que du Bitcoin, de l'Ethereum et du Solana.
- **Actions** : ils n'achètent que Nvidia, Apple, Google, Amazon et Tesla.
- **Mélange** : ils ont les deux, moitié-moitié au maximum.

Dans chaque partie, il y a 7 cerveaux, chacun joué avec 3 niveaux de risque : 21 bots de 1 000 $, donc 63 en tout. Un huitième concurrent, « Tranquille », achète tout au départ et ne fait plus rien : c'est le témoin à battre. Un cerveau donne le même avis dans les trois parties, donc l'IA ne coûte pas plus cher.

Chaque bot peut parier à la hausse ou à la baisse.

| Cerveau | Comment il décide | Il apprend ? |
|---|---|---|
| Règles | Suit la tendance : prix moyen sur 20 h contre 50 h | Non |
| Opinion | Lit les titres d'actualité, le sens des paris de la foule et l'indice peur/avidité | Non |
| Copie | Copie la position moyenne de 20 traders publics | Non |
| IA rapide | Claude lit tout et répond tout de suite | Non |
| IA réfléchie | La même IA, qui réfléchit longtemps avant de répondre | Non |
| IA à mémoire | IA rapide, avec des leçons tirées de ses erreurs | **Oui** |
| Apprenti | Mélange les avis de 15 sources et apprend à qui faire confiance | **Oui** |

Les 5 premiers ne changent jamais. Sans eux, on ne pourrait pas savoir si apprendre sert à quelque chose.

| Risque | Argent engagé au maximum | Sur un seul actif | Le bot s'arrête à |
|---|---|---|---|
| Prudent | 40 % | 10 % | -5 % |
| Équilibré | 100 % | 25 % | -15 % |
| Agressif | 300 % (il emprunte) | 75 % | -40 % |

## 2. Ce qui se passe

- **Toutes les 15 minutes**, le programme lit les prix et coupe les positions qui perdent trop.
- **Toutes les 4 heures**, chaque cerveau donne son avis sur 8 actifs : BTC, ETH, SOL, NVDA, AAPL, GOOGL, AMZN et TSLA.
- L'avis devient une mise, selon le niveau de risque. Le faux courtier l'exécute au vrai prix, avec de vrais frais.

**Exemple.** « Règles · Équilibré » a 1 000 $ et pense « forte hausse » sur le Bitcoin. Il mise 250 $. Si le Bitcoin monte de 4 %, il gagne environ 10 $. S'il baisse d'environ 5,6 %, la position est coupée et il perd environ 14 $.

## 3. Comment les bots s'améliorent

**L'Apprenti** note chaque source sur ce que ses avis ont vraiment rapporté, frais compris. Il met ensuite en concurrence 27 façons de s'en servir. Une façon d'apprendre ne prend la main que si elle a **nettement** mieux marché que de ne rien apprendre, et elle la perd dès que son avance disparaît.

**L'IA à mémoire** relit ses avis 24 h plus tard et écrit des leçons, une fois par jour au plus. Chaque jeu de leçons est comparé à la même IA sans leçon. S'il ne sert pas, il est retiré. Avant d'écrire les suivantes, elle voit ce qu'ont donné les anciennes et corrige sa méthode.

Donc ce qui améliore s'améliore aussi. Mais il y a trois limites :

- **Une semaine est courte.** Les premières leçons arrivent après environ 32 h, et leur premier résultat 24 h plus tard. Les bots gardent leur mémoire d'une partie à l'autre : plus tu en fais, plus ils ont de matière.
- **Sur le passé, apprendre n'a pas encore fait mieux que ne rien apprendre.** Deux premières versions de l'Apprenti faisaient même moins bien, car elles couraient après la chance. La version actuelle est plus prudente : sur les prix de 2020 à 2023, elle fait jeu égal.
- **La chance peut encore tromper les bots.** Dans les tests, des leçons inutiles passent pour bonnes environ 1 fois sur 10.

## 4. Les fichiers à double-cliquer

| Fichier | Effet |
|---|---|
| `Ouvrir le tableau de bord.bat` | Affiche un accueil en phrases simples : qui gagne, combien chaque bot possède, et si ça marche. Le bouton « Voir tout le détail » montre les courbes et les tableaux |
| `Envoyer les reglages.bat` | Envoie tes réglages sur GitHub, pour la partie suivante |
| `Activer le secours PC.bat` | Fait tourner les bots sur ce PC au lieu de GitHub |
| `Couper le secours PC.bat` | Arrête les bots sur ce PC |

**Choisir le montant :** ouvre le tableau de bord, puis « Réglages ». Tu peux y changer l'argent par bot, la durée, les cerveaux, les actifs et les limites de risque. Les réglages valent pour la partie **suivante** : celle en cours garde les siens.

## 5. Mettre en ligne sur GitHub

GitHub réveille les bots même quand ton PC est éteint.

1. **Crée un compte** sur github.com, si tu n'en as pas.
2. **Crée un dépôt** sur github.com/new : nom `arene-de-bots`, coche **Public**, n'ajoute aucun fichier. En privé, l'application et la pause entre deux passages ne marchent pas gratuitement.
3. **Envoie les fichiers.** Claude peut le faire avec ton accord. Une fenêtre GitHub s'ouvrira pour que tu te connectes.
4. **Crée le jeton de l'IA.** Dans un terminal, lance `claude setup-token` et suis les étapes. Le jeton ne s'affiche qu'une fois. **Ne le colle jamais dans une discussion** : il donne accès à ton abonnement.
5. **Range le jeton dans GitHub.** Dans ton dépôt : Settings, Secrets and variables, Actions, New repository secret. Nom : `CLAUDE_CODE_OAUTH_TOKEN`. Valeur : le jeton.
6. **Règle la pause entre deux passages.** Settings, Environments, New environment. Nom : `pause`. Coche « Wait timer », écris 13, enregistre.
7. **Teste les sources.** Onglet Actions, « 1 - Test des sources », Run workflow. Tout doit être « OK ».
8. **Lance la répétition.** Onglet Actions, « 2 - Passage des bots », Run workflow, choisis « nouvelle essai ». Laisse tourner 24 h.
9. **Lance la vraie partie** de la même façon, avec « nouvelle officielle ».

Avant l'étape 9, vérifie après 24 h :

- au moins 80 % des passages sont arrivés ;
- aucune décision de 4 h n'a été manquée ;
- ton abonnement supporte les appels à l'IA (regarde ta consommation dans Claude avant et après).

**Sur téléphone,** ouvre l'application (section 6) : elle est mise à jour à chaque passage. `RESULTATS.md`, dans le dépôt, dit la même chose en texte.

**Le rythme :** chaque passage prépare le suivant, environ 15 minutes plus tard. GitHub a aussi des réveils programmés, mais il en oublie beaucoup : ils servent de secours.

**À la fin de la partie,** le réveil s'éteint tout seul. Pour en lancer une autre : onglet Actions, « 2 - Passage des bots », **Enable workflow**, puis Run workflow.

## 6. L'application du téléphone

Elle montre en grand ce que tu as gagné, en vert, ou perdu, en rouge. Le chiffre bouge avec les vrais prix. En haut, trois boutons : **Crypto**, **Actions** et **Mélange**.

En haut à droite, c'est le **mouvement du moment** : ce que tu viens de gagner ou de perdre dans la dernière minute. Il peut être vert alors que ton total est rouge, et l'inverse.

**L'installer sur Android**

1. Sur ton téléphone, ouvre `https://loscripts.github.io/arene-de-bots/arene.apk`. Le fichier se télécharge.
2. Ouvre-le. Si Android bloque, autorise ton navigateur à installer des applications, puis reviens.
3. Touche « Installer », ouvre l'application et accepte les notifications.
4. Dans l'onglet **Alertes**, touche « La laisser active ». Sinon, Android peut l'endormir écran éteint.

**Les notifications**

- **Suivi en direct** : une notification noire reste affichée, avec une case par partie, et change toute seule. Écran allumé, toutes les 3 secondes en Wi-Fi et toutes les 15 secondes avec ton forfait mobile. Écran éteint, toutes les 2 minutes environ.
- **Alertes** : un son quand une partie ou un bot bouge beaucoup, quand tu passes de la perte au gain ou l'inverse, quand un autre bot prend la tête, quand un bot s'arrête, et quand tes bots achètent ou vendent. Tu règles la sensibilité dans l'onglet Alertes.

**Sur iPhone** : ouvre `https://loscripts.github.io/arene-de-bots/` dans Safari, puis Partager, « Sur l'écran d'accueil ». Il n'y a pas de notifications.

**La refabriquer** : `python android/construire.py`. Il faut les outils Android dans `../outils-android`. La clé `android/cle/` signe l'application : garde-la, sinon il faudra désinstaller l'application avant d'installer une nouvelle version. Pour proposer une mise à jour, augmente le numéro dans `appli/version.json` avant de la fabriquer. Les écrans, eux, se mettent à jour tout seuls.

Si tu passes sur le PC de secours, l'application s'arrête aux derniers résultats envoyés à GitHub.

## 7. Si GitHub ne marche pas : ton PC

Double-clique sur `Activer le secours PC.bat`. Windows lance alors un passage toutes les 15 minutes. Laisse le PC allumé, sans mise en veille.

- Désactive d'abord « 2 - Passage des bots » sur GitHub (onglet Actions, menu « … », Disable workflow). Sinon les bots tourneraient aux deux endroits.
- Une fois sur le PC, garde la partie sur le PC jusqu'à la fin.

## 8. Ce que ça coûte

- **Prix et actualités :** gratuit, sans compte.
- **IA :** elle utilise les limites de ton abonnement Claude. Compte 84 appels par semaine, et jusqu'à environ 133 quand l'IA à mémoire a des leçons en service. Pour réduire, décoche des cerveaux IA dans les réglages.
- **GitHub :** gratuit pour un dépôt public. Un dépôt privé a droit à des minutes gratuites chaque mois, puis GitHub bloque au lieu de facturer si aucun moyen de paiement n'est enregistré.

## 9. Lire le résultat

Le verdict se fait sur le profil Équilibré, avec une règle fixée avant le départ :

| Verdict | Ce que ça veut dire |
|---|---|
| Éliminé | Il perd de l'argent, ou fait moins bien que Tranquille |
| À prolonger | Il gagne et bat Tranquille, mais ça peut être de la chance |
| Prometteur | Il gagne, bat Tranquille et bat 99,8 % de ses jumeaux au hasard |

Un « jumeau au hasard » mise autant et au même moment que le bot, mais tire la direction au sort. La zone grise du graphique montre où finissent 9 jumeaux sur 10. Tant qu'une courbe reste dedans, son gain peut n'être que de la chance.

**À quoi t'attendre.** Sur 28 semaines passées, « Règles · Équilibré » a perdu de l'argent 57 % du temps, et « Tranquille · Équilibré » 54 %. Une semaine négative est donc normale. Même « Prometteur » veut dire « on recommence en fictif », pas « on y met du vrai argent ».

## 10. Quand tu as fini

1. Arrête la partie : « 2 - Passage des bots », Run workflow, « arreter ».
2. Supprime le secret `CLAUDE_CODE_OAUTH_TOKEN` dans Settings, Secrets and variables, Actions.
3. Révoque le jeton dans les réglages de ton compte Claude. Il est valable un an, donc ne saute pas cette étape.
4. Si tu as activé le secours PC, double-clique sur `Couper le secours PC.bat`.

## Lexique

- **Position :** un pari en cours sur un actif, à la hausse ou à la baisse.
- **Levier :** miser plus que ce qu'on possède. Gains et pertes sont multipliés.
- **Coupure :** vente automatique quand une position perd trop.
- **Frais :** ce que prend la plateforme à chaque ordre.
- **Financement :** petite somme payée ou reçue chaque heure tant qu'une position reste ouverte.
- **Pire baisse :** la plus grosse chute depuis le meilleur moment du bot.
- **Avis juste :** le prix a bougé dans le sens annoncé 24 h plus tard.
- **Répétition :** partie d'essai de 24 h, qui ne compte pas.
