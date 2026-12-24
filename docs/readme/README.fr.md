<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent et ses sept personnages, côte à côte" width="100%">
</p>

<h3 align="center">Un agent qui se comporte comme une personne, sur toutes les plateformes que vous utilisez.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Licence : Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <strong>Français</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent fait entrer un personnage IA dans vos discussions : sur Telegram, Discord, Slack, WeChat, QQ et bien d’autres messageries, ou seul à seul avec vous sur votre ordinateur. Le personnage écrit des messages courts, comme le ferait une personne, se souvient des personnes à qui il parle et juge lui-même quand répondre.

personagent est gratuit et fonctionne sur votre propre ordinateur, avec le modèle de langage de votre choix ; certains modèles sont gratuits eux aussi. Le personnage répond tant que personagent est ouvert.

[**Installation**](#installation) | [Messageries](#messageries) | [Coût](#coût) | [Guide d’utilisation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md) | [Nouveautés](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (en anglais)

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.fr.webp" alt="Une discussion de groupe à propos des jeux de société du vendredi. Sam ne peut pas venir et ne dit pas pourquoi. Nova, le personnage, se souvient que Sam passe son permis de conduire pour la quatrième fois samedi matin, lui rappelle de penser aux rétroviseurs et promet de lui garder sa chaise." width="920">
</p>

## Il sait quand parler

Dans un groupe, il répond quand on s’adresse à lui et intervient quand il a quelque chose à dire. Le reste du temps, il se tait, et personagent vous en indique la raison. Personne d’autre ne la voit.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.fr.webp" alt="Deux moments d’une discussion de groupe. Chloé demande qui a le double des clés et Julien répond ; le personnage ne dit rien, et une ligne indique : « Pas de réponse : rien à ajouter ». Ensuite, le groupe vote entre « pain au chocolat » et « chocolatine » ; Julien choisit le premier mot, le personnage le second." width="920">
</p>

## Il se souvient des personnes

Ce qu’elles lui ont dit, depuis quand il les connaît et ce qu’elles ont prévu. Vous pouvez lire, corriger et supprimer ses souvenirs.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.fr.webp" alt="Ce que le personnage retient de Léna, chaque souvenir avec sa date ; parmi eux, une allergie aux cacahuètes. Dans la discussion, il lui déconseille donc le mafé." width="920">
</p>

## Sept personnages, ou le vôtre

Choisissez un personnage prêt à l’emploi, décrivez-en un en une phrase ou importez une carte de personnage. Si on lui demande sérieusement s’il est une IA, chaque personnage répond oui.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.fr.webp" alt="Les sept personnages prêts à l’emploi, chacun avec un court exemple de sa façon de parler : DeepSeek-chan, Claude-chan, GPT-chan, l’oreille attentive, la grande lectrice, le joueur et l’amie pince-sans-rire" width="920">
</p>

## Tout sur une seule page

Les discussions de toutes vos messageries, les contacts, le personnage et les réglages se trouvent sur une seule page, sur votre ordinateur. Le personnage est le même dans toutes les messageries et ne répond que dans les discussions que vous approuvez.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/page-chats.fr.webp" alt="La page de personagent : à gauche, les discussions de toutes les messageries ; au milieu, une discussion de groupe ouverte, avec une ligne qui indique pourquoi le personnage n’a pas répondu ; à droite, le personnage" width="920">
</p>

## Installation

Vous n’avez rien à installer au préalable. Une seule ligne de commande installe personagent et l’ouvre ; la même ligne sert ensuite à le mettre à jour.

**Windows :** appuyez sur la touche Windows, saisissez `PowerShell` et appuyez sur Entrée. Collez cette ligne, puis appuyez sur Entrée :

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS et Linux :** ouvrez un terminal (sous macOS, dans Applications > Utilitaires). Collez cette ligne, puis appuyez sur Entrée :

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Choisissez ensuite la langue, le personnage et le modèle, puis écrivez au personnage. Le guide présente les [autres modes d’installation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#installation-et-première-ouverture), et le guide de déploiement traite des [serveurs, des NAS et de Docker](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md#sur-un-serveur-un-nas-ou-dans-docker).

## Messageries

| Mode de connexion | Messageries |
|---|---|
| Scanner un code QR | QQ, WeChat (discussions privées) |
| Créer un bot dans la messagerie et coller une à quatre valeurs | Telegram, Discord, KOOK, Feishu / Lark, DingTalk, Slack, bot IA WeCom, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat |
| Disposer d’une adresse publique ou d’un autre logiciel | Application WeCom, compte officiel WeChat, QQ par webhook, OneBot v11, Satori |

Les développeurs peuvent [en connecter d’autres](https://github.com/wangkant/personagent/blob/main/docs/connectors.fr.md).

## Coût

personagent est gratuit. Le modèle est fourni par un service de votre choix, aux tarifs de ce service, et la qualité des conversations dépend surtout du modèle. Options gratuites :

- Les modèles gratuits d’OpenRouter : il suffit de se connecter, sans paiement ; 50 requêtes par jour, à raison d’une ou deux par message
- `glm-4.7-flash` de Zhipu GLM, avec un compte
- Ollama ou LM Studio sur votre propre ordinateur

DeepSeek, SiliconFlow, Qwen, Kimi, Doubao, OpenAI, Gemini et tout autre service compatible OpenAI conviennent également. La section [Coûts et modèles](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#coûts-et-modèles) indique ce qui utilise des requêtes.

## Confidentialité

Les réglages, la mémoire et les connexions restent dans un seul dossier de votre ordinateur ; personagent n’a pas de serveur. Le service de modèle que vous choisissez reçoit les messages que le personnage lit et ceux auxquels il répond. Lorsque le personnage cherche quelque chose, les moteurs de recherche reçoivent les termes recherchés ; si un message contient un lien, la page est ouverte pour en lire le titre. Une fois par jour, personagent demande à pypi.org si une nouvelle version existe ; vous pouvez désactiver cette recherche. Prévenez les personnes avec qui le personnage discute qu’il s’agit d’un bot, et demandez leur consentement : [Confidentialité et consentement](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#confidentialité-et-consentement).

## Documentation

| Document | Sujet |
|---|---|
| [Guide d’utilisation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md) | Installation, personnage, mémoire, messageries, dépannage |
| [Guide de déploiement](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md) | Serveurs, Docker, accès depuis d’autres appareils, tous les réglages |
| [Protocole des connecteurs](https://github.com/wangkant/personagent/blob/main/docs/connectors.fr.md) | Connexion d’autres plateformes |
| [Journal des modifications](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (en anglais) | Nouveautés de chaque version |
| [Contribuer](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (en anglais) | Travail sur le code et les traductions |
| [Avertissement](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.fr.md) | Comptes, confidentialité et licences |

Si quelque chose ne fonctionne pas ou si le personnage a dit ce qu’il ne fallait pas, [ouvrez un ticket](https://github.com/wangkant/personagent/issues/new/choose) ou posez votre question sur le [forum](https://github.com/wangkant/personagent/discussions). Signalez les problèmes de sécurité au moyen du [formulaire privé](https://github.com/wangkant/personagent/security/advisories/new).

## Licence

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang. Les connecteurs de `integrations/` sont sous licence MIT. Les images de trois personnages sont sous licence [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md), qui n’autorise pas l’usage commercial. [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE) énumère toutes les parties qui ont leur propre licence.

De nombreuses messageries sont connectées au moyen d’[AstrBot](https://github.com/AstrBotDevs/AstrBot) ; la connexion à WeChat suit les notes de protocole [openclaw-weixin](https://github.com/Tencent/openclaw-weixin) de Tencent.
