# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

此外掛程式將 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 連接至 [personagent](https://github.com/wangkant/personagent)：將你列出的聊天轉送給角色，並傳回回覆。

只有在你已自行執行 AstrBot 時，才需要此外掛程式。在 personagent 頁面的「聊天平台」中新增的平台不需要此外掛程式，或會自動安裝。

## 安裝

AstrBot 必須至少啟動過一次，且必須已安裝 personagent。

**在同一台電腦上。** 執行：

```bash
personagent connect astrbot                       # 詢問資料夾、群組與使用者
personagent connect astrbot <AstrBot data 資料夾>  # 不詢問；清單起初為空
```

`<AstrBot data 資料夾>` 是 AstrBot 的 `data` 資料夾。此指令會複製外掛程式，並在兩端寫入相同的權杖；再次執行時會保留你的清單。每次更新 personagent 後，請再次執行。常用選項如下，須與 data 資料夾一起使用：

| 選項 | 作用 |
|---|---|
| `--qq`、`--no-qq` | 轉送透過 NapCat 連接的 QQ，或停止轉送 |
| `--platform <名稱> --token <權杖>` | 同時在 AstrBot 中啟用 Telegram、Discord、Slack、KOOK、飛書或 QQ |
| `--url https://...` | 位於其他位置的 personagent 的位址 |

**在其他電腦上。** 從[最新版本](https://github.com/wangkant/personagent/releases/latest)下載 `astrbot_plugin_personagent.zip`，並在 AstrBot 外掛程式頁面的 **Install from File**（从文件安装）中上傳，再設定 `personagent_url` 與 `connector_token`。更新方式相同；使用 AstrBot 4.29 之前的版本時，請先解除安裝舊版外掛程式，並保留其設定檔。

接著重新啟動 AstrBot，啟動 personagent（`personagent up` 或 `personagent run`），並在清單所列的群組中傳送角色的名稱。

## 設定

| 設定 | 預設值 | 說明 |
| --- | --- | --- |
| `groups` | `[]` | 要轉送的群組。為空時，不轉送任何群組 |
| `dm_users` | `[]` | 要轉送其私訊的使用者。為空時，不轉送任何私訊 |
| `personagent_url` | `http://127.0.0.1:8080` | personagent 的位址：回送位址（loopback），或附有權杖的 HTTPS 位址 |
| `connector_token` | `""` | personagent 的 `CONNECTOR_TOKEN` |
| `timeout_s` | `420` | 等待回覆的秒數。請維持在 personagent 的 `LLM_TIMEOUT_S` 的三倍以上 |
| `excluded_platforms` | `["aiocqhttp"]` | 一律不轉送的配接器。`aiocqhttp` 是透過 NapCat 連接的 QQ |
| `block_default` | `true` | 不讓 AstrBot 自己的模型在角色的聊天中回覆 |
| `forward_quoted_text` | `true` | 傳送所引用訊息的文字與作者 |
| `quote_max_chars` | `200` | 引用文字的長度上限 |
| `max_inline_image_bytes` | `4000000` | 隨訊息傳送的圖片大小上限；較大的圖片會以縮小的副本傳送 |
| `outbox_enabled` | `true` | 傳送角色主動發出的訊息 |
| `outbox_wait_s` | `25` | 每次請求這類訊息時等待的秒數，最多 30 |
| `connector_id` | `""` | 此 AstrBot 的名稱。留空時會自動產生，之後固定使用。兩個 AstrBot 須使用不同的名稱 |

在聊天中傳送 `/sid` 可顯示其 ID。在 `groups` 與 `dm_users` 中，不帶前綴的 ID 適用於所有配接器，`telegram:ID` 僅適用於一個配接器，`telegram:*` 則轉送該配接器上所有同類的聊天。單獨的 `*` 會轉送所有聊天，此時由 personagent 的 `ACCESS_GROUPS` 與 `ACCESS_DM_USERS` 決定要回覆哪些聊天。

### personagent 的執行位置

- **同一台電腦：** 保留預設位址。
- **其他電腦：** 使用 HTTPS，並在兩端設定相同的權杖。以未加密的 HTTP 連接其他主機會遭到拒絕。
- **在 Docker 中執行的 AstrBot：** 在容器內，`127.0.0.1` 指的是容器本身。請讓容器使用主機網路（`network_mode: host`；Docker Desktop 須為 4.34 以上版本，並已啟用主機網路），或使用 HTTPS 位址。

## 透過 NapCat 連接 QQ

官方 QQ 機器人不需要 AstrBot 或 NapCat。NapCat 專案已於 2026 年 11 月終止，無法再下載。如需透過你已有的 NapCat 使用 QQ 帳號：

1. 執行 `personagent connect astrbot <AstrBot data 資料夾> --qq`。此指令會從 `excluded_platforms` 中移除 `aiocqhttp`，並在 personagent 中設定 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`；請保留這兩項變更，否則將無法找到 QQ 聊天的記憶。
2. 在 personagent 的 `.env` 中，將 `QQ_BOT_ID` 設為該帳號的號碼。
3. 在 `groups` 中列出群組。如果 personagent 的 `ACCESS_GROUPS` 列有 QQ 群組，請一併加入。私訊僅回覆 `ADMIN_IDS` 或 `ACCESS_DM_USERS` 中的帳號。
4. 群組訊息較多時，請在 AstrBot 中調高 `platform_settings.rate_limit` 或將其關閉；AstrBot 預設每分鐘只處理 30 則訊息，超出的訊息會延後處理。

NapCat 中的步驟與帳號的風險，請參閱[部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md#透過-napcat-連接-qqonebot)。

## 平台

在平台提供的範圍內，角色可接收文字、提及、引用、圖片、貼圖與語音訊息，並以平台自己的形式回覆。平台與 AstrBot 配接器的限制如下：

| 配接器 | 限制 |
| --- | --- |
| `aiocqhttp` | Markdown 會以原始文字顯示 |
| `qq_official`、`qq_official_webhook` | 在群組中只會收到提及機器人的訊息。QQ 有提供時才有名稱，且無法提及他人；只能在 60 分鐘內回覆，且無法主動傳訊 |
| `telegram` | 開啟 BotFather 的隱私模式時，在群組中只會收到指令、提及與回覆。無法檢視動態貼圖。被提及的人須曾傳送過訊息，才能識別 |
| `discord` | 需要 Message Content Intent |
| `slack` | 主動傳送的訊息會傳送至頻道，而非討論串 |
| `kook` | AstrBot 4.25.5 會捨棄僅包含圖片、檔案、語音訊息或影片的訊息；4.30.5 會予以轉送 |
| `lark` | 如果沒有讀取所有群組訊息的權限，只會收到提及機器人的訊息。名稱、引用、轉傳訊息與圖片各需要一項權限，personagent 的頁面會列出這些權限 |
| `dingtalk` | 在群組中只會收到提及機器人的訊息。回覆中無法使用提及或引用 |
| `line` | 不支援引用文字，回覆中也無法使用提及。傳送圖片需要公開的 HTTPS `callback_api_base`。主動傳送的訊息會計入推播額度 |
| `mattermost` | 不轉送其他機器人與 Webhook 的訊息 |
| `misskey` | 僅支援聊天與聊天室，不轉送公開貼文。新帳號在變更隱私設定之前，只會收到互相追蹤者的訊息 |
| `satori` | 同一伺服器的所有頻道共用一個聊天 |
| `webchat` | 僅支援一對一聊天 |
| `wecom` | 僅支援一對一聊天，不支援引用。客服模式無法主動傳訊 |
| `wecom_ai_bot` | 在群組中只會收到提及機器人的訊息。無法提及他人，也無法主動傳訊。使用長連線時，圖片需要 `msg_push_webhook_url`。請在 AstrBot 中設定 `wecom_ai_bot_name` |
| `weixin_official_account` | 僅支援一對一聊天。在被動模式下，每則訊息僅能在 5 秒內回覆一次，且無法傳送圖片。無法主動傳訊 |
| `weixin_oc` | 僅支援一對一聊天 |

## 疑難排解

在 AstrBot 的記錄檔中，此外掛程式的內容以 `personagent:` 開頭。

| 記錄檔中的訊息 | 處理方式 |
| --- | --- |
| `refusing unsafe personagent_url`、`outbox off` | 請使用回送位址，或使用 HTTPS 並設定 `connector_token` |
| `agent refused the request (403): invalid request envelope` | 請將兩端的權杖設為相同，校正兩端的時間，並確認代理伺服器沒有變更請求內容 |
| `agent refused the request (403): stale or invalid sent_at` | 訊息早於 personagent 的 `CONNECTOR_MAX_EVENT_AGE_S`，通常發生於長時間停止之後 |
| `agent refused the request (403): authentication required`、`only local requests accepted` | 請在兩端設定相同的權杖 |
| `agent at capacity (429)` | 請調高 personagent 的 `CONNECTOR_MAX_INFLIGHT` |
| `agent rejected the body as too large (413)` | 請調高 personagent 的 `SERVER_MAX_BODY_BYTES` |
| `timed out waiting for the agent` | 請調高 `timeout_s`，或選擇較快的模型 |
| `agent request failed` | personagent 沒有在執行，或位址不正確。請填寫基底位址，不含 `/v1/events` |
| `outbox: agent has no outbox` | personagent 已關閉 `CONNECTOR_OUTBOX_ENABLED` |
| `outbox: no running platform` | AstrBot 中的配接器已關閉或已改名 |

如果由 AstrBot 自己的模型回覆，表示無法連線至 personagent，或該聊天不在允許清單中。如果沒有任何回覆，表示角色選擇不發言，或該聊天正在等待核准（`personagent access`）。請執行 `personagent doctor`，再查看 personagent 的記錄檔。

通訊協定的說明請參閱[連接器通訊協定](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-TW.md)。
