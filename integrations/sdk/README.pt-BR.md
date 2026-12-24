# SDK de conectores

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português (Brasil) | [Русский](README.ru.md)

`personagent_connector.py` é o lado cliente do [protocolo de conectores](../../docs/connectors.pt-BR.md) em um único arquivo. Ele assina cada requisição, recusa uma URL base insegura e executa o ciclo da caixa de saída, em que cada entrega é feita no máximo uma vez e confirmada. Ele precisa somente do `httpx`: copie o arquivo para a pasta do seu conector e execute `pip install httpx`. Ele não é publicado como pacote.

## Exemplo

Este programa é um conector completo para uma plataforma simulada, o terminal: cada linha digitada chega ao personagem como uma mensagem privada, e as respostas dele são exibidas. Inicie o personagent com `personagent up` ou, somente com o personagem, com `personagent run` e, em seguida, execute o programa na pasta que contém `personagent_connector.py`. A porta é a de `SERVER_PORT` no `.env` do personagent.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # CONNECTOR_TOKEN do .env na pasta do personagent; em branco somente se também estiver em branco lá


def show(item: dict) -> None:
    # Um conector real envia cada item à plataforma como uma mensagem.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # Uma entrega da caixa de saída: uma mensagem que o personagem envia por iniciativa
    # própria. Um conector real encontra a conversa por delivery["reply_handle"].
    for item in delivery["items"]:
        show(item)
    return "sent", len(delivery["items"])


async def chat(conn: Connector) -> None:
    while True:
        try:
            text = await asyncio.to_thread(input, "> ")
        except EOFError:
            return
        if not text.strip():
            continue
        answer = await conn.send_event({
            "platform": "console",
            "conversation_type": "dm",
            "sender_id": "me",
            "sender_name": "Me",
            "bot_id": "bot",
            "message_id": uuid.uuid4().hex,
            "sent_at": int(time.time()),
            "addressed": True,
            "segments": [{"type": "text", "text": text}],
            "reply_handle": "me",
            "capabilities": ["outbox"],
        })
        for item in answer["replies"]:
            show(item)
        if not answer["owned"]:
            print("(personagent did not take this message)")


async def main() -> None:
    conn = Connector(BASE_URL, TOKEN, connector_id="console-1")
    outbox = asyncio.create_task(conn.run_outbox(deliver))
    try:
        await chat(conn)
    finally:
        outbox.cancel()
        await conn.aclose()


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
```

`deliver` retorna `(status, sent_items)`, em que o status é `sent`, `partial`, `failed`, `refused` ou `unsupported`, como na tabela de status do protocolo. Quando somente alguns itens foram enviados, retorne `("partial", n)`. O ciclo confirma cada entrega na consulta seguinte, não envia nenhuma duas vezes e informa como `expired` uma entrega cujo prazo terminou antes que `deliver` fosse chamado.

## Erros

`send_event` entrega os eventos de uma conversa na ordem das chamadas. Enquanto não é possível acessar o personagent, como durante uma reinicialização, ele reenvia o evento por até dez minutos (`resend_s`).

`send_event` lança `httpx.HTTPStatusError` para um status de erro. `error_code(exc.response)` retorna o `code` estável do personagent, como `invalid_schema` ou `invalid_envelope`; a [tabela de erros](../../docs/connectors.pt-BR.md#erros) explica cada um. `run_outbox` nunca lança uma exceção por uma consulta recusada. Ele registra o status e o código e tenta novamente com uma pausa crescente de até um minuto; após um `404`, aguarda dez minutos.
