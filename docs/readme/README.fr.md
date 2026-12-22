<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">Un agent qui se comporte comme une personne, sur toutes les plateformes que vous utilisez.<br>Il a un caractère qui lui est propre, se souvient, apprend des personnes avec qui il parle et juge par lui-même quand prendre la parole.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Licence : Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <strong>Français</strong> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

*Ceci est une traduction du README anglais, qui fait référence et peut être plus récent.*

personagent fonctionne sur votre propre ordinateur et y conserve tout ce qu'il enregistre. Il fonctionne partout où vous en avez besoin : dans les discussions de groupe et les discussions privées sur QQ, WeChat, Telegram, Discord et dix-huit autres plateformes, dans une fenêtre sur votre ordinateur et au sein d'assistants de programmation tels que Claude Code et Codex. Vous choisissez ou rédigez son caractère, et il fonctionne avec n'importe quel modèle compatible OpenAI.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.jpg" alt="La discussion dans la page locale, avec une conversation d'exemple : le personnage répond par de courts messages séparés et se souvient de ce que la personne ne mange pas. La barre latérale présente le personnage en haut, puis « Activité », « Connecter des plateformes » et « Répétition », et en bas « Application », « Personnage et réglages » et « Quitter »" width="960">
</p>

<p align="center"><em>La discussion dans la page locale, avec une conversation d'exemple.</em></p>

## Pourquoi personagent

<table>
<tr>
<td width="220" valign="top"><strong>Il a un caractère qui lui est propre.</strong></td>
<td valign="top">
Sept personnalités prédéfinies. Trois sont des personnages que la communauté dessine déjà : DeepSeek-chan, GPT-chan et Claude-chan, avec des portraits qui clignent des yeux, réfléchissent et parlent.<br>
Vous pouvez réécrire la fiche du personnage à tout moment. Ce qu'il a appris est conservé.<br>
Importez une carte de personnage Tavern en un seul fichier, ou décrivez un personnage en une phrase et laissez rédiger sa fiche. Votre propre personnage s'enregistre sous forme de carte à partager.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il parle comme une personne.</strong></td>
<td valign="top">
Il écrit comme on écrit dans une discussion : des phrases courtes et simples dans la langue de la conversation, sans listes, sans titres ni formules d'assistant, et il le dit quand il ne sait pas.<br>
Sur la plupart des plateformes, une réponse arrive en quelques messages courts, séparés par le temps d'une saisie ; Telegram, Discord et Matrix affichent en plus l'indicateur de saisie.<br>
Il récupère les autocollants que les gens envoient et les utilise quand ils conviennent, et la nuit il n'intervient guère à moins d'être appelé.<br>
Si vous l'activez, il lance une conversation après un long silence et revient sur les projets que les gens ont évoqués.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il se souvient.</strong></td>
<td valign="top">
Chaque discussion a sa propre mémoire : des messages récents qui survivent à un redémarrage, un résumé de la conversation antérieure, des événements datés et des faits concernant les personnes, qu'il tient à jour lui-même.<br>
Le résumé, les événements et les faits figurent dans la vue <strong>Activité</strong>, où chaque élément peut être oublié ou rétabli.<br>
Les mots de passe, les codes à usage unique, les numéros de carte bancaire et les numéros d'identité chinois qu'il reconnaît ne sont jamais enregistrés comme notes ; le journal de la discussion conserve toutefois le message, pendant 30 jours sauf si vous modifiez cette durée.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il apprend des corrections confirmées.</strong></td>
<td valign="top">
Ce qu'une correction lui apprend, comme le nom que le groupe donne à la salle de sport, se retrouve dans toutes ses réponses suivantes dans cette discussion.<br>
Un troll ou un simple spectateur ne peut pas le rééduquer.<br>
Lorsque les réactions ne permettent pas de trancher un changement, il décide lui-même et consigne pourquoi ; personne n'a rien à approuver.<br>
Chaque changement est consigné, et chacun peut être annulé.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il sait quand se taire.</strong></td>
<td valign="top">
Dans un groupe, il répond quand on l'appelle. Sinon, un modèle juge si une personne interviendrait.<br>
Une rafale de messages reçoit une seule réponse.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il se connecte à toutes vos plateformes.</strong></td>
<td valign="top">
Vingt-deux plateformes de discussion se connectent depuis une seule page, en scannant un code avec votre téléphone ou en collant quelques valeurs. La plupart acceptent les discussions de groupe comme les discussions privées.<br>
Une plateforme connectée ne répond qu'aux discussions que vous approuvez : un inconnu reçoit un code court, et vous l'approuvez dans la page, où <strong>C'est moi</strong> fait aussi de vous l'administrateur.<br>
Le même agent répond dans une fenêtre sur votre ordinateur ainsi que dans Claude Code, Codex et DeepSeek Harness.<br>
Tout logiciel qui accepte une adresse compatible OpenAI, comme Open WebUI ou SillyTavern, peut parler au même personnage.<br>
Toute autre plateforme peut être ajoutée par un pont AstrBot, Koishi ou Matrix, ou par un connecteur que vous écrivez.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il fonctionne avec ce que vous avez.</strong></td>
<td valign="top">
N'importe quel modèle compatible OpenAI : les modèles gratuits d'OpenRouter, un service payant ou un modèle exécuté sur votre propre ordinateur avec Ollama.<br>
Une seule ligne l'installe, avec son propre Python, sur un ordinateur où rien n'est installé. La page est en anglais, en chinois ou dans huit autres langues, et une connexion avec OpenRouter dans le navigateur, ou une clé de modèle collée, suffit pour commencer la discussion ; si Ollama ou LM Studio tourne déjà, un clic suffit.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il fait des recherches.</strong></td>
<td valign="top">
Quand un message demande quelque chose qu'il devrait vérifier, il fait une recherche sur le web avant de répondre. Aucune clé n'est nécessaire ; une clé Tavily rend la recherche plus fiable.<br>
Quand une recherche ou un outil ne renvoie rien, il en est informé et peut dire qu'il n'a pas pu vérifier, au lieu de répondre comme s'il savait.<br>
Collez le bloc tiré du README d'un serveur MCP, et le personnage peut chercher des informations ou agir au moyen des outils de ce serveur, un par réponse, en répondant avec sa propre voix.<br>
Chaque outil a un interrupteur et un choix de qui peut en déclencher l'utilisation : vous seul, ou toute personne à qui le personnage répond. Un outil que son serveur signale comme destructif vous reste réservé.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Il s'exécute là où vous en avez besoin.</strong></td>
<td valign="top">
Sur votre propre ordinateur dans une fenêtre, ou sur un serveur, un NAS ou dans Docker, maintenu en fonctionnement par <code>personagent service install</code>.<br>
Avec un mot de passe de la page défini, la même page s'ouvre depuis un téléphone ou un autre ordinateur, derrière une connexion.
</td>
</tr>
</table>

