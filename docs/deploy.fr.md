# Déployer personagent

[English](deploy.md) · [简体中文](deploy.zh-CN.md) · [繁體中文](deploy.zh-TW.md) · [日本語](deploy.ja.md) · [한국어](deploy.ko.md) · [Español](deploy.es.md) · Français · [Deutsch](deploy.de.md) · [Português (Brasil)](deploy.pt-BR.md) · [Русский](deploy.ru.md)

Le [démarrage rapide](start.fr.md) et le [guide d'utilisation](guide.fr.md) vous amènent jusqu'à une première discussion. Ils couvrent l'installation, le [dossier personagent](guide.fr.md#installation-et-dossier-personagent), la configuration sur la page locale et la connexion d'une plateforme. Ce guide couvre ce dont a besoin un déploiement réel, et ce qu'il faut vérifier quand le bot se tait.

## La configuration la plus courte qui fonctionne

La page locale (`personagent`, ou `personagent init --terminal` pour l'assistant de configuration dans le terminal) vérifie la clé avec une petite requête, puis écrit `.env` dans le dossier personagent. La discussion nécessite une clé, et `.env.example` propose par défaut les modèles gratuits d'OpenRouter :

```
LLM_API_KEY=...
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=openrouter/free
```

Ces deux lignes sont nécessaires : un `.env` qui ne définit que la clé utilise les valeurs par défaut du code, `https://api.deepseek.com` et `deepseek-flash` de DeepSeek, et non OpenRouter. Vous pouvez les pointer vers n'importe quel endpoint compatible OpenAI, hébergé ou local (Ollama, llama.cpp). Collez l'adresse de l'API telle que le fournisseur la documente, racine ou base versionnée comme `.../v1` ou `.../api/paas/v4`. Tant que vous n'écrivez pas de `persona.txt`, le `data/persona.example.<lang>.txt` fourni le remplace. Tant que `PERSONA_NAME` n'est pas défini (la configuration le définit), le personnage s'appelle « bot ».

La page écrit aussi `PERSONA_NAME`, `AGENT_LANG` et un `CONNECTOR_TOKEN`. Les plateformes connectées depuis la page n'ont besoin de rien de plus dans `.env`. Leurs identifiants vont dans `<home>/platforms/` : `direct.json` contient les plateformes que personagent connecte lui-même, et l'AstrBot géré conserve les autres dans sa propre configuration. Ajouts facultatifs :

```
ADMIN_IDS=telegram:12345             # the admin's accounts, <platform>:<id>
# QQ through NapCat (OneBot) only
QQ_BOT_ID=...                        # the bot account's number
CONNECTOR_QQ_PLATFORMS=aiocqhttp
```

Les clés restent sur cette machine. Le fournisseur de modèles que vous choisissez voit les conversations. Tout le reste de `.env.example` a une valeur par défaut qui fonctionne. `SERVER_HOST` et `SERVER_PORT` valent `127.0.0.1:8080`, `QQ_ONEBOT_URL` est vide (pas de serveur HTTP NapCat), et un `ACCESS_GROUPS` vide laisse tous les groupes au connecteur.

## Le lancer

`personagent` ouvre la page locale. Tant que la page est ouverte, il exécute l'agent, le processus qui maintient les plateformes connectées directement, et l'AstrBot géré s'il est installé. Relancer `personagent` réutilise une page ouverte. `personagent up` démarre les mêmes processus sans navigateur.

Dans les deux cas, ces processus s'arrêtent avec lui, quelle que soit la façon dont il s'arrête. Ce qu'une exécution précédente plantée a laissé est arrêté au démarrage suivant. Chaque processus écrit son journal dans `<home>/runtime/desktop/` (`agent.log`, `direct.log`, `astrbot.log`).

La page locale, `personagent up` et `personagent chat` demandent à pypi.org au plus une fois par jour si un personagent plus récent est sorti. Si c'est le cas, la vue Discussion et le terminal affichent la commande qui met à jour cette copie. La requête ne contient que le numéro de version, et `UPDATE_CHECK_ENABLED=false` désactive la vérification.

`personagent run` démarre l'agent seul, comme le décrit [Exécuter le service](guide.fr.md#exécuter-le-service). Utilisez-le quand vos propres connecteurs (un AstrBot que vous exécutez, Satori, Matrix) lui parlent. `personagent doctor` vérifie les réglages et sonde chaque service en amont.

**Réglages renommés en 1.0.** Tant qu'un nom de réglage retiré par la 1.0 reste défini, le démarrage refuse avec le code de sortie 2 et liste chacun sous la forme `OLD -> NEW`. `personagent doctor --fix` les renomme dans `<home>/.env`. Il conserve les valeurs et les commentaires, enregistre l'ancien fichier sous `.env.bak`, et commente une ancienne ligne dont le nouveau nom est déjà défini. Un nom retiré défini dans l'environnement plutôt que dans `.env` doit être renommé là où il est défini. `personagent doctor` sort avec 1 tant qu'il en reste, et `--json` les liste sous `retired_settings`. `HOST`, `PORT` et `LOG_FILE` ne comptent que s'ils sont écrits dans `.env`.

### Activité

[Activité](guide.fr.md#activité) est une vue de la page locale. Elle ne nécessite aucune installation supplémentaire, ne charge rien depuis Internet et n'affiche jamais de clés ni de jetons. Elle lit l'API JSON du service d'agent démarré par la page locale. Avec `personagent run` seul, lisez le journal du service et utilisez plutôt `personagent learned` et `personagent memory`. `DASHBOARD_ENABLED=false` désactive l'API. La vue l'indique alors, et `personagent doctor` affiche `activity: off (...)`.

L'API se trouve sous `/api/dashboard/` sur le service d'agent :

- `GET conversations` et `GET conversation?id=<chat id>` lisent les discussions que le service connaît et une discussion en détail. Chaque discussion de `conversations` comporte `learned`, `observing` (le nombre d'éléments en observation) et `latest` (le moment où un élément a été adopté pour la dernière fois). `conversation` renvoie les listes `learned` et `observing`. Un élément en observation comporte `standing` (son stade, ce qui lui manque encore, la raison du personnage et la date à laquelle il sera écarté) ; un élément adopté comporte `by` (`reactions`, `character` ou `person`) et `why`. `conversation` renvoie aussi ce dont la discussion se souvient : `memories`, `core_note` et `core_at`, `thread`, `episodes`, `removed` et `memory_status`.
- `POST candidates/<id>/promote`, `replace`, `reject`, `rollback` et `restore` sont les actions facultatives d'une personne sur ce qu'il a appris. Chacune va dans le même registre que `personagent learned`, avec l'acteur `dashboard`. `restore` rétablit ce que le personnage ou le délai a écarté, et ce que le personnage ou une règle a retiré du service ; ce qu'une personne a annulé ou écarté, et ce qu'une règle de contenu a rejeté, reste en l'état. `promote` ne rétablit pas un élément qui a été annulé.
- `POST memory/forget` avec le corps `{"conv": "<chat id>", "kind": "note", "id": "<id>"}` oublie un élément et répond avec le `tid` que `POST memory/restore` (`{"tid": "<tid>"}`) prend pour le rétablir. `kind` vaut `note`, `episode`, `thread` ou `core`. L'ancien corps `{"conv": "<chat id>", "note": "<note id>"}` fonctionne toujours, et sans `note` il oublie la note principale de la discussion.
- `POST memory/forget_chat` avec `{"conv": "<chat id>"}` oublie tout ce dont cette discussion se souvient. Cette action est irréversible.
- `GET memory/list?conv=<chat id>` liste ce dont chaque discussion se souvient et ce qui peut encore être restauré ; `personagent memory` le lit pendant l'exécution du service.
- `GET memory/evidence?conv=<chat id>&kind=note|episode&id=<id>` renvoie les lignes du journal de la discussion sur lesquelles repose un fait ou un événement (`lines`, chacune avec `seq`, `t`, `name`, `self` et `text`), le nombre de lignes citées (`refs`) et si le journal est activé (`on`). Dans `conversation` et `memory/list`, chaque fait porte aussi `refs` et `checked` (quand une vérification l'a confirmé pour la dernière fois ; `0` si jamais), chaque événement `refs`, et chaque discussion `log` (`on`, `days`, `lines` et `first_at`).

Chaque appel nécessite l'en-tête `X-Personagent-Dashboard-Token` avec le jeton de `dashboard.token` dans le dossier d'exécution (`<home>/runtime/` sauf si `AGENT_RUNTIME_DIR` le déplace). Seul votre compte utilisateur peut lire ce fichier, que le service crée au démarrage. Un appel sans l'en-tête reçoit 401 (`dashboard_token`), et un mauvais jeton reçoit 403 (`wrong_token`). `CONNECTOR_TOKEN` et `X-Personagent-Token` ne l'ouvrent pas. Ils servent uniquement aux connecteurs et à `/health/details`.

- Les écritures nécessitent aussi `X-Personagent-Dashboard: 1` et `Content-Type: application/json`. Si la requête envoie un `Origin`, il doit être celui du service.
- Les requêtes de navigateur intersites sont refusées.
- Les réponses remplacent chaque identifiant par `***`. Les URL des vérifications de démarrage masquent aussi le nom d'utilisateur, le mot de passe et la requête.
- Les scripts sur le même ordinateur peuvent appeler l'API de la même façon que la page locale.

Le service ne sert aucune page. `GET /` répond par une courte note qui renvoie vers la page locale et vers `personagent learned`, et c'est aussi ce qu'ouvre désormais un ancien lien `?token=`. La page locale n'écoute que sur 127.0.0.1. Sur un serveur sans page locale, `personagent learned` affiche ce que le personnage a appris, ce qu'il observe et pourquoi, et vous permet d'adopter un élément, de l'écarter, de l'annuler, ou de rétablir ce que le personnage ou le délai a écarté et ce que le personnage ou une règle a retiré du service. `personagent memory` liste ce dont il se souvient, et oublie ou restaure un élément.

## Sur un serveur, un NAS ou dans Docker

personagent fonctionne bien sur une machine sans écran. Trois éléments le permettent : la page répond aux autres appareils derrière un mot de passe, `personagent service install` la maintient en fonctionnement après un redémarrage, et une image exécute l'ensemble dans Docker.

### Un serveur en partant de zéro

1. Installez personagent sur le serveur ([Installation et dossier personagent](guide.fr.md#installation-et-dossier-personagent) ; les programmes d'installation en une ligne fonctionnent via SSH).
2. Définissez un mot de passe de la page. Il est saisi deux fois sans être affiché, et seule son empreinte est enregistrée dans `.env` :

   ```
   personagent page password
   ```

   Sur un serveur sans personne au clavier, `personagent page password --random` en génère un et l'affiche une seule fois.
3. Rendez la page accessible aux autres appareils. Ajoutez à `<home>/.env` :

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Démarrez-le : `personagent up`. Il affiche le lien pour cet ordinateur et l'adresse pour les autres appareils, sur le port 8090 sauf si `PAGE_PORT` en indique un autre. Ouvrez cette adresse sur un téléphone ou un autre ordinateur, connectez-vous, collez la clé de modèle et connectez les plateformes. Le code QR d'une plateforme s'affiche dans la page. Le personnage démarre dès que la clé est enregistrée.
5. Maintenez-le en fonctionnement : `personagent service install`.

### La page depuis un autre appareil

| Réglage | Signification |
|---|---|
| `PAGE_HOST` | Où la page écoute. Vide ou `127.0.0.1` : cet ordinateur uniquement, via le lien muni de son jeton, comme auparavant. `0.0.0.0` ou `::` : les autres appareils aussi. Une adresse précise de cet ordinateur fonctionne également ; la page écoute alors aussi sur `127.0.0.1`, pour le lien. |
| `PAGE_PORT` | Le port de la page. Vide : un port libre sur l'interface de bouclage, 8090 au-delà. |
| `PAGE_PASSWORD` | Ce avec quoi les autres appareils se connectent : 12 caractères ou plus, dont 5 différents. `personagent page password` enregistre son empreinte ; une valeur en clair provenant de l'environnement (Docker) fonctionne aussi. |
| `PAGE_ALLOWED_HOSTS` | Les noms d'hôte auxquels la page répond, comme `nas.local` ou un nom Tailscale. Les adresses saisies sous forme numérique et le nom propre de cet ordinateur fonctionnent toujours. |

Comme pour tout réglage, l'environnement l'emporte sur `.env`. Dès que `PAGE_HOST`, `PAGE_PORT` ou `PAGE_PASSWORD` est défini, `personagent up` sert aussi la page ; `personagent up --page` le fait sans eux. `personagent start --no-browser` garde son sens : il affiche le lien sans rien ouvrir, et tant que `up` sert la page, il affiche le lien de cette page.

**Refus.** Au-delà de l'interface de bouclage, la page ne démarre pas sans mot de passe, ni avec un mot de passe faible ; elle indique quel réglage est en cause et comment le corriger, et `personagent doctor` ainsi que la vue **Application** de la page affichent la même chose. `doctor` comporte une ligne pour la page : où elle écoute et si un mot de passe la protège.

**Connexion.** Un appareil autre que cet ordinateur reçoit une page de connexion. Le bon mot de passe lui donne un cookie de session (HttpOnly, SameSite=Strict, Secure derrière HTTPS) valable 7 jours, jusqu'à **Se déconnecter** en bas de la barre latérale, jusqu'au changement du mot de passe ou jusqu'au redémarrage de personagent. Chaque mauvais mot de passe impose une attente d'une seconde ; cinq depuis une même adresse en 15 minutes bloquent cette adresse pendant 15 minutes. Le mot de passe est comparé en temps constant et n'est jamais journalisé ni affiché. L'API de la page n'accepte une session qu'avec l'en-tête propre à la page et refuse les requêtes provenant d'un autre site (`Origin`, `Sec-Fetch-Site`) et celles adressées à un nom d'hôte non autorisé : une page web ne peut donc ni utiliser la session ni atteindre la page sous un nom qui lui serait propre.

**Sur cet ordinateur, rien ne change.** Un navigateur de cet ordinateur qui ouvre le lien muni du jeton est admis sans mot de passe. Une requête passant par un proxy compte comme provenant d'un autre appareil, même depuis cet ordinateur.

**Ce qu'un autre appareil ne peut pas faire.** Ouvrir un dossier, l'icône du Bureau, le démarrage à l'ouverture de session, les boutons de la fenêtre de l'application, Quitter et la mise à jour depuis la page agissent sur l'ordinateur où s'exécute personagent : la page les masque donc sur un autre appareil et l'API les refuse. Les sauvegardes, restaurations et réinitialisations fonctionnent, et leurs fichiers restent sur cet ordinateur.

### Accéder à la page en toute sécurité

La page utilise le HTTP simple. Sur un réseau que vous ne contrôlez pas, le mot de passe et la session peuvent être lus en transit ; utilisez donc l'une de ces solutions :

- **Un tunnel SSH.** Laissez `PAGE_HOST` vide, définissez `PAGE_PORT=8090` et lancez `personagent up`. Depuis votre propre ordinateur :

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  puis ouvrez le lien qu'a affiché `personagent up` (avec `#token=`), ou lancez `personagent start --no-browser` sur le serveur pour l'afficher à nouveau. Aucun mot de passe n'est nécessaire : pour la page, le tunnel est cet ordinateur.
- **Tailscale ou ZeroTier.** Tous deux chiffrent le trafic entre vos appareils. Définissez `PAGE_HOST=0.0.0.0` (ou l'adresse Tailscale du serveur) et le mot de passe de la page, et ajoutez le nom Tailscale du serveur à `PAGE_ALLOWED_HOSTS` si vous l'utilisez.
- **Un proxy inverse en HTTPS** (Caddy, nginx, celui d'un NAS). Gardez `PAGE_HOST=127.0.0.1`, définissez le mot de passe de la page et indiquez le nom public dans `PAGE_ALLOWED_HOSTS`. Une requête passant par le proxy reçoit alors la page de connexion, tandis que le lien sur le serveur lui-même fonctionne toujours. Avec Caddy :

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  Avec nginx, transmettez l'hôte et le schéma :

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Toutes les requêtes proviennent alors de l'adresse du proxy : cinq mauvais mots de passe, de qui que ce soit, suspendent la connexion pour tout le monde pendant 15 minutes.

personagent ne termine pas lui-même le TLS et n'ouvre pas de tunnels.

### Le maintenir en fonctionnement : `personagent service`

```
personagent service install     # write the service and start it
personagent service status
personagent service restart     # after an update
personagent service remove
```

Ajoutez `--dry-run` pour afficher le fichier et les commandes sans les exécuter. Le service exécute `personagent up` pour ce dossier personagent avec le Python propre à cette installation, le redémarre après une défaillance et écrit sa sortie dans `<home>/runtime/desktop/service.log`, lisible par votre seul utilisateur. Il n'est pas installé tant que `up` ne pourrait pas rester actif : avant la fin de la configuration (sauf si la page est configurée pour un autre appareil), avec une page sans mot de passe, ou sous uvx, dont la copie est temporaire.

Sous Linux et macOS, le service conserve le `PATH` du terminal dans lequel vous avez lancé `install`, afin que les outils lancés avec `uvx` ou `npx` soient trouvés. Si vous installez plus tard un tel programme dans un nouveau dossier, relancez `personagent service install`.

- **Linux :** une unité utilisateur systemd, `~/.config/systemd/user/personagent.service` (un autre dossier personagent reçoit un suffixe), activée avec `systemctl --user enable --now`. Les services d'un utilisateur s'arrêtent quand il se déconnecte et ne démarrent qu'à sa connexion, sauf si le mode « linger » est activé : `install` lance `loginctl enable-linger` et, si ce n'est pas autorisé, affiche la commande `sudo` à exécuter. Avec ce mode, le service démarre au démarrage du système. Le code de sortie 2 (configuration non terminée, page sans mot de passe, autre personagent sur ce dossier) n'entraîne pas de redémarrage. Il n'existe pas de variante à l'échelle du système : l'unité utilisateur s'exécute sous votre compte, ce qui est le choix le plus sûr.
- **macOS :** un LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`, chargé avec `launchctl bootstrap gui/<uid>`. Il s'exécute tant que votre session est ouverte : sur un Mac qui sert d'autres personnes, activez l'ouverture de session automatique.
- **Windows :** le démarrage à l'ouverture de session propre à l'application (le même interrupteur que dans la vue **Application**) : personagent s'ouvre derrière son icône de la zone de notification lorsque vous ouvrez votre session. Il n'est pas redémarré après une défaillance ; `restart` n'est pas disponible.

### Docker

```
docker compose up -d
docker compose logs personagent      # the page password the first start made
```

`compose.yaml` dans le dépôt exécute `ghcr.io/wangkant/personagent` avec la page sur le port 8090 et le dossier personagent dans le volume `personagent-data` (monté sur `/data`). Sans Compose :

```
docker run -d --name personagent --init --restart unless-stopped \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Premier lancement : ouvrez `http://<server>:8090/`, connectez-vous avec le mot de passe figurant dans le journal, collez une clé de modèle et connectez les plateformes ; les codes QR s'affichent dans la page. L'image exécute `personagent up` sous un utilisateur non privilégié, avec `PAGE_HOST=0.0.0.0` et `PAGE_PORT=8090`. Indiquez `PAGE_PASSWORD` dans l'environnement pour choisir votre propre mot de passe ; sinon, le premier démarrage en génère un, n'enregistre que son empreinte dans `/data/.env` et l'affiche une seule fois. Tout autre réglage peut aussi être indiqué dans l'environnement. `docker exec -it personagent personagent page password` change le mot de passe, et `docker exec personagent personagent doctor` vérifie la configuration. Publiez le port sous la forme `127.0.0.1:8090:8090` pour réserver la page à un tunnel SSH ou à un proxy sur le même hôte. Un montage de dossier (bind mount) doit être accessible en écriture à l'utilisateur 1000.

Sous Windows et macOS, Docker Desktop fait entrer dans le conteneur toutes les connexions à un port publié depuis une seule adresse de passerelle, si bien que la page voit tous les appareils comme un seul : cinq mots de passe erronés depuis n'importe quel appareil suspendent la connexion de tous les appareils pendant 15 minutes. Sous Linux, chaque appareil conserve sa propre adresse. Avec Docker Desktop, tenez le port à l'écart des réseaux auxquels vous ne faites pas confiance : publiez-le sous la forme `127.0.0.1:8090:8090` et utilisez un tunnel SSH, ou accédez-y via Tailscale.

Ce dont un conteneur ne dispose pas :

- **La fenêtre de l'application, l'icône de la zone de notification et l'icône du Bureau.** Il n'y a pas d'écran ; la page fait tout cela.
- **La mise à jour depuis la page.** L'image se met à jour en en récupérant une nouvelle : `docker compose pull && docker compose up -d`. L'avis de mise à jour l'indique.
- **L'AstrBot géré** fonctionne : il nécessite glibc (l'image est basée sur Debian), un dossier personagent accessible en écriture (`/data`) et un accès sortant à PyPI et GitHub, ou à leurs miroirs (`PERSONAGENT_MIRROR`). Il est téléchargé dans le volume, soit plusieurs centaines de mégaoctets.
- **Votre fuseau horaire.** L'horloge d'un conteneur est en UTC. Définissez `PERSONA_TZ_OFFSET_HOURS` (le nombre d'heures d'avance sur UTC, par exemple `8` ou `-5`) dans `compose.yaml` ou avec `-e` ; sinon, le personnage donne l'heure et observe ses heures de silence nocturnes selon l'UTC.

Le contrôle de santé de l'image interroge `/health` de la page. Des images sont publiées pour amd64 et arm64 à chaque version, étiquetées avec le numéro de version et `latest`.

## Ce que l'hôte doit fournir

1. **Un dossier personagent accessible en écriture.** Le démarrage prend un verrou sur `<home>/.personagent.instance.lock`, hors de `runtime/`. Avec un dossier personagent en lecture seule, le démarrage échoue.
2. **Un processus par dossier personagent.** Un second `personagent run` sur le même dossier s'arrête en l'indiquant par une phrase.
3. **Un port libre.** Un port occupé ou interdit entraîne également un arrêt accompagné d'une phrase explicative. Choisissez-en un autre avec `--port` ou `SERVER_PORT`.

`AGENT_RUNTIME_DIR` doit se résoudre sous le dossier personagent, sinon le démarrage échoue. Un `PERSONA_FILE` ou `PERSONA_CARD_FILE` relatif se résout aussi sous ce dossier, donc une fiche du personnage conservée ailleurs nécessite un chemin absolu.

Un fichier `memory.json`, `core_memory.json` ou `episodes.json` endommagé arrête le démarrage avec le code de sortie 2 et une phrase qui nomme le fichier et sa copie `.bak` à mettre à sa place. Le fichier endommagé n'est pas modifié.

## Connecter des plateformes

Ajoutez des plateformes sous **Connecter des plateformes** sur la page locale. personagent vérifie les identifiants auprès de la plateforme avant d'enregistrer quoi que ce soit. Si la plateforme les refuse, la page affiche le refus et ne conserve rien.

Sur un serveur sans écran, connectez depuis un terminal les plateformes que personagent connecte lui-même avec `personagent connect <plateforme>`, par exemple `personagent connect telegram`. La commande effectue les mêmes étapes et les mêmes vérifications que la page et enregistre les valeurs sous la même forme. QQ et WeChat affichent leur QR code dans le terminal, et Twitch affiche un lien et un code. Avec `--no-input` et toutes les valeurs passées en options, elle ne pose aucune question et sort avec le code 2 lorsqu'une valeur obligatoire manque. `personagent up` démarre ensuite personagent avec ses plateformes connectées. Le guide d'utilisation décrit [la commande et ses options](guide.fr.md#connecter-une-plateforme-dans-le-terminal).

**Connectées par personagent lui-même.** QQ, WeChat personnel, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK et Stoat fonctionnent dans un seul processus « direct », sans AstrBot ni NapCat. Une plateforme qui ne peut pas être chargée est ignorée, et les autres démarrent malgré tout. Le tableau ci-dessous couvre les quatre premières ; le guide d'utilisation indique [ce dont les six autres ont besoin et leurs limites](guide.fr.md#plateformes-connectées-par-personagent-lui-même).

| Plateforme | Ce que vous faites | Limites |
|---|---|---|
| QQ (bot officiel) | Scannez un code QR avec QQ mobile, qui crée un bot ou en choisit un que vous avez créé. Coller l'AppID et l'AppSecret est la solution de repli. | Tant que le bot n'est pas certifié, QQ ne le laisse rejoindre que les groupes dont vous êtes propriétaire. Dans un groupe, il ne reçoit que les messages qui le mentionnent avec @, sauf si le propriétaire du groupe active la réception de tous les messages sur le profil du bot dans ce groupe ; d'ici là, il ne peut pas intervenir de lui-même. |
| WeChat personnel | Scannez avec WeChat (l'API de bots iLink de Tencent). | Discussions individuelles uniquement. WeChat ne donne pas de messages de groupe à ces bots. |
| Telegram | Collez le jeton de @BotFather. | |
| Discord | Collez le jeton du bot, avec Message Content Intent activé. | |

**Via l'AstrBot géré.** Toutes les autres plateformes passent par un AstrBot que personagent télécharge, avec son propre runtime Python 3.12, et exécute sans interface. Il n'a pas de tableau de bord et ne nécessite pas de seconde connexion. KOOK, Feishu/Lark (connexion longue), DingTalk (mode Stream), Slack (Socket Mode, et le lien du guide préremplit l'application), bot IA WeCom (connexion longue), Mattermost et Misskey demandent une ou deux valeurs. Le groupe Avancé nécessite une adresse publique ou un autre logiciel : application WeCom, compte officiel WeChat, webhook QQ, OneBot v11 (NapCat) et Satori. LINE n'est pas proposé.

Sur les deux voies, une plateforme connectée depuis la page ou avec `personagent connect <platform>` demande l'approbation des nouvelles discussions : le personnage répond à l'administrateur ainsi qu'aux personnes et aux groupes que l'administrateur a approuvés, et toute autre personne reçoit un message fixe avec un code court et attend dans **Connecter des plateformes** ou dans `personagent access` (voir [Garder le contrôle](#garder-le-contrôle)). Un dossier personagent configuré avant cette version, ou une plateforme passée à **Répondre aux nouvelles discussions sans approbation**, répond à chaque groupe et message privé que la plateforme transmet au bot. Pour le limiter, utilisez **Répondre uniquement dans ces groupes** sur la page. La page l'enregistre sous `ACCESS_GROUPS`, et `ACCESS_DM_USERS` joue le même rôle pour les messages privés ; dès que l'un des deux contient une entrée pour une plateforme, cette plateforme est limitée à ses entrées (voir [les listes d'autorisation de personagent](#via-un-astrbot-que-vous-exécutez-déjà)). Les identifiants arrivent sous la forme `<platform>:<id>`, par exemple `qq_official:<openid>`, `weixin_oc:<id>`, `telegram:<id>` et `discord:<id>`. Le bot QQ officiel voit des openids, pas des numéros QQ. Connecter une plateforme directement supprime la connexion AstrBot de cette même plateforme.

## Garder le contrôle

Tout ce qui suit se fait sur la page locale. Les réglages se trouvent sous **Personnage et réglages** → **Réglages avancés** et s'appliquent lorsque vous cliquez sur **Enregistrer les réglages avancés**. Le nom de chaque réglage dans `.env` figure entre parenthèses ; une modification faite directement dans `.env` prend effet au redémarrage de personagent.

- **Approuver les nouvelles discussions.** Sur une plateforme listée dans `ACCESS_APPROVAL_PLATFORMS` (toute plateforme connectée à partir de cette version), une discussion qui ne figure dans aucune des deux listes ci-dessous ne reçoit aucune réponse du modèle. Un message privé reçoit une ligne fixe avec un code de six caractères, au plus une fois par jour ; un groupe non approuvé entend au plus une ligne par jour, et seulement lorsque quelqu'un s'adresse au personnage. La demande attend dans **Connecter des plateformes** avec **Approuver**, **Refuser** et, pour un message privé, **C'est moi**, qui fait du compte un administrateur une fois que vous avez saisi le code reçu dans votre propre discussion. Sur un serveur, `personagent access` liste les demandes et `personagent access approve CODE` (ou `decline`, `admin`) en tranche une. Les discussions approuvées et refusées sont conservées dans `approvals.json`, dans le dossier d'exécution, que le service en cours lit aussitôt ; elles s'ajoutent à `ADMIN_IDS`, `ACCESS_DM_USERS` et `ACCESS_GROUPS`, que ceux-ci proviennent de `.env` ou de l'environnement, et ne les modifient jamais. Une discussion refusée reste sans réponse quelle que soit la règle. Les demandes expirent au bout de trois jours ; au plus vingt messages privés et dix groupes attendent par plateforme. Une plateforme ne demande l'approbation que lorsqu'elle est connectée pour la première fois, sans décision enregistrée et encore sans discussion. `personagent access policy <platform> open` (ou **Répondre aux nouvelles discussions sans approbation** sur la page) désactive l'approbation pour une plateforme.
- **Vous désigner comme administrateur.** Envoyez un message privé au personnage, puis, sous **Réponses, administrateur et accès**, cliquez sur **Choisir parmi les discussions récentes** et sur **C'est moi** (`ADMIN_IDS`) à côté de votre compte. C'est la méthode à suivre avec le bot QQ officiel, qui voit un openid et non votre numéro QQ.
- **Ne répondre que dans certains groupes.** Dans la même liste, cochez **Répondre dans ce groupe** pour chaque groupe à conserver, ou saisissez les identifiants sous **Répondre uniquement dans ces groupes** (`ACCESS_GROUPS`). Dès qu'un groupe d'une plateforme est listé, le personnage ne répond plus dans les autres groupes de cette plateforme. Un groupe où se trouve le bot QQ officiel connecté par code QR a un identifiant de la forme `qq_official:<id>`, que QQ n'affiche pas : mentionnez le bot une fois dans ce groupe, puis choisissez le groupe avec **Choisir parmi les discussions récentes**.
- **Suspendre toutes les réponses.** Désactivez **Répondre aux messages** (`AGENT_ENABLED`), le premier réglage de **Réponses, administrateur et accès** ; l'enregistrement demande une confirmation. Le personnage reste connecté et ne répond à rien tant que vous ne le réactivez pas.
- **Suspendre certains groupes seulement.** Dans la même liste, cochez **Rester silencieux ici** à côté d'un groupe, ou saisissez son identifiant dans **Rester silencieux dans ces groupes** (`ACCESS_PAUSED_GROUPS`). Le personnage n'y répond à rien, même lorsqu'on s'adresse à lui, et le bot propre à la plateforme reste également silencieux ; ailleurs, il continue de répondre. Les messages d'un groupe en pause ne sont ni conservés ni utilisés pour l'apprentissage. Retirez le groupe de la liste pour reprendre.
- **Ne répondre que si on s'adresse à lui.** Activez **Dans les groupes, ne répondre que si on s'adresse à lui** (`CHAT_ONLY_WHEN_CALLED`) dans **Prise de parole et style des réponses**. Dans les groupes, le personnage ne répond alors que lorsqu'on prononce son nom, qu'on le mentionne ou qu'on répond à l'un de ses messages, et n'intervient ni ne commence jamais une conversation de lui-même. Les discussions privées ne sont pas concernées.
- **N'être instruit que par vous.** Activez **N'apprendre que des corrections de l'administrateur** (`REACT_LEARN_ADMIN_ONLY`) dans **Apprentissage**. Les réactions des personnes absentes de **Vos comptes** sont toujours enregistrées, mais rien de ce qu'elles suggèrent n'est adopté. Renseignez d'abord vos comptes ; sans compte, seules les corrections faites dans **Discussion** sur cette page instruisent le personnage.
- **Annuler un apprentissage.** Dans **Activité**, choisissez la discussion et cliquez sur **Annuler** à côté de l'élément, ou exécutez `personagent learned rollback <id>`.
- **Le retirer d'un groupe.** Retirez le bot depuis la plateforme elle-même. Le déconnecter sous **Connecter des plateformes** met seulement fin à la connexion de personagent ; le bot reste membre de ses groupes.
- **S'il est retiré ou restreint.** Un groupe qui a retiré le bot ne lui envoie simplement plus rien, et il n'y a rien à reconnecter. Si la plateforme bannit le bot ou le met hors ligne, la connexion d'une plateforme que personagent connecte lui-même s'arrête et **Connecter des plateformes** en indique la raison.

## Via un AstrBot que vous exécutez déjà

AstrBot, NapCat (OneBot), Koishi (via le [connecteur Satori](../integrations/satori/README.fr.md)) et Matrix (via le [connecteur Matrix](../integrations/matrix/README.fr.md) et les ponts mautrix) sont des ponts tiers avec lesquels personagent fonctionne. Aucun n'est nécessaire pour les plateformes que personagent connecte lui-même.

AstrBot transmet les messages à personagent via un plugin dans `integrations/astrbot/astrbot_plugin_personagent/`. Le plugin envoie chaque message à `POST /v1/events` et relaie les réponses reçues. Il récupère aussi la boîte d'envoi de personagent (`outbox_enabled`, activé par défaut), afin que le personnage puisse prendre la parole en premier là où la plateforme le permet à un bot. Le README du plugin contient le tableau. L'AstrBot géré reçoit le plugin automatiquement. Pour votre propre AstrBot, démarrez-le une fois pour qu'il crée son dossier de données (celui qui contient `cmd_config.json`, `plugins/` et `config/`), puis exécutez :

```
personagent connect astrbot                       # asks, and finds AstrBot's folder itself
personagent connect astrbot <AstrBot data dir>    # asks nothing
```

La commande copie le plugin dans `<data dir>/plugins/` et écrit un même `CONNECTOR_TOKEN` dans `.env` et dans la configuration du plugin. Elle définit `personagent_url` sur `http://127.0.0.1:<SERVER_PORT>` sauf si le plugin a déjà une URL qu'il accepte (une URL de bouclage, tunnels compris, ou HTTPS).

Pour un AstrBot sur une autre machine, téléchargez `astrbot_plugin_personagent.zip` depuis la [dernière version](https://github.com/wangkant/personagent/releases/latest) et envoyez-le sous **Install from File** sur la page des plugins d'AstrBot. Réglez son `connector_token` sur le `CONNECTOR_TOKEN` du `.env` de personagent, et `personagent_url` sur une adresse HTTPS de personagent (voir [Exposer les endpoints](#exposer-les-endpoints)).

Après une mise à niveau de personagent, relancez `connect astrbot` ou envoyez le nouveau zip. AstrBot 4.29 et versions ultérieures remplacent la copie installée. Sur les versions antérieures, désinstallez-le d'abord et laissez **Also delete plugin configuration file** décoché.

Options de `connect astrbot` :

- `--qq` retire `aiocqhttp` de `excluded_platforms`, et `--no-qq` le remet. Sans l'un ni l'autre, le routage QQ reste tel quel. `CONNECTOR_QQ_PLATFORMS` suit ce que le plugin finit par faire.
- `--platform qq_official|telegram|discord|slack|kook|lark --token <token>` active aussi cet adaptateur dans la configuration d'AstrBot. Slack prend aussi `--app-token`, et Lark et QQ prennent `--app-id` et `--app-secret`. Une entrée d'adaptateur existante garde ses autres réglages (proxy, URL de base, interrogation) et ne reçoit que les nouveaux identifiants.
- `--url https://...` définit une adresse HTTPS où le plugin envoie.
- `--install` télécharge plutôt un AstrBot géré, et `--start` le démarre.

La première exécution laisse les listes d'autorisation vides. Une nouvelle exécution les conserve, ainsi que les autres plateformes exclues.

Le plugin refuse par défaut. Remplissez `groups`, et `dm_users` pour les messages privés, dans la WebUI d'AstrBot, ou répondez aux questions de `connect`. Les messages privés sont transmis dès que `dm_users` n'est pas vide. Le [README du plugin](../integrations/astrbot/astrbot_plugin_personagent/README.fr.md) liste toutes les clés. L'AstrBot géré ouvre chaque plateforme que vous connectez avec `<platform>:*`. Une fois le plugin installé, redémarrez AstrBot ou rechargez les plugins dans sa WebUI. Du côté de personagent :

- `CONNECTOR_TOKEN` authentifie chaque requête. La requête porte l'en-tête `X-Personagent-Token` et un HMAC-SHA256, avec le jeton comme clé, sur `timestamp.nonce.body`, et une protection contre le rejeu rejette les nonces réutilisés. Une requête capturée ne peut être ni rejouée ni modifiée. Le jeton sert aussi de clé de signature ; ne le consignez donc jamais dans les journaux et remplacez-le en cas de fuite. Il est facultatif sur un seul hôte et obligatoire entre hôtes.
- `ADMIN_IDS` liste les comptes de l'administrateur sous la forme `<platform>:<id>` (`telegram:12345`, `discord:4242`). Un identifiant seul ou `qq:<id>` est un numéro QQ. `ADMIN_NAME` définit le nom de l'administrateur. Tous les comptes listés appartiennent à une seule personne, envers qui le personnage adopte un ton plus proche en groupe et en message privé, qui peut gérer ce que le bot retient d'un groupe et peut lui enseigner seule. Via AstrBot, la plateforme est le nom d'adaptateur qu'affiche AstrBot, et `/sid` dans une discussion affiche un identifiant.
- `ACCESS_GROUPS` et `ACCESS_DM_USERS` permettent à personagent de restreindre lui-même une plateforme, sous la même forme `<platform>:<id>`. Chaque plateforme est restreinte séparément. Une plateforme sans entrée est laissée au connecteur, et une seule entrée limite cette plateforme à ses entrées. Un tour que personagent refuse repart sans être pris en charge, donc le modèle d'AstrBot peut y répondre.
- `ACCESS_APPROVAL_PLATFORMS` nomme les plateformes (ici avec les noms d'adaptateur d'AstrBot) où les deux listes s'appliquent même lorsqu'elles n'ont aucune entrée pour la plateforme. Une discussion qui ne figure dans aucune est retenue pour l'approbation de l'administrateur et prise en charge, si bien que le modèle d'AstrBot reste lui aussi silencieux ; `groups` et `dm_users` du plugin décident toujours en premier de ce qui atteint personagent.

Pour AstrBot dans Docker ou sur un autre hôte, voir [le guide d'utilisation](guide.fr.md#ponts-que-vous-exécutez-vous-même).

### QQ via NapCat (OneBot)

Cette voie utilise un compte QQ personnel au lieu d'un bot officiel. Vous avez besoin d'un second compte QQ dans les groupes visés, pas le vôtre (voir [DISCLAIMER.md](DISCLAIMER.fr.md)). Il se connecte, en général par code QR et dans une session qui survit aux redémarrages, à une implémentation de OneBot v11 reliée à l'adaptateur `aiocqhttp` d'AstrBot. [NapCat](https://github.com/NapNeko/NapCatQQ) est testé et s'attache au client de bureau QQ NT. LLOneBot et Lagrange sont d'autres implémentations de OneBot v11. Ajoutez vous-même ce compte à chaque groupe : tant qu'il n'en est pas membre, aucun message du groupe n'atteint le personnage.

Sur l'AstrBot géré, ajoutez **Avancé > OneBot v11 (NapCat)** sur la page locale et pointez NapCat vers `ws://127.0.0.1:6199/ws`. Le [guide en chinois](deploy.zh-CN.md) le détaille étape par étape. Avec votre propre AstrBot, retirez `aiocqhttp` de `excluded_platforms` du plugin, définissez `CONNECTOR_QQ_PLATFORMS=aiocqhttp` (`--qq` fait les deux), et définissez `QQ_BOT_ID` (`personagent connect astrbot` le demande).

**`CONNECTOR_QQ_PLATFORMS` est obligatoire ici.** Sans lui, les identifiants QQ arrivent avec un espace de noms (`aiocqhttp:123456`) et chaque conversation semble nouvelle. La mémoire, l'historique et les exemples appris sont indexés par l'identifiant nu, et les registres dérivent les identifiants de ligne de l'identifiant de conversation, donc la séparation ne peut pas être réparée ensuite.

Les identifiants nus portent l'autorité QQ, donc les entrées QQ de `ADMIN_IDS`, `ACCESS_GROUPS` et `ACCESS_DM_USERS` s'appliquent en plus des listes d'autorisation du plugin. Un message privé QQ doit être dans `dm_users` *et* venir de l'administrateur ou d'une entrée de `ACCESS_DM_USERS`. Quand `ACCESS_GROUPS` contient des groupes QQ, un groupe QQ doit être dans les deux. Ne mettez une plateforme dans `CONNECTOR_QQ_PLATFORMS` que si vous confiez cette autorité à son connecteur.

**Le serveur HTTP de NapCat** (`QQ_ONEBOT_URL`, vide par défaut) est facultatif sur cette voie. personagent envoie aussi des messages de sa propre initiative :

- les messages proactifs (`PROACTIVE_ENABLED`, désactivé par défaut) ;
- la question posée deux minutes après un rejet (`REACT_ELICIT_ENABLED`) ;
- l'excuse envoyée dans un groupe quand l'appel au modèle échoue.

Ils repartent par la boîte d'envoi du plugin tant que le plugin la récupère. Sinon, ils vont à `QQ_ONEBOT_URL` si l'URL est définie. Seul le balayage des @mentions manquées hors ligne nécessite le serveur, avec `QQ_BOT_ID`. Le balayage s'exécute au démarrage puis toutes les 30 minutes. Il couvre les groupes QQ de `ACCESS_GROUPS` plus tout groupe actif depuis le dernier redémarrage, et rejoue les @mentions de moins d'une heure. Avec l'URL vide, `personagent doctor` affiche le pont OneBot comme "not configured".

**Perdu sur toutes les voies de connecteur** (direct, AstrBot ou autre connecteur), sans réglage pour le récupérer :

- l'OCR de secours pour les images qu'aucun modèle de vision n'a décrites ;
- la recherche de citations via NapCat. Les citations se résolvent à partir de l'index propre à personagent des messages récents, et du texte cité qu'un connecteur envoie avec la citation.

Les nouveaux autocollants sont collectés sur toutes les voies, comme sur QQ : à partir des images publiées dans les groupes qui arrivent intégrées au message ou marquées comme autocollants. Une photo qu'un connecteur n'envoie que sous forme de lien n'est pas collectée.

## Plusieurs plateformes

Plusieurs connecteurs peuvent fonctionner côte à côte avec un seul personagent, car chacun nomme sa plateforme (`telegram:-1001234`, `matrix:!room:example.org`). Le processus direct, AstrBot, Satori et Matrix peuvent tous s'exécuter simultanément. Ne faites pas entrer une même discussion par deux connecteurs, sinon chaque message arrive deux fois. Les identifiants avec espace de noms n'entrent jamais en collision avec un numéro QQ nu.

Les messages que personne n'a demandés atteignent une plateforme via un connecteur qui récupère la boîte d'envoi de personagent. Ce sont les prises de parole proactives, la question après un rejet et l'excuse quand l'appel au modèle échoue dans un groupe. L'excuse d'un message privé repart dans la réponse à la requête qui a apporté le message.

Le processus direct et les trois connecteurs de ce dépôt récupèrent tous la boîte d'envoi, sur les plateformes où un bot peut écrire en premier. QQ limite le débit des messages spontanés d'un bot officiel, et une personne peut les désactiver. Votre propre connecteur envoie `connector_id`, `reply_handle` et `"capabilities": ["outbox"]` avec ses événements et fait une interrogation longue de `/v1/outbox` (voir [le protocole des connecteurs](connectors.fr.md)). Sans un tel connecteur, personagent ne parle qu'à l'intérieur de la requête qui a apporté un message. Les boucles proactives ignorent ces conversations, et la question et l'excuse ne sont pas envoyées.

La page locale récupère elle aussi la boîte d'envoi, uniquement pour sa propre discussion. Un événement provenant d'un programme qui ne récupère pas la boîte d'envoi, comme un assistant de programmation qui s'exprime dans une discussion, ne retire pas cette discussion à un connecteur qui la récupère (voir [le protocole des connecteurs](connectors.fr.md#boîte-denvoi--post-v1outbox)).

`PROACTIVE_PLATFORMS` limite où la boucle proactive peut parler en premier. `PROACTIVE_PLATFORMS=qq_official` la garde sur le bot QQ officiel, et `qq` sur QQ via NapCat. `CONNECTOR_OUTBOX_ENABLED=false` désactive complètement la boîte d'envoi.

Pour parler en premier en message privé sans la boîte d'envoi, votre propre planificateur (une tâche de plugin AstrBot, une entrée cron) peut envoyer un événement de message privé marqué `"proactive": true`. Voir [Parler en premier sans la boîte d'envoi](connectors.fr.md#parler-en-premier-sans-la-boîte-denvoi).

## Exposer les endpoints

Gardez `SERVER_HOST=127.0.0.1` quand le connecteur et personagent partagent une machine. Un conteneur compte comme la même machine seulement avec l'espace de noms réseau de l'hôte ou le réseau hôte. L'agent démarré par la page locale ou par `personagent up` écoute toujours sur `127.0.0.1` ; la page elle-même suit `PAGE_HOST` ([La page depuis un autre appareil](#la-page-depuis-un-autre-appareil)). Sinon :

1. Définissez `SERVER_HOST=0.0.0.0` (ou `--host 0.0.0.0`) et `CONNECTOR_TOKEN`. Le démarrage refuse une écoute réseau sans le jeton. Il n'exige pas `QQ_ONEBOT_SECRET`, mais sans lui le `/v1/onebot` obsolète est désactivé sur une écoute réseau. Chaque requête vers lui reçoit 403 `onebot_disabled`, et le journal indique pourquoi une fois.
2. Placez devant un proxy inverse HTTPS ou un tunnel privé. Tous les connecteurs de ce dépôt n'envoient que vers le bouclage, ou vers HTTPS avec un jeton défini. Le plugin AstrBot journalise tout le reste comme `refusing unsafe personagent_url`, et les connecteurs Satori et Matrix refusent de démarrer.
3. Gardez le corps intact à l'octet près, car la signature le couvre, et gardez les horloges à moins de cinq minutes d'écart.

Avec un identifiant vide, son endpoint ne sert que les programmes locaux qui appellent directement `http://127.0.0.1` ou `http://localhost`. Une requête reçoit 403 `non_local_request` si elle contient l'un des éléments suivants :

- un en-tête `Origin` ;
- un `Sec-Fetch-Site` autre que `none` ;
- un `Host` autre que `localhost`, `127.0.0.1` ou `::1` ;
- un en-tête de proxy : `X-Forwarded-For`, `Forwarded`, `X-Real-IP`, `CF-Connecting-IP`, `Via`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `X-Forwarded-Port`, `True-Client-IP`, `X-Client-IP` ou `X-Original-Forwarded-For`.

Un proxy sur le même hôte qui n'en ajoute aucun paraît encore local. Définissez `CONNECTOR_TOKEN` (et `QQ_ONEBOT_SECRET` si vous utilisez `/v1/onebot`) avant d'ajouter un proxy ou un tunnel, même sur un seul hôte.

## Endpoints de santé

- `GET /health` est gratuit et ouvert, et n'appelle rien.
- `GET /health/details` sonde les services en amont (en cache 60 s). Avec `CONNECTOR_TOKEN` vide, il ne répond qu'aux requêtes locales. Avec un jeton défini, il ne répond **qu'aux** requêtes portant un en-tête `X-Personagent-Token` correspondant, même depuis le bouclage. Il renvoie 503 quand une sonde critique échoue ou ne peut pas s'exécuter. Les sondes critiques sont les modèles de discussion et, quand QQ utilise l'entrée directe OneBot (`QQ_BOT_ID` et `QQ_ONEBOT_URL` définis, `CONNECTOR_QQ_PLATFORMS` non défini), le pont OneBot.
- `personagent doctor [--json]` exécute les mêmes sondes plus la vérification des réglages, et sort avec un code non nul dans le même cas. Quand la dernière vérification des mises à jour date d'un jour, il demande aussi à pypi.org la version la plus récente (`UPDATE_CHECK_ENABLED=false` l'évite).

## Coûts

- **Les sondes consomment du crédit.** `personagent doctor` et `/health/details` envoient une toute petite complétion de discussion pour chaque tâche qu'ils vérifient, et non une par modèle : les réponses en privé, les réponses en groupe, la décision de recherche web et l'évaluation des réactions (tant que `REACT_LEARN_ENABLED` est activé) en envoient une chacune, même quand elles partagent un modèle. Avec les réglages par défaut, cela fait quatre requêtes à `LLM_MODEL` à chaque exécution. Sur un modèle gratuit, elles comptent dans la limite quotidienne, qui est de 50 requêtes sur les modèles gratuits d'OpenRouter, et le décompte de l'utilisation des modèles ci-dessous ne les inclut pas. Les décisions d'apprentissage (tant que `PROMOTE_JUDGE_ENABLED` et `PROMOTE_AUTO_ENABLED` sont activés) et la révision de ses propres réponses (tant que `EVOLVE_AUTO_ENABLED` est activé) en envoient une de plus chacune seulement si aucune sonde précédente pour les réponses, les réactions ou l'apprentissage n'a déjà interrogé le même modèle. L'auto-évaluation (tant que `EVAL_ENABLED` est activé) et la vision, si elle est configurée, en envoient une chacune. Une exécution envoie aussi un embedding si `EMBEDDING_MODEL` est défini, et une recherche Tavily si `TAVILY_API_KEY` est défini. `/health` et les vérifications des réglages et des registres sont gratuits.
- **L'utilisation des modèles est comptée.** Chaque requête adressée à un modèle est décomptée par modèle et par jour d'après l'utilisation déclarée par le fournisseur, avec le coût lorsque le fournisseur l'indique. `personagent doctor` affiche la journée en cours et les 7 derniers jours, et la vue **Application** de la page locale affiche les mêmes chiffres. Le fichier de décompte est écrit en arrière-plan, au plus toutes les 5 secondes et une dernière fois à l'arrêt. Une requête est un appel au modèle, et un message en entraîne généralement plusieurs ; la vue Application répartit aussi les requêtes du jour par usage. Un arrêt forcé, comme lorsque l'on quitte l'application sous Windows, peut faire perdre les décomptes des 5 dernières secondes.
- **Apprentissage et mémoire.** Les décisions d'apprentissage propres au personnage coûtent chacune un appel à `PROMOTE_JUDGE_MODEL`, au plus `PROMOTE_JUDGE_BATCH` toutes les `PROMOTE_JUDGE_INTERVAL_S`. La consolidation de la mémoire coûte un appel à `LLM_JUDGE_MODEL` par passage d'une discussion, au plus 16 par discussion et `MEMORY_CALLS_PER_DAY` (40) pour l'ensemble des discussions chaque jour. `PROMOTE_JUDGE_ENABLED=false` et `MEMORY_CALLS_PER_DAY=0` les désactivent.
- **Les scripts de `tools/`** diffèrent. Certains sont gratuits et d'autres appellent un modèle. Le tableau de [tools.md](tools.fr.md) indique lesquels.
- **`personagent eval`** appelle le modèle pour chaque cas, sauf dans la suite `memory`, qui s'exécute hors ligne avec des réponses scénarisées. Les suites de persona et d'apprentissage nécessitent aussi un second modèle comme juge (`BENCH_JUDGE_MODEL`).
- **Mémoire.** Au-delà de 256 conversations avec espace de noms (hors QQ), la conversation inactive la moins récemment active est retirée de la mémoire vive et perd ses réactions en attente. Ses messages non consolidés sont d'abord consolidés, et ses messages récents restent dans `runtime/recent.json` pendant 72 heures, sauf si `MEMORY_KEEP_RECENT=false`. Les faits, les événements, les notes principales et les registres restent. Une conversation au milieu d'une requête n'est jamais évincée. Les souvenirs à long terme sont chargés du disque au démarrage et ne sont pas concernés par ce plafond.
- **Disque.** Le journal de preuves et le registre de candidats dans `runtime/` sont en ajout seul et jamais tronqués. `personagent doctor` signale chacun au-delà de 50 Mo (`LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES`). Les fichiers de mémoire restent petits : `recent.json` conserve les discussions actives au cours des 72 dernières heures, et `memory_trash.jsonl` conserve les éléments supprimés pendant 30 jours au plus. Avant la première modification de chaque jour, `memory.json`, `core_memory.json` et `episodes.json` sont copiés dans un fichier du même nom se terminant par `.bak`, et le premier démarrage de cette version conserve l'ancien fichier de mémoire sous le nom `memory.json.pre-v2`. Après **Oublier cette discussion** ou un oubli demandé dans la discussion, les copies `.bak` sont réécrites à partir des fichiers actuels et `memory.json.pre-v2` perd ce qui a été oublié, de sorte qu'aucune copie des fichiers de mémoire ne le conserve ; une sauvegarde faite auparavant le conserve toutefois, de même que la discussion propre à la page (`runtime/desktop/browser-chat.json`) jusqu'à **Nouvelle discussion** ou **Oublier les discussions de cette page**, sauf ce qu'un oubli demandé dans cette discussion en a retiré. Sauvegardez `runtime/`, car il contient tout ce que le bot a appris et tout ce dont il se souvient.
- **Journal de la discussion.** Le journal de chaque discussion dans `runtime/log/` conserve ses lignes pendant `MEMORY_LOG_DAYS` (30) jours et 5 000 lignes au plus, et il est élagué une fois par jour. Il n'a pas de copie `.bak`, n'entre jamais dans une sauvegarde, et toute forme d'oubli l'atteint. La vérification des faits dans ce journal se fait dans les appels de consolidation, et une discussion calme reçoit au plus un appel de vérification seule par jour, dans la limite de `MEMORY_CALLS_PER_DAY`. Une sauvegarde contient en revanche `recent.json` et `pending_reactions.json`, qui conservent du texte récent des discussions.

## Quand le bot se tait

Les causes sont listées de la plus courante à la moins courante. Quand la page locale exécute l'agent, [Activité](guide.fr.md#activité) montre si les messages arrivent et pourquoi il s'est tu. Sur un serveur, lisez le journal du service et utilisez `personagent learned` pour ce qu'il a appris.

Si aucune plateforme de discussion n'est connectée et que vous n'utilisez que la page locale ou `personagent chat`, commencez plutôt par la section [Dépannage](guide.fr.md#dépannage) du guide d'utilisation.

1. **Rien ne lui parvient.** Sur la page locale, vérifiez que la plateforme apparaît comme connectée, et lisez `runtime/desktop/direct.log` ou `astrbot.log`. Le bot QQ officiel doit être dans le groupe, et QQ décide quels messages de groupe il reçoit. Un bot WeChat personnel ne reçoit jamais de groupes. Dans un AstrBot que vous exécutez, remplissez `groups` du plugin (et `dm_users` pour les messages privés), et pour NapCat retirez `aiocqhttp` de `excluded_platforms`. Les connecteurs Satori et Matrix ont leurs propres listes d'autorisation dans leur `.env`. Voir leurs README. Dans ce cas, la discussion n'apparaît jamais dans Activité.
2. **L'agent est désactivé.** La ligne `agent:` de la bannière de `personagent run` affiche `OFF:`, suivi de la raison et de la solution. Sans `LLM_API_KEY`, ajoutez une clé sur la page locale (ou définissez `LLM_API_KEY`) et redémarrez. Avec `AGENT_ENABLED=false`, mettez-le à `true` dans `<home>/.env` et redémarrez. D'ici là, chaque événement reçoit `owned: false`, et le premier journalise une seule ligne ERROR avec le même conseil.
3. **Le modèle d'AstrBot répond à la place.** Le plugin s'est rabattu parce que la requête a échoué, que personagent a écarté le message (point 5) ou que l'agent est désactivé (point 2). Le journal d'AstrBot affiche `refusing unsafe personagent_url`, `agent refused the request (403): <message>` (ou un autre statut, voir le tableau ci-dessous) ou `timed out waiting for the agent`. `timeout_s` doit couvrir l'anti-rebond et les appels au modèle du tour, ainsi que le tour qui réfléchissait à l'arrivée du message. Les appels au modèle d'un tour se partagent 1,5 × `LLM_TIMEOUT_S`, dans un groupe comme en message privé ; maintenez donc 3 × `LLM_TIMEOUT_S` en dessous de cette valeur. Sa valeur par défaut (420) couvre celle de l'agent (3 × 120 = 360 s). Augmentez-la quand vous augmentez `LLM_TIMEOUT_S`.
4. **Il n'a pas été appelé.** Dans un groupe, il répond à son nom (`PERSONA_NAME`) ou à un @. Sinon, il attend assez de conversation (`CHAT_TRIGGER_COUNT`, 30 messages par défaut) et peut quand même passer. De 02:00 à 07:00 dans son fuseau horaire, il reste le plus souvent en retrait des discussions où il n'a pas été appelé. Le fuseau horaire est `PERSONA_TZ_OFFSET_HOURS`. Laissé vide, c'est UTC+8 quand `AGENT_LANG` vaut `zh` ou `zh-TW`, et sinon le décalage de cette machine. Un message de groupe qui arrive plus de 10 minutes après son envoi, dans les deux minutes qui suivent le premier message de sa plateforme depuis le démarrage, fait partie d'un arriéré : il est conservé comme contexte et ne reçoit pas de réponse, et le journal du service l'indique. Activité montre la raison de chaque tour récent. Pour observer la même décision hors ligne, exécutez `personagent chat --trigger 4`.
5. **Les listes d'autorisation de personagent.** `ACCESS_GROUPS` et `ACCESS_DM_USERS` s'appliquent sur toutes les voies, et un message privé QQ à identifiant nu nécessite aussi l'administrateur ou une entrée. Un message qu'elles écartent repart sans être pris en charge, donc via AstrBot son modèle peut y répondre. personagent journalise chaque conversation refusée une fois, en INFO, avec le réglage qui l'a refusée. Sur une plateforme listée dans `ACCESS_APPROVAL_PLATFORMS`, une discussion qui ne figure dans aucune des deux listes attend plutôt l'approbation : `personagent access` l'affiche, et le journal indique « waiting for the admin's approval ».
6. **L'appel au modèle échoue.** Une clé rejetée (401 ou 403) ou un solde vide (402 ou quota épuisé) journalise une ligne ERROR qui nomme l'hôte du fournisseur et le réglage à corriger. Exécutez `personagent doctor`. Il envoie quelques toutes petites requêtes (voir [Coûts](#coûts)) et affiche le statut de chacune, ce qui détecte aussi un `LLM_BASE_URL` ou `LLM_MODEL` erroné. Lorsque le modèle principal dépasse le délai ou que la connexion est coupée, et que `LLM_FALLBACK_MODEL` désigne un autre modèle, l'appel passe immédiatement au modèle de secours, de sorte que le tour reçoit tout de même une réponse dans le temps imparti. Une erreur qu'un fournisseur envoie à l'intérieur d'une réponse normale, comme les défaillances en amont d'OpenRouter, est traitée comme l'erreur HTTP correspondante. Tant que le modèle est hors service, le personnage envoie une courte excuse, dans son propre style, lorsqu'il est appelé, au plus une fois par conversation toutes les cinq minutes ; Activité affiche le tour avec la mention « le modèle n'a pas répondu ».
7. **Un réglage mal orthographié.** Le journal de démarrage et `personagent doctor` listent chaque clé que `.env.example` ne connaît pas, et toute valeur commençant par `#`.
8. **Un BOM sur `.env`.** Le nom du premier réglage porte le BOM et n'atteint jamais le processus. Le démarrage et `personagent doctor` le signalent. Réenregistrez le fichier en UTF-8 sans BOM.
9. **`QQ_BOT_ID` non défini ou erroné avec NapCat.** Via AstrBot, les @mentions fonctionnent encore, mais le balayage des mentions manquées s'appuie dessus. Sur l'entrée directe OneBot, une @mention n'est jamais reconnue. Le bot démarre sans erreur, ne journalise rien et n'y répond jamais. `personagent doctor` avertit quand `QQ_BOT_ID` est vide et que d'autres réglages QQ sont définis. Le bot QQ officiel ne l'utilise pas.
10. **Il répond, mais a oublié ce qu'il a appris.** Soit NapCat QQ arrive sans `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, soit `PERSONA_NAME` ou `PERSONA_VERSION` a changé, ce qui démarre un nouveau personnage. Le journal avertit quand le matériel promu de l'ancien personnage est refusé en bloc. Modifier `persona.txt`, y compris dans la zone **Fiche du personnage** de la page, ne démarre pas de nouveau personnage. Ses révisions sous un même `PERSONA_VERSION` partagent une portée d'apprentissage (`runtime/persona_lineage.json`). Pour intégrer des lignes apprises sous un hachage de persona que la lignée ne contient pas, exécutez `personagent learned lineage adopt <hash>`, puis `personagent learned rebuild`. Le hachage se trouve dans la portée du candidat dans `personagent learned show <id>`. Passer `AGENT_LANG` du chinois à une autre langue ou inversement bascule aussi vers les autres fichiers appris de `runtime/`.

Si aucun de ces points n'est la cause, [ouvrez un ticket](https://github.com/wangkant/personagent/issues/new/choose) : « Bug report » si quelque chose ne fonctionne pas, « Question » si vous ne savez pas s'il s'agit d'un bug. Joignez la sortie de `personagent doctor`, et vérifiez avant de la coller qu'elle ne contient ni clé ni identifiant de compte.

Les erreurs de `/v1/events` sont listées ci-dessous. Le plugin AstrBot journalise le message, et `code` est le champ stable sur lequel un client peut se baser.

| Statut | `code` | Message dans le journal d'AstrBot | Cause |
|---|---|---|---|
| 403 | `unauthenticated` | authentication required | pas de `CONNECTOR_TOKEN`, et l'appelant n'est pas sur cette machine |
| 403 | `non_local_request` | no credential is configured; only local requests accepted | pas de `CONNECTOR_TOKEN`, et la requête est passée par un navigateur, un proxy ou un autre nom d'hôte |
| 403 | `invalid_envelope` | invalid request envelope: … | jeton, en-têtes ou signature manquants ou erronés, horloges à plus de 5 min d'écart, nonce réutilisé ou protection contre le rejeu pleine (`connector replay guard full` dans le journal de l'agent) |
| 403 | `stale_event` | stale or invalid sent_at | `sent_at` diffère de maintenant de plus de `CONNECTOR_MAX_EVENT_AGE_S` (24 h), horodatages futurs ou en millisecondes compris |
| 400 | `invalid_schema` | invalid event schema: … | un champ obligatoire manque : `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at`, et `conversation_id` pour les groupes |
| 400 | `client_disconnected` | client disconnected | l'appelant a raccroché pendant l'envoi |
| 408 | `body_timeout` | request body not received in time | le corps a mis plus de 30 s à arriver |
| 413 | `body_too_large` | request body too large | dépasse `SERVER_MAX_BODY_BYTES` (8 Mo), en général une image intégrée |
| 429 | `capacity_exceeded` | webhook capacity exceeded | dépasse `CONNECTOR_MAX_INFLIGHT` tours en cours ; réessayez après 3 s |

## Ancienne méthode : l'entrée directe OneBot

Le webhook de NapCat peut encore envoyer des événements à `POST /v1/onebot`, et personagent répond via `QQ_ONEBOT_URL`. Cette route est obsolète et reste pendant toute la 1.x. Utilisez plutôt la connexion du bot QQ officiel, ou NapCat via AstrBot avec `CONNECTOR_QQ_PLATFORMS=aiocqhttp`. La route avertit une fois à la première utilisation et marque chaque réponse avec `Deprecation: true`.

Pour passer à NapCat via AstrBot, ajoutez OneBot v11 (NapCat) sur la page locale, ou exécutez `personagent connect astrbot <AstrBot data dir> --qq` pour votre propre AstrBot et remplissez les listes d'autorisation. Pointez le client WebSocket de NapCat vers lui et désactivez le client HTTP de NapCat (gardez son serveur HTTP). La mémoire et l'apprentissage sont conservés, car `CONNECTOR_QQ_PLATFORMS` conserve les identifiants.

Si vous utilisez encore l'ancienne route :

- Configurez les deux sens comme le décrit la [documentation de NapCat](https://napneko.github.io/). Il vous faut un **serveur HTTP** à `QQ_ONEBOT_URL` pour l'envoi, et un **client HTTP** qui envoie à `http://127.0.0.1:8080/v1/onebot` (`SERVER_HOST`, `SERVER_PORT`). `QQ_ONEBOT_URL` est vide par défaut ; écrivez-le donc dans `.env`. Sans lui, le bot reçoit mais ne répond jamais. La vérification préalable et `personagent doctor` avertissent quand cette route semble configurée (`QQ_BOT_ID` ou `QQ_ONEBOT_SECRET` défini, `CONNECTOR_QQ_PLATFORMS` vide) et que `QQ_ONEBOT_URL` est vide.
- Si NapCat est sur une autre machine, réglez `QQ_ONEBOT_SECRET` sur le `secret` du client HTTP. Sinon, quiconque atteint le port peut forger des événements. Les corps doivent alors porter `x-signature: sha1=<hex>` (403 `bad_signature`), et les événements horodatés à plus de cinq minutes d'écart reçoivent 403 `stale_event`. Sans le secret, la route ne répond qu'aux programmes sur cet hôte, et sur une écoute réseau elle est désactivée (403 `onebot_disabled`).
- Avec AstrBot sur le même compte, gardez `aiocqhttp` dans `excluded_platforms`, sinon chaque message arrive deux fois.

Vérifiez l'envoi avec `curl http://127.0.0.1:3000/get_login_info`. Vérifiez la réception en surveillant le journal de personagent pendant que vous écrivez au bot dans un groupe.
