# Conector Satori

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português (Brasil) | [Русский](README.ru.md)

Este conector liga o [personagent](https://github.com/wangkant/personagent) a um servidor [Satori](https://satori.chat). O Satori é um protocolo de mensagens multiplataforma. Um servidor como o [Koishi](https://koishi.chat) (com o plugin `server-satori`) ou o LuckyLilliaBot faz login nas plataformas de mensagens, e um cliente como este recebe todas as mensagens de todos os logins por um único websocket. Assim, um único processo do conector leva o personagem a todas as plataformas para as quais o servidor tem um adaptador.

O Satori e o Koishi são softwares de terceiros. O personagent não precisa deles para QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK ou Stoat, que ele conecta por conta própria, nem para as plataformas que a página local configura pelo AstrBot. Use este conector se você já executa o Koishi ou se quer uma plataforma que só o Koishi alcança. **Apps > Satori**, na página, também conecta um servidor desse tipo, mas todos os canais de um servidor compartilham então uma única conversa; este conector os mantém separados e permite escolher quais conversas são encaminhadas.

O conector encaminha cada mensagem permitida para o `POST /v1/events` do personagent como um evento neutro ([docs/connectors.md](../../docs/connectors.pt-BR.md)) e envia as respostas de volta pelo Satori. Ele também consulta a caixa de saída do personagent, de modo que aberturas de conversa programadas, perguntas de acompanhamento e desculpas também chegam à conversa.

O [satori-python](https://github.com/RF-Tar-Railt/satori-python) cuida do lado do Satori: o websocket, a lista de logins e a API HTTP. Este conector faz a conversão entre o Satori e o formato de eventos do personagent e usa [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py) para a assinatura e o ciclo da caixa de saída.

## Instalação com o Koishi

1. **Koishi.** Instale o Koishi com o inicializador para desktop ou com `npm init koishi@latest`. No console dele, adicione e configure um adaptador para a sua plataforma, como `adapter-telegram` ou `adapter-discord`, e confirme que o bot está online. Ative os plugins `server` e `server-satori`. O Koishi passa a oferecer o Satori em `http://127.0.0.1:5140/satori`. Defina um `token` em `server-satori` se outros dispositivos puderem acessar essa porta.

   O Koishi continua executando os outros plugins. Se um deles também responder a mensagens, como um modelo de conversa ou um plugin de respostas, ele responderá junto com o personagem, e o conector não consegue silenciá-lo. Desative esse plugin ou configure-o para ignorar as conversas que você encaminha.

2. **O personagent.** Execute o personagent com `personagent up`; consulte o [guia de implantação](../../docs/deploy.pt-BR.md). Se o conector e o personagent estiverem em computadores diferentes, defina `CONNECTOR_TOKEN` no `.env` do personagent e disponibilize-o por HTTPS. Defina o token antes de adicionar qualquer proxy ou túnel, mesmo em um único computador.

3. **O conector.** O conector é um script deste repositório; ele precisa de uma cópia do repositório (um clone ou o ZIP do GitHub) e de um ambiente Python próprio, porque o `satori-python` não é uma das dependências do personagent. Em um clone que já tem o `.venv` do personagent, instale nesse ambiente:

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Se você instalou o personagent do PyPI com o pip ou o executa com o uvx, crie um venv separado ao lado da cópia:

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   No Windows, o interpretador é `.venv\Scripts\python.exe` ou `connector-venv\Scripts\python.exe`. Em seguida, copie o arquivo de configurações:

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   Em `integrations/satori/.env`, defina a URL e o token do servidor Satori, a URL base e o `CONNECTOR_TOKEN` do personagent e as conversas a encaminhar (consulte [Listas de permissões](#listas-de-permissões)). Depois, inicie o conector com o mesmo interpretador:

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` lê outro arquivo de configurações. Qualquer configuração também pode ser informada como variável de ambiente, que tem precedência sobre o arquivo.

4. **Verificar o funcionamento.** Para cada bot do servidor, o registro mostra uma linha como `Satori login telegram:7000 is ONLINE`. Mencione o bot em um grupo encaminhado. O registro do personagent mostra o turno, e a resposta aparece na conversa. Se nada acontecer, defina `SATORI_LOG_LEVEL=DEBUG`.

## Configurações

| Configuração | Padrão | Significado |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | O servidor Satori. O `/v1` no final é opcional. O endereço padrão do LuckyLilliaBot é `http://127.0.0.1:5600`. |
| `SATORI_TOKEN` | | O token do servidor (no Koishi, o `token` de `server-satori`). |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | A URL base do personagent. `/v1/events` e `/v1/outbox` são acrescentados. |
| `CONNECTOR_TOKEN` | | O `CONNECTOR_TOKEN` do personagent. |
| `SATORI_GROUPS` | | Grupos a encaminhar, como IDs de canal ou de servidor (guild), opcionalmente `platform:id`. Vazio não encaminha nenhum, `*` encaminha todos. |
| `SATORI_DM_USERS` | | Pessoas cujas mensagens privadas são encaminhadas, como IDs de usuário, opcionalmente `platform:id`. Vazio não encaminha nenhuma, `*` encaminha todas. |
| `SATORI_PLATFORMS` | todas | Limita o conector a essas plataformas do Satori. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | Altera os nomes com que o personagent vê as plataformas: `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | Consultar a caixa de saída do personagent. |
| `SATORI_CONNECTOR_ID` | a partir de `SATORI_URL` | O ID deste conector no personagent. Não o altere. |
| `SATORI_TIMEOUT_S` | `420` | Quanto tempo um turno pode levar. Mantenha o valor acima de 3 × o `LLM_TIMEOUT_S` do personagent. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | Baixar no conector as imagens com URL pública em vez de passar a URL ao personagent. |
| `SATORI_LOG_LEVEL` | `INFO` | |

A URL do personagent precisa ser um endereço de loopback ou HTTPS com `CONNECTOR_TOKEN` definido. Caso contrário, o conector se recusa a iniciar. Quando a configuração faz com que `SATORI_TOKEN` seja enviado por `http` simples a outro computador, o conector registra um aviso.

## Listas de permissões

Por padrão, o conector não encaminha nenhuma conversa: enquanto as listas estão vazias, tudo é recusado.

- Um grupo é um canal do Satori. Ele é encaminhado quando o ID do canal ou o ID do servidor está em `SATORI_GROUPS`. No Discord ou no KOOK, portanto, um ID de servidor admite todos os canais desse servidor, e cada canal continua sendo uma conversa separada.
- Uma conversa privada é encaminhada quando o ID de usuário do remetente está em `SATORI_DM_USERS`.
- Uma entrada pode indicar a plataforma, como em `telegram:-1001234` ou `discord:4242`, e então só vale nessa plataforma. Uma entrada sem plataforma vale em todas.
- `*` encaminha todos os grupos (ou todas as conversas privadas) e marca o evento com `prefiltered: false`. Nesse caso, `ACCESS_GROUPS` e `ACCESS_DM_USERS` do personagent decidem, e uma plataforma sem entradas ali é recusada.

O plugin `inspect` do Koishi mostra os IDs de plataforma, canal, servidor e usuário de uma mensagem.

## Nomes de plataforma e QQ

O personagent armazena os IDs como `<platform>:<id>`, em que a plataforma é a do login do Satori (`telegram`, `discord`, `onebot` e assim por diante). A linha de registro da etapa 4 a mostra. Há dois casos especiais:

- **QQ pelo OneBot** (o `adapter-onebot` do Koishi, com o NapCat ou o LuckyLilliaBot por trás) usa números do QQ como IDs. Para manter o que o personagem aprendeu em uma instalação existente com o QQ, adicione a plataforma a `CONNECTOR_QQ_PLATFORMS` do personagent (`CONNECTOR_QQ_PLATFORMS=onebot`). Os IDs dela são então armazenados sem prefixo, como os números do QQ do NapCat, e as entradas do QQ em `ACCESS_GROUPS` e `ACCESS_DM_USERS` se aplicam a eles. Faça isso somente para uma plataforma cujos IDs sejam de fato números do QQ. O servidor Satori do próprio LuckyLilliaBot chama a plataforma de `ntqq`, e os IDs dela também são números do QQ.
- **A API oficial de bots do QQ** (o `adapter-qq` do Koishi) chama a plataforma de `qq`, mas os IDs dela são openids, e não números do QQ. O conector altera o nome da plataforma para `qqbot`. `SATORI_PLATFORM_NAMES` substitui essa alteração. Pelo Koishi, ela responde somente em grupos: o `server-satori` envia a resposta de uma conversa privada para o endpoint de grupos, e o QQ a recusa. O personagent também pode conectar bots oficiais do QQ por conta própria, sem o Koishi.

## O que funciona

| Recurso | Situação |
|---|---|
| Grupos e conversas privadas | Sim. Uma conversa privada é um canal `DIRECT` ou uma mensagem sem servidor. Um tópico do Telegram pertence à conversa do grupo dele, e as respostas chegam ao tópico como respostas à mensagem. |
| Detecção de mensagens dirigidas ao bot (`addressed`) | Um `<at>` do bot (pelo ID ou, quando o servidor não informa o ID, pelo nome do bot) e uma resposta a uma das mensagens dele. `@all` conta como texto, e não como menção. |
| Mensagens citadas | O texto citado, o remetente e o ID, obtidos de um elemento `<quote>` ou de `message.quote`. Uma citação que traz somente um ID é consultada no servidor. |
| Mensagens encaminhadas | Marcadas como palavras de outra pessoa, com o nome que o servidor informa. De um histórico de conversa que o servidor não obteve, informa-se apenas que foi encaminhado. |
| Imagens recebidas | Imagens `data:` e `internal:` e imagens no servidor Satori são incorporadas. URLs públicas são repassadas para que o personagent as baixe. Uma imagem de uma rede privada ou que não pode ser baixada é enviada como um segmento de mídia `photo`, sem a URL. No máximo 4 downloads e 4 MB de imagens incorporadas por mensagem. |
| Figurinhas e emojis | Uma figurinha cuja imagem o servidor envia chega como uma imagem marcada como figurinha. `<emoji>` e o `<face>` do QQ chegam como emojis, e o personagem sabe que não consegue vê-los. |
| Voz, vídeo, arquivos | Enviados como segmentos `media` (`voice`, `video` e `file` com o nome); o personagent decide como informar o personagem. |
| Respostas | Texto, e imagens como URIs `data:`, cada um enviado como uma mensagem separada, com um pequeno intervalo. Em grupos, uma menção pedida pelo personagent se torna um `<at>`. Um texto com mais de 1950 caracteres é dividido, porque o Discord não aceita mais de 2000. |
| Plataformas de resposta passiva | As respostas levam o `referrer` do evento. O adaptador do Koishi para a API oficial de bots do QQ não o lê; para esse adaptador, o conector indica a mensagem respondida em um elemento `<passive>`. O QQ permite pouco além disso. |
| Caixa de saída | Aberturas de conversa programadas, perguntas de acompanhamento e desculpas vão para o canal pelo login que recebeu a conversa. O conector assina cada `reply_handle` com uma chave derivada de `SATORI_TOKEN` e `CONNECTOR_TOKEN` e envia somente aos que ele mesmo assinou. Depois que você altera um dos tokens, uma conversa volta a ser alcançável quando envia uma mensagem. Um personagent com `CONNECTOR_OUTBOX_ENABLED=false` responde 404, e o conector tenta novamente a cada 10 minutos. |
| Indicador de digitação | Não. O Satori não tem uma API para isso. |
| Não encaminhado | Mensagens de outros bots, edições e exclusões, e mensagens enviadas enquanto a conexão com o servidor estava interrompida, que o Koishi não envia novamente. O conector continua tentando se reconectar. |
| `owned` | Respeitado: o conector não envia mais nada. Ele não consegue impedir outros plugins do Koishi (consulte a etapa 1). |

As regras das plataformas continuam valendo. A API oficial de bots do QQ, por exemplo, limita rigorosamente as mensagens que um bot pode enviar sem ser solicitado, e as entregas da caixa de saída podem voltar como `failed`.

## Testes

`tests/test_satori_connector.py` é executado sem o satori-python e sem rede. Ele simula os objetos de elemento, a conta e o personagent.
