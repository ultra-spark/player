## [1.0.4]

### API
* Amélioration de l'action `set-url` pour modifier l'URL du Player depuis une application externe.
* Enregistrement de la nouvelle URL dans `config.json`.
* Navigation directe de Chromium via CDP, sans redémarrage normal du Player.
* Normalisation automatique des URL.
* Redémarrage automatique du Player si la navigation CDP échoue.

### Démarrage
* Activation du débogage distant Chromium sur localhost pour permettre la navigation CDP.

## [1.0.3]

### API

* Ajout de l'action `set-url` : modification de l'URL dans config.json et redémarrage automatique du Player.


## [1.0.2]

### Audio

* Ajout de la sélection de la sortie audio.
* Récupération des sorties disponibles via l'API Core.


## [1.0.1]

* modifiaction de la tempo de demarrage du service
  passage de 2 à 5 dans le fiochier start-player.sh


## [1.0.0]

###

**Player**

* url du contenu.
* affichage du deviceinfo.html.
* suppression du cache du navigateur



**service**

* Installation du service.
* Demmarage du service.
* Arret du service.
* Redemmarage du service.
* Desinstallation du service.

* Lien du ChangeLog.
