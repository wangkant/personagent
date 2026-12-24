# 連接器通訊協定

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | 繁體中文 | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

連接器用於將一個聊天平台，或涵蓋多個平台的程式，連接至 personagent。連接器將每則訊息轉換為通用的事件，傳送至 `POST /v1/events`，再將回應中的回覆傳回聊天。角色主動傳送的訊息，例如開啟話題的訊息，則透過 `POST /v1/outbox` 取得。

| 連接器 | 平台 | 程式碼 |
|---|---|---|
| 內建 | QQ、個人微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat | `persona_agent/direct/` |
| [AstrBot 外掛程式](../integrations/astrbot/astrbot_plugin_personagent/README.zh-TW.md) | AstrBot 支援的平台 | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.zh-TW.md) | Satori 伺服器（例如 Koishi）支援的平台 | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.zh-TW.md) | 加密的 Matrix 聊天室，以及透過 mautrix 橋接的 WhatsApp、Signal 等 | `integrations/matrix/` |

## 撰寫連接器

1. 接收訊息。略過機器人自己的訊息，以及不屬於訊息的事件。
2. 建立[事件](#事件post-v1events)並傳送。
3. 依序傳送 `replies` 中的回覆，每項各為一則訊息。`owned` 為 true 時，請勿讓其他機器人回覆。
4. 如果平台允許機器人主動傳訊，請一併執行[寄件匣](#寄件匣post-v1outbox)迴圈。

Python 輔助模組 [`integrations/sdk`](../integrations/sdk/README.zh-TW.md) 會為請求加上簽章、維持同一聊天中的訊息順序、等待 personagent 重新啟動，並執行寄件匣迴圈；其說明文件附有一個完整的連接器。

personagent 內建的每個平台都是 `persona_agent/direct/` 中的一個模組，實作 `base.py` 中的 `Platform`。平台在 `persona_agent/direct/__init__.py` 中註冊，並在 `persona_agent/connections.py` 中描述，包括頁面使用的欄位與步驟。`zulip.py` 是一個精簡的範例。

如需測試連接器，請使用執行中的 `personagent up`，或以 `personagent run` 僅執行角色，並以 `curl http://127.0.0.1:8080/health` 檢查。連接埠為 `.env` 中的 `SERVER_PORT`；8080 遭佔用時，`up` 會在該處寫入其他連接埠。

## 位址與簽章

請傳送至回送位址（loopback），或在附上權杖的情況下傳送至 HTTPS 位址，並拒絕其他所有位址。伺服器端的設定請參閱[對外開放端點](deploy.zh-TW.md#對外開放端點)。

頁面與 `personagent up` 會在 `.env` 中建立 `CONNECTOR_TOKEN`。該設定留空時，僅接受同一台電腦上的程式，且無須標頭。設定後，每個請求都必須包含：

| 標頭 | 值 |
|---|---|
| `X-Personagent-Token` | 權杖 |
| `X-Personagent-Timestamp` | Unix 時間（秒），與 personagent 的時間相差不得超過五分鐘 |
| `X-Personagent-Nonce` | 新的隨機值，最多 128 個字元 |
| `X-Personagent-Signature` | `sha256=` 加上十六進位的 HMAC-SHA256，計算內容為 `timestamp + "." + nonce + "." + body`，並以權杖作為金鑰 |

簽章須依實際傳送的請求內容位元組計算。權杖同時也是金鑰，請勿寫入記錄檔。

personagent 以 `platform:id` 的格式儲存 ID，例如 `telegram:-1001234`。請傳送原始 ID，personagent 會加上前綴。請選擇一個不含 `:` 的小寫平台名稱並固定使用，因為記憶會以該名稱歸檔。只有列於 `CONNECTOR_QQ_PLATFORMS` 的平台會使用不帶前綴的 ID，即 QQ 號碼。

## 事件：`POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "攀岩社",
  "sender_id": "42",
  "sender_name": "阿傑",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "小夏，今天過得如何？"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| 欄位 | 說明 |
|---|---|
| `platform`、`conversation_type`、`sender_id`、`message_id`、`sent_at` | 必填。`conversation_type` 為 `group` 或 `dm`；`sent_at` 為 Unix 時間（秒） |
| `conversation_id` | 群組必填 |
| `conversation_name`、`sender_name`、`bot_id` | 顯示給使用者的名稱，以及機器人自己的 ID |
| `conversation_link` | 開啟該群組的 `https://` 位址，最多 512 個字元。頁面會將其與聊天一併顯示；之後的訊息未提供時，會沿用先前的位址 |
| `parent_id` | 聊天為討論串時（例如在 Discord 上），其所屬的群組。討論串各有獨立的脈絡與記憶；除非單獨列出，否則回覆、等待核准、拒絕與靜音的狀態皆與群組相同。請以群組的名稱作為 `conversation_name` |
| `thread_name` | 討論串的名稱，最多 127 個字元。頁面會將其顯示於群組名稱之後 |
| `addressed` | 訊息提及機器人或回覆其訊息時為 true。轉傳訊息中的提及不計入 |
| `segments` | 依序排列的內容，請參閱下文 |
| `connector_id`、`reply_handle` | 字串，用於寄件匣。前者為固定的 ID，每個連接器各不相同，最多 128 個字元；後者為之後聯繫該聊天所需的資料，最多 512 個字元。其他格式會略過，且不會產生錯誤 |
| `capabilities` | `outbox`：會讀取寄件匣。`quote_text`：會傳送引用的文字。`text_only`：該聊天無法顯示圖片 |
| `prefiltered` | 預設為 true：回覆你轉送的所有對象，除非 `ACCESS_GROUPS` 或 `ACCESS_DM_USERS` 中有該平台的項目。設為 false 時，僅回覆所列的項目。如需讓新聊天要求核准，請將平台名稱加入 `.env` 中的 `ACCESS_APPROVAL_PLATFORMS` |
| `proactive` | 請參閱[不使用寄件匣的主動傳訊](#不使用寄件匣的主動傳訊) |

| 片段 | 欄位 |
|---|---|
| `text` | `text` |
| `mention` | `user_id`、`name`。`user_id` 等於 `bot_id` 時，表示提及機器人 |
| `image` | `url` 或 `b64`；以圖片傳送的貼圖須加上 `sticker: true` |
| `emoji` | `name`；自訂表情符號或平台貼圖的 `id` |
| `media` | `kind`：`voice`、`video`、`file`、`photo` 或 `sticker`；檔案的 `name`、語音訊息的 `transcript`、貼圖的 `emoji`。用於角色無法讀取的內容 |
| `forward` | 原作者的 `name`。其後的片段為轉傳內容，不是傳送者自己的話 |
| `reply` | 所引用訊息的 `message_id`、`text`、`sender_id`、`sender_name` |

請以 `media` 片段描述媒體，切勿使用「（語音訊息）」之類的文字，否則會視為傳送者輸入的內容。

回應：

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "還不錯，就是下了一整個下午的雨", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`：personagent 已接手此訊息，即使角色選擇不回覆、`replies` 為空。為 false 時，表示該聊天不在允許清單中，或 personagent 無法回覆；此時可由其他機器人回覆。
- `mention_user_id`：提及此人。其值為 `platform:id`，使用前請移除前綴。
- `reason: "excuse"` 表示因模型發生錯誤而傳送的簡短訊息，請比照其他訊息傳送。
- `handled`：已送出內容，僅供統計使用。

規則：

- **時間上限。** 請求會持續到整次回覆完成。請至少預留 `LLM_TIMEOUT_S` 的三倍時間，預設為 360 秒，因為一則訊息可能須先等待前一則處理完成。
- **接連傳送的訊息**會合併為一次回覆。只有最後一則訊息的請求會包含回覆；其他請求傳回 `owned: true`，不含回覆。
- **重複的訊息**不會再次得到回覆，並傳回 `owned: true`，不含回覆。逾時後請勿重新傳送訊息；連線失敗時（例如重新啟動期間），請以相同的 `message_id` 重新傳送相同的事件。
- **回覆進行期間收到的記憶指令**，會在稍後透過寄件匣回覆，或包含在等待中的請求回應內。
- **較舊的訊息。** 啟動後不久收到的群組訊息，如果已超過 10 分鐘，角色會閱讀，但不會回覆。

## 寄件匣：`POST /v1/outbox`

personagent 不會立即回應，而是等到有訊息待傳送，或經過 `wait_s`（最多 30 秒）為止。下一個請求須附上前一次的結果。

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
  "items": [{"type": "text", "text": "還有人醒著嗎"}]
}], "next_wait_s": 25}
```

`items` 的格式與 `replies` 相同。`reason` 為 `proactive`、`follow_up` 或 `excuse`。聊天傳送過附有 `reply_handle` 的訊息後，角色才能主動聯繫該聊天。

| `status` | 說明 |
|---|---|
| `sent` | 全部已傳送 |
| `partial` | 已傳送前 `sent_items` 項 |
| `failed` | 未傳送任何內容 |
| `expired` | 未在 `expires_in_s` 內開始傳送 |
| `refused` | 連接器已不再服務此聊天 |
| `unsupported` | 平台不允許在此傳送；在 `reply_handle` 變更之前，personagent 不會再嘗試 |

- 每筆投遞只會交付一次。請勿重複傳送相同的 `delivery_id`。
- 請依序傳送同一聊天的投遞內容，再立即發出下一個請求。只有經過確認的訊息才視為已傳送。
- 超過 90 秒未發出請求的連接器會視為離線，其訊息不會排入寄件匣。
- 收到 `404` 與 `outbox_disabled` 後，請等待約十分鐘再發出下一個請求。

## 不使用寄件匣的主動傳訊

你可以用自己的排程程式發起私訊：傳送一個 `dm` 事件，加上 `"proactive": true` 與新的 `message_id`。其中的文字是給角色的提示，例如「對方今天早上考試」，最多 500 個字元，且不會記錄為對方說過的話。角色可能選擇不傳送訊息。此提示會計入 `PROACTIVE_DM_COOLDOWN_S`。在群組中，此欄位沒有作用。

## 錯誤

發生錯誤時，回應為 `{"error": "...", "code": "..."}`。`code` 固定不變，說明文字則可能變更。

| 狀態碼 | `code` | 原因 |
|---|---|---|
| 400 | `invalid_schema` | 缺少欄位或欄位不正確，或請求內容屬於另一個端點；`error` 會指出該欄位 |
| 400 | `client_disconnected` | 呼叫端在傳送期間中斷連線 |
| 403 | `unauthenticated` | 未設定 `CONNECTOR_TOKEN`，且呼叫端位於其他電腦 |
| 403 | `non_local_request` | 未設定 `CONNECTOR_TOKEN`，且請求來自瀏覽器、代理伺服器或其他主機名稱 |
| 403 | `invalid_envelope` | 權杖或簽章不正確、缺少標頭、時間相差超過五分鐘，或 nonce 已使用過 |
| 403 | `forbidden` | `/health/details`：缺少權杖或權杖不正確 |
| 403 | `stale_event` | `sent_at` 與目前時間相差超過 `CONNECTOR_MAX_EVENT_AGE_S`，或以毫秒為單位 |
| 404 | `outbox_disabled` | 寄件匣或角色已關閉 |
| 408 | `body_timeout` | 傳送請求內容超過 30 秒 |
| 413 | `body_too_large` | 超過 `SERVER_MAX_BODY_BYTES`，通常是因為圖片過大 |
| 429 | `capacity_exceeded` | 同時處理的請求過多，請依 `Retry-After` 等待 |

## 其他端點

- `GET /health` 傳回 `{"status": "ok", "agent_enabled": true}`。值為 false 時，表示未設定模型金鑰，或已關閉回覆。`GET /health/details` 請參閱[對外開放端點](deploy.zh-TW.md#對外開放端點)。
- `/api/dashboard/` 供同一台電腦上的頁面與 `personagent memory` 使用。此端點需要 `runtime/dashboard.token` 中的權杖，不屬於公開介面，格式可能隨任何版本變更。在指令碼中請使用 `personagent memory list --json`。

## `tools/` 中的指令碼

供使用儲存庫副本（clone）的人使用。各檔案的開頭說明其用法。

| 指令碼 | 用途 | 模型請求 |
|---|---|---|
| `behavior_eval.py` | 以 `tools/evals/` 中的案例，評測角色的發言時機、符合人設的程度、學習與記憶。`persona` 與 `learning` 測試組需要另一個模型擔任評分者（`BENCH_JUDGE_MODEL`） | 大量；使用 `--suite memory` 時無 |
| `import_stickers_folder.py` | 將一個資料夾中的圖片加入貼圖庫 | 每張圖片一次；使用 `--no-tag` 或 `--dry-run` 時無 |
| `bootstrap_from_history.py` | 透過 NapCat 從 QQ 群組收集貼圖與訊息長度 | 無 |
| `sticker_holdout_eval.py` | 依據你自己的標註，檢查貼圖的選擇 | 每張圖片數次 |
| `package_smoke.py`、`welcome_smoke.py`、`window_smoke.py`、`docker_smoke.py` | 完整測試已安裝的套件、頁面、應用程式視窗與映像檔 | 無 |
| `locale_gaps.py`、`release_notes.py`、`make_app_icon.py`、`make_figures.py` | 缺少的翻譯、版本的更新說明、應用程式圖示、角色的姿勢圖 | 無 |
