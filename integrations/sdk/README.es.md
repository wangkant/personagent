# SDK de conectores

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | Español | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py` es la parte cliente del [protocolo de conectores](../../docs/connectors.es.md) en un solo archivo. Firma cada solicitud, rechaza una URL base insegura y ejecuta el bucle de la bandeja de salida, en el que cada mensaje se entrega una vez como máximo y se confirma. Solo necesita `httpx`: copie el archivo junto a su conector y ejecute `pip install httpx`. No se publica como paquete.

## Ejemplo

Este programa es un conector completo para una plataforma de prueba, el terminal: cada línea que escribe llega al personaje como mensaje privado, y sus respuestas se muestran en pantalla. Inicie personagent con `personagent up`, o con `personagent run` para iniciar solo el personaje, y ejecute después el programa desde la carpeta que contiene `personagent_connector.py`. El puerto es `SERVER_PORT`, en el `.env` de personagent.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # CONNECTOR_TOKEN del .env de la carpeta de personagent; en blanco solo si allí también lo está


def show(item: dict) -> None:
    # Un conector real envía cada elemento a la plataforma como un mensaje.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # Una entrega de la bandeja de salida: un mensaje que el personaje envía por
    # iniciativa propia. Un conector real localiza el chat con delivery["reply_handle"].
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

`deliver` devuelve `(status, sent_items)`, donde `status` es `sent`, `partial`, `failed`, `refused` o `unsupported`, como en la tabla de confirmaciones del protocolo. Si solo se enviaron algunos elementos, devuelva `("partial", n)`. El bucle confirma cada entrega en la consulta siguiente, no envía ninguna dos veces e indica como `expired` una entrega cuyo plazo venció antes de llamar a `deliver`.

## Errores

`send_event` transmite los eventos de un chat en el orden de las llamadas. Mientras no se puede acceder a personagent, como durante un reinicio, vuelve a enviar un evento durante un máximo de diez minutos (`resend_s`).

`send_event` lanza `httpx.HTTPStatusError` ante un estado de error. `error_code(exc.response)` devuelve el `code` estable de personagent, como `invalid_schema` o `invalid_envelope`; la [tabla de errores](../../docs/connectors.es.md#errores) explica cada uno. `run_outbox` nunca lanza una excepción por una consulta rechazada. Anota en el registro el estado y el código, y lo intenta de nuevo con una pausa creciente de hasta un minuto; después de un `404` espera diez minutos.
