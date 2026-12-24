# Satori 連接器

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

此連接器將 [personagent](https://github.com/wangkant/personagent) 連接至 [Satori](https://satori.chat) 伺服器。Satori 是跨平台的聊天通訊協定。[Koishi](https://koishi.chat)（搭配 `server-satori` 外掛程式）或 LuckyLilliaBot 等伺服器負責登入各聊天平台；此連接器則是伺服器的用戶端，透過一條 WebSocket 連線接收所有已登入帳號的訊息。因此，只需執行一個連接器，角色便可使用該伺服器的配接器所支援的所有平台。

Satori 與 Koishi 是第三方軟體。QQ、個人微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 與 Stoat 由 personagent 直接連接，另有一些平台可在頁面上透過 AstrBot 設定，這些平台都不需要此連接器。如果你已在執行 Koishi，或需要只有 Koishi 支援的平台，請使用此連接器。頁面的「聊天平台 > Satori」也可以連接這類伺服器，但同一伺服器的所有頻道會共用一個聊天；此連接器則會將各頻道分開，並可選擇要轉送的聊天。

連接器將允許的每則訊息轉換為通用的事件，傳送至 personagent 的 `POST /v1/events`（請參閱[連接器通訊協定](../../docs/connectors.zh-TW.md)），再透過 Satori 傳回回覆。連接器也會讀取 personagent 的寄件匣，因此主動傳訊、追問與錯誤說明同樣會送達聊天。

[satori-python](https://github.com/RF-Tar-Railt/satori-python) 負責 Satori 端，包括 WebSocket、登入清單與 HTTP API。此連接器負責在 Satori 與 personagent 的事件格式之間轉換，並使用 [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py) 處理簽章與寄件匣迴圈。

## 使用 Koishi 設定

1. **Koishi。** 以桌面啟動器或 `npm init koishi@latest` 安裝 Koishi。在其主控台中新增並設定平台的配接器，例如 `adapter-telegram` 或 `adapter-discord`，並確認機器人已上線。啟用 `server` 與 `server-satori` 外掛程式後，Koishi 會在 `http://127.0.0.1:5140/satori` 提供 Satori 服務。如果本機以外的裝置可以存取該連接埠，請為 `server-satori` 設定 `token`。

   Koishi 會繼續執行其他外掛程式。如果其中有外掛程式也會回覆訊息，例如聊天模型或自動回覆外掛程式，該外掛程式會與角色同時回覆，連接器無法阻止。請停用該外掛程式，或調整其適用範圍，以排除你要轉送的聊天。

2. **personagent。** 以 `personagent up` 執行 personagent，請參閱[部署指南](../../docs/deploy.zh-TW.md)。如果連接器與 personagent 位於不同的主機，請在 personagent 的 `.env` 中設定 `CONNECTOR_TOKEN`，並透過 HTTPS 提供 personagent。在加入任何代理伺服器或通道之前，請先設定權杖，即使只有一台主機也是如此。

3. **連接器。** 此連接器是儲存庫中的指令碼，因此需要儲存庫的副本（以 git 複製，或從 GitHub 下載 ZIP）與獨立的 Python 環境，因為 `satori-python` 不在 personagent 的相依套件中。如果複製的儲存庫中已有 personagent 的 `.venv`，請安裝至該環境：

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   如果 personagent 是以 pip 從 PyPI 安裝，或以 uvx 執行，請在副本旁另外建立 venv：

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   在 Windows 上，直譯器為 `.venv\Scripts\python.exe` 或 `connector-venv\Scripts\python.exe`。接著複製設定檔：

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   在 `integrations/satori/.env` 中，設定 Satori 伺服器的 URL 與權杖、personagent 的基底 URL 與 `CONNECTOR_TOKEN`，以及要轉送的聊天（請參閱[允許清單](#允許清單)）。再以相同的直譯器啟動連接器：

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` 可讀取其他設定檔。所有設定也可以透過環境變數提供，並優先於設定檔。

4. **確認運作正常。** 對於伺服器上的每個機器人，記錄檔會顯示類似 `Satori login telegram:7000 is ONLINE` 的內容。請在要轉送的群組中提及機器人；personagent 的記錄檔會顯示處理過程，回覆則會出現在聊天中。如果沒有任何反應，請設定 `SATORI_LOG_LEVEL=DEBUG`。

## 設定

| 設定 | 預設值 | 說明 |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | Satori 伺服器。結尾的 `/v1` 可省略。LuckyLilliaBot 的預設值為 `http://127.0.0.1:5600`。 |
| `SATORI_TOKEN` | | 伺服器的權杖（在 Koishi 中為 `server-satori` 的 `token`）。 |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | personagent 的基底 URL，會自動加上 `/v1/events` 與 `/v1/outbox`。 |
| `CONNECTOR_TOKEN` | | personagent 的 `CONNECTOR_TOKEN`。 |
| `SATORI_GROUPS` | | 要轉送的群組，以頻道 ID 或伺服器（guild）ID 表示，也可以寫成 `platform:id`。留空時不轉送，`*` 代表全部轉送。 |
| `SATORI_DM_USERS` | | 要轉送其私訊的使用者，以使用者 ID 表示，也可以寫成 `platform:id`。留空時不轉送，`*` 代表全部轉送。 |
| `SATORI_PLATFORMS` | 全部 | 僅限這些 Satori 平台。 |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | 變更平台在 personagent 中的名稱：`satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | 讀取 personagent 的寄件匣。 |
| `SATORI_CONNECTOR_ID` | 依 `SATORI_URL` 產生 | 此連接器在 personagent 中的 ID，請維持不變。 |
| `SATORI_TIMEOUT_S` | `420` | 一次回覆的時間上限。請維持在 personagent 的 `LLM_TIMEOUT_S` 的三倍以上。 |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | 由連接器下載公開的圖片 URL，而非將 URL 交由 personagent 處理。 |
| `SATORI_LOG_LEVEL` | `INFO` | |

personagent 的 URL 必須是回送位址（loopback），或是已設定 `CONNECTOR_TOKEN` 的 HTTPS 位址，否則連接器會拒絕啟動。如果 `SATORI_TOKEN` 會以未加密的 `http` 傳送至其他主機，連接器會在記錄檔中提出警告。

## 允許清單

連接器預設不轉送任何訊息，清單為空時也是如此。

- 群組即 Satori 頻道。頻道 ID 或伺服器 ID 列於 `SATORI_GROUPS` 時，才會轉送該群組。因此，在 Discord 或 KOOK 上，填寫一個伺服器 ID 即允許其中的所有頻道，而每個頻道仍是獨立的聊天。
- 傳送者的使用者 ID 列於 `SATORI_DM_USERS` 時，才會轉送其私訊。
- 項目可指定平台，例如 `telegram:-1001234` 或 `discord:4242`，此時僅適用於該平台。未指定平台的項目適用於所有平台。
- `*` 會轉送所有群組（或所有私訊），並將事件標示為 `prefiltered: false`；此時由 personagent 的 `ACCESS_GROUPS` 與 `ACCESS_DM_USERS` 決定，如果其中沒有該平台的項目，則一律拒絕。

Koishi 的 `inspect` 外掛程式可顯示訊息的平台、頻道、伺服器與使用者 ID。

## 平台名稱與 QQ

personagent 以 `<platform>:<id>` 的格式儲存 ID，其中的平台為 Satori 登入帳號的平台（`telegram`、`discord`、`onebot` 等），可從步驟 4 的記錄中得知。有兩種特殊情況：

- **透過 OneBot 使用 QQ**（Koishi 的 `adapter-onebot`，搭配 NapCat 或 LuckyLilliaBot）時，ID 為 QQ 號碼。如需保留角色在現有 QQ 部署中學到的內容，請將該平台加入 personagent 的 `CONNECTOR_QQ_PLATFORMS`（`CONNECTOR_QQ_PLATFORMS=onebot`）。其 ID 會以不帶前綴的形式儲存，與來自 NapCat 的 QQ 號碼相同，`ACCESS_GROUPS` 與 `ACCESS_DM_USERS` 中的 QQ 項目也適用。此設定僅適用於 ID 確實為 QQ 號碼的平台。LuckyLilliaBot 自己的 Satori 伺服器將平台命名為 `ntqq`，其 ID 同樣為 QQ 號碼。
- **官方 QQ 機器人 API**（Koishi 的 `adapter-qq`）將平台命名為 `qq`，但其 ID 為 openid，不是 QQ 號碼。連接器會將該平台改名為 `qqbot`，`SATORI_PLATFORM_NAMES` 可覆寫此名稱。透過 Koishi 時，此機器人僅能在群組中回覆：`server-satori` 會將私訊的回覆傳送至群組的端點，因而遭到 QQ 拒絕。personagent 也可以直接連接官方 QQ 機器人，無須使用 Koishi。

## 支援的功能

| 功能 | 狀態 |
|---|---|
| 群組與私訊 | 支援。私訊為 `DIRECT` 頻道，或不含伺服器的訊息。Telegram 主題併入所屬群組的聊天；角色會以回覆原訊息的方式，將訊息送達該主題。 |
| 是否提及機器人（`addressed`） | 提及機器人的 `<at>`（依 ID 判斷；伺服器未提供 ID 時，依機器人的名稱判斷），以及對機器人訊息的回覆。`@all` 視為文字，不視為提及。 |
| 引用訊息 | 引用的文字、傳送者與 ID，取自 `<quote>` 元素或 `message.quote`。引用僅提供 ID 時，會向伺服器查詢。 |
| 轉傳訊息 | 標示為他人的話，並附上伺服器提供的名稱。伺服器未擷取內容的聊天紀錄，只會告知角色有這樣一份紀錄。 |
| 接收圖片 | `data:` 與 `internal:` 圖片，以及 Satori 伺服器上的圖片會內嵌傳送。公開的 URL 會交由 personagent 下載。來自私人網路或無法下載的圖片，會以 `photo` 媒體片段傳送，不包含 URL。每則訊息最多下載 4 次，內嵌圖片合計最多 4 MB。 |
| 貼圖與表情符號 | 伺服器提供圖片的貼圖，會以標示為貼圖的圖片送達。`<emoji>` 與 QQ 的 `<face>` 以表情符號送達，角色知道自己看不到其內容。 |
| 語音、影片、檔案 | 以 `media` 片段傳送（`voice`、`video`，以及附有名稱的 `file`）；由 personagent 決定如何告知角色。 |
| 回覆 | 文字，以及以 `data:` URI 表示的圖片，各為獨立的訊息，並間隔短暫的時間傳送。在群組中，personagent 要求的提及會轉換為 `<at>`。超過 1950 個字元的文字會分段傳送，因為 Discord 最多接受 2000 個字元。 |
| 被動回覆的平台 | 回覆會附上事件的 `referrer`。Koishi 的官方 QQ 機器人 API 配接器不會讀取該欄位，因此連接器會為該配接器以 `<passive>` 元素指明所回覆的訊息。除此之外，QQ 幾乎不允許其他傳送方式。 |
| 寄件匣 | 主動傳訊、追問與錯誤說明，會透過接收該聊天訊息的登入帳號傳送至頻道。連接器會以 `SATORI_TOKEN` 與 `CONNECTOR_TOKEN` 衍生的金鑰為每個回覆識別碼加上簽章，且只會傳送至自己簽署過的識別碼。變更任一權杖後，該聊天須先有新訊息，角色才能再次主動傳訊。personagent 設定 `CONNECTOR_OUTBOX_ENABLED=false` 時會傳回 404，連接器每 10 分鐘會再試一次。 |
| 「正在輸入」提示 | 不支援。Satori 沒有對應的 API。 |
| 不轉送的內容 | 其他機器人的訊息、編輯與刪除，以及與伺服器連線中斷期間的訊息（Koishi 不會補送）。連接器會持續嘗試重新連線。 |
| `owned` | 支援：連接器不會再傳送其他內容，但無法阻止 Koishi 的其他外掛程式（請參閱步驟 1）。 |

各平台的規定仍然適用。例如，官方 QQ 機器人 API 嚴格限制機器人主動傳送的訊息，因此寄件匣的投遞可能傳回 `failed`。

## 測試

`tests/test_satori_connector.py` 無須安裝 satori-python，也不需要網路。測試會模擬元素物件、帳號與 personagent。
