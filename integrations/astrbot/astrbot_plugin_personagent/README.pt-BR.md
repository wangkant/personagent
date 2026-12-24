# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português (Brasil) | [Русский](README.ru.md)

Este plugin conecta o [AstrBot](https://github.com/AstrBotDevs/AstrBot) ao [personagent](https://github.com/wangkant/personagent): ele encaminha ao personagem as conversas que você lista e envia as respostas de volta.

Ele só é necessário se você já executa o AstrBot. As plataformas adicionadas em **Apps**, na página do personagent, são configuradas sem ele ou o instalam automaticamente.

## Instalação

O AstrBot precisa ter sido iniciado pelo menos uma vez, e o personagent precisa estar instalado.

**No mesmo computador.** Execute:

```bash
personagent connect astrbot                 # pede a pasta, os grupos e as pessoas
personagent connect astrbot <data folder>   # não pede nada; as listas começam vazias
```

`<data folder>` é a pasta `data` do AstrBot. O comando copia o plugin, grava o mesmo token nos dois lados e mantém as suas listas quando é executado novamente. Execute-o após cada atualização do personagent. Opções úteis, cada uma junto com a pasta de dados:

| Opção | Efeito |
|---|---|
| `--qq`, `--no-qq` | Encaminhar o QQ pelo NapCat ou deixar de encaminhá-lo |
| `--platform <name> --token <token>` | Ativar também o Telegram, o Discord, o Slack, o KOOK, o Lark ou o QQ no AstrBot |
| `--url https://...` | O endereço de um personagent em outro computador |

**Em outro computador.** Baixe o `astrbot_plugin_personagent.zip` da [versão mais recente](https://github.com/wangkant/personagent/releases/latest) e envie-o em **Install from File**, na página de plugins do AstrBot. Depois, defina `personagent_url` e `connector_token`. A atualização é feita da mesma forma; antes do AstrBot 4.29, desinstale primeiro a versão antiga e mantenha o arquivo de configuração dela.

Em seguida, reinicie o AstrBot, inicie o personagent (`personagent up` ou `personagent run`) e escreva o nome do personagem em um grupo da lista.

## Configurações

| Chave | Padrão | Significado |
| --- | --- | --- |
| `groups` | `[]` | Grupos a encaminhar. Enquanto a lista estiver vazia, nenhum grupo é encaminhado |
| `dm_users` | `[]` | Pessoas cujas mensagens privadas são encaminhadas. Enquanto a lista estiver vazia, nenhuma mensagem privada é encaminhada |
| `personagent_url` | `http://127.0.0.1:8080` | Endereço do personagent. Loopback ou HTTPS com um token |
| `connector_token` | `""` | O `CONNECTOR_TOKEN` do personagent |
| `timeout_s` | `420` | Segundos de espera por uma resposta. Mantenha o valor acima de três vezes o `LLM_TIMEOUT_S` do personagent |
| `excluded_platforms` | `["aiocqhttp"]` | Adaptadores que nunca são encaminhados. `aiocqhttp` é o QQ pelo NapCat |
| `block_default` | `true` | Mantém o modelo do próprio AstrBot em silêncio nas conversas do personagem |
| `forward_quoted_text` | `true` | Envia o texto e o autor de uma mensagem citada |
| `quote_max_chars` | `200` | Comprimento máximo do texto citado |
| `max_inline_image_bytes` | `4000000` | Tamanho máximo de uma imagem enviada junto; uma imagem maior é enviada como uma cópia menor |
| `outbox_enabled` | `true` | Entrega as mensagens que o personagem envia por conta própria |
| `outbox_wait_s` | `25` | Segundos que uma requisição por essas mensagens pode aguardar, no máximo 30 |
| `connector_id` | `""` | Nome deste AstrBot. Em branco: gerado uma vez e mantido. Dois AstrBots precisam de nomes diferentes |

Em uma conversa, `/sid` mostra os IDs dela. Em `groups` e `dm_users`, um ID simples vale para todos os adaptadores, `telegram:ID` vale para um adaptador, e `telegram:*` encaminha todas as conversas desse tipo nele. Um `*` sozinho encaminha tudo; nesse caso, `ACCESS_GROUPS` e `ACCESS_DM_USERS` do personagent decidem.

### Onde o personagent pode ser executado

- **No mesmo computador:** mantenha o endereço padrão.
- **Em outro computador:** HTTPS e o mesmo token nos dois lados. HTTP simples para outro computador é recusado.
- **AstrBot no Docker:** dentro do contêiner, `127.0.0.1` é o próprio contêiner. Use a rede do host (`network_mode: host`; Docker Desktop 4.34 ou posterior, com a rede do host ativada) ou um endereço HTTPS.

## QQ pelo NapCat

Os bots oficiais do QQ não precisam do AstrBot nem do NapCat. O NapCat foi encerrado em novembro de 2026 e não pode mais ser baixado. Para uma conta do QQ operada por uma cópia que você já tenha:

1. Execute `personagent connect astrbot <data folder> --qq`. O comando remove `aiocqhttp` de `excluded_platforms` e define `CONNECTOR_QQ_PLATFORMS=aiocqhttp` no personagent; mantenha os dois, ou a memória das conversas do QQ não será mais encontrada.
2. Defina `QQ_BOT_ID`, no `.env` do personagent, como o número da conta.
3. Liste os grupos em `groups`. Se `ACCESS_GROUPS` do personagent já lista grupos do QQ, adicione os novos também ali. Mensagens privadas são respondidas somente quando vêm de contas em `ADMIN_IDS` ou `ACCESS_DM_USERS`.
4. Para grupos movimentados, aumente `platform_settings.rate_limit` no AstrBot ou desative-o: por padrão, ele atrasa as mensagens que excedem 30 por minuto.

O [guia de implantação](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md#qq-pelo-napcat-onebot) contém as etapas no NapCat e o risco para a conta.

## Plataformas

O personagem recebe textos, menções, citações, imagens, figurinhas e mensagens de voz na medida em que a plataforma os entrega, e responde na forma própria de cada plataforma. Limites das plataformas e dos adaptadores do AstrBot:

| Adaptador | Limites |
| --- | --- |
| `aiocqhttp` | O Markdown aparece como foi digitado |
| `qq_official`, `qq_official_webhook` | Os grupos entregam somente mensagens que mencionam o bot. Os nomes aparecem somente quando o QQ os envia, e não há menções. O personagem só pode responder em até 60 minutos e não pode escrever por conta própria |
| `telegram` | Com o modo de privacidade do BotFather ativado, os grupos entregam somente comandos, menções e respostas. Figurinhas animadas não podem ser vistas. Uma pessoa mencionada é reconhecida depois de ter escrito |
| `discord` | Requer o intent Message Content |
| `slack` | As mensagens que o personagem envia por conta própria vão para o canal, e não para um tópico |
| `kook` | O AstrBot 4.25.5 descarta mensagens que contêm somente uma imagem, um arquivo, uma mensagem de voz ou um vídeo; o 4.30.5 as repassa |
| `lark` | Sem a permissão para ler todas as mensagens de grupo, chegam somente as que mencionam o bot. Nomes, citações, mensagens encaminhadas e imagens exigem, cada um, uma permissão própria; a página do personagent as lista |
| `dingtalk` | Os grupos entregam somente mensagens que mencionam o bot. Sem menções nem citações nas respostas |
| `line` | Sem texto citado e sem menções nas respostas. As imagens enviadas precisam de um `callback_api_base` HTTPS público. As mensagens que o personagem envia por conta própria contam para a cota de push |
| `mattermost` | Mensagens de outros bots e de webhooks não são encaminhadas |
| `misskey` | Somente conversas e salas; notas públicas não são encaminhadas. Uma conta nova recebe mensagens somente de seguidores mútuos até que as configurações de privacidade dela sejam alteradas |
| `satori` | Todos os canais de um servidor compartilham uma única conversa |
| `webchat` | Somente conversas privadas |
| `wecom` | Somente conversas privadas, sem citações. No modo de atendimento ao cliente, o personagem não pode escrever por conta própria |
| `wecom_ai_bot` | Os grupos entregam somente mensagens que mencionam o bot. Não há menções, e o personagem não pode escrever por conta própria. Em uma conexão persistente, as imagens precisam de um `msg_push_webhook_url`. Defina `wecom_ai_bot_name` no AstrBot |
| `weixin_official_account` | Somente conversas privadas. No modo passivo, uma resposta por mensagem, em até 5 segundos e sem imagens. O personagem não pode escrever por conta própria |
| `weixin_oc` | Somente conversas privadas |

## Solução de problemas

As linhas do plugin no registro do AstrBot começam com `personagent:`.

| Mensagem no registro | O que fazer |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | Use loopback ou HTTPS com `connector_token` |
| `agent refused the request (403): invalid request envelope` | Use o mesmo token nos dois lados, acerte os dois relógios e não permita que um proxy altere o corpo |
| `agent refused the request (403): stale or invalid sent_at` | A mensagem é mais antiga do que `CONNECTOR_MAX_EVENT_AGE_S` do personagent, em geral após uma parada longa |
| `agent refused the request (403): authentication required`, `only local requests accepted` | Defina o mesmo token nos dois lados |
| `agent at capacity (429)` | Aumente `CONNECTOR_MAX_INFLIGHT` do personagent |
| `agent rejected the body as too large (413)` | Aumente `SERVER_MAX_BODY_BYTES` do personagent |
| `timed out waiting for the agent` | Aumente `timeout_s` ou escolha um modelo mais rápido |
| `agent request failed` | O personagent não está em execução, ou o endereço está incorreto. Informe o endereço base, sem `/v1/events` |
| `outbox: agent has no outbox` | `CONNECTOR_OUTBOX_ENABLED` está desativado no personagent |
| `outbox: no running platform` | O adaptador foi desativado ou renomeado no AstrBot |

Se o modelo do próprio AstrBot responder, o personagent não foi alcançado ou a conversa não está nas listas dele. Se ninguém responder, o personagem decidiu ficar em silêncio ou a conversa aguarda aprovação (`personagent access`). Execute `personagent doctor` e, em seguida, consulte o registro do personagent.

O protocolo está descrito em [docs/connectors.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.pt-BR.md).
