# 連接器 SDK

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

`personagent_connector.py` 以單一檔案實作[連接器通訊協定](../../docs/connectors.zh-TW.md)的用戶端。此模組會為每個請求加上簽章、拒絕不安全的基底 URL，並執行寄件匣迴圈，確保每次投遞最多傳送一次並加以確認。此模組僅需要 `httpx`：將檔案複製到連接器旁，再執行 `pip install httpx`。此模組未發布為套件。

## 範例

此程式是一個完整的連接器，以終端機代替聊天平台：你輸入的每一行會以私訊送達角色，角色的回覆則會顯示於終端機。請先以 `personagent up` 啟動 personagent，或以 `personagent run` 僅執行角色，再從 `personagent_connector.py` 所在的資料夾執行此程式。連接埠為 personagent 的 `.env` 中的 `SERVER_PORT`。

```python
import asyncio
import time
import uuid

from personagent_connector import Connector

BASE_URL = "http://127.0.0.1:8080"
TOKEN = ""  # personagent 資料夾中 .env 的 CONNECTOR_TOKEN；僅在該處為空時留空


def show(item: dict) -> None:
    # 實際的連接器會將每個項目當作一則訊息傳送至平台。
    if item.get("type") == "text":
        print("character:", item["text"])
    else:
        print("character sent:", item.get("type"))


async def deliver(delivery: dict) -> tuple[str, int]:
    # 寄件匣的傳送項目：角色主動傳送的訊息。實際的連接器
    # 透過 delivery["reply_handle"] 找到對應的聊天。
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

`deliver` 傳回 `(status, sent_items)`，其中 status 為 `sent`、`partial`、`failed`、`refused` 或 `unsupported`，與通訊協定中的確認狀態表相同。僅傳送部分項目時，請傳回 `("partial", n)`。迴圈會在下一次請求時確認每次投遞，不會重複傳送；如果在呼叫 `deliver` 之前投遞已逾期，則回報為 `expired`。

## 錯誤

`send_event` 會依呼叫順序送出同一聊天的事件。無法連線至 personagent 時（例如重新啟動期間），會重新傳送事件，最長持續十分鐘（`resend_s`）。

收到錯誤狀態碼時，`send_event` 會擲回 `httpx.HTTPStatusError`。`error_code(exc.response)` 會傳回 personagent 固定不變的 `code`，例如 `invalid_schema` 或 `invalid_envelope`；各代碼的說明請參閱[錯誤表](../../docs/connectors.zh-TW.md#錯誤)。`run_outbox` 不會因請求遭拒而擲回例外；它會記錄狀態碼與 `code`，並以逐漸延長的間隔再次嘗試，最長一分鐘；收到 `404` 後則會等待十分鐘。
