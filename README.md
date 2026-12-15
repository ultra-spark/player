# Player

Application de lecture web du Smart Device.

Le Player est une application autonome située dans :

```text
~/smart_device/applications/player/
```

Le **Core** du Smart Device ne connaît pas le fonctionnement interne du Player.
Il fournit uniquement les routes génériques permettant de charger les fichiers de l'application et de transmettre les appels API à son propre `server.py`.

---

# 1. Architecture

Le fonctionnement général est :

```text
                    SMART DEVICE
                         │
                         ▼
                   core/server.py
                         │
          ┌──────────────┴──────────────┐
          │                             │
          ▼                             ▼
   Fichiers application          API application
          │                             │
          ▼                             ▼
 applications/player/        applications/player/server.py
                                        │
                                        ▼
                              Actions du Player
                                        │
                                        ▼
                              player.service
                                        │
                                        ▼
                                    Chromium
```

Le Core ne contient donc pas la logique spécifique du Player.

---

# 2. Structure du dossier

```text
applications/player/
│
├── README.md
│
├── server.py
│
├── start-player.sh
│
├── config.json
│
├── index.html
│
├── device-info.html
│
├── js/
│   └── app.js
│
└── chromium-profile/
```

## `server.py`

Serveur/API spécifique au Player.

Il contient les fonctions permettant de :

* lire la configuration ;
* enregistrer la configuration ;
* démarrer le Player ;
* arrêter le Player ;
* redémarrer le Player ;
* vider le cache Chromium.

---

# 3. Configuration

La configuration du Player est enregistrée dans :

```text
applications/player/config.json
```

Exemple :

```json
{
    "url": "http://192.168.4.194/webapp-salons",
    "show_device_info": true
}
```

## Paramètres

### `url`

URL du contenu à afficher par Chromium.

Exemple :

```json
"url": "http://192.168.4.194/webapp-salons"
```

### `show_device_info`

Détermine si la page `device-info.html` doit être affichée au démarrage.

```json
"show_device_info": true
```

Le Player affiche alors :

```text
device-info.html
        │
        │ 10 secondes
        ▼
       URL
```

Avec :

```json
"show_device_info": false
```

Chromium démarre directement sur l'URL configurée.

---

# 4. `start-player.sh`

Le script :

```text
start-player.sh
```

est lancé par `player.service`.

Son rôle est notamment de :

1. déterminer le dossier du Player ;
2. lire `config.json` ;
3. récupérer l'URL ;
4. récupérer `show_device_info` ;
5. déterminer l'URL de démarrage ;
6. lancer Chromium.

Lorsque `show_device_info` est activé, le script utilise :

```text
http://127.0.0.1:8080/applications/player/device-info.html
```

avec un paramètre :

```text
return_url
```

Exemple :

```text
http://127.0.0.1:8080/applications/player/device-info.html?return_url=http://192.168.4.194/webapp-salons
```

---

# 5. `device-info.html`

Cette page affiche les informations du Smart Device :

* nom du Smart Device ;
* Screen ID ;
* adresse IP ;
* URL du contenu.

Elle récupère les informations générales via :

```text
/api/config
```

L'URL à laquelle revenir est transmise par :

```text
return_url
```

Exemple :

```text
device-info.html?return_url=http://192.168.4.194/webapp-salons
```

La page affiche cette URL puis attend :

```text
10 secondes
```

avant de rediriger Chromium vers :

```text
return_url
```

Le fonctionnement est donc :

```text
Chromium
   │
   ▼
device-info.html
   │
   ├── affiche les informations
   │
   ├── affiche return_url
   │
   └── attend 10 secondes
            │
            ▼
      URL du contenu
```

---

# 6. API du Player

Les API spécifiques au Player sont définies dans :

```text
applications/player/server.py
```

La fonction principale est :

```python
def api(action, data=None):
```

Les actions disponibles sont :

```text
config
set-url
restart
start
stop
clear-cache
```

---

# 7. API `config`

## Lecture

```text
GET /api/applications/player/config
```

Cette action retourne le contenu de :

```text
applications/player/config.json
```

## Écriture

```text
POST /api/applications/player/config
```

avec un JSON contenant la nouvelle configuration.

Cette action appelle :

```python
save_config(data)
```

---

# 8. API `set-url`

## Objectif

Permet de modifier l'URL du Player depuis une application externe sans redemarrer normalement le service.

## Requete

POST /api/applications/player/set-url

Corps JSON :

    {"url": "https://monsite.fr"}

## Exemple de changement d URL

URL actuelle : https://ancien-site.fr

Nouvelle URL : https://nouveau-site.fr

