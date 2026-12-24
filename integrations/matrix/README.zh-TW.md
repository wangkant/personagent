# Matrix 連接器

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

此連接器將 [personagent](https://github.com/wangkant/personagent) 連接至 Matrix 聊天室，並透過 [mautrix 橋接程式](https://docs.mau.fi/bridges/)連接 WhatsApp、Signal、Messenger、Instagram、Google Messages 等網路。橋接程式是第三方軟體，由你在自己管理的主伺服器（homeserver）上執行。透過頁面連接的平台不需要橋接程式。

personagent 也可以直接連接 Matrix，無須使用此連接器：在頁面的「聊天平台」中，或執行 `personagent connect matrix`，填寫主伺服器位址、機器人帳號的密碼或存取權杖，以及你自己的 Matrix ID。這種內建的連接方式只能讀取未啟用端對端加密的聊天室，且只會加入你以該 Matrix ID 邀請機器人加入的聊天室。如果機器人必須讀取加密的聊天室、在橋接聊天室或其他人邀請的聊天室中回覆，或遵循聊天室與使用者的允許清單，請改用此連接器。

此連接器是以 [matrix-nio](https://github.com/matrix-nio/matrix-nio) 為基礎的小型獨立程式，支援端對端加密，且不需要 libolm。連接器以一般 Matrix 使用者的身分登入主伺服器，將允許的聊天室中的每則訊息轉換為通用的事件，傳送至 personagent 的 `POST /v1/events`（請參閱[連接器通訊協定](../../docs/connectors.zh-TW.md)），再將回覆傳回聊天室。連接器也會讀取 personagent 的寄件匣，因此主動傳訊、追問與錯誤說明同樣會送達 Matrix。

## 功能

接收訊息時，允許的聊天室中的每則訊息依下列方式處理：

- 事件使用平台名稱 `matrix` 與原始的 Matrix ID，因此 personagent 儲存的 ID 為 `matrix:@alex:example.org` 與 `matrix:!room:example.org`。
- 聊天室列於機器人的 `m.direct` 中，或除了機器人與 `MATRIX_IGNORE_USERS` 中的使用者之外只有一名成員時，視為私訊。私訊以對方區分，群組以聊天室區分。在 `MATRIX_GROUPS` 中以 ID 列出的聊天室一律視為群組。
- 訊息提及機器人、回覆機器人的訊息，或位於機器人訊息的討論串中時，`addressed` 為 true。提及是指 `m.mentions`；如果用戶端版本過舊而無法傳送 `m.mentions`，則為文字中的使用者標籤（pill）或機器人的使用者 ID。
- 回覆會附上所引用訊息的傳送者與文字。連接器從最近事件的快取中取得，或另外擷取原始事件；並會移除舊版用戶端加在前方的引用內容（`> <@alex:example.org> ...`），因此 personagent 不會將他人的話誤認為傳送者的話。
- 4 MB 以內的圖片與貼圖會下載，在加密的聊天室中會先解密，再傳送至 personagent。語音訊息、影片、檔案，以及無法下載的圖片會以 `media` 片段傳送；檔案會保留名稱。在未加密的聊天室中，較大的圖片會改為傳送主伺服器提供的預覽圖。
- 聊天室中的訊息依傳送順序送達 personagent。圖片之後的訊息會等待圖片下載完成。personagent 仍可同時處理多個回覆。
- 時間戳記為主伺服器的 `origin_server_ts`。
- 連接器會略過機器人自己的訊息、`m.notice` 訊息（機器人使用的類型）、編輯、表情回應、`MATRIX_IGNORE_USERS` 的訊息、啟動時首次同步傳回的舊訊息，以及超過 `MATRIX_MAX_EVENT_AGE_S` 的舊訊息，例如橋接程式回填至新聊天室的歷史訊息。

傳送訊息時：

- 文字回覆為 `m.text`。personagent 要求在群組中提及某人時，回覆會以使用者標籤開頭，並在 `m.mentions` 中列出此人。其他回覆的 `m.mentions` 皆為空，因此用戶端不會因文字中出現的名稱而發出通知。
- 圖片回覆會上傳，在加密的聊天室中會加密。
- personagent 處理私訊或提及機器人的訊息時，會顯示正在輸入。
- 討論串中的訊息會在該討論串中回覆。
- personagent 接手聊天後，機器人會將訊息標示為已讀（`MATRIX_READ_RECEIPTS_ENABLED`）。透過橋接時，對方的網路上會顯示已讀標記。
- 寄件匣的訊息會傳送至該聊天最近所在的聊天室。事件的 `reply_handle` 為聊天室 ID。

## 安裝

你需要執行中的 personagent，以及供機器人使用的 Matrix 帳號。請建立專用的帳號，不要與他人共用。

此連接器是儲存庫中的指令碼，因此需要儲存庫的副本（以 git 複製，或從 GitHub 下載 ZIP）與獨立的 Python 環境，因為 `matrix-nio` 不在 personagent 的相依套件中。如果複製的儲存庫中已有 personagent 的 `.venv`，請安裝至該環境：

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

如果 personagent 是以 pip 從 PyPI 安裝，或以 uvx 執行，請在副本旁另外建立 venv：

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

在 Windows 上，直譯器為 `.venv\Scripts\python.exe` 或 `connector-venv\Scripts\python.exe`。接著複製設定檔：

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

編輯 `integrations/matrix/.env`：

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

再以相同的直譯器，在執行 personagent 的電腦上啟動連接器：

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# 或：.venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

邀請機器人加入 `MATRIX_GROUPS` 中列出的聊天室後，機器人即會加入。在 Element 中，聊天室 ID 位於聊天室設定的「進階」中。

### 登入

以密碼登入最為簡便。連接器會將取得的工作階段（使用者 ID、裝置 ID 與存取權杖）儲存於 `MATRIX_STORE_DIR/session.json`，並在下次啟動時沿用，因此重新啟動不會建立新的裝置。刪除該檔案即可重新登入。

如需使用現有的存取權杖，請設定 `MATRIX_ACCESS_TOKEN`。連接器會向主伺服器查詢權杖所屬的帳號。請勿使用你自己正在使用的工作階段的權杖，因為登出該工作階段也會使機器人登出。

主伺服器將機器人登出時（`M_UNKNOWN_TOKEN`），連接器會停止並顯示錯誤。先前以密碼登入時，再次啟動即會重新登入；使用 `MATRIX_ACCESS_TOKEN` 時，請先設定新的權杖。其他同步錯誤會在延遲後再次嘗試，延遲時間每次加倍，最長一分鐘。

### personagent 的執行位置

通訊協定要求 `PERSONAGENT_URL` 必須是回送位址（loopback），或是 HTTPS 位址，並將 `CONNECTOR_TOKEN` 設為與 personagent 的 `CONNECTOR_TOKEN` 相同；否則連接器會拒絕啟動。在 personagent 前方加入任何代理伺服器或通道之前，請先在兩端設定權杖，即使只有一台主機也是如此。

## 設定

[.env.example](.env.example) 列出所有設定。清單以逗號分隔，並接受萬用字元，因此 `@*:example.org` 符合整個伺服器。清單為空時，不會回覆任何人。單獨的 `*` 符合所有人，並將事件標示為 `prefiltered: false`；此時僅由 personagent 的 `ACCESS_GROUPS` 與 `ACCESS_DM_USERS` 決定，如果其中沒有該平台的項目，則一律拒絕。

| 設定 | 預設值 | 說明 |
|---|---|---|
| `MATRIX_GROUPS` | | 會回覆的群組聊天室，以聊天室 ID 表示。`*` 代表機器人已加入的所有聊天室。 |
| `MATRIX_DM_USERS` | | 可以私訊機器人的使用者。`*` 代表所有人。 |
| `MATRIX_INVITE_FROM` | | 機器人接受其邀請的使用者。`MATRIX_GROUPS` 中聊天室的邀請，以及 `MATRIX_DM_USERS` 的私訊邀請一律接受。其他邀請會維持待處理。 |
| `MATRIX_IGNORE_USERS` | | 一律不回覆；連接器區分私訊與群組時，也不將其計為成員。 |
| `MATRIX_E2EE_ENABLED` | `false` | 端對端加密，請參閱下文。 |
| `MATRIX_TIMEOUT_S` | `420` | 一次回覆的時間上限。請維持在 personagent 的 `LLM_TIMEOUT_S` 的三倍以上。 |
| `MATRIX_OUTBOX_ENABLED` | `true` | 讀取 personagent 的寄件匣。 |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | personagent 接手聊天後，將訊息標示為已讀。 |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | 略過超過此時間的舊訊息。 |

## 橋接：WhatsApp、Signal、Messenger、Instagram 等

mautrix 橋接程式以其他網路的帳號登入該網路，並將其中的聊天鏡像至 Matrix 聊天室，稱為橋接聊天室（portal）。對方的每個人在 Matrix 中都顯示為虛擬使用者，例如 `@whatsapp_4912345:example.org`。以機器人的 Matrix 帳號登入橋接程式時，角色便會出現在該網路上：WhatsApp 聯絡人傳送訊息至角色的號碼，橋接程式將訊息送進橋接聊天室，再由此連接器轉送，回覆則循相同路徑傳回。

| 網路 | 橋接程式 |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger、Instagram 私訊 | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages（透過 Android 手機的 RCS 與簡訊） | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice、LinkedIn、Twitter/X 私訊、Bluesky 私訊、Google Chat、iMessage | 其他 [mautrix 橋接程式](https://github.com/mautrix) |
| Telegram、Discord、Slack、Zulip、IRC | 有對應的橋接程式，但不使用橋接也可以連接這些網路。personagent 直接連接 Telegram、Discord、Zulip 與 IRC，並透過其執行的 AstrBot 連接 Slack。 |

設定步驟：

1. 執行一個由你管理的主伺服器（Synapse，或支援應用程式服務的其他伺服器），並依照[官方文件](https://docs.mau.fi/bridges/)安裝橋接程式。在橋接程式的 `permissions` 中，將機器人帳號的權限等級設為 `user`。
2. 以機器人的身分登入 Element，開啟與橋接機器人的聊天（例如 `@whatsappbot:example.org`），並傳送 `login`。連結角色要使用的網路帳號：對於 WhatsApp、Signal 與 Google Messages，請以角色的手機掃描 QR 碼；對於 Messenger 與 Instagram，請提供 Meta 的登入資訊。請參閱[使用橋接程式](https://docs.mau.fi/bridges/general/using-bridges.html)。
3. 讓連接器加入橋接聊天室，並排除橋接程式自己的訊息：

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   `MATRIX_IGNORE_USERS` 中的第二項是角色自己的號碼在橋接程式中的虛擬使用者。未設定[雙重操控（double puppeting）](https://docs.mau.fi/bridges/general/double-puppeting.html)時，在角色的手機上輸入的訊息會以該虛擬使用者的身分送達 Matrix，機器人便會回覆自己。`MATRIX_GROUPS=*` 會轉送機器人所在的所有群組橋接聊天室，而 personagent 只會在 `ACCESS_GROUPS` 中以 `matrix:!room:server` 列出的聊天室中回覆。如需改由連接器選擇聊天室，請在此處列出聊天室 ID。

### 帳號的操控方式

- 橋接程式是該網路的非官方用戶端，以一般使用者帳號登入（連結的裝置或網頁工作階段）。橋接程式不使用機器人 API，網路上也沒有任何標示說明該帳號是機器人。
- 角色需要自己的帳號，通常也需要自己的電話號碼，且手機必須保持連線。手機離線約兩週後，WhatsApp 會中斷連結的裝置；Google Messages 僅在 Android 手機連線時運作。
- 在群組中，角色的帳號與其他成員看起來沒有差別。請告知對方正在與機器人聊天。
- 表情回應、編輯、刪除、投票與通話不會轉送至 personagent。

### 各網路的條款

連接之前，請先閱讀各網路的條款。

- [WhatsApp](https://www.whatsapp.com/legal/terms-of-service) 將自動傳送訊息列為不允許的通訊，禁止未經授權的非個人用途，並可能停用違反規定的帳號。其認可的自動化途徑為 WhatsApp Business Platform，橋接程式並未使用該平台。
- [Signal](https://signal.org/legal/) 同樣將自動傳送訊息列為不允許的行為。
- [Facebook](https://www.facebook.com/terms.php) 與 [Instagram](https://help.instagram.com/581066165581870) 禁止未經 Meta 許可的自動化存取；如果帳號從 Meta 無法辨識的用戶端登入，可能會遭到鎖定。
- Google Messages 適用 [Google 服務條款](https://policies.google.com/terms)，以及你的電信業者對簡訊與 RCS 的條款；電信業者可能對自動傳送的訊息收費或加以限制。

請使用專為此用途建立、即使遭停權也無妨的帳號，並僅在對方知道自己正在與機器人聊天的情況下使用。另請參閱[機器人使用的帳號](../../docs/deploy.zh-TW.md#機器人使用的帳號)。

## 端對端加密

`MATRIX_E2EE_ENABLED=false`（預設值）時，機器人只讀取未加密的聊天室。在加密的聊天室中，連接器會記錄無法解密訊息，且一律不會以純文字回覆。

`MATRIX_E2EE_ENABLED=true` 時：

- `MATRIX_STORE_DIR`（預設為指令碼旁的 `runtime/`，git 會忽略該目錄）存放裝置的金鑰與同步權杖。請保留此目錄。遺失後，機器人會成為新的裝置，無法讀取先前加密的任何內容。
- 重新啟動前後必須使用相同的裝置。以密碼登入時，會透過儲存的工作階段沿用裝置；使用存取權杖時，請將 `MATRIX_DEVICE_ID` 設為該權杖所屬的裝置。
- 機器人會與聊天室中的所有裝置共用金鑰，無論該裝置是否經過驗證。機器人無法以互動方式驗證自己，因此其他人會看到其裝置未經驗證。機器人不支援金鑰備份與交叉簽署。
- 尚未收到金鑰的訊息會寫入記錄檔並略過，不會再次嘗試。
- mautrix 橋接程式可以加密其橋接聊天室（[端對橋接加密](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)）。這些金鑰由你伺服器上的橋接程式持有，因此保護範圍到此為止，其他網路則以自己的加密方式傳送訊息。如果橋接程式會加密橋接聊天室，請開啟 `MATRIX_E2EE_ENABLED`。

## 測試

`tests/test_matrix_connector.py` 會模擬 Matrix 用戶端與 personagent，因此無須安裝 matrix-nio，也不需要網路：

```bash
python -m pytest tests/test_matrix_connector.py
```
