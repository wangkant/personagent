# 커넥터 SDK

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py`는 [커넥터 프로토콜](../../docs/connectors.ko.md)의 클라이언트 쪽을 구현한 파일입니다. 요청마다 서명하고, 안전하지 않은 기본 URL을 거부하며, 메시지를 최대 한 번만 전달하고 결과를 알리는 아웃박스 루프를 실행합니다. `httpx`만 필요하므로 이 파일을 커넥터 옆에 복사하고 `pip install httpx`를 실행하십시오. 패키지로는 배포하지 않습니다.

## 예제

다음 프로그램은 터미널을 플랫폼 대신 사용하는 완전한 커넥터입니다. 입력한 줄은 각각 개인 메시지로 캐릭터에게 전달되고, 캐릭터의 답장이 출력됩니다. `personagent up` 또는 캐릭터만 실행하는 `personagent run`으로 personagent를 시작한 후, `personagent_connector.py`가 있는 폴더에서 프로그램을 실행하십시오. 포트는 personagent의 `.env`에 있는 `SERVER_PORT`입니다.

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # personagent 폴더의 .env에 있는 CONNECTOR_TOKEN. 그 값이 비어 있을 때만 비워 둡니다


def show(item: dict) -> None:
    # 실제 커넥터는 각 항목을 메시지 하나로 플랫폼에 보냅니다.
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # 아웃박스 전달: 캐릭터가 스스로 보내는 메시지입니다. 실제 커넥터는
    # delivery["reply_handle"]로 해당 채팅을 찾습니다.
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

`deliver`는 `(status, sent_items)`를 반환합니다. status는 프로토콜의 결과 표에 있는 `sent`, `partial`, `failed`, `refused`, `unsupported` 중 하나입니다. 일부 항목만 보낸 경우 `("partial", n)`을 반환하십시오. 루프는 각 전달의 결과를 다음 요청에 담아 알리고, 같은 항목을 두 번 보내지 않으며, `deliver`를 호출하기 전에 시간이 지난 항목은 `expired`로 알립니다.

## 오류

`send_event`는 한 채팅의 이벤트를 호출한 순서대로 전달합니다. 다시 시작하는 동안처럼 personagent에 연결할 수 없으면 최대 10분(`resend_s`) 동안 이벤트를 다시 보냅니다.

오류 상태를 받으면 `send_event`는 `httpx.HTTPStatusError` 예외를 발생시킵니다. `error_code(exc.response)`는 `invalid_schema`나 `invalid_envelope`와 같이 바뀌지 않는 personagent의 `code`를 반환하며, 각 코드의 의미는 [오류 표](../../docs/connectors.ko.md#오류)에 있습니다. `run_outbox`는 요청이 거부되어도 예외를 발생시키지 않습니다. 상태와 코드를 로그에 기록하고 간격을 최대 1분까지 늘려 가며 다시 시도합니다. `404`를 받으면 10분 동안 기다립니다.
