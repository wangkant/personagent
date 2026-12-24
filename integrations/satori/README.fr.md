# Connecteur Satori

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Ce connecteur relie [personagent](https://github.com/wangkant/personagent) à un serveur [Satori](https://satori.chat). Satori est un protocole de discussion multiplateforme. Un serveur comme [Koishi](https://koishi.chat) (avec son plugin `server-satori`) ou LuckyLilliaBot se connecte aux plateformes de discussion, et un client comme celui-ci reçoit par un seul websocket les messages de toutes ces connexions. Un seul processus de connecteur suffit donc pour que le personnage soit présent sur toutes les plateformes pour lesquelles le serveur possède un adaptateur.

Satori et Koishi sont des logiciels tiers. personagent n’en a pas besoin pour QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK ou Stoat, qu’il connecte lui-même, ni pour les plateformes que sa page locale installe au moyen d’AstrBot. Utilisez ce connecteur si vous exécutez déjà Koishi, ou pour une plateforme que seul Koishi permet d’atteindre. Dans la page, **Messageries > Satori** connecte aussi un tel serveur, mais tous les canaux d’un serveur y partagent alors une seule discussion ; ce connecteur les sépare et vous permet de choisir les discussions à transmettre.

Le connecteur transmet chaque message autorisé au `POST /v1/events` de personagent sous la forme d’un événement neutre ([docs/connectors.fr.md](../../docs/connectors.fr.md)) et renvoie les réponses par Satori. Il interroge aussi la boîte d’envoi de personagent ; les messages que le personnage écrit en premier, les questions de suivi et les messages d’excuse arrivent donc également dans la discussion.

[satori-python](https://github.com/RF-Tar-Railt/satori-python) gère le côté Satori : le websocket, la liste des connexions et l’API HTTP. Ce connecteur fait la correspondance entre Satori et le format d’événements de personagent, et utilise [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py) pour la signature et la boucle de la boîte d’envoi.

## Configuration avec Koishi

1. **Koishi.** Installez Koishi avec son lanceur pour ordinateur ou avec `npm init koishi@latest`. Dans sa console, ajoutez et configurez un adaptateur pour votre plateforme, comme `adapter-telegram` ou `adapter-discord`, et vérifiez que le bot est en ligne. Activez les plugins `server` et `server-satori`. Koishi fournit alors Satori à l’adresse `http://127.0.0.1:5140/satori`. Donnez un `token` à `server-satori` si ce port est accessible depuis un autre ordinateur.

   Koishi continue d’exécuter ses autres plugins. Si l’un d’eux répond aussi aux messages, comme un modèle de langage ou un plugin de réponse, il répondra en même temps que le personnage, et le connecteur ne peut pas l’en empêcher. Désactivez ce plugin, ou excluez-en les discussions que vous transmettez.

2. **personagent.** Exécutez personagent avec `personagent up` ; voir le [guide de déploiement](../../docs/deploy.fr.md). Si le connecteur et personagent se trouvent sur des ordinateurs différents, définissez `CONNECTOR_TOKEN` dans le `.env` de personagent et rendez celui-ci accessible en HTTPS. Définissez le jeton avant d’ajouter un proxy ou un tunnel, même sur un seul ordinateur.

3. **Le connecteur.** Le connecteur est un script de ce dépôt ; il demande donc une copie du dépôt (un clone, ou le ZIP de GitHub) et son propre environnement Python, car `satori-python` ne fait pas partie des dépendances de personagent. Dans un clone qui possède déjà le `.venv` de personagent, installez-le dans cet environnement :

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Si vous avez installé personagent depuis PyPI avec pip, ou si vous l’exécutez avec uvx, créez un environnement distinct à côté de la copie :

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Sous Windows, l’interpréteur est `.venv\Scripts\python.exe` ou `connector-venv\Scripts\python.exe`. Copiez ensuite le fichier de réglages :

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   Dans `integrations/satori/.env`, définissez l’URL et le jeton du serveur Satori, l’URL de base et le `CONNECTOR_TOKEN` de personagent, et les discussions à transmettre (voir [Listes d’autorisation](#listes-dautorisation)). Démarrez ensuite le connecteur avec le même interpréteur :

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` lit un autre fichier de réglages. Chaque réglage peut aussi être fourni par une variable d’environnement, qui a priorité sur le fichier.

4. **Vérification.** Pour chaque bot du serveur, le journal affiche une ligne comme `Satori login telegram:7000 is ONLINE`. Mentionnez le bot dans un groupe transmis. Le journal de personagent montre ce tour de conversation, et la réponse apparaît dans la discussion. Si rien ne se passe, définissez `SATORI_LOG_LEVEL=DEBUG`.

## Réglages

| Réglage | Défaut | Signification |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | Le serveur Satori. Le `/v1` final est facultatif. L’adresse par défaut de LuckyLilliaBot est `http://127.0.0.1:5600`. |
| `SATORI_TOKEN` | | Le jeton du serveur (dans Koishi, le `token` de `server-satori`). |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | L’URL de base de personagent. `/v1/events` et `/v1/outbox` y sont ajoutés. |
| `CONNECTOR_TOKEN` | | Le `CONNECTOR_TOKEN` de personagent. |
| `SATORI_GROUPS` | | Groupes à transmettre, par identifiant de canal ou de serveur (guild), éventuellement sous la forme `platform:id`. Vide : aucun ; `*` : tous. |
| `SATORI_DM_USERS` | | Personnes dont les messages privés sont transmis, par identifiant d’utilisateur, éventuellement sous la forme `platform:id`. Vide : aucune ; `*` : toutes. |
| `SATORI_PLATFORMS` | toutes | Limite le connecteur à ces plateformes Satori. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | Renomme les plateformes telles que personagent les voit : `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | Interroge la boîte d’envoi de personagent. |
| `SATORI_CONNECTOR_ID` | d’après `SATORI_URL` | L’identifiant de ce connecteur auprès de personagent. Ne le changez pas. |
| `SATORI_TIMEOUT_S` | `420` | Durée maximale d’un tour. Gardez une valeur supérieure à 3 × le `LLM_TIMEOUT_S` de personagent. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | Télécharge dans le connecteur les images dont l’URL est publique, au lieu de transmettre l’URL à personagent. |
| `SATORI_LOG_LEVEL` | `INFO` | |

L’URL de personagent doit être une adresse de bouclage, ou une adresse HTTPS avec `CONNECTOR_TOKEN` défini. Sinon, le connecteur refuse de démarrer. Si `SATORI_TOKEN` devait être envoyé en `http` non chiffré à un autre ordinateur, le connecteur inscrit un avertissement dans le journal.

## Listes d’autorisation

Par défaut, le connecteur refuse tout : lorsque les listes sont vides, il ne transmet rien.

- Un groupe est un canal Satori. Il est transmis lorsque l’identifiant de son canal ou de son serveur (guild) figure dans `SATORI_GROUPS`. Sur Discord ou KOOK, un seul identifiant de serveur suffit donc pour tous les canaux de ce serveur, et chaque canal reste une discussion distincte.
- Un message privé est transmis lorsque l’identifiant d’utilisateur de l’expéditeur figure dans `SATORI_DM_USERS`.
- Une entrée peut indiquer sa plateforme, comme `telegram:-1001234` ou `discord:4242`, et ne s’applique alors qu’à celle-ci. Une entrée sans plateforme s’applique à toutes.
- `*` transmet tous les groupes (ou tous les messages privés) et marque l’événement `prefiltered: false`. Les réglages `ACCESS_GROUPS` et `ACCESS_DM_USERS` de personagent décident alors, et une plateforme qui n’y figure pas est refusée.

Le plugin `inspect` de Koishi affiche la plateforme et les identifiants de canal, de serveur et d’utilisateur d’un message.

## Noms de plateforme et QQ

personagent enregistre les identifiants sous la forme `<platform>:<id>`, où la plateforme est celle de la connexion Satori (`telegram`, `discord`, `onebot`, etc.). La ligne de journal de l’étape 4 l’indique. Deux cas sont particuliers :

- **QQ par OneBot** (`adapter-onebot` de Koishi, relié à NapCat ou à LuckyLilliaBot) utilise les numéros QQ comme identifiants. Pour conserver ce que personagent a appris avec une connexion QQ existante, ajoutez la plateforme à son `CONNECTOR_QQ_PLATFORMS` (`CONNECTOR_QQ_PLATFORMS=onebot`). Les identifiants sont alors enregistrés sans préfixe, comme les numéros QQ de NapCat, et les entrées QQ de `ACCESS_GROUPS` et de `ACCESS_DM_USERS` s’y appliquent. Ne le faites que pour une plateforme dont les identifiants sont réellement des numéros QQ. Le serveur Satori de LuckyLilliaBot nomme la plateforme `ntqq` ; ses identifiants sont aussi des numéros QQ.
- **L’API officielle des bots QQ** (`adapter-qq` de Koishi) nomme sa plateforme `qq`, mais ses identifiants sont des openid, et non des numéros QQ. Le connecteur renomme la plateforme en `qqbot` ; `SATORI_PLATFORM_NAMES` permet de choisir un autre nom. Par Koishi, elle ne répond que dans les groupes : `server-satori` envoie la réponse à un message privé au point d’accès des groupes, et QQ la refuse. personagent peut aussi connecter lui-même les bots QQ officiels, sans Koishi.

## Fonctions prises en charge

| Fonction | État |
|---|---|
| Groupes et messages privés | Oui. Un message privé est un canal `DIRECT`, ou un message sans serveur (guild). Un sujet Telegram fait partie de la discussion de son groupe, et les réponses y arrivent en réponse au message. |
| Messages adressés au bot (`addressed`) | Un `<at>` du bot (par identifiant, ou par son nom lorsque le serveur ne fournit pas d’identifiant), et une réponse à l’un de ses messages. `@all` est traité comme du texte, et non comme une mention. |
| Messages cités | Le texte cité, l’expéditeur et l’identifiant, tirés d’un élément `<quote>` ou de `message.quote`. Une citation qui ne contient qu’un identifiant est recherchée sur le serveur. |
| Messages transférés | Signalés comme les mots de quelqu’un d’autre, avec le nom que fournit le serveur. Un historique de discussion que le serveur n’a pas récupéré est seulement mentionné. |
| Images reçues | Les images `data:` et `internal:`, ainsi que celles du serveur Satori, sont intégrées. Les URL publiques sont transmises, et personagent les récupère. Une image d’un réseau privé, ou impossible à télécharger, est envoyée comme segment `media` de type `photo`, sans son URL. Par message, 4 téléchargements et 4 Mo d’images intégrées au maximum. |
| Autocollants et émojis | Un autocollant dont le serveur envoie l’image arrive comme une image marquée comme autocollant. `<emoji>` et le `<face>` de QQ arrivent comme émojis, et le personnage sait qu’il ne peut pas les voir. |
| Messages vocaux, vidéos, fichiers | Envoyés comme segments `media` (`voice`, `video`, et `file` avec son nom) ; personagent décide de la façon dont le personnage en est informé. |
| Réponses | Du texte, et des images sous forme d’URI `data:`, chaque élément étant envoyé comme un message distinct après un court intervalle. Dans les groupes, une mention demandée par personagent devient un `<at>`. Un texte de plus de 1950 caractères est découpé, car Discord en accepte 2000 au maximum. |
| Plateformes à réponse passive | Les réponses contiennent le `referrer` de l’événement. L’adaptateur de Koishi pour l’API officielle des bots QQ ne le lit pas ; pour cet adaptateur, le connecteur indique donc dans un élément `<passive>` le message auquel il répond. QQ n’autorise guère autre chose. |
| Boîte d’envoi | Les messages écrits en premier, les questions de suivi et les messages d’excuse vont au canal par la connexion qui a reçu la discussion. Le connecteur signe chaque `reply_handle` avec une clé dérivée de `SATORI_TOKEN` et de `CONNECTOR_TOKEN`, et n’envoie qu’à ceux qu’il a signés. Après la modification de l’un de ces jetons, une discussion redevient joignable dès qu’elle a envoyé un message. Avec `CONNECTOR_OUTBOX_ENABLED=false`, personagent répond 404, et le connecteur réessaie toutes les 10 minutes. |
| Indicateur de saisie | Non. Satori n’a pas d’API à cet effet. |
| Non transmis | Les messages d’autres bots, les modifications et les suppressions, ainsi que les messages envoyés pendant que la connexion au serveur était interrompue, que Koishi ne renvoie pas. Le connecteur continue d’essayer de se reconnecter. |
| `owned` | Respecté : le connecteur n’envoie rien d’autre. Il ne peut pas arrêter les autres plugins de Koishi (voir l’étape 1). |

Les règles des plateformes continuent de s’appliquer. L’API officielle des bots QQ, par exemple, limite strictement les messages qu’un bot peut envoyer de lui-même ; les envois de la boîte d’envoi peuvent donc y revenir avec le statut `failed`.

## Tests

`tests/test_satori_connector.py` s’exécute sans satori-python et sans réseau. Il simule les éléments de message, le compte et personagent.
