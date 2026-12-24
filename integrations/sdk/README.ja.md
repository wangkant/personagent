# コネクター SDK

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py` は、[コネクタープロトコル](../../docs/connectors.ja.md)のクライアント側を 1 つのファイルにまとめたものです。各リクエストに署名し、安全でないベース URL を拒否します。アウトボックスのループは、各配信を 2 回以上送信することはなく、結果を報告します。必要なのは `httpx` だけです。ファイルをコネクターと同じ場所にコピーし、`pip install httpx` を実行してください。パッケージとしては公開していません。

## 例

次のプログラムは、ターミナルをプラットフォームに見立てた、そのまま動作するコネクターです。入力した各行が DM としてキャラクターに届き、返信が表示されます。`personagent up`、またはキャラクターのみを動かす `personagent run` で personagent を起動してから、`personagent_connector.py` のあるフォルダーでこのプログラムを実行してください。ポートは、personagent の `.env` の `SERVER_PORT` です。

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # personagent フォルダーの .env にある CONNECTOR_TOKEN。空欄にするのは .env でも空欄の場合のみ


def show(item: dict) -> None:
    # 実際のコネクターは、各項目を 1 件のメッセージとしてプラットフォームに送信します。
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # アウトボックスの配信：キャラクターが自分から送信するメッセージ。実際の
    # コネクターは delivery["reply_handle"] でチャットを特定します。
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

`deliver` は `(status, sent_items)` を返します。status は、プロトコルの結果の表と同じ `sent`、`partial`、`failed`、`refused`、`unsupported` のいずれかです。一部の項目だけを送信できた場合は、`("partial", n)` を返してください。ループは、各配信の結果を次の取得のときに報告し、同じ配信を 2 回送信することはありません。`deliver` を呼び出す前に期限が切れた配信は、`expired` として報告します。

## エラー

`send_event` は、1 つのチャットのイベントを呼び出された順序で送信します。再起動中など、personagent に接続できない間は、最長 10 分間イベントを再送します（`resend_s`）。

`send_event` は、エラーのステータスに対して `httpx.HTTPStatusError` を送出します。`error_code(exc.response)` は、`invalid_schema` や `invalid_envelope` など、personagent の変わらない `code` を返します。それぞれの意味は、[エラーの表](../../docs/connectors.ja.md#エラー)を参照してください。`run_outbox` は、取得が拒否されても例外を送出しません。ステータスとコードをログに記録し、間隔を最長 1 分まで延ばしながら再試行します。`404` の後は 10 分待ちます。
