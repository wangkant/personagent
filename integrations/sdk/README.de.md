# Konnektor-SDK

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py` ist die Client-Seite des [Konnektor-Protokolls](../../docs/connectors.de.md) in einer einzigen Datei. Sie signiert jede Anfrage, lehnt eine unsichere Basis-URL ab, fragt die Outbox ab, stellt jede Nachricht höchstens einmal zu und bestätigt sie. Erforderlich ist nur `httpx`: Kopieren Sie die Datei neben Ihren Konnektor und führen Sie `pip install httpx` aus. Als Paket wird sie nicht veröffentlicht.

## Beispiel

Dieses Programm ist ein vollständiger Konnektor; als Plattform dient das Terminal: Jede eingegebene Zeile erreicht die Figur als private Nachricht, und ihre Antworten werden ausgegeben. Starten Sie personagent mit `personagent up` oder, nur für die Figur, mit `personagent run`, und führen Sie das Programm dann in dem Ordner aus, der `personagent_connector.py` enthält. Den Port gibt `SERVER_PORT` in der `.env` von personagent an.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # CONNECTOR_TOKEN aus .env im personagent-Ordner; nur leer, wenn es auch dort leer ist


def show(item: dict) -> None:
    # Ein echter Konnektor sendet jedes Element als eigene Nachricht an die Plattform.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # Eine Zustellung aus der Outbox: eine Nachricht, die die Figur von sich aus sendet.
    # Ein echter Konnektor findet den Chat über delivery["reply_handle"].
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

`deliver` gibt `(status, sent_items)` zurück; status ist `sent`, `partial`, `failed`, `refused` oder `unsupported`, wie in der Tabelle der Bestätigungen im Protokoll. Wurden nur einige Elemente gesendet, geben Sie `("partial", n)` zurück. `run_outbox` bestätigt jede Zustellung bei der nächsten Abfrage, sendet keine zweimal und meldet eine Zustellung als `expired`, wenn ihre Frist vor dem Aufruf von `deliver` abgelaufen ist.

## Fehler

`send_event` übergibt die Ereignisse eines Chats in der Reihenfolge der Aufrufe. Solange personagent nicht erreichbar ist, etwa während eines Neustarts, sendet es ein Ereignis bis zu zehn Minuten lang erneut (`resend_s`).

`send_event` löst bei einem Fehlerstatus `httpx.HTTPStatusError` aus. `error_code(exc.response)` gibt den gleichbleibenden `code` von personagent zurück, etwa `invalid_schema` oder `invalid_envelope`; die [Fehlertabelle](../../docs/connectors.de.md#fehler) erklärt jeden davon. `run_outbox` löst bei einer abgelehnten Abfrage nie eine Ausnahme aus. Es protokolliert den Status und den Code und versucht es erneut, wobei die Pausen bis auf eine Minute anwachsen; nach einem `404` wartet es zehn Minuten.
