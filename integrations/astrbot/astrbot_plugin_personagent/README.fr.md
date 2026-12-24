# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Ce plugin connecte [AstrBot](https://github.com/AstrBotDevs/AstrBot) à [personagent](https://github.com/wangkant/personagent) : il transmet au personnage les discussions que vous indiquez et renvoie les réponses.

Il n’est nécessaire que si vous exécutez déjà AstrBot. Les plateformes ajoutées sous **Messageries** dans la page de personagent se passent de lui ou l’installent automatiquement.

## Installation

AstrBot doit avoir été démarré une fois, et personagent doit être installé.

**Sur le même ordinateur.** Exécutez :

```bash
personagent connect astrbot                              # demande le dossier, les groupes et les personnes
personagent connect astrbot <dossier data d'AstrBot>     # ne demande rien ; les listes sont vides au départ
```

`<dossier data d'AstrBot>` est le dossier `data` d’AstrBot. La commande copie le plugin, écrit le même jeton des deux côtés et conserve vos listes lorsque vous l’exécutez de nouveau. Exécutez-la après chaque mise à jour de personagent. Options utiles, à employer chacune avec le dossier data :

| Option | Effet |
|---|---|
| `--qq`, `--no-qq` | Transmet QQ via NapCat, ou cesse de le faire |
| `--platform <name> --token <token>` | Active aussi Telegram, Discord, Slack, KOOK, Lark ou QQ dans AstrBot |
| `--url https://...` | L’adresse d’un personagent situé ailleurs |

