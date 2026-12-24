# Protocole des connecteurs

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | Français | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

Un connecteur relie à personagent une plateforme de discussion, ou un programme qui en couvre plusieurs. Il convertit chaque message en un événement au format commun, l’envoie à `POST /v1/events` et transmet à la discussion les réponses contenues dans la réponse HTTP. Les messages que le personnage envoie de sa propre initiative, pour engager une conversation par exemple, se récupèrent auprès de `POST /v1/outbox`.

| Connecteur | Plateformes | Code |
|---|---|---|
| Intégré | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [Plugin AstrBot](../integrations/astrbot/astrbot_plugin_personagent/README.fr.md) | Les plateformes d’AstrBot | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.fr.md) | Les plateformes d’un serveur Satori, comme Koishi | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.fr.md) | Les salons Matrix chiffrés, ainsi que WhatsApp, Signal et d’autres par des ponts mautrix | `integrations/matrix/` |

## Écrire un connecteur

1. Recevez un message. Ignorez les messages du bot lui-même et les événements qui ne sont pas des messages.
2. Construisez l’[événement](#événements-post-v1events) et envoyez-le.
3. Envoyez les `replies` dans l’ordre, chacune comme un message distinct. Lorsque `owned` vaut true, ne laissez aucun autre bot répondre.
4. Si la plateforme permet à un bot de parler en premier, exécutez aussi la boucle de la [boîte d’envoi](#boîte-denvoi-post-v1outbox).

Le module Python [`integrations/sdk`](../integrations/sdk/README.fr.md) signe les requêtes, conserve l’ordre des messages d’une discussion, attend la fin d’un redémarrage de personagent et exécute la boucle de la boîte d’envoi ; son README contient un connecteur complet.

Une plateforme intégrée à personagent est un seul module de `persona_agent/direct/` qui implémente `Platform` de `base.py`. Elle est enregistrée dans `persona_agent/direct/__init__.py` et décrite, avec ses champs et ses étapes pour la page, dans `persona_agent/connections.py`. `zulip.py` en est un exemple concis.

Pour essayer un connecteur, utilisez le `personagent up` en cours d’exécution, ou `personagent run` pour le personnage seul, et vérifiez `curl http://127.0.0.1:8080/health`. Le port est `SERVER_PORT` dans `.env` ; `up` y en inscrit un autre lorsque 8080 est occupé.

## Adresses et signature

Envoyez les requêtes à une adresse de bouclage (loopback), ou en HTTPS avec un jeton ; refusez toute autre adresse. [Exposer les points d’accès](deploy.fr.md#exposer-les-points-daccès) traite du côté serveur.

La page et `personagent up` créent `CONNECTOR_TOKEN` dans `.env`. Tant qu’il est vide, seuls les programmes du même ordinateur sont acceptés, sans en-têtes. Lorsqu’il est défini, chaque requête comporte :

| En-tête | Valeur |
|---|---|
| `X-Personagent-Token` | Le jeton |
| `X-Personagent-Timestamp` | Heure Unix en secondes, avec au plus cinq minutes d’écart par rapport à l’horloge de personagent |
| `X-Personagent-Nonce` | Une nouvelle valeur aléatoire, de 128 caractères au maximum |
| `X-Personagent-Signature` | `sha256=` suivi du HMAC-SHA256, en hexadécimal, de `timestamp + "." + nonce + "." + body`, avec le jeton comme clé |

La signature porte sur les octets du corps, exactement tels qu’ils sont envoyés. Le jeton est aussi la clé ; ne l’écrivez donc pas dans les journaux.

personagent enregistre les identifiants sous la forme `platform:id`, comme `telegram:-1001234`. Envoyez les identifiants bruts ; il ajoute le préfixe. Choisissez un seul nom de plateforme, en minuscules et sans `:`, et gardez-le, car la mémoire est classée sous ce nom. Seules les plateformes énumérées dans `CONNECTOR_QQ_PLATFORMS` conservent des identifiants sans préfixe, qui sont des numéros QQ.

## Événements (`POST /v1/events`)

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "Climbing",
  "sender_id": "42",
  "sender_name": "Alex",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "Nova, how was your day?"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| Champ | Signification |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | Obligatoires. `conversation_type` vaut `group` ou `dm` ; `sent_at` est en secondes Unix |
| `conversation_id` | Obligatoire pour un groupe |
| `conversation_name`, `sender_name`, `bot_id` | Les noms tels que les personnes les voient, et l’identifiant du bot lui-même |
| `conversation_link` | L’adresse `https://` qui ouvre le groupe, de 512 caractères au maximum. La page l’affiche avec la discussion et la conserve lorsque les messages suivants ne la contiennent pas |
| `parent_id` | Le groupe dont cette discussion est un fil, comme sur Discord. Le fil garde son propre contexte et sa propre mémoire, mais suit le groupe pour les réponses, l’approbation, le refus et la mise en sourdine, sauf s’il figure lui-même dans une liste. Envoyez le nom du groupe comme `conversation_name` |
| `thread_name` | Le nom du fil, de 127 caractères au maximum. La page l’affiche après le nom du groupe |
| `addressed` | True lorsque le message mentionne le bot ou lui répond. Une mention à l’intérieur d’un message transféré ne compte pas |
| `segments` | Le contenu, dans l’ordre ; voir plus bas |
| `connector_id`, `reply_handle` | Chaînes nécessaires à la boîte d’envoi. La première est un identifiant fixe, différent pour chaque connecteur, de 128 caractères au maximum ; la seconde, de 512 caractères au maximum, contient ce qu’il vous faut pour joindre la discussion plus tard. Toute autre valeur est ignorée sans erreur |
| `capabilities` | `outbox` : interroge la boîte d’envoi. `quote_text` : envoie le texte cité. `text_only` : la discussion ne peut pas afficher d’images |
| `prefiltered` | True par défaut : toute personne dont vous transmettez les messages reçoit une réponse, sauf si `ACCESS_GROUPS` ou `ACCESS_DM_USERS` contient des entrées pour la plateforme. False : seules ces entrées reçoivent une réponse. Pour que les nouvelles discussions demandent une approbation, ajoutez le nom de la plateforme à `ACCESS_APPROVAL_PLATFORMS` dans `.env` |
| `proactive` | Voir [Parler en premier sans la boîte d’envoi](#parler-en-premier-sans-la-boîte-denvoi) |

| Segment | Champs |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. Il s’agit du bot lorsque `user_id` est égal à `bot_id` |
| `image` | `url` ou `b64` ; `sticker: true` pour un autocollant envoyé sous forme d’image |
| `emoji` | `name`, `id` d’un émoji personnalisé ou d’un autocollant de la plateforme |
| `media` | `kind` : `voice`, `video`, `file`, `photo` ou `sticker` ; `name` d’un fichier, `transcript` d’un message vocal, `emoji` d’un autocollant. Pour les contenus que le personnage ne peut pas voir |
| `forward` | `name` de l’auteur d’origine. Les segments qui le suivent sont transférés et ne sont pas les mots de l’expéditeur |
| `reply` | `message_id`, `text`, `sender_id`, `sender_name` du message cité |

Décrivez les médias par un segment `media`, jamais par des mots comme « (message vocal) », qui sembleraient saisis par l’expéditeur.

La réponse :

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned` : personagent a pris le message en charge, même s’il a choisi de se taire et que `replies` est vide. False signifie que la discussion ne figure pas dans ses listes ou qu’il ne peut pas répondre ; un autre bot peut alors le faire.
- `mention_user_id` : mentionnez cette personne. La valeur est `platform:id` ; retirez le préfixe avant de l’utiliser.
- `reason: "excuse"` signale un court message envoyé parce que le modèle a échoué. Envoyez-le comme les autres.
- `handled` : une réponse a été remise. Sert uniquement aux statistiques.

Règles :

- **Durée maximale.** La requête reste ouverte pendant tout le tour de conversation. Prévoyez au moins trois fois `LLM_TIMEOUT_S`, soit 360 secondes par défaut, car un message attend parfois d’abord le précédent.
- **Les messages rapprochés** forment un seul tour. Seule la requête du dernier message contient les réponses ; les autres renvoient `owned: true` sans réponse.
- **Les messages répétés** ne reçoivent pas de nouvelle réponse ; ils renvoient `owned: true` sans réponse. Si le délai est dépassé, ne renvoyez pas le message ; si la connexion échoue, comme pendant un redémarrage, renvoyez le même événement avec le même `message_id`.
- **Les commandes de mémoire** reçues pendant un tour en cours obtiennent leur réponse plus tard, par la boîte d’envoi ou dans la réponse HTTP à une requête en attente.
- **Anciens messages.** Un message de groupe de plus de 10 minutes qui arrive juste après un démarrage est lu, mais ne reçoit pas de réponse.

## Boîte d’envoi (`POST /v1/outbox`)

personagent retient la requête jusqu’à ce qu’un message soit en attente ou que `wait_s` (30 au maximum) soit écoulé. La requête suivante contient les résultats de la précédente.

```json
{"kind": "outbox.pull", "connector_id": "my-bot-1", "wait_s": 25, "max_deliveries": 10,
 "acks": [{"delivery_id": "d_5c1f", "status": "sent", "sent_items": 1}]}
```

```json
{"deliveries": [{
  "delivery_id": "d_9a07",
  "conversation_key": "telegram:-1001234",
  "reply_handle": "-1001234",
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "reason": "proactive",
  "expires_in_s": 300,
  "items": [{"type": "text", "text": "anyone still up?"}]
}], "next_wait_s": 25}
```

`items` a la même forme que `replies`. `reason` vaut `proactive`, `follow_up` ou `excuse`. Une discussion peut être jointe dès qu’elle a envoyé un message avec un `reply_handle`.

| `status` | Signification |
|---|---|
| `sent` | Tout a été envoyé |
| `partial` | Les `sent_items` premiers éléments ont été envoyés |
| `failed` | Rien n’a été envoyé |
| `expired` | L’envoi n’a pas commencé dans le délai `expires_in_s` |
| `refused` | Le connecteur ne dessert plus cette discussion |
| `unsupported` | La plateforme ne le permet pas ici ; personagent n’essaie plus tant que le `reply_handle` ne change pas |

- Un envoi n’est remis qu’une fois. N’envoyez jamais deux fois le même `delivery_id`.
- Envoyez dans l’ordre les éléments destinés à une même discussion, puis interrogez de nouveau la boîte d’envoi aussitôt. Seuls les messages confirmés comptent comme dits.
- Un connecteur qui n’a pas interrogé la boîte d’envoi depuis 90 secondes est considéré comme absent, et rien n’est mis en attente pour lui.
- Après un `404` avec `outbox_disabled`, attendez environ dix minutes avant la requête suivante.

## Parler en premier sans la boîte d’envoi

Votre propre planificateur peut engager une discussion privée : envoyez un événement `dm` avec `"proactive": true` et un nouveau `message_id`. Le texte est une indication destinée au personnage, comme « son examen avait lieu ce matin », de 500 caractères au maximum ; il n’est pas enregistré comme les mots de la personne. Le personnage peut se taire. L’indication compte dans `PROACTIVE_DM_COOLDOWN_S`. Dans un groupe, ce champ n’a aucun effet.

## Erreurs

Une erreur renvoie `{"error": "...", "code": "..."}`. Le `code` est stable ; la phrase peut changer.

| Statut | `code` | Cause |
|---|---|---|
| 400 | `invalid_schema` | Un champ manque ou est erroné, ou le corps est destiné à l’autre point d’accès ; `error` l’indique |
| 400 | `client_disconnected` | L’appelant a fermé la connexion pendant l’envoi |
| 403 | `unauthenticated` | `CONNECTOR_TOKEN` n’est pas défini, et l’appelant se trouve sur un autre ordinateur |
| 403 | `non_local_request` | `CONNECTOR_TOKEN` n’est pas défini, et la requête est passée par un navigateur, un proxy ou un autre nom d’hôte |
| 403 | `invalid_envelope` | Jeton ou signature erronés, en-tête manquant, horloges à plus de cinq minutes d’écart, ou nonce déjà utilisé |
| 403 | `forbidden` | `/health/details` : le jeton manque ou est erroné |
| 403 | `stale_event` | `sent_at` s’écarte de plus de `CONNECTOR_MAX_EVENT_AGE_S`, ou est en millisecondes |
| 404 | `outbox_disabled` | La boîte d’envoi ou le personnage est désactivé |
| 408 | `body_timeout` | La réception du corps a pris plus de 30 secondes |
| 413 | `body_too_large` | Plus de `SERVER_MAX_BODY_BYTES`, en général à cause d’une image |
| 429 | `capacity_exceeded` | Trop de requêtes simultanées ; attendez la durée indiquée par `Retry-After` |

## Autres points d’accès

- `GET /health` répond `{"status": "ok", "agent_enabled": true}`. False signifie qu’aucune clé de modèle n’est définie ou que les réponses sont désactivées. `GET /health/details` est décrit dans [Exposer les points d’accès](deploy.fr.md#exposer-les-points-daccès).
- `/api/dashboard/` sert à la page et à `personagent memory` sur le même ordinateur. Il demande le jeton de `runtime/dashboard.token` et n’est pas une interface publique ; sa forme peut changer à chaque version. Pour les scripts, utilisez `personagent memory list --json`.

## Scripts de `tools/`

Ces scripts s’adressent aux personnes qui travaillent à partir d’un clone. L’en-tête de chaque fichier en explique l’utilisation.

| Script | Rôle | Requêtes au modèle |
|---|---|---|
| `behavior_eval.py` | Mesure quand le personnage prend la parole, sa fidélité à sa fiche, l’apprentissage et la mémoire, sur les cas de `tools/evals/`. Les suites `persona` et `learning` demandent un second modèle comme évaluateur (`BENCH_JUDGE_MODEL`) | Nombreuses ; aucune avec `--suite memory` |
| `import_stickers_folder.py` | Ajoute un dossier d’images à la bibliothèque d’autocollants | Une par image ; aucune avec `--no-tag` ou `--dry-run` |
| `bootstrap_from_history.py` | Recueille les autocollants et les longueurs de message des groupes QQ par NapCat | Aucune |
| `sticker_holdout_eval.py` | Compare le choix des autocollants à vos propres étiquettes | Plusieurs par image |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | Essaient de bout en bout un paquet installé, la page, la fenêtre de l’application et l’image Docker | Aucune |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | Traductions manquantes, notes d’une version, icône de l’application, poses des personnages | Aucune |
