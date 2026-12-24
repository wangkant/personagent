# Connecteur Matrix

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | Français | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Ce connecteur fait entrer [personagent](https://github.com/wangkant/personagent) dans des salons Matrix et, par des [ponts mautrix](https://docs.mau.fi/bridges/), sur WhatsApp, Signal, Messenger, Instagram, Google Messages et d’autres réseaux. Les ponts sont des logiciels tiers que vous exécutez vous-même, sur un serveur d’accueil (homeserver) que vous contrôlez. personagent n’en a pas besoin pour les plateformes qu’il connecte depuis sa page locale.

personagent connecte aussi Matrix lui-même, sans ce connecteur : la vue **Messageries** de sa page locale, ou `personagent connect matrix`, demande l’adresse du serveur d’accueil, le mot de passe ou le jeton d’accès du compte du bot, et votre propre identifiant Matrix. Cette connexion intégrée ne lit que les salons sans chiffrement de bout en bout, et ne rejoint que les salons où vous invitez le bot depuis cet identifiant Matrix. Utilisez plutôt ce connecteur lorsque le bot doit lire des salons chiffrés, répondre dans les portails des ponts ou dans des salons où d’autres personnes l’invitent, ou suivre des listes d’autorisation de salons et de personnes.

Le connecteur est un petit processus autonome fondé sur [matrix-nio](https://github.com/matrix-nio/matrix-nio), qui prend en charge le chiffrement de bout en bout sans libolm. Il se connecte à un serveur d’accueil comme un utilisateur Matrix ordinaire, transmet chaque message des salons autorisés au `POST /v1/events` de personagent sous la forme d’un événement indépendant de la plateforme ([docs/connectors.fr.md](../../docs/connectors.fr.md)) et publie les réponses dans le salon. Il interroge aussi la boîte d’envoi de personagent ; les messages que le personnage écrit en premier, les questions de suivi et les messages d’excuse arrivent donc également dans Matrix.

## Fonctionnement

À la réception, pour chaque message d’un salon autorisé :

- L’événement utilise la plateforme `matrix` et les identifiants Matrix bruts ; personagent enregistre donc `matrix:@alex:example.org` et `matrix:!room:example.org`.
- Un salon est considéré comme une discussion privée lorsque le `m.direct` du bot l’indique, ou lorsqu’il compte exactement un membre en plus du bot et des utilisateurs de `MATRIX_IGNORE_USERS`. Une discussion privée est identifiée par la personne, un groupe par le salon. Un salon dont l’identifiant figure dans `MATRIX_GROUPS` est toujours un groupe.
- `addressed` vaut true lorsque le message mentionne le bot, répond à l’un de ses messages ou se trouve dans un fil ouvert sur l’un d’eux. Une mention est `m.mentions` ou, pour les clients trop anciens pour envoyer `m.mentions`, une pastille (pill) ou l’identifiant d’utilisateur du bot dans le texte.
- Une réponse contient l’expéditeur et le texte du message cité. Le connecteur les prend dans un cache des événements récents, ou récupère l’événement d’origine. Il retire le texte de repli que les anciens clients placent au début (`> <@alex:example.org> ...`) ; personagent n’attribue donc jamais à l’expéditeur les mots de quelqu’un d’autre.
- Les images et les autocollants de 4 Mo au maximum sont téléchargés, déchiffrés dans les salons chiffrés, puis transmis à personagent en binaire. Les messages vocaux, les vidéos, les fichiers et les images impossibles à télécharger sont envoyés comme segments `media` ; un fichier garde son nom. Pour une image plus volumineuse dans un salon sans chiffrement, l’aperçu du serveur d’accueil est envoyé.
- Les messages d’un salon parviennent à personagent dans l’ordre d’envoi. Un message envoyé après une image attend la fin du téléchargement de celle-ci. personagent peut néanmoins traiter plusieurs tours à la fois.
- L’horodatage est le `origin_server_ts` du serveur d’accueil.
- Le connecteur ignore les messages du bot lui-même, les messages `m.notice` (le type qu’envoient les bots), les modifications, les réactions, les messages de `MATRIX_IGNORE_USERS`, les messages en attente que renvoie la première synchronisation au démarrage et tout ce qui est plus ancien que `MATRIX_MAX_EVENT_AGE_S`, comme l’historique qu’un pont copie dans un nouveau salon.

À l’envoi :

- Les réponses sous forme de texte sont de type `m.text`. Lorsque personagent demande de mentionner quelqu’un dans un groupe, la réponse commence par une pastille et indique cette personne dans `m.mentions`. Toutes les autres réponses contiennent un `m.mentions` vide ; aucun client ne transforme donc un nom du texte en notification.
- Les réponses sous forme d’image sont téléversées, et chiffrées dans les salons chiffrés.
- Un indicateur de saisie s’affiche pendant que personagent traite un message privé ou un message adressé au bot.
- Un message d’un fil reçoit sa réponse dans ce fil.
- Dès que personagent prend la discussion en charge, le bot marque le message comme lu (`MATRIX_READ_RECEIPTS_ENABLED`). Par un pont, cela correspond à la confirmation de lecture sur l’autre réseau.
- Les envois de la boîte d’envoi vont au salon d’où la discussion est venue en dernier. Le `reply_handle` de l’événement est l’identifiant du salon.

## Installation

Il vous faut un personagent en cours d’exécution et un compte Matrix pour le bot. Créez un compte réservé au bot au lieu de partager celui d’une personne.

Le connecteur est un script de ce dépôt ; il demande donc une copie du dépôt (un clone, ou le ZIP de GitHub) et son propre environnement Python, car `matrix-nio` ne fait pas partie des dépendances de personagent. Dans un clone qui possède déjà le `.venv` de personagent, installez-le dans cet environnement :

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Si vous avez installé personagent depuis PyPI avec pip, ou si vous l’exécutez avec uvx, créez un environnement distinct à côté de la copie :

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Sous Windows, l’interpréteur est `.venv\Scripts\python.exe` ou `connector-venv\Scripts\python.exe`. Copiez ensuite le fichier de réglages :

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

Modifiez `integrations/matrix/.env` :

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

Démarrez ensuite le connecteur à côté de personagent, avec le même interpréteur :

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# ou : .venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

Invitez le bot dans un salon indiqué dans `MATRIX_GROUPS` : il le rejoint automatiquement. Dans Element, l’identifiant du salon se trouve dans les paramètres du salon, sous Avancé.

### Connexion au serveur

La connexion par mot de passe est la plus simple pour commencer. Le connecteur enregistre la session obtenue (identifiant d’utilisateur, identifiant d’appareil et jeton d’accès) dans `MATRIX_STORE_DIR/session.json` et la réutilise au démarrage suivant ; un redémarrage ne crée donc pas de nouvel appareil. Supprimez ce fichier pour vous connecter de nouveau.

Pour utiliser un jeton d’accès existant, définissez `MATRIX_ACCESS_TOKEN`. Le connecteur demande au serveur d’accueil à quel compte appartient le jeton. N’utilisez pas le jeton d’une session dont vous vous servez vous-même : la fermer déconnecterait aussi le bot.

Lorsque le serveur d’accueil déconnecte le bot (`M_UNKNOWN_TOKEN`), le connecteur s’arrête avec une erreur qui l’indique. Après une connexion par mot de passe, il suffit de le redémarrer pour qu’il se connecte de nouveau. Avec `MATRIX_ACCESS_TOKEN`, définissez d’abord un nouveau jeton. Après tout autre échec de synchronisation, il réessaie au bout d’un délai qui double chaque fois, jusqu’à une minute.

### Où personagent peut s’exécuter

Le protocole fixe la règle : `PERSONAGENT_URL` doit être une adresse de bouclage, ou une adresse HTTPS avec un `CONNECTOR_TOKEN` identique à celui de personagent. Sinon, le connecteur refuse de démarrer. Définissez le jeton des deux côtés avant de placer un proxy ou un tunnel devant personagent, même sur un seul ordinateur.

## Réglages

[.env.example](.env.example) énumère tous les réglages. Les éléments d’une liste sont séparés par des virgules et acceptent les caractères génériques ; `@*:example.org` correspond ainsi à tout un serveur. Une liste vide ne répond à personne. Un `*` seul correspond à tout le monde et marque l’événement `prefiltered: false`. Les réglages `ACCESS_GROUPS` et `ACCESS_DM_USERS` de personagent décident alors seuls, et une plateforme qui n’y figure pas est refusée.

| Réglage | Défaut | Signification |
|---|---|---|
| `MATRIX_GROUPS` | | Salons de groupe où répondre, par identifiant. `*` désigne tous les salons que le bot a rejoints. |
| `MATRIX_DM_USERS` | | Personnes qui peuvent parler au bot en privé. `*` désigne tout le monde. |
| `MATRIX_INVITE_FROM` | | Utilisateurs dont le bot accepte les invitations. Les invitations aux salons indiqués dans `MATRIX_GROUPS` et les invitations en privé de `MATRIX_DM_USERS` sont toujours acceptées. Les autres restent en attente. |
| `MATRIX_IGNORE_USERS` | | Ne reçoivent jamais de réponse et ne comptent pas comme membres lorsque le connecteur distingue une discussion privée d’un groupe. |
| `MATRIX_E2EE_ENABLED` | `false` | Chiffrement de bout en bout. Voir plus bas. |
| `MATRIX_TIMEOUT_S` | `420` | Durée maximale d’un tour. Gardez une valeur supérieure à 3 × le `LLM_TIMEOUT_S` de personagent. |
| `MATRIX_OUTBOX_ENABLED` | `true` | Interroge la boîte d’envoi de personagent. |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | Marque les messages comme lus dès que personagent prend la discussion en charge. |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | Les messages plus anciens, en secondes, sont ignorés. |

## Ponts vers WhatsApp, Signal, Messenger, Instagram et d’autres réseaux

Un pont mautrix se connecte à un autre réseau avec un compte de ce réseau et en reproduit les discussions dans des salons Matrix, appelés portails. Chaque personne de l’autre côté apparaît dans Matrix comme un utilisateur fantôme, par exemple `@whatsapp_4912345:example.org`. Lorsque le compte Matrix du bot est celui qui est connecté au pont, le personnage est présent sur ce réseau. Un contact WhatsApp écrit au numéro du personnage, le pont publie le message dans un salon portail, ce connecteur le transmet et la réponse revient par le même chemin.

| Réseau | Pont |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger, messages privés d’Instagram | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages (RCS et SMS par un téléphone Android) | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice, LinkedIn, messages privés de Twitter/X et de Bluesky, Google Chat, iMessage | Les autres [ponts mautrix](https://github.com/mautrix) |
| Telegram, Discord, Slack, Zulip, IRC | Des ponts existent, mais ces réseaux sont accessibles sans pont. personagent connecte lui-même Telegram, Discord, Zulip et IRC, et Slack par l’AstrBot qu’exécute sa page locale. |

Pour en installer un :

1. Exécutez un serveur d’accueil que vous contrôlez (Synapse, ou un autre serveur qui prend en charge les services applicatifs) et installez le pont en suivant [sa documentation](https://docs.mau.fi/bridges/). Donnez au compte du bot le niveau `user` dans les `permissions` du pont.
2. Connectez-vous à Element avec le compte du bot, ouvrez une discussion avec le bot du pont (par exemple `@whatsappbot:example.org`) et envoyez `login`. Associez le compte que le personnage utilisera sur le réseau. Pour WhatsApp, Signal et Google Messages, scannez le code QR avec le téléphone du personnage. Pour Messenger et Instagram, fournissez les identifiants de connexion Meta. Voir [Using bridges](https://docs.mau.fi/bridges/general/using-bridges.html) (en anglais).
3. Laissez le connecteur rejoindre les portails, et excluez les messages du pont lui-même :

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   La seconde entrée de `MATRIX_IGNORE_USERS` est l’utilisateur fantôme que le pont crée pour le numéro du personnage lui-même. Sans [double puppeting](https://docs.mau.fi/bridges/general/double-puppeting.html), un message saisi sur le téléphone du personnage arrive dans Matrix sous le nom de ce fantôme, et le bot se répondrait à lui-même. `MATRIX_GROUPS=*` transmet tous les portails de groupe où se trouve le bot ; personagent ne répond alors que dans les salons que son `ACCESS_GROUPS` contient sous la forme `matrix:!room:server`. Pour choisir les salons dans le connecteur, inscrivez leurs identifiants ici.

### Compte utilisé par le pont

- Le pont est un client non officiel du réseau, connecté avec un compte d’utilisateur ordinaire (un appareil associé ou une session web). Il n’utilise pas d’API pour les bots, et rien sur le réseau n’indique que ce compte est un bot.
- Le personnage a besoin de son propre compte, en général avec son propre numéro de téléphone, et le téléphone doit rester joignable. WhatsApp déconnecte les appareils associés lorsque le téléphone est hors ligne depuis environ deux semaines, et Google Messages ne fonctionne que tant que le téléphone Android est en ligne.
- Dans les discussions de groupe, le compte du personnage ressemble à celui de n’importe quel autre membre. Informez les personnes qu’elles s’adressent à un bot.
- Les réactions, les modifications, les suppressions, les sondages et les appels ne sont pas transmis à personagent.

### Conditions de chaque réseau

Lisez les conditions de chaque réseau avant de le connecter.

- [WhatsApp](https://www.whatsapp.com/legal/terms-of-service) classe l’envoi automatique de messages parmi les communications interdites, proscrit l’usage non personnel qu’il n’a pas autorisé et peut bannir les comptes concernés. Pour l’automatisation, la voie autorisée est WhatsApp Business Platform, qu’un pont n’utilise pas.
- [Signal](https://signal.org/legal/) interdit également l’envoi automatique de messages.
- [Facebook](https://www.facebook.com/terms.php) et [Instagram](https://help.instagram.com/581066165581870) interdisent l’accès automatisé sans l’autorisation de Meta, et Meta peut bloquer un compte qui se connecte depuis un client qu’il ne reconnaît pas.
- Google Messages relève des [conditions de Google](https://policies.google.com/terms) et de celles de votre opérateur mobile pour les SMS et les RCS ; ce dernier peut facturer ou limiter les messages automatisés.

Utilisez un compte réservé à cet usage, dont la perte serait acceptable, et uniquement dans des discussions où les personnes savent qu’elles s’adressent à un bot. Voir aussi [Quel compte utilise le bot](../../docs/deploy.fr.md#quel-compte-utilise-le-bot).

## Chiffrement de bout en bout

Avec `MATRIX_E2EE_ENABLED=false` (valeur par défaut), le bot ne lit que les salons non chiffrés. Dans un salon chiffré, il inscrit dans le journal qu’il ne peut pas déchiffrer le message, et il n’y envoie jamais de réponse en clair.

Avec `MATRIX_E2EE_ENABLED=true` :

- `MATRIX_STORE_DIR` (par défaut `runtime/` à côté du script, ignoré par git) contient les clés de l’appareil et le jeton de synchronisation. Conservez ce dossier. S’il est perdu, le bot devient un nouvel appareil, qui ne peut rien lire de ce qui a été chiffré auparavant.
- L’appareil doit rester le même d’un redémarrage à l’autre. Une connexion par mot de passe le conserve grâce à la session enregistrée. Avec un jeton d’accès, inscrivez dans `MATRIX_DEVICE_ID` l’appareil associé au jeton.
- Le bot partage ses clés avec tous les appareils du salon, vérifiés ou non. Il ne peut pas participer à une vérification interactive ; son appareil apparaît donc comme non vérifié. Il n’a ni sauvegarde des clés ni signature croisée.
- Un message dont la clé n’est pas arrivée est signalé dans le journal et ignoré, sans nouvelle tentative.
- Un pont mautrix peut chiffrer ses portails ([end-to-bridge encryption](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)). Le pont garde ces clés sur votre serveur ; la protection s’arrête donc là, et l’autre réseau achemine le message avec son propre chiffrement. Si votre pont chiffre les portails, activez `MATRIX_E2EE_ENABLED`.

## Tests

`tests/test_matrix_connector.py` simule le client Matrix et personagent ; il s’exécute donc sans matrix-nio et sans réseau :

```bash
python -m pytest tests/test_matrix_connector.py
```