**Sur un autre ordinateur.** Téléchargez `astrbot_plugin_personagent.zip` depuis la [dernière version](https://github.com/wangkant/personagent/releases/latest) et importez-le sous **Install from File** dans la page des plugins d’AstrBot. Définissez ensuite `personagent_url` et `connector_token`. La mise à jour se fait de la même façon ; avant AstrBot 4.29, désinstallez d’abord l’ancienne version en conservant son fichier de configuration.

Redémarrez ensuite AstrBot, démarrez personagent (`personagent up` ou `personagent run`) et écrivez le nom du personnage dans un groupe indiqué.

## Réglages

| Clé | Défaut | Signification |
| --- | --- | --- |
| `groups` | `[]` | Groupes à transmettre. Tant que la liste est vide, aucun groupe n’est transmis |
| `dm_users` | `[]` | Personnes dont les messages privés sont transmis. Tant que la liste est vide, aucun ne l’est |
| `personagent_url` | `http://127.0.0.1:8080` | Adresse de personagent : une adresse de bouclage, ou HTTPS avec un jeton |
| `connector_token` | `""` | Le `CONNECTOR_TOKEN` de personagent |
| `timeout_s` | `420` | Durée d’attente d’une réponse, en secondes. Gardez une valeur supérieure à trois fois le `LLM_TIMEOUT_S` de personagent |
| `excluded_platforms` | `["aiocqhttp"]` | Adaptateurs jamais transmis. `aiocqhttp` correspond à QQ via NapCat |
| `block_default` | `true` | Empêche le modèle propre d’AstrBot de répondre dans les discussions du personnage |
| `forward_quoted_text` | `true` | Envoie le texte et l’auteur d’un message cité |
| `quote_max_chars` | `200` | Longueur maximale du texte cité |
| `max_inline_image_bytes` | `4000000` | Taille maximale d’une image jointe ; une image plus grande est envoyée sous forme de copie réduite |
| `outbox_enabled` | `true` | Remet les messages que le personnage envoie de sa propre initiative |
| `outbox_wait_s` | `25` | Durée d’attente d’une requête pour ces messages, en secondes, 30 au maximum |
| `connector_id` | `""` | Nom de cet AstrBot. Vide : généré une fois, puis conservé. Deux AstrBot doivent avoir deux noms |

Dans une discussion, `/sid` affiche ses identifiants. Dans `groups` et `dm_users`, un identifiant seul s’applique à tous les adaptateurs, `telegram:ID` à un seul, et `telegram:*` transmet toutes les discussions de ce type sur cet adaptateur. Un `*` seul transmet tout ; les réglages `ACCESS_GROUPS` et `ACCESS_DM_USERS` de personagent décident alors.

### Où personagent peut s’exécuter

- **Même ordinateur :** gardez l’adresse par défaut.
- **Autre ordinateur :** HTTPS et le même jeton des deux côtés. HTTP sans chiffrement vers un autre ordinateur est refusé.
- **AstrBot dans Docker :** à l’intérieur du conteneur, `127.0.0.1` désigne le conteneur. Donnez-lui le réseau de l’hôte (`network_mode: host` ; Docker Desktop 4.34 ou version ultérieure, avec le réseau de l’hôte activé) ou utilisez une adresse HTTPS.

## QQ via NapCat

Les bots QQ officiels n’ont besoin ni d’AstrBot ni de NapCat. NapCat a cessé d’exister en novembre 2026 et ne peut plus être téléchargé. Pour un compte QQ piloté par une copie que vous possédez déjà :

1. Exécutez `personagent connect astrbot <dossier data d'AstrBot> --qq`. Cette commande retire `aiocqhttp` de `excluded_platforms` et définit `CONNECTOR_QQ_PLATFORMS=aiocqhttp` dans personagent ; conservez les deux, sinon la mémoire des discussions QQ n’est plus retrouvée.
2. Dans le `.env` de personagent, donnez à `QQ_BOT_ID` le numéro du compte.
3. Indiquez les groupes dans `groups`. Si le réglage `ACCESS_GROUPS` de personagent contient des groupes QQ, ajoutez-les-y également. Les messages privés ne reçoivent une réponse que s’ils viennent de comptes inscrits dans `ADMIN_IDS` ou `ACCESS_DM_USERS`.
4. Pour les groupes très actifs, augmentez `platform_settings.rate_limit` dans AstrBot ou désactivez cette limite : par défaut, les messages au-delà de 30 par minute sont retardés.

[Déployer personagent](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md#qq-via-napcat-onebot) décrit les étapes dans NapCat et le risque pour le compte.

## Plateformes

Le personnage reçoit les textes, les mentions, les citations, les images, les autocollants et les messages vocaux dans la mesure où la plateforme les transmet, et il répond sous la forme propre à la plateforme. Limites des plateformes et des adaptateurs d’AstrBot :

| Adaptateur | Limites |
| --- | --- |
| `aiocqhttp` | Le Markdown s’affiche tel qu’il est saisi |
| `qq_official`, `qq_official_webhook` | Les groupes ne transmettent que les messages qui mentionnent le bot. Les noms ne sont connus que là où QQ les envoie, et les mentions sont impossibles ; les réponses ne sont acceptées que pendant 60 minutes, et rien ne peut être envoyé spontanément |
| `telegram` | Lorsque le mode de confidentialité de BotFather est activé, les groupes ne transmettent que les commandes, les mentions et les réponses. Les autocollants animés ne peuvent pas être vus. Une personne mentionnée est reconnue une fois qu’elle a écrit |
| `discord` | Nécessite Message Content Intent |
| `slack` | Les messages spontanés vont dans le canal, et non dans un fil |
| `kook` | AstrBot 4.25.5 perd les messages qui ne contiennent qu’une image, un fichier, un message vocal ou une vidéo ; AstrBot 4.30.5 les transmet |
| `lark` | Sans l’autorisation de lire tous les messages de groupe, seuls les messages qui mentionnent le bot arrivent. Les noms, les citations, les messages transférés et les images demandent chacun une autorisation ; la page de personagent les énumère |
| `dingtalk` | Les groupes ne transmettent que les messages qui mentionnent le bot. Ni mentions ni citations dans les réponses |
| `line` | Pas de texte cité, et pas de mentions dans les réponses. L’envoi d’images demande un `callback_api_base` public en HTTPS. Les messages spontanés comptent dans le quota de messages push |
| `mattermost` | Les messages d’autres bots et des webhooks ne sont pas transmis |
| `misskey` | Discussions privées et salons uniquement ; les notes publiques ne sont pas transmises. Un nouveau compte ne reçoit que les messages des abonnés mutuels tant que ses réglages de confidentialité ne sont pas modifiés |
| `satori` | Tous les canaux d’un serveur partagent une seule discussion |
| `webchat` | Discussions privées uniquement |
| `wecom` | Discussions privées uniquement, sans citations. Le mode service client ne peut rien envoyer spontanément |
| `wecom_ai_bot` | Les groupes ne transmettent que les messages qui mentionnent le bot. Pas de mentions, et rien ne peut être envoyé spontanément. Avec une connexion longue, les images demandent un `msg_push_webhook_url`. Définissez `wecom_ai_bot_name` dans AstrBot |
| `weixin_official_account` | Discussions privées uniquement. En mode passif, une seule réponse par message, dans les 5 secondes et sans images. Rien ne peut être envoyé spontanément |
| `weixin_oc` | Discussions privées uniquement |

## Dépannage

Dans le journal d’AstrBot, les lignes du plugin commencent par `personagent:`.

| Message du journal | Ce qu’il faut faire |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | Utilisez une adresse de bouclage, ou HTTPS avec `connector_token` |
| `agent refused the request (403): invalid request envelope` | Utilisez le même jeton des deux côtés, réglez les deux horloges et vérifiez qu’aucun proxy ne modifie le corps des requêtes |
| `agent refused the request (403): stale or invalid sent_at` | Le message est plus ancien que ne le permet `CONNECTOR_MAX_EVENT_AGE_S` dans personagent, en général après un long arrêt |
| `agent refused the request (403): authentication required`, `only local requests accepted` | Définissez le même jeton des deux côtés |
| `agent at capacity (429)` | Augmentez `CONNECTOR_MAX_INFLIGHT` dans personagent |
| `agent rejected the body as too large (413)` | Augmentez `SERVER_MAX_BODY_BYTES` dans personagent |
| `timed out waiting for the agent` | Augmentez `timeout_s`, ou choisissez un modèle plus rapide |
| `agent request failed` | personagent n’est pas en cours d’exécution, ou l’adresse est erronée. Il s’agit de l’adresse de base, sans `/v1/events` |
| `outbox: agent has no outbox` | `CONNECTOR_OUTBOX_ENABLED` est désactivé dans personagent |
| `outbox: no running platform` | L’adaptateur a été désactivé ou renommé dans AstrBot |

Si le modèle propre d’AstrBot répond, personagent n’a pas été joint, ou la discussion ne figure pas dans ses listes. Si personne ne répond, le personnage a choisi de se taire, ou la discussion attend une approbation (`personagent access`). Exécutez `personagent doctor`, puis lisez le journal de personagent.

Le protocole est décrit dans le [protocole des connecteurs](https://github.com/wangkant/personagent/blob/main/docs/connectors.fr.md).
