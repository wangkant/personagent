# SDK для коннекторов

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | Русский

`personagent_connector.py` — это клиентская сторона [протокола коннекторов](../../docs/connectors.ru.md) в одном файле. Он подписывает каждый запрос, отклоняет небезопасный базовый URL и выполняет цикл исходящей очереди с доставкой не более одного раза и подтверждениями. Ему нужен только `httpx`: скопируйте файл в папку своего коннектора и выполните `pip install httpx`. В виде пакета он не публикуется.

## Пример

Эта программа — полный коннектор, в котором платформу заменяет терминал: каждая введённая строка поступает персонажу как личное сообщение, а его ответы выводятся на экран. Запустите personagent командой `personagent up` или, если нужен только персонаж, `personagent run`, а затем запустите программу из папки, в которой лежит `personagent_connector.py`. Порт задаёт `SERVER_PORT` в `.env` personagent.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # CONNECTOR_TOKEN из .env в папке personagent; пусто, только если он пуст и там


def show(item: dict) -> None:
    # Настоящий коннектор отправляет каждый элемент на платформу отдельным сообщением.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # Доставка из исходящей очереди: сообщение, которое персонаж отправляет по своей
    # инициативе. Настоящий коннектор находит чат по delivery["reply_handle"].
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

`deliver` возвращает `(status, sent_items)`, где status равен `sent`, `partial`, `failed`, `refused` или `unsupported`, как в таблице подтверждений протокола. Если отправлена только часть элементов, верните `("partial", n)`. Цикл подтверждает каждую доставку при следующем запросе, ни одну не отправляет дважды и сообщает о доставке как `expired`, если её срок истёк до вызова `deliver`.

## Ошибки

`send_event` передаёт события одного чата в порядке вызовов. Пока personagent недоступен, например во время перезапуска, событие отправляется повторно в течение не более десяти минут (`resend_s`).

При коде ошибки `send_event` вызывает исключение `httpx.HTTPStatusError`. `error_code(exc.response)` возвращает постоянный `code` personagent, например `invalid_schema` или `invalid_envelope`; каждый из них объяснён в [таблице ошибок](../../docs/connectors.ru.md#ошибки). `run_outbox` никогда не вызывает исключение из-за отклонённого запроса: он записывает в журнал код HTTP и `code` и повторяет попытку с растущей паузой, не превышающей одной минуты; после `404` он ждёт десять минут.
