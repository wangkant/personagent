<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent e seus sete personagens, lado a lado" width="100%">
</p>

<h3 align="center">Um agente que se comporta como uma pessoa, em todas as plataformas que você usa.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Licença: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <strong>Português (Brasil)</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

O personagent leva um personagem de IA às suas conversas: no Telegram, no Discord, no Slack, no WeChat, no QQ e em muitos outros apps de mensagens, ou a sós com você no seu computador. O personagem escreve mensagens curtas, como as pessoas fazem, lembra-se de quem conversa com ele e decide por conta própria quando responder.

O personagent é gratuito e funciona no seu próprio computador, com o modelo de linguagem que você escolher; alguns modelos também são gratuitos. O personagem responde enquanto o personagent está aberto.

[**Instalação**](#instalação) | [Apps de mensagens](#apps-de-mensagens) | [Custos](#custos) | [Guia do usuário](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md) | [Novidades](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (em inglês)

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.pt-BR.webp" alt="Uma conversa em grupo sobre os jogos de tabuleiro de sexta-feira. Léo não pode ir e não diz o motivo. Nova, o personagem, lembra que a quarta prova de direção de Léo é no sábado de manhã, recomenda que olhe o retrovisor e promete guardar a cadeira dele." width="920">
</p>

## Ele sabe quando falar

Em um grupo, responde quando é chamado e entra na conversa quando tem algo a dizer. No restante do tempo, fica em silêncio, e o personagent mostra o motivo a você. Ninguém mais vê esse motivo.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.pt-BR.webp" alt="Dois momentos de uma conversa em grupo. Bia pergunta quem está com a chave reserva e Rafa responde; o personagem não diz nada, e uma linha informa: “Sem resposta: nada a acrescentar”. Depois, o grupo vota sobre uva-passa no arroz; Rafa vota não, e o personagem vota sim." width="920">
</p>

## Ele se lembra das pessoas

O que contaram, há quanto tempo ele as conhece e o que ainda está por vir. Você pode ler, corrigir e remover o que ele lembra.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.pt-BR.webp" alt="O que o personagem lembra de Helena, cada memória com sua data; entre elas, uma alergia a amendoim. Na conversa, por esse motivo, ele recomenda que o acarajé dela venha sem vatapá, que leva amendoim." width="920">
</p>

## Sete personagens, ou o seu

Escolha um personagem pronto, descreva um em uma frase ou importe um cartão de personagem. Se alguém perguntar a sério se ele é uma IA, qualquer personagem responde que sim.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.pt-BR.webp" alt="Os sete personagens prontos, cada um com um breve exemplo de como conversa: DeepSeek-chan, Claude-chan, GPT-chan, o ouvinte acolhedor, a amante dos livros, o gamer e a amiga de humor seco" width="920">
</p>

## Tudo em uma única página

As conversas de todos os seus apps, os contatos, o personagem e as configurações ficam em uma única página no seu computador. O personagem é o mesmo em todos os apps e responde somente às conversas que você aprova.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/page-chats.pt-BR.webp" alt="A página do personagent: as conversas de todos os apps à esquerda, uma conversa em grupo aberta no centro, com uma linha que diz por que o personagem não respondeu, e o personagem à direita" width="920">
</p>

## Instalação

Não é preciso instalar nada antes. Uma única linha de comando instala e abre o personagent; mais tarde, a mesma linha serve para atualizá-lo.

**Windows:** pressione a tecla Windows, digite `PowerShell` e pressione Enter. Cole esta linha e pressione Enter:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS e Linux:** abra um terminal (no macOS, em Aplicativos > Utilitários). Cole esta linha e pressione Enter:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Em seguida, escolha o idioma, o personagem e o modelo e comece a conversar. O guia do usuário traz [outras formas de instalar](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#instalação-e-primeira-execução), e o guia de implantação trata de [servidores, dispositivos NAS e Docker](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md#em-um-servidor-um-nas-ou-no-docker).

## Apps de mensagens

| Como se conecta | Apps |
|---|---|
| Escanear um QR code | QQ, WeChat (conversas privadas) |
| Criar um bot no app e colar de um a quatro valores | Telegram, Discord, KOOK, Feishu / Lark, DingTalk, Slack, bot de IA do WeCom, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat |
| Requer um endereço público ou outro software | Aplicativo do WeCom, Conta Oficial do WeChat, QQ por webhook, OneBot v11, Satori |

Desenvolvedores podem [conectar outros apps](https://github.com/wangkant/personagent/blob/main/docs/connectors.pt-BR.md).

## Custos

O personagent é gratuito. O modelo vem de um serviço que você escolhe, aos preços desse serviço. A qualidade da conversa depende principalmente do modelo. Opções gratuitas:

- Os modelos gratuitos do OpenRouter: basta fazer login, sem pagamento; são 50 solicitações por dia, e cada mensagem usa uma ou duas
- O `glm-4.7-flash` da Zhipu GLM, com uma conta
- O Ollama ou o LM Studio no seu próprio computador

DeepSeek, SiliconFlow, Qwen, Kimi, Doubao, OpenAI, Gemini e qualquer outro serviço compatível com a OpenAI também funcionam. A seção [Custos e modelos](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#custos-e-modelos) explica o que consome solicitações.

## Privacidade

As configurações, a memória e os logins ficam em uma pasta no seu computador; não existe um servidor do personagent. O serviço de modelo que você escolhe recebe as mensagens que o personagem lê e responde. Quando o personagem pesquisa algo, os buscadores recebem os termos pesquisados; se uma mensagem contém um link, a página é aberta para ler o título. Uma vez por dia, o personagent consulta o pypi.org para saber se há uma nova versão, o que pode ser desativado. Informe às pessoas com quem o personagem conversa que ele é um bot e peça o consentimento delas: [Privacidade e consentimento](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#privacidade-e-consentimento).

## Documentação

| Documento | Assunto |
|---|---|
| [Guia do usuário](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md) | Instalação, personagem, memória, apps de mensagens, solução de problemas |
| [Guia de implantação](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md) | Servidores, Docker, acesso por outros dispositivos, todas as configurações |
| [Protocolo de conectores](https://github.com/wangkant/personagent/blob/main/docs/connectors.pt-BR.md) | Como conectar outras plataformas |
| [Histórico de versões](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (em inglês) | As novidades de cada versão |
| [Como contribuir](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (em inglês) | Como trabalhar no código e nas traduções |
| [Aviso legal](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.pt-BR.md) | Contas, privacidade e licenças |

Se algo não funcionar ou se o personagem disser algo que não devia, [abra uma issue](https://github.com/wangkant/personagent/issues/new/choose) ou pergunte em [Discussions](https://github.com/wangkant/personagent/discussions). Comunique problemas de segurança pelo [formulário privado](https://github.com/wangkant/personagent/security/advisories/new).

## Licença

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang. Os conectores em `integrations/` estão sob a licença MIT. As imagens de três personagens estão sob a [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md), que não permite uso comercial. O arquivo [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE) lista todas as partes com licença própria.

Muitos apps são conectados por meio do [AstrBot](https://github.com/AstrBotDevs/AstrBot); a conexão com o WeChat segue as notas de protocolo do [openclaw-weixin](https://github.com/Tencent/openclaw-weixin), da Tencent.
