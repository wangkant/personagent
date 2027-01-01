# Déployer personagent

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | Français | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

Cette page explique comment exécuter personagent sans fenêtre : sur un serveur, sur un NAS ou dans Docker. Elle présente aussi tous les réglages. Le [guide d’utilisation](guide.fr.md) traite de l’installation et de l’utilisation quotidienne.

## Modes de démarrage

| Commande | Ce qui s’exécute |
|---|---|
| `personagent` | La page, dans la fenêtre de l’application ou dans un navigateur, avec le personnage et les plateformes connectées, jusqu’à sa fermeture |
| `personagent start --no-browser` | La même chose sans rien ouvrir ; affiche le lien de la page |
| `personagent up` | Le personnage et les plateformes connectées, sans la page. Sert aussi la page lorsque `PAGE_HOST`, `PAGE_PORT` ou `PAGE_PASSWORD` est défini, ou avec `--page` |
| `personagent run` | Le personnage seul. Les [connecteurs](connectors.fr.md) que vous exécutez vous-même fonctionnent avec cette commande et avec `up` |
| `personagent doctor` | Une vérification des réglages, de la page, du modèle et des autres services |

- **Dossier personagent.** Tout est conservé dans un seul dossier, `~/personagent` par défaut et `/data` dans Docker : les réglages (`.env`), le personnage, `platforms/` (connexions) et `runtime/` (mémoire et journaux). `--home DIR` ou `AGENT_HOME` en désigne un autre ; donnez à chaque personnage le sien. Le dossier doit être accessible en écriture, et un seul personagent peut l’utiliser à la fois.
- **Journaux.** `runtime/desktop/`, dans le dossier personagent, contient `agent.log`, `direct.log` (plateformes que personagent connecte lui-même), `astrbot.log` (les autres) et `service.log`.
- **Réglages.** La page et les commandes du terminal écrivent dans `.env` ; une modification faite à la main s’applique après un redémarrage. Les variables d’environnement ont priorité pour les réglages `PAGE_` et pour `personagent run`. Un personnage démarré par la page, par `personagent up` ou dans Docker prend dans `.env` tous les réglages qui y figurent, même vides. Le reste est décrit dans [Contenu du dossier personagent](#contenu-du-dossier-personagent).

## Sur un serveur, un NAS ou dans Docker

### Un serveur à partir de zéro

1. [Installez personagent](guide.fr.md#installation-et-première-ouverture). Les programmes d’installation en une ligne fonctionnent via SSH. Ouvrez ensuite un nouveau terminal ou reconnectez-vous.
2. Définissez le mot de passe de la page. Il est saisi deux fois sans être affiché, et seule son empreinte est enregistrée :

   ```
   personagent page password
   ```

   `personagent page password --random` en génère un et l’affiche une seule fois.
3. Rendez la page accessible aux autres appareils. Ajoutez à `.env`, dans le dossier personagent :

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Exécutez `personagent up`. L’adresse destinée aux autres appareils s’affiche, avec le port 8090 sauf si `PAGE_PORT` est défini.
5. Ouvrez cette adresse sur un autre appareil, connectez-vous, choisissez un personnage, puis connectez le modèle et les plateformes. Les codes QR s’affichent dans la page.
6. Arrêtez personagent avec Ctrl+C et exécutez `personagent service install`. Le service démarre aussitôt, puis à chaque redémarrage du serveur ; voir [Le maintenir en fonctionnement](#le-maintenir-en-fonctionnement).

Une plateforme peut aussi être connectée dans le terminal, par exemple avec `personagent connect telegram` ; pour QQ et WeChat, le code QR s’y affiche. Sans nom, `personagent connect` énumère les plateformes. Si personagent est déjà en cours d’exécution, redémarrez-le ensuite ; pour un service, avec `personagent service restart`. Sans navigateur, `personagent init --terminal` demande le modèle et le personnage. Dans un script :

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

`personagent init --help` et `personagent connect --help` énumèrent les valeurs possibles.

### La page depuis un autre appareil

| Réglage | Signification |
|---|---|
| `PAGE_HOST` | Adresse sur laquelle la page écoute. Vide : cet ordinateur uniquement. `0.0.0.0` ou `::` : tous les réseaux. Une adresse de cet ordinateur : le réseau correspondant et cet ordinateur |
| `PAGE_PORT` | Vide : un port libre pour cet ordinateur seul, 8090 pour les autres appareils |
| `PAGE_PASSWORD` | Au moins 12 caractères, dont 5 différents. `personagent page password` n’en enregistre que l’empreinte |
| `PAGE_ALLOWED_HOSTS` | Noms d’hôte auxquels la page répond, comme `nas.local`, séparés par des virgules. Les adresses numériques et le nom de cet ordinateur fonctionnent toujours |

- Sur l’ordinateur lui-même, **Réglages > Accès > Autres appareils** fait la même chose sans modifier de fichier : la section demande un mot de passe, ouvre aussitôt la page aux autres appareils, affiche l’adresse et énumère les appareils connectés.
- Sans mot de passe assez robuste, la page ne démarre pas pour les autres appareils, et `personagent doctor` le signale.
- Une connexion reste valable 7 jours, sauf si vous sélectionnez **Se déconnecter**, changez le mot de passe ou redémarrez personagent. Après cinq mots de passe erronés en 15 minutes, une adresse est refusée pendant 15 minutes.
- Sur l’ordinateur lui-même, le lien affiché, qui contient un jeton, ouvre la page sans mot de passe.
- Ce qui agit sur l’ordinateur où s’exécute personagent, comme l’ouverture de dossiers, l’icône du Bureau, le lancement au démarrage de Windows, la fermeture et la mise à jour, n’est pas disponible depuis un autre appareil. La sauvegarde, la restauration et **Tout supprimer** le sont ; les fichiers restent sur cet ordinateur. Une restauration conserve l’accès et le mot de passe qui y sont définis, et non ceux de la sauvegarde.

### Accéder à la page en toute sécurité

La page utilise HTTP, sans chiffrement : sur un réseau que vous ne contrôlez pas, le mot de passe peut donc être intercepté. Choisissez l’une de ces solutions :

- **Tunnel SSH.** Laissez `PAGE_HOST` vide, définissez `PAGE_PORT=8090` et exécutez `personagent up`. Sur votre propre ordinateur :

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  Ouvrez ensuite le lien affiché par `personagent up` ; `personagent start --no-browser` l’affiche de nouveau. Aucun mot de passe n’est nécessaire.
- **Tailscale, ZeroTier ou un autre VPN.** Définissez `PAGE_HOST=0.0.0.0` et le mot de passe. Ajoutez le nom du serveur dans ce réseau à `PAGE_ALLOWED_HOSTS`.
- **Proxy inverse en HTTPS.** Définissez `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090` et le mot de passe, et inscrivez le nom public dans `PAGE_ALLOWED_HOSTS`. Avec Caddy :

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx doit transmettre l’hôte et le schéma :

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Lorsque le proxy se trouve sur le même ordinateur, les mots de passe erronés sont comptés séparément pour chaque visiteur. Lorsque personagent s’exécute dans Docker ou que le proxy se trouve sur un autre ordinateur, tous les visiteurs comptent comme une seule adresse et sont refusés ensemble.

### Le maintenir en fonctionnement

```
personagent service install     # le démarre aussi ; --dry-run affiche seulement les étapes
personagent service status
personagent service restart
personagent service remove
```

Sous Linux et macOS, le service exécute `personagent up` pour le dossier personagent actuel. Terminez d’abord la configuration ou définissez le mot de passe de la page, et quittez personagent. Pour ouvrir la page pendant que le service fonctionne, définissez `PAGE_PORT=8090` dans `.env` ; `personagent` l’ouvre alors.

| Système | Ce qui est installé |
|---|---|
| Linux | Une unité utilisateur systemd, `~/.config/systemd/user/personagent.service`. Elle redémarre après une défaillance. Pour fonctionner sans session ouverte, elle a besoin du mode « linger » ; si `install` n’est pas autorisé à l’activer, la commande `sudo` à exécuter s’affiche |
| macOS | Un LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. Il s’exécute tant que votre session est ouverte |
| Windows | personagent démarre à l’ouverture de votre session. Si **Rester en arrière-plan** est activé dans **Réglages > Général**, seule son icône apparaît dans la zone de notification ; sinon, la fenêtre s’ouvre. `restart` n’est pas disponible |

Sous Linux et macOS, le service conserve le `PATH` du terminal dans lequel il a été installé. Une copie lancée avec `uvx` est temporaire et ne peut pas servir de service.

### Docker

Avec le fichier [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) du dépôt :

```
docker compose up -d
docker compose logs personagent      # affiche le mot de passe généré pour la page
```

Sans Compose :

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Ouvrez `http://<server>:8090/` et connectez-vous avec le mot de passe indiqué dans le journal. L’image existe pour amd64 et arm64, s’exécute avec l’utilisateur 1000 et conserve le dossier personagent dans `/data` ; un montage de dossier (bind mount) doit être accessible en écriture à cet utilisateur.

- **Mot de passe.** Le premier démarrage en génère un et l’affiche une seule fois. Pour choisir le vôtre, définissez `PAGE_PASSWORD` dans l’environnement ou exécutez `docker compose exec personagent personagent page password` ; sans Compose, `docker exec -it personagent personagent page password`.
- **Fuseau horaire.** Un conteneur est réglé sur UTC. Choisissez le fuseau horaire du personnage dans **Réglages > Réponses** ; son horloge et ses heures de repos le suivent.
- **Autres réglages.** Ils se trouvent dans `/data/.env`. Par exemple, `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` en modifie un, et `docker compose restart` l’applique.
- **Réseaux.** Avec Docker Desktop, la page voit une seule adresse pour tous les appareils ; les mots de passe erronés sont donc comptés pour tous ensemble. Sur un réseau auquel vous ne faites pas confiance, publiez le port sous la forme `127.0.0.1:8090:8090` et utilisez un tunnel SSH ou un proxy sur le même ordinateur.
- **Plateformes via AstrBot.** Elles fonctionnent également. AstrBot est téléchargé dans le volume et occupe plusieurs centaines de mégaoctets.
- **Votre propre connecteur.** Il partage le réseau du conteneur : `network_mode: "service:personagent"` dans Compose, ou `--network container:personagent`. Il envoie ses requêtes à `http://127.0.0.1:8080` avec le `CONNECTOR_TOKEN` de `/data/.env`.

## Mises à jour

personagent demande à pypi.org, au maximum une fois par jour, si une version plus récente existe ; `UPDATE_CHECK_ENABLED=false` désactive cette demande. Si c’est le cas, la page et le terminal affichent la commande qui correspond à votre installation :

| Mode d’installation | Commande |
|---|---|
| Le programme d’installation en une ligne ou `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| Un clone | `git pull`, puis `python -m pip install -e .` |
| Docker avec Compose | `docker compose pull && docker compose up -d` |
| Docker sans Compose | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent`, puis `docker run` comme précédemment ; le volume est conservé |

Enregistrez d’abord une sauvegarde dans **Réglages > Données** ; dans Docker, `docker compose cp personagent:/data/backups .` la copie hors du conteneur. Arrêtez personagent avant la mise à jour et démarrez-le ensuite ; pour un service sous Linux ou macOS, exécutez `personagent service restart` après la mise à jour.

## Plateformes de discussion

La page présente toutes les plateformes dans **Messageries > Toutes les messageries**, avec les étapes propres à chacune. personagent connecte lui-même QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK et Stoat. Les autres passent par AstrBot, un programme tiers que personagent télécharge et exécute. La plupart ne demandent ni adresse publique ni autre programme ; les exceptions figurent [plus bas](#plateformes-qui-demandent-une-adresse-publique-ou-un-autre-logiciel).

### Qui reçoit une réponse

Une plateforme connectée dans la page ou avec `personagent connect` demande une approbation : une nouvelle personne reçoit un code court, un nouveau groupe une ligne qui indique qu’il n’est pas encore approuvé, et la demande attend votre décision. Traitez-la en haut de **Discussions** ou dans le terminal :

```
personagent access                       # demandes en attente avec leur code, et discussions déjà traitées
personagent access approve CODE          # pour refuser : decline CODE
personagent access admin CODE            # c'est mon propre compte
personagent access undo ID               # annule une approbation ou un refus
personagent access policy telegram open  # répond sans approbation ; approve la rétablit
```

Une demande expire au bout de 3 jours. La **Liste d’autorisation**, dans **Réglages > Accès**, contient les groupes et les personnes qui n’ont pas besoin d’approbation ; là où l’approbation est désactivée, seuls ceux qui y figurent pour cette messagerie reçoivent une réponse. Vos propres comptes se trouvent dans **Contacts**, sous votre nom. **Mettre en sourdine**, dans le menu **Plus d’options** d’un groupe sous **Discussions**, fait taire le personnage dans ce groupe, et **Mettre en pause**, dans le menu **Plus d’options** en haut à droite, le fait taire partout.

### Quel compte utilise le bot

| Connexion | Compte utilisé | À respecter |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat et la plupart des plateformes via AstrBot | Un bot de la plateforme, par l’interface destinée aux bots | Les conditions pour les développeurs et les limites fixées par la plateforme |
| Matrix, Twitch, IRC | Un compte ordinaire que vous créez pour le bot | Les règles du serveur et du canal. Libera.Chat, par exemple, exige l’autorisation des opérateurs d’un canal pour un bot d’IA |
| OneBot v11 (NapCat, LLBot, Lagrange) ; WhatsApp, Signal et d’autres par des ponts mautrix | Un compte personnel piloté par un client non officiel | La plateforme peut restreindre ou bannir le compte. Utilisez un compte secondaire, jamais votre compte principal |

Informez les personnes d’une discussion qu’elles s’adressent à une IA. Le guide décrit [ce qui quitte l’ordinateur](guide.fr.md#confidentialité-et-consentement).

### Plateformes qui demandent une adresse publique ou un autre logiciel

Les trois premières reçoivent les messages sur un port de rappel (callback), modifiable lors de la connexion, qui doit être accessible depuis Internet, en général par un proxy inverse en HTTPS.

| Plateforme | Ce qu’il vous faut | Port ou adresse par défaut |
|---|---|---|
| Application WeCom | Corp ID, Secret, jeton de rappel, EncodingAESKey. Messages privés uniquement | 6195 |
| Compte officiel WeChat | AppID, AppSecret, Token, EncodingAESKey. Messages privés uniquement | 6194 |
| QQ (webhook) | AppID, AppSecret. Pour la plupart des bots, préférez le code QR sous QQ, qui ne demande pas d’adresse publique | 6196 |
| OneBot v11 | Un programme comme NapCat avec un compte QQ secondaire ; voir [plus bas](#qq-via-napcat-onebot) | `ws://127.0.0.1:6199/ws` |
| Satori | Un serveur Satori, comme Koishi | `http://localhost:5140/satori/v1` |

Dans Docker, publiez aussi le port de rappel, par exemple `-p 6195:6195`.

### Avec un AstrBot que vous exécutez déjà

Si vous exécutez déjà AstrBot, personagent peut répondre par son intermédiaire. Sur le même ordinateur :

```
personagent connect astrbot                  # demande le dossier, les groupes et les personnes
personagent connect astrbot <dossier data>   # ne demande rien
```

Cette commande installe le plugin et écrit le même `CONNECTOR_TOKEN` des deux côtés. Redémarrez AstrBot, démarrez personagent et inscrivez les discussions à transmettre dans `groups` et `dm_users` du plugin ; tant que les deux sont vides, rien n’est transmis. Exécutez de nouveau la commande après chaque mise à jour de personagent.

Pour un AstrBot sur un autre ordinateur ou dans un conteneur, installez dans AstrBot le fichier `astrbot_plugin_personagent.zip` de la [dernière version](https://github.com/wangkant/personagent/releases/latest). Inscrivez une adresse HTTPS de personagent dans son `personagent_url` et la valeur de `CONNECTOR_TOKEN` dans son `connector_token` ; HTTP sans chiffrement n’est accepté qu’au sein d’un même ordinateur. Voir [Exposer les points d’accès](#exposer-les-points-daccès). Pour un conteneur sur le même ordinateur, le réseau de l’hôte convient aussi, comme l’explique le README du plugin.

Le [README du plugin](../integrations/astrbot/astrbot_plugin_personagent/README.fr.md) énumère toutes les options. Koishi et d’autres serveurs Satori peuvent aussi utiliser le [connecteur Satori](../integrations/satori/README.fr.md). Les salons Matrix chiffrés et les ponts mautrix nécessitent le [connecteur Matrix](../integrations/matrix/README.fr.md).

### QQ via NapCat (OneBot)

Cette section ne concerne pas le bot QQ officiel, connecté par code QR. NapCat, lui, se connecte avec un compte QQ personnel secondaire ; le risque est décrit [plus haut](#quel-compte-utilise-le-bot).

NapCat a cessé d’exister en novembre 2026 et ne peut plus être téléchargé ; les étapes ci-dessous supposent donc que vous en possédez déjà une copie. [LLBot](https://luckylillia.com/guide/install_astrbot) et Lagrange utilisent le même protocole, OneBot v11 ; personagent n’a pas été testé avec eux.

1. Connectez NapCat avec le compte secondaire. Ajoutez vous-même ce compte aux groupes.
2. Dans **Messageries**, connectez **OneBot v11** et conservez le port 6199.
3. Dans l’interface web de NapCat, ajoutez un client WebSocket avec l’URL `ws://127.0.0.1:6199/ws` et activez-le.
4. Dans `.env`, donnez à `QQ_BOT_ID` le numéro du compte, puis redémarrez personagent.

Avec votre propre AstrBot, exécutez `personagent connect astrbot <dossier data> --qq` à la place de l’étape 2. Les deux méthodes définissent `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, qui enregistre les numéros QQ sans préfixe. Conservez ce réglage : la mémoire est classée selon ces identifiants, et sans lui chaque discussion repart de zéro.

`QQ_ONEBOT_URL`, l’adresse du serveur HTTP de NapCat, est facultatif. Avec ce réglage, personagent répond aussi aux mentions de la dernière heure reçues pendant qu’il était hors ligne.

L’envoi direct de NapCat vers `/v1/onebot` est obsolète et reste disponible dans les versions 1.x. Il nécessite `QQ_BOT_ID` et `QQ_ONEBOT_URL`, ainsi que `QQ_ONEBOT_SECRET` lorsque NapCat s’exécute sur un autre ordinateur. Ne l’utilisez pas avec AstrBot pour un même compte, sinon chaque message arrive deux fois.

## Plusieurs plateformes

Toutes les plateformes partagent un même personnage. Chaque discussion garde sa propre mémoire ; ce que vous dites au personnage en privé est partagé entre les comptes enregistrés comme les vôtres. Ne faites pas arriver une même discussion par deux connexions, sinon chaque message reçoit deux réponses.

Le personnage peut écrire en premier là où la plateforme le permet à un bot. `PROACTIVE_PLATFORMS=qq_official`, par exemple, limite cette possibilité au bot QQ officiel. QQ n’autorise que quelques messages de ce type, et les utilisateurs peuvent les désactiver.

## Exposer les points d’accès

`personagent up` réserve les points d’accès du personnage à cet ordinateur. Seul un connecteur situé sur un autre ordinateur en a besoin :

1. Vérifiez que `CONNECTOR_TOKEN` est défini dans `.env`. La page et `personagent up` en créent un ; pour `personagent run`, saisissez une longue valeur aléatoire.
2. Placez un proxy inverse en HTTPS sur le même ordinateur et redirigez vers `127.0.0.1:8080` ; `personagent up` peut continuer de fonctionner. Uniquement si le proxy se trouve sur un autre ordinateur, définissez `SERVER_HOST=0.0.0.0` et démarrez avec `personagent run`, car `up` ignore `SERVER_HOST`. Les connecteurs n’envoient leurs requêtes qu’à leur propre ordinateur, ou en HTTPS avec le jeton.
3. Transmettez le corps des requêtes sans le modifier, car il est signé, et gardez un écart de moins de cinq minutes entre les deux horloges.

Définissez le jeton avant d’ajouter un proxy, même sur un seul ordinateur : avec un proxy, une requête venue de l’extérieur peut paraître locale.

| Point d’accès | Rôle |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | Réception des messages, et envoi des messages que le personnage écrit de sa propre initiative ; voir le [protocole des connecteurs](connectors.fr.md) |
| `GET /health` | Indique si le service fonctionne ; accessible à tous et gratuit |
| `GET /health/details` | Interroge aussi le modèle et les autres services, au maximum une fois par minute, avec quelques petites requêtes. Envoyez le jeton dans `X-Personagent-Token`. Statut 503 lorsque le modèle ne répond pas |

<a id="réglages-fins"></a>

## Réglages

Tous les réglages, avec leur valeur par défaut. Ceux dont le nom se termine par `_S` sont en secondes. La première configuration remplit ce qui est nécessaire ; le reste peut rester tel quel. [`.env.example`](../.env.example) explique plus en détail les réglages courants (en anglais).

| Réglage | Défaut | Signification |
|---|---|---|
| **Modèle** | | |
| `LLM_API_KEY` | | Clé du service de modèle |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Adresse d’un service compatible OpenAI, local ou non. La configuration inscrit le service que vous choisissez |
| `LLM_MODEL` | `deepseek-flash` | Nom du modèle auprès de ce service |
| `LLM_DM_MODEL` | `LLM_MODEL` | Autre modèle pour les discussions privées |
| `LLM_JUDGE_MODEL` | modèle de secours, sinon `LLM_MODEL` | Modèle peu coûteux pour les décisions rapides et la mise en ordre de la mémoire |
| `LLM_FALLBACK_MODEL` | | Modèle de secours lorsque le modèle principal est surchargé ou échoue |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | ceux du modèle principal | Service et clé du modèle de secours |
| `LLM_FALLBACK_THINKING` | `false` | Envoie le champ `thinking` de DeepSeek au service de secours sans test préalable |
| `LLM_FALLBACK_DURATION_S` | `180` | Durée pendant laquelle le modèle de secours prend le relais, et pendant laquelle un modèle en échec est écarté |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | Au-delà de ce nombre de requêtes dans ce délai, les réponses que personne n’a demandées utilisent le modèle de secours |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | Durée pendant laquelle un modèle est écarté après un statut 429 |
| `LLM_TIMEOUT_S` | `120` | Durée maximale d’une requête ; un tour peut durer 1,5 fois plus longtemps |
| `LLM_MAX_RETRIES` | `2` | Nouvelles tentatives après une erreur temporaire |
| **Personnage** | | |
| `PERSONA_NAME` | | Le nom auquel le personnage répond |
| `PERSONA_FILE` | `persona.txt` | La fiche du personnage, dans le dossier personagent |
| `PERSONA_CARD_FILE` | `persona.card.json` | Le style des réponses, dans le dossier personagent |
| `PERSONA_AVATAR` | | Image dans la page : la clé d’un personnage prêt à l’emploi, comme `deepseek`, ou `own` pour votre propre image dans le dossier personagent (`avatar.png`, `.jpg` ou `.webp`) |
| `PERSONA_VERSION` | | Une nouvelle étiquette met de côté ce qui a été appris des corrections ; l’ancienne le rétablit |
| `PERSONA_TZ_OFFSET_HOURS` | celui de cet ordinateur ; `8` en chinois | Heures d’avance sur UTC, de `-12` à `14` |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR` ou `ru` |
| **Accès** | | Les identifiants s’écrivent `platform:id`, séparés par des virgules |
| `ADMIN_IDS` | | Vos propres comptes |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | Le nom que le personnage vous donne, et votre relation avec lui |
| `ACCESS_APPROVAL_PLATFORMS` | | Plateformes où les nouvelles discussions attendent une approbation |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | Groupes et personnes auxquels il répond ; une entrée limite sa plateforme aux entrées indiquées |
| `ACCESS_PAUSED_GROUPS` | | Groupes mis en sourdine |
| `AGENT_ENABLED` | `true` | Avec `false`, le personnage ne répond à aucun message |
| **Conversation** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | Dans les groupes, répond uniquement aux messages qui lui sont adressés |
| `CHAT_TRIGGER_COUNT` | `30` | Nombre de messages dans un groupe avant qu’il envisage d’intervenir |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | Durée pendant laquelle il suit la conversation après une réponse |
| `CHAT_CONTEXT_MESSAGES` | `120` | Nombre de messages récents gardés par discussion ; une réponse en lit 60 au maximum |
| `PROACTIVE_ENABLED` | `false` ; `me` dans un nouveau dossier personagent | Écrit en premier : `false` (jamais), `me` (à vous seul, en privé) ou `true` (aussi dans les discussions approuvées) |
| `PROACTIVE_PLATFORMS` | toutes | Plateformes où il peut écrire en premier |
| `PROACTIVE_INTERVAL_S` | `1500` | Intervalle auquel il l’envisage |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | Silence requis au préalable, dans un groupe et en privé |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | Délai minimal entre deux messages de ce type, dans un groupe et en privé |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | Probabilité à chaque vérification, dans un groupe et en privé |
| **Mémoire** | | |
| `MEMORY_SHARE_ROOMS` | `false` | Utilise dans les autres groupes ce qu’un groupe sait d’une personne |
| `MEMORY_CALLS_PER_DAY` | `40` | Requêtes au modèle par jour pour mettre la mémoire en ordre ; `0` désactive cette mise en ordre |
| `MEMORY_KEEP_RECENT` | `true` | Conserve les messages récents pendant 72 heures, même après un redémarrage |
| `MEMORY_LOG_DAYS` | `30` | Durée de conservation de l’historique des discussions, en jours ; `0` ne conserve rien et supprime l’historique existant |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | Nombre de faits et d’événements conservés par discussion |
| `MEMORY_PROMPT_CHARS` | `2400` | Nombre de caractères de mémoire utilisés pour une réponse |
| `MEMORY_TIDY_EVERY` | `8` | Nombre de nouveaux souvenirs qui déclenche une mise en ordre ; `0` la désactive |
| `MEMORY_FILE` | `memory.json` | Fichier des faits, dans `AGENT_RUNTIME_DIR` |
| **Recherche et images** | | |
| `TAVILY_API_KEY` | | Recherche avec Tavily ; vide : DuckDuckGo et d’autres moteurs de recherche |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | Modèle qui décrit les images ; vide : les images ne sont pas lues |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | Taille maximale d’une image |
| `EMBEDDING_MODEL` | | Trouve les souvenirs d’après le sens, en plus des mots |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | ceux du modèle principal | Service et clé du modèle d’embeddings |
| **Apprentissage par les corrections** | | |
| `REACT_LEARN_ENABLED` | `true` | Lit les réactions à ses réponses |
| `REACT_LEARN_ADMIN_ONLY` | `false` | Apprend uniquement de vous |
| `REACT_ELICIT_ENABLED` | `true` | Après un rejet resté sans réponse, demande une fois ce qui n’allait pas |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | Attente avant de poser la question, et entre deux questions |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | Durée pendant laquelle une réponse attend une réaction, et nombre de réponses en attente à la fois |
| `REACT_FIX_WINDOW_S` | `600` | Durée après une correction pendant laquelle la réponse suivante compte comme la version améliorée |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | Modèle qui lit les réactions |
| `PROMOTE_AUTO_ENABLED` | `true` | Avec `false`, rien de ce qui est nouvellement appris n’est utilisé |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | Nombre de réactions concordantes requises, de réactions claires parmi elles et de personnes différentes. Les valeurs par défaut sont aussi les valeurs minimales |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | Ne cumule que les réactions d’une même discussion |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | Jours après lesquels une réaction ne compte plus, et après lesquels un cas ouvert est abandonné ; `0` : jamais |
| `PROMOTE_JUDGE_ENABLED` | `true` | Le personnage tranche les cas que les réactions laissent ouverts |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | Modèle utilisé pour ces décisions |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | Intervalle entre les décisions, et nombre de cas traités à la fois |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | Réponses et corrections apprises en usage ; `0` : sans limite |
| **Page et service** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | Voir [La page depuis un autre appareil](#la-page-depuis-un-autre-appareil) |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | Où écoutent les points d’accès du personnage ; `SERVER_HOST` ne s’applique qu’à `personagent run` |
| `SERVER_MAX_BODY_BYTES` | `8000000` | Taille maximale d’une requête |
| `SERVER_LOG_FILE` | | Écrit aussi le journal dans ce fichier ; il peut contenir des conversations |
| `UPDATE_CHECK_ENABLED` | `true` | Recherche les mises à jour une fois par jour |
| `PERSONAGENT_MIRROR` | `auto` | Miroirs en Chine continentale pour le téléchargement d’AstrBot : `auto`, `cn` ou `off` |
| `AGENT_HOME` | `~/personagent` | Le dossier personagent ; dans un clone, le clone lui-même |
| `AGENT_RUNTIME_DIR` | `runtime` | Dossier de la mémoire et des journaux, dans le dossier personagent |
| `DASHBOARD_ENABLED` | `true` | Avec `false`, la page ne peut pas modifier la mémoire pendant que le personnage est en fonctionnement |
| **Connecteurs** | | |
| `CONNECTOR_TOKEN` | généré | Secret partagé avec les connecteurs |
| `CONNECTOR_QQ_PLATFORMS` | | Plateformes de connecteur dont les identifiants sont des numéros QQ, comme `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | Envoie par le connecteur les messages que le personnage écrit de sa propre initiative |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | Les messages plus anciens sont refusés |
| `CONNECTOR_MAX_INFLIGHT` | `64` | Messages traités à la fois |
| **QQ via NapCat** | | |
| `QQ_BOT_ID` | | Le numéro QQ du compte du bot |
| `QQ_ONEBOT_URL` | | Adresse du serveur HTTP de NapCat |
| `QQ_ONEBOT_IMAGE_DIR` | | Dossier d’images de NapCat, lorsqu’il transmet des chemins de fichiers |
| `QQ_ONEBOT_SECRET` | | Secret du point d’accès obsolète `/v1/onebot` |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | Requêtes à `/v1/onebot` traitées à la fois |
| **Maintenance** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | Taille à partir de laquelle les fichiers d’apprentissage donnent lieu à un avertissement |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | Évaluateur pour [`tools/behavior_eval.py`](connectors.fr.md#scripts-de-tools) |

## Contenu du dossier personagent

| Fichier ou dossier | Contenu | Confidentiel |
|---|---|---|
| `.env` | Réglages et clés en texte clair | Clés |
| `persona.txt`, `persona.card.json` | La fiche du personnage et le style des réponses | |
| `data/` | Vos propres notes de contexte, filtres de mots et dialogues d’exemple | |
| `platforms/` | Connexions aux plateformes, et l’AstrBot qu’exécute personagent | Connexions |
| `runtime/` | Mémoire, messages récents, apprentissages issus des corrections, approbations ; l’historique des discussions dans `log/`, les journaux dans `desktop/` | Conversations |
| `stickers/` | Images recueillies dans les discussions | Images |
| `backups/` | Sauvegardes, non chiffrées | Clés, connexions, conversations |

Ces fichiers peuvent être écrits à la main et s’appliquent après un redémarrage :

- **`persona.card.json`** contient les surnoms par lesquels on appelle le personnage, et deux règles pour ses réponses : `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`.
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json` et `data/examples.<lang>.jsonl`** sont les notes de contexte, les filtres de mots et les dialogues d’exemple. `<lang>` est `zh` pour le chinois et `en` pour toutes les autres langues. Seuls des filtres sont fournis, et votre propre fichier les remplace. Le `pattern` d’un filtre est une expression régulière Python ; l’action `replace` remplace le passage trouvé, `reject` supprime toute la réponse. Un exemple de chacun, dans cet ordre :

  ```json
  {"entries": [{"keywords": ["salle de sport", "la grotte"], "content": "Le groupe appelle « la grotte » la salle de sport de la rue des Lilas.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex : la pire façon de préparer des nouilles instantanées"], "reply": "regarder des crimes culinaires à minuit, c'est un choix"}
  ```
- **Un bloc `[style]` dans `persona.txt`** modifie le comportement du personnage dans les discussions privées :

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  La première valeur est la valeur par défaut : `length` (`short`, `medium`, `long`), la longueur ; `vent`, lorsque quelqu’un se confie ou se plaint (`hold`, `ask`, `solve`) ; `recs`, lorsque quelqu’un demande une recommandation (`ask_back`, `offer`) ; `good_news`, pour une bonne nouvelle (`cheer`, `deadpan`) ; `particles`, les mots de remplissage (`capped`, `free`, `none`) ; et `fatigue`, lorsqu’il en a assez (`stock`, `own`).

<a id="coûts"></a>

## Coûts et sauvegarde

- **Requêtes au modèle.** Un message demande en général une ou deux requêtes ; les décisions rapides, l’apprentissage et la mémoire utilisent aussi le modèle. **Réglages > Modèle > Utilisation** et `personagent doctor` affichent les requêtes du jour et des 7 derniers jours. La façon dont le personnage s’exprime dépend surtout du modèle.
- **Vérifications.** `personagent doctor` et `/health/details` envoient quelques petites requêtes. Avec un modèle gratuit, elles comptent dans sa limite quotidienne, qui est de 50 chez OpenRouter.
- **Dépenser moins.** Définissez un `LLM_JUDGE_MODEL` peu coûteux, activez `CHAT_ONLY_WHEN_CALLED` ou réduisez `MEMORY_CALLS_PER_DAY`.
- **Sauvegarde.** Arrêtez personagent et copiez le dossier personagent, ou enregistrez une sauvegarde dans **Réglages > Données**. Une sauvegarde faite dans la page contient les clés, les connexions et les derniers messages de chaque discussion, mais ni l’historique complet des discussions (`runtime/log/`) ni les journaux.

## Quand le bot se tait

Exécutez d’abord `personagent doctor` ; cette commande indique la plupart des causes et leur remède. Vérifiez ensuite, dans cet ordre :

| Symptôme | Cause et remède |
|---|---|
| Rien n’arrive | La plateforme n’est pas connectée : voir **Messageries**, `direct.log` ou `astrbot.log`. WeChat ne transmet jamais les groupes. Un bot QQ ne reçoit que les messages de groupe qui le mentionnent, sauf si le propriétaire du groupe les autorise tous |
| Une nouvelle discussion reçoit un code, ou une ligne qui indique qu’elle n’est pas encore approuvée | Elle attend une approbation, en haut de **Discussions** ou dans `personagent access` |
| `personagent run` ou le journal affiche `OFF:` | La clé manque (`LLM_API_KEY`), ou les réponses sont désactivées (`AGENT_ENABLED`) |
| Aucune discussion ne reçoit de réponse, et la page affiche **En pause** | Sélectionnez **Démarrer** |
| Le journal indique que le modèle a refusé la clé ou que le crédit est épuisé | Corrigez la clé ou rechargez le compte auprès du service de modèle. `LLM_FALLBACK_MODEL` couvre les pannes brèves |
| Il répond en privé, mais pas dans un groupe | La ligne affichée dans le groupe, sous **Discussions**, en donne la raison. En général, le message ne lui était pas adressé, le groupe ne figure pas dans `ACCESS_GROUPS`, ou il est en sourdine (`ACCESS_PAUSED_GROUPS`) |
| Il intervient rarement la nuit | De 2 h à 7 h à son horloge, il ne parle guère que si l’on s’adresse à lui. Vérifiez `PERSONA_TZ_OFFSET_HOURS` |
| Les messages envoyés pendant un redémarrage restent sans réponse | Les messages de groupe de plus de 10 minutes sont lus, mais ne reçoivent pas de réponse |
| Le modèle propre d’AstrBot répond | Le plugin n’a pas pu joindre personagent ; le journal d’AstrBot en donne la raison. `403` : les jetons diffèrent ou les horloges ont plus de cinq minutes d’écart. `refusing unsafe personagent_url` : utilisez l’adresse du même ordinateur, ou HTTPS. `timed out` : portez `timeout_s` au-delà de trois fois `LLM_TIMEOUT_S`, car un message attend parfois d’abord le précédent |
| Les mentions reçues par NapCat ne sont pas reconnues | `QQ_BOT_ID` est absent ou erroné |
| Ce qu’il a appris a disparu | Un autre personnage a été choisi ou `PERSONA_VERSION` a changé, ou `CONNECTOR_QQ_PLATFORMS` manque pour NapCat |
| personagent ne démarre pas | La raison s’affiche : un port occupé, un fichier de mémoire endommagé (avec la copie à restaurer), un second personagent dans le même dossier, ou des noms de réglages antérieurs à la 1.0, que `personagent doctor --fix` renomme |

Si rien de cela ne s’applique, [ouvrez un ticket](https://github.com/wangkant/personagent/issues/new/choose) avec le résultat de `personagent doctor`. Retirez-en d’abord les clés et les identifiants de compte.
