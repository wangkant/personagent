# Guide d’utilisation

[English](guide.md) | [简体中文](guide.zh-CN.md) | [繁體中文](guide.zh-TW.md) | [日本語](guide.ja.md) | [한국어](guide.ko.md) | [Español](guide.es.md) | Français | [Deutsch](guide.de.md) | [Português (Brasil)](guide.pt-BR.md) | [Русский](guide.ru.md)

- [Installation et première ouverture](#installation-et-première-ouverture)
- [Le personnage](#le-personnage)
- [Discuter avec lui](#discuter-avec-lui)
- [Mémoire](#mémoire)
- [Messageries](#messageries)
- [Prise de parole](#prise-de-parole)
- [Images, recherche et autocollants](#images-recherche-et-autocollants)
- [Coûts et modèles](#coûts-et-modèles)
- [Confidentialité et consentement](#confidentialité-et-consentement)
- [Sauvegarde et changement d’ordinateur](#sauvegarde-et-changement-dordinateur)
- [Mise à jour et désinstallation](#mise-à-jour-et-désinstallation)
- [Dépannage](#dépannage)
- [Commandes du terminal](#commandes-du-terminal)

Pour exécuter personagent sur un serveur ou un NAS, ou dans Docker, lisez aussi le [guide de déploiement](deploy.fr.md).

<a id="installation-et-dossier-personagent"></a>

## Installation et première ouverture

Vous n’avez rien à installer au préalable. Ouvrez un terminal, collez une seule ligne et appuyez sur Entrée. Sous Windows, appuyez sur la touche Windows, saisissez `PowerShell` et appuyez sur Entrée pour l’ouvrir ; sous macOS, ouvrez Terminal dans Applications > Utilitaires.

Windows :

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS et Linux :

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

L’installation prend quelques minutes. personagent s’ouvre ensuite ; vous pourrez le rouvrir comme suit :

| Système | S’ouvre dans | Pour le rouvrir |
|---|---|---|
| Windows | sa propre fenêtre | l’icône sur le Bureau ou dans le menu Démarrer |
| macOS | le navigateur | `personagent.command` sur le Bureau |
| Linux | le navigateur | personagent dans le menu des applications |

Si `raw.githubusercontent.com` est injoignable, remplacez `https://raw.githubusercontent.com/wangkant/personagent/main/` par `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`. En Chine continentale, le programme d’installation utilise automatiquement des miroirs.

Autres modes d’installation :

| Vous disposez de | Commande |
|---|---|
| Python 3.10 ou version ultérieure | `python -m pip install personagent`, puis `personagent`. Sous macOS et Linux, la commande est `python3`. |
| pipx | `pipx install personagent`, puis `personagent` |
| [uv](https://docs.astral.sh/uv/) | `uvx personagent` le lance sans l’installer |
| Windows, sans terminal | Téléchargez **Source code (zip)** depuis la [dernière version](https://github.com/wangkant/personagent/releases/latest), décompressez-le dans un dossier que vous garderez, puis double-cliquez sur `start.bat` |

Pour disposer d’une fenêtre séparée sous macOS et Linux, installez l’extra `app`, par exemple avec `uv tool install --python 3.12 "personagent[app]"`.

À la première ouverture, la page vous demande trois choses :

1. **Langue.** La langue de la page et, dans un premier temps, celle du personnage.
2. **Personnage.** Choisissez un personnage prêt à l’emploi, décrivez le vôtre en une ou deux phrases, ou importez une carte de personnage. Tout peut être modifié par la suite.
3. **Modèle.** Le modèle de langage qui rédige les réponses. Pour les modèles gratuits d’OpenRouter, connectez-vous à OpenRouter dans le navigateur. Pour un autre service, créez-y un compte puis une clé API (une sorte de mot de passe destiné aux programmes), et collez-la ; **Obtenir une clé** ouvre la page correspondante. De nombreux services demandent de créditer d’abord le compte d’une petite somme. Ollama et LM Studio sont proposés lorsqu’ils sont en cours d’exécution sur l’ordinateur.

Le personnage démarre avec l’application et répond dans toutes les messageries connectées tant que l’application est ouverte.

- Sous Windows, il peut continuer après la fermeture de la fenêtre et démarrer avec l’ordinateur : ce sont les options **Rester en arrière-plan** et **Lancer au démarrage de l’ordinateur** dans **Réglages > Général**.
- Sous macOS et Linux, personagent s’exécute dans la fenêtre du terminal, qui doit rester ouverte. L’onglet du navigateur peut être fermé. Pour vous passer du terminal, voir [Le maintenir en fonctionnement](deploy.fr.md#le-maintenir-en-fonctionnement).

Pour quitter, sélectionnez **Quitter** dans le menu **Plus d’options** en haut à droite.

personagent tient en une seule page, affichée dans sa propre fenêtre ou dans votre navigateur. Elle comporte cinq vues :

| Vue | Contenu |
|---|---|
| **Discussions** | Votre discussion avec le personnage, ainsi que tous les groupes et toutes les discussions privées des messageries connectées |
| **Contacts** | Les souvenirs du personnage sur chaque personne |
| **Personnage** | Profil, prise de parole, mémoire, notes de contexte et cartes de personnage |
| **Messageries** | Connexion des messageries |
| **Réglages** | Modèle, réponses, accès, général, données |

![La vue Discussions : la liste des discussions avec une demande en tête, un groupe ouvert avec une ligne qui indique pourquoi le personnage n’a pas répondu, et, à droite, un résumé et les souvenirs du personnage](pictures/page-chats.fr.webp)

## Le personnage

**Personnage > Profil** réunit ce qui définit le personnage :

- **Nom.** C’est aussi le nom par lequel on l’appelle dans un groupe. S’il change, le personnage garde tout ce qu’il a appris.
- **Image.** Elle apparaît dans la page et sur les cartes de personnage, mais pas dans les messageries. La vôtre peut être un fichier PNG, JPEG ou WebP de 2 Mo au maximum.
- **Langue.** Elle est indépendante de celle de la page. Dans une discussion, le personnage écrit dans la langue de cette discussion.
- **Fiche du personnage.** Le texte qui le décrit : qui il est, ce qu’il aime, comment il écrit. Elle compte 16 000 caractères au maximum. Elle est envoyée en entier au modèle à chaque réponse ; une fiche courte coûte donc moins cher. Des habitudes concrètes et quelques lignes écrites comme le personnage les écrirait ont plus d’effet qu’une liste de qualités.

**Rédiger à partir d’une description** crée un projet de fiche à partir d’une ou deux phrases, au moyen d’une requête au modèle. Rien ne change tant que vous n’avez pas enregistré. Les modifications s’appliquent dès le message suivant.

![Le profil d’un personnage : nom, image, langue et fiche](pictures/page-character.fr.webp)

**Changer de personnage** remplace la fiche. Les souvenirs sur les personnes et les discussions sont conservés ; ce que le personnage a dit à son propre sujet et ce qu’il a appris des corrections est mis de côté, puis rétabli si vous revenez à lui. Lorsqu’une mise à jour améliore un personnage prêt à l’emploi, la nouvelle version vous est proposée ; une fiche que vous avez modifiée reste intacte.

### Notes de contexte

Les notes de contexte, dans **Personnage > Plus**, sont des informations que le personnage n’utilise que lorsque le sujet est abordé : des lieux, des personnes ou l’histoire de son univers, par exemple. Chaque note comporte des mots-clés et un texte. Lorsqu’un mot-clé apparaît dans les messages récents, le personnage reçoit le texte, pour cinq notes au maximum à la fois. Une note **Toujours active** accompagne chaque réponse, sans mot-clé. Les fichiers World Info de SillyTavern peuvent être importés.

### Cartes de personnage

**Personnage > Plus** lit aussi les cartes de personnage de SillyTavern et de programmes similaires, aux formats PNG, JSON et CHARX. Un aperçu présente le nom, la fiche, les notes de contexte, les dialogues d’exemple et l’image ; vous choisissez les éléments à reprendre. De nombreuses cartes demandent une narration ou des actions entre astérisques. Supprimez ces consignes dans l’aperçu si le personnage doit écrire comme une personne dans une discussion.

Votre propre personnage peut être enregistré sous forme de carte PNG ou JSON à partager. La carte ne contient ni clés, ni souvenirs, ni noms des personnes avec qui il discute.

## Discuter avec lui

Écrivez dans **Discussions**, dans la discussion qui porte le nom du personnage, ou dans n’importe quelle messagerie connectée. Il répond par un ou plusieurs messages courts, et une seule fois si vous lui en envoyez plusieurs à la suite. Lorsque [**Lire les images**](#images-recherche-et-autocollants) est activé, vous pouvez aussi envoyer des images dans la page.

Les discussions des messageries connectées se lisent aussi dans la page, aussi loin que remonte [l’historique des discussions](#portée-des-souvenirs). Pour participer à l’une d’elles, écrivez dans sa messagerie. Là où le personnage s’est tu, une ligne en donne la raison, par exemple « Pas de réponse : message destiné à d’autres » ; sélectionnez-la pour lire l’explication complète.

Le menu **Plus d’options** d’une discussion ouverte propose :

| Action | Effet |
|---|---|
| **Nouvelle discussion** | Reprend à zéro votre propre discussion. Les souvenirs sont conservés, et la discussion précédente reste affichée au-dessus tant que l’historique la conserve. |
| **Mettre en sourdine** | Dans un groupe : le personnage n’y répond pas et n’en retient rien |
| **Oublier cette discussion** | Supprime son historique et les souvenirs qui en proviennent ; voir [Lui faire oublier](#lui-faire-oublier) |

Vous pouvez parler au personnage avec vos propres mots. Pour être certain qu’il retienne ou oublie quelque chose, utilisez les [commandes de mémoire](#commandes-de-mémoire).

Si quelqu’un lui demande sérieusement s’il est une IA, il répond oui. Lorsque quelqu’un parle de suicide ou d’automutilation, il ne prend pas ces propos à la légère et indique où trouver de l’aide.

### Corrections

Corrigez-le comme vous corrigeriez une personne, en citant son message ou en l’appelant par son nom :

```text
Alex :  Nova, le déploiement a encore planté
Nova :  regarde d'abord les logs, puis reviens à la version d'avant
Alex :  Nova, je voulais juste râler
Nova :  je comprends. pas terrible comme fin de journée
Alex :  haha c'est clair
```

Alex a dit ce qui n’allait pas, puis a accepté la seconde réponse : il fallait ces deux réactions. Le personnage sait désormais, dans cette discussion, comment répondre à Alex. Une correction prend effet selon les règles suivantes :

| Situation | Résultat |
|---|---|
| La personne à qui il répondait a dit ce qui n’allait pas ou a accepté la seconde réponse, et une autre réaction dans la même discussion va dans le même sens | La correction est désormais appliquée dans cette discussion |
| Les réactions se contredisent ou ne sont pas claires | Le personnage décide et consigne sa raison |
| Il n’y a que des rires, ou des remarques d’autres participants | Rien de nouveau n’est appris |
| Aucune nouvelle réaction n’arrive dans les 30 jours | La correction est mise de côté |

**Personnage > Mémoire** affiche ce qu’il a appris. **Ne plus utiliser** écarte définitivement un élément. Dans **Réglages > Données > Options de mémoire**, **Apprendre des corrections** peut être limité à vos propres corrections ou désactivé.

## Mémoire

Le personnage retient plus que les derniers messages : ce que les personnes lui ont dit et ce qui compte pour elles, depuis quand il les connaît et comment ils s’entendent, ce qui s’est passé dans chaque discussion, et ce qu’il a dit de sa propre vie. Il met de temps en temps de l’ordre dans ses souvenirs, ce qui prend quelques requêtes au modèle par jour.

| Où | Contenu |
|---|---|
| **Contacts** | Pour vous et pour chaque autre personne, ce que le personnage a retenu et la relation qu’il entretient avec elle |
| **Discussions**, à côté d’une discussion ouverte | Un résumé et les souvenirs issus de cette discussion |
| **Personnage > Mémoire** | Ce qu’il a dit à son propre sujet et ce qu’il a appris des [corrections](#corrections) |

![La vue Contacts : une personne et les souvenirs du personnage à son sujet](pictures/page-people.fr.webp)

Placez le pointeur sur un souvenir pour le corriger ou le supprimer ; sur un écran tactile, ouvrez son menu. Un souvenir supprimé figure au même endroit, sous **Supprimés récemment**, d’où il peut être restauré.

### Commandes de mémoire

Elles fonctionnent dans toutes les discussions, commencent par le nom du personnage ou par une mention, et n’utilisent aucune requête au modèle :

| Dites | Effet |
|---|---|
| `Nova, retiens que Sam est végétarien` | Crée un souvenir |
| `Nova, oublie végétarien` | Supprime tous les souvenirs qui correspondent à ces mots, ainsi que les lignes de l’historique dont ils proviennent. Un souvenir qui dit le contraire est conservé. Si aucun souvenir ne correspond clairement, le personnage demande lequel est visé. |
| `Nova, tu te souviens de quoi ?` | Énumère les souvenirs que vous avez le droit de consulter |
| `Nova, qu'est-ce que tu as appris ?` | Indique ce qui a été corrigé ou apprécié dans cette discussion |

Un souvenir peut être consulté et effacé par la personne qu’il concerne, par celle qui l’a confié et par vous, en tant qu’[administrateur](#qui-peut-lui-parler). Un souvenir qui ne concerne personne en particulier peut être consulté par tout le groupe.

Les commandes fonctionnent dans les dix langues ; le guide de chaque langue les énumère.

### Portée des souvenirs

| Ce qui est dit | Est connu dans |
|---|---|
| En privé | cette discussion privée. Ce que vous dites en tant qu’administrateur est également connu dans vos discussions privées des autres messageries. |
| Dans un groupe, au sujet d’une personne | ce groupe et les discussions privées avec cette personne |
| Dans un groupe, au sujet du groupe | ce groupe |

Dans **Réglages > Données > Options de mémoire**, **Partager entre les groupes** permet d’utiliser dans d’autres groupes ce que le personnage a appris sur une personne dans l’un d’eux.

Les mots de passe, les codes à usage unique, les numéros de carte bancaire et les numéros de pièce d’identité ou de compte reconnaissables ne sont pas enregistrés comme souvenirs. Les messages eux-mêmes, c’est-à-dire l’historique des discussions, sont conservés pendant la durée choisie sous **Conserver les discussions** dans **Réglages > Données**, 30 jours par défaut ; avec **Ne pas conserver**, aucun n’est gardé.

### Lui faire oublier

| Action | Ce qui disparaît | Restauration possible |
|---|---|---|
| Supprimer un souvenir dans **Contacts**, à côté d’une discussion ouverte ou dans **Personnage > Mémoire** | Ce souvenir | Pendant 24 heures, au même endroit, sous **Supprimés récemment** |
| Dire `Nova, oublie …`, voir [Commandes de mémoire](#commandes-de-mémoire) | Les souvenirs correspondants et les lignes dont ils proviennent | Non |
| **Oublier cette discussion** dans le menu **Plus d’options** de la discussion | L’historique de la discussion et tous les souvenirs qui en proviennent. L’approbation et ce que le personnage a appris des corrections sont conservés. | Non |
| **Oublier cette personne** dans **Contacts** ; non proposé pour vous-même | Tous les souvenirs à son sujet, sa discussion privée et ses messages dans les groupes. Ce que d’autres ont écrit à son sujet est conservé, de même que son autorisation de discuter et ce que le personnage a appris des corrections. | Non |
| **Effacer la mémoire** dans **Réglages > Données** | Tous les souvenirs et tout l’historique des discussions ; voir [Sauvegarde et changement d’ordinateur](#sauvegarde-et-changement-dordinateur) | Les souvenirs, à partir de la sauvegarde enregistrée au préalable |

Les messages présents dans les messageries ne sont pas modifiés. Ce que le personnage a supprimé de lui-même peut être restauré pendant 30 jours.

<a id="le-placer-dans-une-discussion"></a><a id="ponts-que-vous-exécutez-vous-même"></a>

## Messageries

Ouvrez **Messageries**, choisissez une messagerie et suivez les étapes affichées dans la page ; **Toutes les messageries** présente la liste complète. personagent vérifie auprès de la messagerie ce que vous saisissez et indique aussitôt si la connexion fonctionne. Sauf pour QQ et WeChat, où il suffit de scanner un code, utilisez un compte créé pour le bot, et non le vôtre.

| Messagerie | Ce qu’il vous faut | Remarques |
|---|---|---|
| QQ | QQ sur mobile, pour scanner le code | Crée un bot officiel, visible dans QQ sur mobile sous Contacts > Bots. Tant que QQ ne l’a pas certifié, il ne peut rejoindre que les groupes dont vous êtes propriétaire ou administrateur. Dans un groupe, il ne reçoit que les messages qui le mentionnent, tant que le propriétaire du groupe ne l’a pas sélectionné dans la liste des membres et autorisé à tout recevoir. |
| WeChat | WeChat, pour scanner le code | Connecte un bot distinct à votre WeChat ; vos propres discussions ne sont pas concernées. Discussions privées uniquement. |
| Telegram | Un jeton de bot de [@BotFather](https://t.me/BotFather) | Pour que le personnage puisse lire tous les messages d’un groupe, envoyez `/setprivacy` à BotFather, choisissez **Disable**, puis ajoutez de nouveau le bot au groupe |
| Discord | Un jeton de bot du [Developer Portal](https://discord.com/developers/applications) | Activez-y Message Content Intent |
| Slack | Deux jetons | Le lien affiché dans la page crée l’application avec les autorisations nécessaires |
| KOOK, DingTalk, Feishu / Lark, bot IA WeCom, Mattermost, Misskey | Une ou deux valeurs fournies par la messagerie | Pour Lark, le service international, modifiez aussi l’adresse du serveur dans la page |
| Matrix | Un compte pour le bot et votre propre identifiant Matrix | Uniquement des salons sans chiffrement de bout en bout. Element sur ordinateur permet d’en créer un. |
| Twitch | Un compte Twitch pour le personnage et une application Twitch gratuite | Chaînes uniquement, pas de chuchotements |
| IRC, Zulip, VK, Stoat | Une à quatre valeurs fournies par la messagerie | |
| Application WeCom, compte officiel WeChat, QQ (webhook) | Une adresse publique | Voir le [guide de déploiement](deploy.fr.md#plateformes-qui-demandent-une-adresse-publique-ou-un-autre-logiciel) |
| OneBot v11, Satori | Un programme qui utilise ce protocole, en cours d’exécution | Voir la même section |

Sur Twitch et IRC, le personnage n’envoie que du texte. personagent connecte lui-même QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK et Stoat. Pour les autres messageries, il télécharge [AstrBot](https://github.com/AstrBotDevs/AstrBot) la première fois et l’exécute en arrière-plan. Si vous exécutez déjà un AstrBot, celui-ci peut être utilisé à la place ; voir [Avec un AstrBot que vous exécutez déjà](deploy.fr.md#avec-un-astrbot-que-vous-exécutez-déjà).

Exemple avec Telegram :

1. Dans Telegram, ouvrez [@BotFather](https://t.me/BotFather), envoyez `/newbot` et choisissez un nom et un nom d’utilisateur. BotFather vous envoie un jeton.
2. Dans **Messageries > Telegram**, collez le jeton et sélectionnez **Connecter**.
3. Dans Telegram, ouvrez votre nouveau bot et envoyez-lui un message. Il répond par un code.
4. En haut de **Discussions**, ouvrez la demande, sélectionnez **C’est mon compte** et saisissez le code. Le personnage répond à partir de votre message suivant.

### Qui peut lui parler

Par défaut, le personnage ne répond qu’aux personnes et aux groupes que vous avez approuvés. Une personne qui lui écrit en privé reçoit un code, et sa demande apparaît en haut de **Discussions**. Dans un groupe, la demande est créée lorsque quelqu’un s’adresse au personnage ; celui-ci indique alors que le groupe n’est pas encore approuvé, sans envoyer de code. Les chaînes et les canaux que vous saisissez pour Twitch et IRC sont considérés comme approuvés. Une demande expire au bout de trois jours ; le message suivant en crée une nouvelle.

| Choix | Effet |
|---|---|
| **Approuver** | Le personnage répond dans cette discussion à partir du message suivant |
| **Refuser** | Il ne répond pas, et la discussion ne peut pas faire de nouvelle demande tant que vous n’annulez pas ce refus dans **Réglages > Accès** |
| **C’est mon compte** | Pour votre propre compte. Saisissez le code reçu dans cette discussion et vous devenez l’administrateur dans cette messagerie : le personnage sait que c’est vous, et vous pouvez lui faire oublier n’importe quel souvenir. |

Si vous désactivez **Approbation des nouvelles discussions** pour une messagerie dans **Messageries**, le personnage y répond à toutes les personnes qui peuvent joindre le bot, et chacun de leurs messages peut coûter une requête au modèle. La **Liste d’autorisation**, dans **Réglages > Accès**, limite alors ses réponses aux groupes et aux personnes que vous y inscrivez. Le nom que le personnage vous donne, votre relation et vos propres comptes se trouvent dans **Contacts**, sous votre nom ; **Modifier vos informations** permet de les changer.

## Prise de parole

Dans une discussion privée, le personnage répond à chaque message. Dans un groupe, il répond lorsqu’il est mentionné, cité ou appelé par son nom ; sinon, il lit la conversation et se demande de temps en temps s’il doit intervenir. **Personnage > Prise de parole** propose deux réglages :

| Réglage | Choix |
|---|---|
| **Dans les groupes** | La fréquence à laquelle il envisage d’intervenir : **Souvent**, **Parfois**, **Rarement** ou **N’intervient jamais** ; dans ce dernier cas, il répond uniquement aux messages qui lui sont adressés. Par défaut : **Parfois**, soit tous les 30 messages environ. |
| **Écrit en premier** | S’il engage la conversation, pour prendre des nouvelles d’un projet dont vous avez parlé ou parce que vous n’avez pas discuté depuis un moment : **Jamais**, **À vous** ou **À tout le monde**, c’est-à-dire dans toutes les discussions approuvées. Par défaut : **À vous**. |

Entre 2 h et 7 h, il intervient beaucoup plus rarement. Il écrit en premier au maximum une fois par jour à chaque personne et toutes les trois heures dans un groupe, jamais entre 23 h et 8 h, et il attend une réponse avant de recommencer. **À vous** suppose une discussion privée dans laquelle vous êtes l’administrateur ; celle de la page suffit. Ces horaires suivent le fuseau horaire du personnage ; si ce n’est pas celui de votre ordinateur, choisissez-le dans **Réglages > Réponses**.

Pour le faire taire :

| Pour arrêter | Action |
|---|---|
| toutes les réponses | **Mettre en pause** dans le menu **Plus d’options** en haut à droite. La pause dure jusqu’à ce que vous sélectionniez **Démarrer**, même si personagent est fermé entre-temps. |
| les réponses dans un groupe | **Mettre en sourdine** dans le menu **Plus d’options** du groupe |
| les interventions spontanées dans les groupes | **N’intervient jamais** dans **Personnage > Prise de parole** |

## Images, recherche et autocollants

| Fonction | Par défaut | Où la modifier |
|---|---|---|
| Recherche web | Activée, avec DuckDuckGo et d’autres moteurs de recherche, sans clé | **Réglages > Modèle > Autres options**. Une clé [Tavily](https://tavily.com) gratuite la rend plus fiable. |
| Lecture des images | Désactivée | **Lire les images**, au même endroit. Il faut un modèle capable d’analyser des images. |
| Émojis et longueur des messages | Aucun émoji ; messages de la longueur habituelle dans une discussion | **Réglages > Réponses** |
| Autocollants | Il recueille les autocollants que les personnes envoient, détermine ce qu’ils expriment et les utilise lorsqu’ils conviennent | Supprimez ceux dont vous ne voulez pas dans `stickers`, dans le dossier personagent que **Réglages > Général** permet d’ouvrir |

Tant que la lecture des images est désactivée, le personnage sait qu’une image a été envoyée et dit qu’il ne peut pas la voir. D’un message vocal, il sait seulement qu’il a été envoyé, sauf si la messagerie en fournit le texte.

## Coûts et modèles

personagent est gratuit. Vous payez directement au service l’utilisation de son modèle.

| Service | Coût |
|---|---|
| OpenRouter, modèles gratuits | Gratuit, avec un compte. 50 requêtes par jour et 20 par minute ; 1 000 par jour après l’achat de 10 dollars américains de crédit. Certaines des entreprises qui les fournissent conservent ce qu’elles reçoivent. |
| Zhipu GLM, `glm-4.7-flash` | Gratuit, avec un compte |
| Ollama, LM Studio | Gratuit. Le modèle s’exécute sur votre ordinateur et rien n’en sort. Un petit modèle s’exprime nettement moins bien. |
| OpenRouter (modèles payants), DeepSeek, SiliconFlow, Alibaba Qwen, Moonshot Kimi, Volcengine Doubao, OpenAI, Google Gemini | Tarifs du service |
| Tout autre service compatible OpenAI | Tarifs du service. Choisissez-le dans **Réglages > Modèle** et saisissez-y son adresse. |

La façon dont le personnage s’exprime dépend du modèle plus que de tout le reste. S’il paraît guindé ou oublie sa fiche, essayez d’abord un modèle plus puissant.

Un message demande en général une ou deux requêtes. D’autres servent à décider s’il intervient, à évaluer une réaction à sa réponse, à faire une recherche et à mettre de l’ordre dans sa mémoire. **Réglages > Modèle > Utilisation** en affiche le nombre.

Pour dépenser moins :

- Choisissez un petit modèle bon marché comme **Modèle rapide** dans **Réglages > Modèle > Autres options**. Les réponses viennent toujours du modèle principal.
- Faites-le intervenir moins souvent dans les groupes.
- Gardez une fiche courte.
- Limitez les groupes dans lesquels il répond.

Un **Modèle de secours**, défini au même endroit, prend le relais lorsque le modèle principal ne répond pas.

## Confidentialité et consentement

personagent n’a pas de serveur. Tout ce qu’il conserve se trouve dans un seul dossier de votre ordinateur, le dossier personagent : `personagent` dans votre dossier utilisateur, ou le dossier décompressé si vous utilisez le ZIP des sources. **Réglages > Général** permet de l’ouvrir.

| Dans le dossier personagent | Contenu |
|---|---|
| `.env` | Les réglages, avec vos clés |
| `persona.txt`, `data/` | La fiche du personnage et ses notes de contexte |
| `runtime/` | La mémoire, l’historique des discussions, les journaux |
| `platforms/` | Les connexions aux messageries |
| `stickers/`, `backups/` | Les autocollants recueillis, les sauvegardes |

Ne partagez pas ce dossier : il contient des clés et de vraies conversations.

Ce qui quitte votre ordinateur :

| Destinataire | Contenu |
|---|---|
| Les messageries | Les messages du personnage |
| Votre service de modèle | Les messages de la discussion, la fiche du personnage et les souvenirs nécessaires à la réponse |
| Votre modèle de secours et votre modèle pour les images, si vous en avez défini | La même chose, ainsi que les images |
| Les moteurs de recherche ou Tavily | Les mots recherchés, lorsqu’il fait une recherche |
| Les sites web dont le lien figure dans un message | La demande de la page, pour en lire le titre |
| pypi.org | Une fois par jour, une demande pour savoir si une nouvelle version existe. **Recherche quotidienne de mises à jour** dans **Réglages > Général** permet de la désactiver. |

Informez les personnes avec qui le personnage discute qu’il s’agit d’un bot dont les messages sont transmis à un service de modèle, et demandez leur consentement avant de l’ajouter à un groupe. Le [guide de déploiement](deploy.fr.md#quel-compte-utilise-le-bot) présente les règles des messageries et les mesures qu’elles peuvent prendre à l’égard d’un compte.

## Sauvegarde et changement d’ordinateur

**Réglages > Données** permet d’enregistrer une sauvegarde : un seul fichier qui contient les réglages et les clés, le personnage, sa mémoire, les autocollants, les connexions aux messageries et les derniers messages de chaque discussion, mais ni l’historique complet des discussions ni les journaux. Vous choisissez entre le Bureau, le dossier Documents et `backups` dans le dossier personagent. Toute personne qui possède ce fichier peut utiliser vos comptes ; gardez-le donc pour vous.

Pour passer à un autre ordinateur :

1. Sur l’ancien, enregistrez une sauvegarde et quittez personagent ; un même bot ne peut pas être connecté à deux endroits à la fois.
2. Copiez la sauvegarde, sans en changer le nom, sur le Bureau ou dans le dossier Documents du nouvel ordinateur.
3. Installez-y personagent et sélectionnez **Restaurer une sauvegarde** à la première étape de la configuration.

Si la configuration est déjà terminée, restaurez la sauvegarde dans **Réglages > Données** ; elle remplace ce qui s’y trouve.

**Réglages > Données** permet aussi d’effacer ces données. Une sauvegarde est enregistrée avant chacune de ces actions :

| Choix | Supprime | Conserve |
|---|---|---|
| **Effacer la mémoire** | Les souvenirs, ce qu’il a appris et tout l’historique des discussions | Les réglages, le personnage, les messageries, les approbations, les autocollants |
| **Tout supprimer** | Tout cela, ainsi que les réglages, les clés, le personnage, les connexions aux messageries et les approbations | Les autocollants, les notes de contexte, les sauvegardes |

<a id="désinstaller-personagent"></a><a id="mettre-à-jour-et-désinstaller-selon-la-voie-dinstallation"></a>

## Mise à jour et désinstallation

Lorsqu’une nouvelle version est disponible, le menu **Plus d’options** en haut à droite l’indique, et **Mettre à jour** dans **Réglages > Général** l’installe : personagent se ferme pendant une minute environ, puis se rouvre. Ce bouton n’existe pas avec uvx, le ZIP des sources, Docker ou un service. Pour procéder manuellement :

| Mode d’installation | Mise à jour | Suppression du programme |
|---|---|---|
| Le programme d’installation en une ligne | de nouveau la même ligne, ou `uv tool upgrade personagent` | `uv tool uninstall personagent` |
| pip | `python -m pip install -U personagent` | `python -m pip uninstall personagent` |
| pipx | `pipx upgrade personagent` | `pipx uninstall personagent` |
| uvx | `uvx personagent@latest` | rien n’est installé |
| Le ZIP des sources | Décompressez le nouveau ZIP et copiez son contenu dans l’ancien dossier, en remplaçant les fichiers existants ; vos propres fichiers sont conservés | supprimez le dossier, qui est aussi le dossier personagent |
| Docker | `docker compose pull && docker compose up -d` | `docker compose down` |

Quittez personagent avant la mise à jour. Vos réglages, le personnage et sa mémoire sont conservés.

Pour tout supprimer :

1. Si personagent démarre tout seul, exécutez `personagent service remove`.
2. Supprimez l’icône : sous Windows, exécutez `personagent shortcut --remove` ; sous macOS, supprimez `personagent.command` du Bureau ; sous Linux, supprimez `~/.local/share/applications/personagent.desktop`.
3. Quittez personagent et supprimez le programme avec la commande ci-dessus.
4. Supprimez le dossier personagent, ainsi que les sauvegardes enregistrées ailleurs.
5. Supprimez la clé auprès du service de modèle et le bot dans chaque messagerie.

Le programme d’installation a pu ajouter `uv` dans `~/.local/bin`. Si vous ne vous en servez pas par ailleurs, [supprimez-le comme l’indique sa documentation](https://docs.astral.sh/uv/getting-started/installation/#uninstallation).

## Dépannage

Commencez par **Lancer la vérification** dans **Réglages > Général**. Elle indique ce qui ne fonctionne pas et, le plus souvent, comment y remédier. Dans un terminal, `personagent doctor` fait de même.

| Ce que vous constatez | Ce qu’il faut faire |
|---|---|
| **Sans réponse** sous votre message | La raison figure à la suite. Clé refusée : saisissez-la de nouveau dans **Réglages > Modèle**. Crédit épuisé : rechargez le compte auprès du service. Limite atteinte : patientez ; la limite quotidienne d’OpenRouter est réinitialisée à minuit UTC. |
| Il est lent ou ses réponses sont étranges | Essayez un autre modèle |
| Il répond dans la page, mais pas dans une messagerie | Vérifiez que la messagerie est connectée dans **Messageries** et que la discussion n’attend pas d’approbation en haut de **Discussions** |
| Il ne répond pas dans un groupe | Appelez-le par son nom. La ligne affichée dans le groupe, sous **Discussions**, en donne la raison. Pour QQ, Telegram et Discord, vérifiez le réglage indiqué dans le tableau de la section [Messageries](#messageries). |
| Une messagerie affiche **Reconnexion en cours** | Elle est injoignable ; personagent continue d’essayer. En Chine continentale, Telegram et Discord nécessitent un proxy : définissez-le dans le système, ou avec `HTTPS_PROXY=http://host:port` dans `.env`, puis redémarrez. |
| Un code QR a expiré | personagent le remplace de lui-même |
| Il se trompe à votre sujet | Corrigez-le dans **Contacts** |
| Il s’est arrêté à la fermeture de la fenêtre | Sous Windows, activez **Rester en arrière-plan** dans **Réglages > Général**. Sous macOS et Linux, laissez la fenêtre du terminal ouverte. |
| Il ne démarre pas | Dans un terminal, `personagent` affiche la raison. Les journaux se trouvent dans `runtime/desktop`, dans le dossier personagent. `personagent doctor --fix` renomme les réglages des versions antérieures à la 1.0. |

Les journaux figurent également dans **Réglages > Général**. Sur un serveur, poursuivez avec [Quand le bot se tait](deploy.fr.md#quand-le-bot-se-tait).

Si cela ne suffit pas, [ouvrez un ticket](https://github.com/wangkant/personagent/issues/new/choose) avec le résultat de la vérification. Les clés n’y figurent pas ; relisez-le avant de le coller, et ne publiez pas de vraies conversations.

## Commandes du terminal

La page suffit pour l’utilisation quotidienne. Les commandes sont destinées aux terminaux et aux scripts ; `personagent <command> --help` affiche les options. Avec uvx, écrivez `uvx personagent` au lieu de `personagent`. `--home DIR` après une commande utilise un autre dossier personagent, par exemple pour un second personnage.

| Commande | Effet |
|---|---|
| `personagent` | Ouvre la page |
| `personagent init --terminal` | Demande le modèle et le personnage dans le terminal |
| `personagent chat` | Discussion dans le terminal, en privé avec `--dm`, sinon sous forme de petit groupe. Elle est tenue à l’écart de vos vraies discussions. |
| `personagent character import FILE`, `export FILE`, `draft "..."` | Cartes de personnage ; fiche rédigée à partir d’une description |
| `personagent connect <platform>` | Connecte une messagerie ; sans nom, affiche la liste |
| `personagent access` | Affiche les demandes des nouvelles discussions, permet d’y répondre et d’annuler une décision |
| `personagent memory` | Affiche, supprime et restaure les souvenirs |
| `personagent learned` | Affiche ce qu’il a appris des corrections et permet d’en écarter des éléments |
| `personagent doctor` | Vérifie la configuration |
| `personagent shortcut` | Recrée l’icône (Windows) |
| `personagent up`, `run`, `page password`, `service` | Pour les serveurs ; voir le [guide de déploiement](deploy.fr.md) |

<a id="le-mesurer"></a><a id="autres-logiciels"></a><a id="agents-de-code"></a><a id="assistants-de-programmation"></a>

Un clone du dépôt contient aussi des [scripts](connectors.fr.md#scripts-de-tools) pour évaluer le personnage et importer des autocollants.

Jusqu’à la version 1.6, personagent pouvait aussi être connecté à des assistants de programmation et servir d’API à d’autres logiciels. Ces deux fonctions n’existent plus. Une entrée restée dans un assistant se retire avec `personagent connect claude-code --remove`, de même pour `codex` et `dsh`.
