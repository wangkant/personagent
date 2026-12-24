# Protocolo de conectores

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | Português (Brasil) | [Русский](connectors.ru.md)

Um conector liga ao personagent uma plataforma de mensagens ou um programa que abrange várias. Ele transforma cada mensagem em um evento de formato comum, envia o evento para `POST /v1/events` e entrega na conversa as respostas recebidas. As mensagens que o personagem envia por conta própria, como a abertura de uma conversa, são obtidas em `POST /v1/outbox`.

| Conector | Plataformas | Código |
|---|---|---|
| Integrado | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [Plugin do AstrBot](../integrations/astrbot/astrbot_plugin_personagent/README.pt-BR.md) | As plataformas do AstrBot | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.pt-BR.md) | As plataformas de um servidor Satori, como o Koishi | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.pt-BR.md) | Salas criptografadas do Matrix, além de WhatsApp, Signal e outros por pontes mautrix | `integrations/matrix/` |

## Escrever um conector

1. Receba uma mensagem. Ignore as mensagens do próprio bot e os eventos que não são mensagens.
2. Monte o [evento](#eventos-post-v1events) e envie-o.
3. Entregue as `replies` em ordem, cada uma como uma mensagem separada. Quando `owned` for verdadeiro, não deixe nenhum outro bot responder.
4. Se a plataforma permite que um bot inicie conversas, execute também o ciclo da [caixa de saída](#caixa-de-saída-post-v1outbox).

O auxiliar em Python [`integrations/sdk`](../integrations/sdk/README.pt-BR.md) assina as requisições, mantém em ordem as mensagens de uma conversa, espera o personagent voltar quando ele é reiniciado e executa o ciclo da caixa de saída; o README dele contém um conector completo.

Uma plataforma integrada ao personagent é um módulo em `persona_agent/direct/` que implementa `Platform`, de `base.py`. Ela é registrada em `persona_agent/direct/__init__.py` e descrita, com os campos e as etapas que a página mostra, em `persona_agent/connections.py`. `zulip.py` é um exemplo compacto.

Para testar um conector, deixe `personagent up` em execução ou, para ter somente o personagem, `personagent run`, e verifique o estado com `curl http://127.0.0.1:8080/health`. A porta é a de `SERVER_PORT` no `.env`; `up` grava outra ali quando a 8080 está ocupada.

## Endereços e assinatura

Envie para um endereço de loopback ou para HTTPS com um token; recuse qualquer outro destino. [Expor os endpoints](deploy.pt-BR.md#expor-os-endpoints) trata do lado do servidor.

A página e `personagent up` criam `CONNECTOR_TOKEN` no `.env`. Enquanto ele está em branco, somente programas no mesmo computador são aceitos, sem cabeçalhos. Quando está definido, cada requisição leva:

| Cabeçalho | Valor |
|---|---|
| `X-Personagent-Token` | O token |
| `X-Personagent-Timestamp` | Segundos Unix, com no máximo cinco minutos de diferença em relação ao relógio do personagent |
| `X-Personagent-Nonce` | Um novo valor aleatório, com no máximo 128 caracteres |
| `X-Personagent-Signature` | `sha256=` e o HMAC-SHA256 em hexadecimal de `timestamp + "." + nonce + "." + body`, com o token como chave |

A assinatura abrange os bytes do corpo exatamente como foram enviados. O token é também a chave; não o deixe aparecer em registros.

O personagent armazena os IDs como `platform:id`, por exemplo `telegram:-1001234`. Envie os IDs sem prefixo; o personagent o acrescenta. Escolha um nome de plataforma em minúsculas, sem `:`, e não o altere, porque a memória é organizada por ele. Somente as plataformas listadas em `CONNECTOR_QQ_PLATFORMS` mantêm IDs sem prefixo, que são números do QQ.

## Eventos: `POST /v1/events`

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

| Campo | Significado |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | Obrigatórios. `conversation_type` é `group` ou `dm`; `sent_at` é informado em segundos Unix |
| `conversation_id` | Obrigatório para um grupo |
| `conversation_name`, `sender_name`, `bot_id` | Os nomes como as pessoas os veem e o ID do próprio bot |
| `conversation_link` | O endereço `https://` que abre o grupo, com no máximo 512 caracteres. A página o mostra junto à conversa e o mantém mesmo que mensagens posteriores não o tragam |
| `parent_id` | O grupo do qual esta conversa é um tópico, como no Discord. O tópico mantém contexto e memória próprios e é respondido, retido para aprovação, recusado ou silenciado como o grupo, a menos que ele mesmo esteja em uma lista. Envie o nome do grupo em `conversation_name` |
| `thread_name` | O nome do tópico, com no máximo 127 caracteres. A página o mostra depois do nome do grupo |
| `addressed` | Verdadeiro quando a mensagem menciona o bot ou responde a ele. Uma menção dentro de uma mensagem encaminhada não conta |
| `segments` | O conteúdo, em ordem; consulte abaixo |
| `connector_id`, `reply_handle` | Strings, necessárias para a caixa de saída. A primeira é um ID fixo, diferente para cada conector, com no máximo 128 caracteres; a segunda é o que você precisa para alcançar a conversa depois, com no máximo 512. Qualquer outro valor é ignorado sem erro |
| `capabilities` | `outbox`: consulta a caixa de saída. `quote_text`: envia o texto citado. `text_only`: a conversa não consegue mostrar imagens |
| `prefiltered` | Verdadeiro por padrão: todos os que você encaminha recebem resposta, a menos que `ACCESS_GROUPS` ou `ACCESS_DM_USERS` tenha entradas para a plataforma. Falso: somente essas entradas recebem resposta. Para que novas conversas peçam aprovação, adicione o nome da plataforma a `ACCESS_APPROVAL_PLATFORMS`, no `.env` |
| `proactive` | Consulte [Iniciar conversas sem a caixa de saída](#iniciar-conversas-sem-a-caixa-de-saída) |

| Segmento | Campos |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. É o bot quando `user_id` é igual a `bot_id` |
| `image` | `url` ou `b64`; `sticker: true` para uma figurinha enviada como imagem |
| `emoji` | `name`, `id` de um emoji personalizado ou de uma figurinha da plataforma |
| `media` | `kind`: `voice`, `video`, `file`, `photo` ou `sticker`; `name` de um arquivo, `transcript` de uma mensagem de voz, `emoji` de uma figurinha. Para conteúdo que o personagem não consegue ver |
| `forward` | `name` do autor original. Os segmentos seguintes são encaminhados e não são palavras do remetente |
| `reply` | `message_id`, `text`, `sender_id`, `sender_name` da mensagem citada |

Descreva mídias com um segmento `media`, nunca com palavras como “(mensagem de voz)”, que pareceriam digitadas pelo remetente.

A resposta:

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`: o personagent assumiu a mensagem, mesmo que tenha decidido ficar em silêncio e `replies` esteja vazio. Falso significa que a conversa não está nas listas dele ou que ele não pode responder; nesse caso, outro bot pode fazê-lo.
- `mention_user_id`: mencione essa pessoa. O valor é `platform:id`; remova o prefixo antes de usá-lo.
- `reason: "excuse"` marca uma mensagem curta enviada porque o modelo falhou. Entregue-a como qualquer outra.
- `handled`: algo foi entregue. Serve apenas para estatísticas.

Regras:

- **Tempo limite.** A requisição dura o turno inteiro. Aguarde pelo menos três vezes `LLM_TIMEOUT_S`, 360 segundos por padrão, porque uma mensagem pode ter de esperar a anterior.
- **Mensagens em sequência rápida** formam um único turno. Somente a requisição da última mensagem traz as respostas; as demais retornam `owned: true` sem nenhuma.
- **Mensagens repetidas** não são respondidas de novo; retornam `owned: true` sem respostas. Após um tempo limite esgotado, não envie a mensagem novamente; quando a conexão falhar, como em uma reinicialização, envie outra vez o mesmo evento com o mesmo `message_id`.
- **Comandos de memória** durante um turno em andamento são respondidos depois, pela caixa de saída ou na resposta de uma requisição em espera.
- **Mensagens antigas.** Uma mensagem de grupo com mais de 10 minutos que chega logo após o início é lida, mas não respondida.

## Caixa de saída: `POST /v1/outbox`

O personagent mantém a requisição aberta até haver uma mensagem à espera ou até que `wait_s` (no máximo 30) se esgote. A requisição seguinte leva os resultados da anterior.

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

`items` tem a forma de `replies`. `reason` é `proactive`, `follow_up` ou `excuse`. O personagem só pode escrever em uma conversa depois de receber dela uma mensagem com `reply_handle`.

| `status` | Significado |
|---|---|
| `sent` | Tudo foi enviado |
| `partial` | Os primeiros `sent_items` itens foram enviados |
| `failed` | Nada foi enviado |
| `expired` | O envio não começou dentro de `expires_in_s` |
| `refused` | O conector não atende mais essa conversa |
| `unsupported` | A plataforma não permite isso ali; o personagent não tenta de novo até que `reply_handle` mude |

- Uma entrega é fornecida uma única vez. Nunca envie o mesmo `delivery_id` duas vezes.
- Envie em ordem as entregas de uma conversa e consulte novamente logo depois. Somente as mensagens confirmadas contam como ditas.
- Um conector que não consulta há 90 segundos é considerado ausente, e nada é colocado na fila para ele.
- Após `404` com `outbox_disabled`, aguarde cerca de dez minutos antes da próxima consulta.

## Iniciar conversas sem a caixa de saída

Um agendador próprio pode iniciar uma conversa privada: envie um evento `dm` com `"proactive": true` e um novo `message_id`. O texto é uma indicação para o personagem, como “a prova dela foi hoje de manhã”, com no máximo 500 caracteres, e não é armazenado como palavras da pessoa. O personagem pode ficar em silêncio. A indicação conta para `PROACTIVE_DM_COOLDOWN_S`. Em grupos, esse campo não tem efeito.

## Erros

Em caso de erro, a resposta é `{"error": "...", "code": "..."}`. O `code` é estável; a frase pode mudar.

| Status | `code` | Causa |
|---|---|---|
| 400 | `invalid_schema` | Um campo está ausente ou incorreto, ou o corpo pertence ao outro endpoint; `error` indica o campo |
| 400 | `client_disconnected` | Quem chamou fechou a conexão durante o envio |
| 403 | `unauthenticated` | `CONNECTOR_TOKEN` não está definido, e quem chamou está em outro computador |
| 403 | `non_local_request` | `CONNECTOR_TOKEN` não está definido, e a requisição veio por um navegador, por um proxy ou com outro nome de host |
| 403 | `invalid_envelope` | Token ou assinatura incorretos, um cabeçalho ausente, relógios com mais de cinco minutos de diferença ou um nonce já usado |
| 403 | `forbidden` | `/health/details`: o token está ausente ou incorreto |
| 403 | `stale_event` | `sent_at` está a mais de `CONNECTOR_MAX_EVENT_AGE_S` do horário atual ou está em milissegundos |
| 404 | `outbox_disabled` | A caixa de saída ou o personagem está desativado |
| 408 | `body_timeout` | O corpo levou mais de 30 segundos |
| 413 | `body_too_large` | Mais de `SERVER_MAX_BODY_BYTES`, em geral por causa de uma imagem |
| 429 | `capacity_exceeded` | Requisições demais ao mesmo tempo; aguarde o tempo de `Retry-After` |

## Outros endpoints

- `GET /health` responde `{"status": "ok", "agent_enabled": true}`. Falso significa que nenhuma chave de modelo está definida ou que as respostas estão desativadas. `GET /health/details` está descrito em [Expor os endpoints](deploy.pt-BR.md#expor-os-endpoints).
- `/api/dashboard/` atende a página e `personagent memory` no mesmo computador. Ele exige o token que está em `runtime/dashboard.token` e não é uma interface pública; a forma dele pode mudar em qualquer versão. Em scripts, use `personagent memory list --json`.

## Scripts em `tools/`

Para quem trabalha a partir de um clone. O início de cada arquivo explica como usá-lo.

| Script | Finalidade | Solicitações ao modelo |
|---|---|---|
| `behavior_eval.py` | Mede quando o personagem fala, até que ponto ele se mantém fiel à persona, o aprendizado e a memória, com os casos em `tools/evals/`. Os conjuntos `persona` e `learning` precisam de um segundo modelo como avaliador (`BENCH_JUDGE_MODEL`) | Muitas; nenhuma com `--suite memory` |
| `import_stickers_folder.py` | Adiciona uma pasta de imagens à coleção de figurinhas | Uma por imagem; nenhuma com `--no-tag` ou `--dry-run` |
| `bootstrap_from_history.py` | Coleta figurinhas e comprimentos de mensagens de grupos do QQ pelo NapCat | Nenhuma |
| `sticker_holdout_eval.py` | Compara a escolha de figurinhas com os seus próprios rótulos | Várias por imagem |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | Testam do início ao fim um pacote instalado, a página, a janela do programa e a imagem do Docker | Nenhuma |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | Traduções ausentes, as notas de uma versão, o ícone do programa, as poses dos personagens | Nenhuma |