Il retient et oublie aussi ce qu'on lui demande dans la discussion (Nova est le nom du personnage par défaut) : `Nova, remember Sam is vegetarian`, `Nova, forget vegetarian` ([commandes de mémoire](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#commandes-de-mémoire)). Ce qu'il conserve, et pour combien de temps, est décrit dans la section [mémoire](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#mémoire) du guide.

## Pour commencer

Rien n'est à installer au préalable. Collez une seule ligne dans un terminal.

Windows (PowerShell) :

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS et Linux :

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Le programme d'installation apporte son propre Python, installe personagent et l'ouvre ; sous Windows, il place aussi une icône sur le bureau. Lorsque PyPI ou GitHub répondent lentement, il passe de lui-même à des miroirs situés en Chine continentale. Le relancer met personagent à jour.

Si Python 3.10 ou une version ultérieure est déjà installé, `python -m pip install personagent` puis `personagent` produisent le même résultat, et avec [uv](https://docs.astral.sh/uv/), `uvx personagent` le lance sans étape d'installation séparée. Sous macOS et Linux, la commande est le plus souvent `python3` ; si pip refuse avec `externally-managed-environment`, utilisez à la place `uvx personagent`, `uv tool install personagent` ou `pipx install personagent`. Sous Windows, vous pouvez aussi télécharger le ZIP des sources et double-cliquer sur `start.bat`, qui télécharge également Python si l'ordinateur n'en dispose pas.

Il s'ouvre dans sa propre fenêtre sous Windows, et dans votre navigateur sous macOS et Linux. La première fois, la page demande en trois étapes sa langue, le personnage et le modèle. À la dernière, cliquez sur **Se connecter avec OpenRouter** et approuvez dans le navigateur, ou collez une clé API de modèle et cliquez sur **Vérifier et commencer la discussion**. Les modèles gratuits d'OpenRouter sont présélectionnés, mais ils demandent eux aussi un compte ou une clé, qui ne coûte rien. `personagent demo` joue trois scènes écrites d'avance sans aucune clé. Le [guide de démarrage](https://github.com/wangkant/personagent/blob/main/docs/start.fr.md) parcourt la page écran par écran.

Vous pouvez aussi le configurer et l'essayer dans un terminal, sans la page. `personagent init --terminal` y pose les questions de configuration. `personagent chat` est une discussion de répétition avec le personnage, un groupe simulé par défaut et une discussion individuelle avec `--dm` ; ce qu'il y apprend reste séparé de vos vraies discussions. `personagent doctor` vérifie la configuration quand quelque chose ne va pas. Si vous ne l'avez pas installé, ajoutez `uvx` devant chaque commande. Le guide donne [toutes les commandes](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#commandes-du-terminal).

personagent est gratuit. Vous payez le service de modèle que vous choisissez, à ses propres tarifs. Un message peut entraîner plusieurs requêtes au modèle : outre la réponse, le personnage décide parfois s'il intervient dans un groupe, évalue l'accueil d'une réponse ou met de l'ordre dans sa mémoire. Les modèles gratuits d'OpenRouter autorisent 50 requêtes par jour, et certains fournisseurs gratuits conservent ce qu'ils reçoivent ; Ollama exécute un modèle sur votre propre ordinateur, sans clé.

## Connectez vos plateformes

Ouvrez **Connecter des plateformes** dans la page locale :

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="La vue Connecter des plateformes de la page locale : les plateformes qui se connectent en scannant un code ou en collant quelques valeurs, les plateformes avancées repliées et les assistants de programmation que le personnage peut rejoindre" width="960">
</p>

| Sur la page | Plateformes | Ce dont vous avez besoin |
|---|---|---|
| Scanner pour connecter | QQ, WeChat personnel | Votre téléphone. Les bots WeChat ne gèrent que les discussions individuelles |
| Coller quelques valeurs | Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat, KOOK, Feishu/Lark, DingTalk, Slack, bot IA WeCom, Mattermost, Misskey | Des valeurs issues de la console de la plateforme ; la page indique lesquelles |
| Avancé | Application WeCom, compte officiel WeChat, webhook QQ, OneBot v11 (NapCat), Satori | Une adresse publique, ou un autre logiciel sur cet ordinateur |

Les plateformes connectées redémarrent à chaque lancement de personagent. personagent connecte lui-même les plateformes à scanner, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK et Stoat ; les autres passent par un [AstrBot](https://github.com/AstrBotDevs/AstrBot) qu'il télécharge et exécute en arrière-plan. Sur un serveur sans écran, `personagent connect <plateforme>` connecte n'importe laquelle de ces dix plateformes depuis le terminal, avec les mêmes étapes et les mêmes vérifications que la page, et `personagent up` démarre tout sans navigateur. La configuration de chaque plateforme est décrite dans le [guide d'utilisation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#le-placer-dans-une-discussion), et QQ en partant de zéro dans le [guide de déploiement en chinois](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md).

Pour tout le reste, la même page propose **Autres logiciels** : activez-le, copiez l'adresse, la clé et le nom du modèle dans toute application qui accepte une adresse compatible OpenAI, et cette application parle à votre personnage, avec la même mémoire que partout ailleurs. Le [guide d'utilisation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#autres-logiciels) donne les détails, et `personagent connect api` fait de même depuis un terminal.

Vous utilisez déjà AstrBot, Koishi ou Matrix ? personagent peut se placer derrière comme agent : voir les [ponts que vous exécutez vous-même](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#ponts-que-vous-exécutez-vous-même), le [connecteur Satori](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.fr.md) et le [connecteur Matrix](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.fr.md).

## Sur un serveur

```sh
personagent page password --random   # prints a password for the page
# then set PAGE_HOST=0.0.0.0 in ~/personagent/.env
personagent up                        # the service, the platforms and the page on port 8090
personagent service install           # keep it running after a reboot (Linux, macOS)
```

Ouvrez `http://<adresse du serveur>:8090/` depuis n'importe quel appareil et connectez-vous avec le mot de passe de la page. Sans mot de passe, la page refuse d'écouter au-delà de l'ordinateur lui-même. Le HTTP simple expose le mot de passe au réseau qu'il traverse : au-delà d'un réseau domestique, utilisez donc un tunnel SSH, Tailscale ou un proxy inverse en HTTPS. Dans Docker, `docker compose up -d` dans un clone du dépôt télécharge l'image publiée et la démarre (`docker compose up -d --build` la construit à partir du clone), et `docker compose logs` affiche le mot de passe généré au premier démarrage ; des images sont publiées sur `ghcr.io/wangkant/personagent` à chaque version. Le [guide de déploiement](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md#sur-un-serveur-un-nas-ou-dans-docker) détaille chaque étape.

## Assistants de programmation

**Laissez-en un s'occuper de l'installation.** Donnez la ligne ci-dessous à un assistant de programmation capable d'exécuter des commandes sur votre ordinateur. Vous collez vous-même votre clé de modèle dans la page locale : la clé ne passe donc jamais par l'assistant.

```text
Lis https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md et installe personagent pour moi.
```

**Parlez à votre personnage pendant que vous travaillez.** Claude Code, Codex et DeepSeek Harness (`dsh`) peuvent parler au personnage, avec la même conversation et la même mémoire que dans la page locale :

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` le retire à nouveau, et **Assistants de programmation**, dans **Connecter des plateformes**, effectue ces deux opérations depuis la page. Le [guide](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#assistants-de-programmation) couvre les autorisations et `--react`, qui permet au personnage de formuler une remarque à la fin d'un tour.

## Mise à jour et désinstallation

Quand une version plus récente est sur PyPI, la page affiche un avis avec la commande de mise à jour qui correspond à votre installation, et dans un terminal `personagent up`, `personagent chat` et `personagent doctor` l'affichent (pour le ZIP des sources, un lien vers la page des versions à la place). Avec pip, c'est `python -m pip install -U personagent` ; avec uvx, rien n'est installé, et `uvx personagent@latest` lance la nouvelle version. Le guide explique comment mettre à jour avec les autres modes d'installation, dans [Mettre à jour et désinstaller, selon la voie d'installation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#mettre-à-jour-et-désinstaller-selon-la-voie-dinstallation). Sur la plupart des installations, **Mettre à jour et rouvrir**, dans la vue **Application** de la page, l'exécute pour vous. Les réglages, le personnage, ce qu'il a appris et les plateformes connectées sont conservés.

Tout cela se trouve dans le dossier personagent, séparément du programme. C'est `~/personagent` (sous Windows, `C:\Users\<name>\personagent`), sauf si vous le lancez depuis un ZIP des sources ou un clone (c'est alors ce dossier), si vous le démarrez dans un dossier qui contient déjà `.env` et `persona.txt`, ou si vous en indiquez un autre avec `--home` ou `AGENT_HOME`. Dans Docker, c'est le volume `personagent-data`. **Vos données**, dans la vue **Application** de la page, affiche le chemin de ce dossier et l'ouvre. Pour le retirer, suivez [Désinstaller personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#désinstaller-personagent) dans le guide.

## Confidentialité

Tout ce que personagent stocke reste sur votre machine, dans un seul dossier personagent. Le fournisseur de modèle que vous choisissez voit les conversations auxquelles il répond, et une fois par jour personagent demande à pypi.org si une version plus récente est sortie (`UPDATE_CHECK_ENABLED=false` désactive cette vérification). Avant de le mettre en contact avec de vraies personnes, informez-les qu'il s'agit d'un bot et obtenez leur consentement ; le [guide](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#confidentialité-et-consentement) détaille ce qui va où.

## Documentation

- [Guide d'utilisation](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md) : configuration, connecteurs, apprentissage, la vue Activité, dépannage.
- [Guide de déploiement](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md) : l'exécution en production, les coûts et les vérifications à effectuer lorsque le bot se tait.
- [Protocole des connecteurs](https://github.com/wangkant/personagent/blob/main/docs/connectors.fr.md) : pour écrire votre propre connecteur.
- [Outils](https://github.com/wangkant/personagent/blob/main/docs/tools.fr.md) : les scripts de `tools/`, à lancer depuis un clone.
- [Journal des modifications](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (en anglais) · [Contribuer](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (en anglais) · [Politique de sécurité](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md) (en anglais) · [Avertissement](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.fr.md)

## Aide et retours

Les signalements, les questions et les idées sont les bienvenus, même modestes. Chacun a son formulaire : [ouvrez une nouvelle issue](https://github.com/wangkant/personagent/issues/new/choose) et choisissez celui qui convient. Les formulaires sont en anglais.

- Quelque chose ne fonctionne pas : **Bug report**. Indiquez la version (`personagent --version`), la façon dont vous l'avez installé et la sortie de `personagent doctor`. Si vous ne l'avez pas installé, ajoutez `uvx` devant ces deux commandes.
- Le personnage a dit ce qu'il ne fallait pas : **Persona report**. Indiquez les quelques messages qui précèdent la réponse, la réponse elle-même et ce qu'il aurait dû dire.
- Une idée, ou quelque chose qu'il ne fait pas encore : **Feature request**, une par issue.
- Une question : **Question**, ou posez-la dans les [échanges sur GitHub](https://github.com/wangkant/personagent/discussions).
- Un problème de sécurité : signalez-le en privé par [le formulaire d'avis de sécurité](https://github.com/wangkant/personagent/security/advisories/new), pas dans une issue publique.

Ne mettez ni clé API ni jeton dans une issue, et modifiez les noms et les identifiants dans tout ce que vous collez. Quand une réponse échoue, la discussion dans la page locale et `personagent chat` en indiquent la cause lorsque c'est possible. Avant un Bug report, **Lancer la vérification**, dans la vue **Application** de la page (`personagent doctor` dans un terminal), et la section [Dépannage](https://github.com/wangkant/personagent/blob/main/docs/guide.fr.md#dépannage) du guide indiquent souvent la cause, et **Copier le résultat** copie ensuite ce que la vérification a trouvé, prêt à être collé dans le signalement. [Quand le bot se tait](https://github.com/wangkant/personagent/blob/main/docs/deploy.fr.md#quand-le-bot-se-tait) est la liste de vérifications pour un bot qui ne répond pas. La vue **Application** donne aussi accès au guide, aux formulaires et aux échanges sur GitHub. [SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md) (en anglais) reprend les mêmes voies.

## Licence

personagent est publié sous la [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang : son utilisation, sa modification et son partage sont gratuits, y compris à des fins commerciales. Les connecteurs de `integrations/` sont sous licence MIT. Les versions jusqu'à la 1.4.0 ont été publiées sous licence MIT, et les versions 1.4.1 à 1.5.0 sous la PolyForm Noncommercial License 1.0.0. Les trois portraits de personnages sont sous licence CC BY-NC-SA 4.0, qui n'autorise pas l'usage commercial, avec les crédits dans [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md).

## Remerciements

- Les autres plateformes de discussion sont atteintes via [AstrBot](https://github.com/AstrBotDevs/AstrBot), [NapCat](https://github.com/NapNeko/NapCatQQ), [Koishi](https://koishi.chat) avec [satori-python](https://github.com/RF-Tar-Railt/satori-python), et [matrix-nio](https://github.com/matrix-nio/matrix-nio) avec les [ponts mautrix](https://docs.mau.fi/bridges/) ; la connexion WeChat suit les [notes de protocole openclaw-weixin](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md) de Tencent.
- L'apprentissage à partir des réactions s'inspire de [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415), de [l'auto-apprentissage d'Alexa](https://arxiv.org/abs/1911.02557) et de [BlenderBot 3x](https://arxiv.org/abs/2306.04707) ; les notes de contexte suivent le World Info de [SillyTavern](https://github.com/SillyTavern/SillyTavern).
