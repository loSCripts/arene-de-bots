# La boîte aux lettres de Fanal

Ce dépôt est privé : c'est par ici que ton téléphone et l'IA se parlent.

- Ton téléphone dépose un message sur la branche `entree`.
- GitHub lance `travail.py`, qui donne le message à Claude avec ton abonnement.
- La réponse arrive sur la branche `reponses`, et ton téléphone la lit.
- Les messages traités et les répliques d'un appel sont effacés à la fin. Les autres réponses le sont au bout de huit jours.

Ta journée ne passe jamais par ici : ni tes notes, ni tes objectifs, ni ton argent. Claude reçoit seulement ce que tu réponds à ses questions, et tes demandes de modification.

Pour tout arrêter : dans Fanal, « L'IA », puis « Ne plus relier l'IA ». Tu peux aussi supprimer ce dépôt, Fanal continue de t'appeler avec tes questions préparées.

Il faut un secret nommé `CLAUDE_CODE_OAUTH_TOKEN` dans « Settings », « Secrets and variables », « Actions ». On l'obtient avec la commande `claude setup-token` (sous Windows, dans PowerShell : `claude.cmd setup-token`).