Commande :

```bash
curl -X POST "http://192.168.4.194:8080/api/applications/player/set-url" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://nouveau-site.fr"}'
```

L API enregistre la nouvelle URL dans config.json puis tente une navigation directe via CDP. Si cette navigation echoue, player.service est redemarre automatiquement.

Le Player demarre ensuite sur :

    https://nouveau-site.fr

---
# 9. API `restart`

```text
POST /api/applications/player/restart
```

Cette action appelle :

```python
restart_player()
```

qui exécute :

```bash
systemctl --user restart player.service
```

---

# 10. API `start`

```text
POST /api/applications/player/start
```

Cette action exécute :

```bash
systemctl --user start player.service
```

---

# 11. API `stop`

```text
POST /api/applications/player/stop
```

Cette action exécute :

```bash
systemctl --user stop player.service
```

Après un arrêt, le service doit être :

```text
Active: inactive (dead)
```

---

# 12. API `clear-cache`

```text
POST /api/applications/player/clear-cache
```

Cette action appelle :

```python
clear_chromium_cache()
```

Les répertoires suivants sont concernés :

```text
chromium-profile/Default/Cache
chromium-profile/Default/Code Cache
chromium-profile/Default/GPUCache
chromium-profile/Default/Local Storage
```

Le profil Chromium principal est :

```text
applications/player/chromium-profile/
```

---

# 13. Tests API avec curl

Les appels peuvent être testés directement depuis le Smart Device.

## Lire la configuration

```bash
curl http://127.0.0.1:8080/api/applications/player/config
```

## Redémarrer

```bash
curl -X POST \
http://127.0.0.1:8080/api/applications/player/restart
```

## Démarrer

```bash
curl -X POST \
http://127.0.0.1:8080/api/applications/player/start
```

## Arrêter

```bash
curl -X POST \
http://127.0.0.1:8080/api/applications/player/stop
```

## Vider le cache

```bash
curl -X POST \
http://127.0.0.1:8080/api/applications/player/clear-cache
```

---

# 14. Rôle du Core

Le fichier :

```text
core/server.py
```

possède une route API générique :

```text
/api/applications/<name>/<action>
```

Par exemple :

```text
/api/applications/player/restart
```

Le Core :

1. récupère `name = player` ;
2. trouve :

```text
applications/player/
```

3. cherche :

```text
applications/player/server.py
```

4. charge dynamiquement ce fichier ;
5. vérifie la présence de :

```python
api()
```

6. exécute :

```python
module.api(action, data)
```

Le Core ne sait donc pas ce que signifie réellement :

```text
restart
```

C'est le `server.py` de l'application qui décide quoi faire.

---

# 15. Routes génériques des fichiers

Le Core sert également les fichiers des applications.

## Page principale

```text
/applications/<name>/index.html
```

Exemple :

```text
/applications/player/index.html
```

Cette route sert :

```text
applications/player/index.html
```

## Ressources

```text
/applications/<name>/<path:filename>
```

Exemple :

```text
/applications/player/js/app.js
```

sert :

```text
applications/player/js/app.js
```

Le même mécanisme fonctionne pour toutes les applications :

```text
applications/player/
applications/autre_application/
```

Le Core n'a pas besoin de connaître leur contenu.

---

# 16. Service systemd

Le Player est lancé par :

```text
player.service
```

Fichier :

```text
~/.config/systemd/user/player.service
```

Configuration actuelle :

```ini
[Unit]
Description=Player Web
After=graphical-session.target core.service
Requires=core.service

[Service]
Type=simple

ExecStart=%h/smart_device/applications/player/start-player.sh

Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

Le service lance :

```text
start-player.sh
```

qui lance ensuite Chromium.

---

# 17. Chaîne complète de fonctionnement

Au démarrage du Smart Device :

```text
systemd
   │
   ▼
player.service
   │
   ▼
start-player.sh
   │
   ▼
config.json
   │
   ├── show_device_info = false
   │          │
   │          ▼
   │       Chromium
   │          │
   │          ▼
   │       URL configurée
   │
   └── show_device_info = true
              │
              ▼
        device-info.html
              │
              ▼
          10 secondes
              │
              ▼
        return_url
              │
              ▼
        URL configurée
```

---

# 18. Principe important

Le Player est une **application autonome**.

Le Core fournit uniquement :

```text
Fichiers
API générique
Chargement dynamique
```

Le Player fournit :

```text
server.py
config.json
start-player.sh
index.html
device-info.html
logique Chromium
gestion du service Player
```

Cela permet d'ajouter d'autres applications sans modifier la logique spécifique du Core.

