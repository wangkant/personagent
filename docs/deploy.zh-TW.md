# 部署 personagent

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | 繁體中文 | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

本頁說明如何在沒有視窗的環境中執行 personagent，包括伺服器、NAS 與 Docker，並列出所有設定。安裝與日常使用請參閱[使用指南](guide.zh-TW.md)。

## 啟動方式

| 指令 | 執行的內容 |
|---|---|
| `personagent` | 在應用程式視窗或瀏覽器中開啟頁面，並執行角色與已連接的平台，直到關閉為止 |
| `personagent start --no-browser` | 同上，但不開啟任何視窗，僅顯示頁面的連結 |
| `personagent up` | 執行角色與已連接的平台，不提供頁面。已設定 `PAGE_HOST`、`PAGE_PORT` 或 `PAGE_PASSWORD`，或加上 `--page` 時，也會提供頁面 |
| `personagent run` | 僅執行角色。你自行執行的[連接器](connectors.zh-TW.md)可搭配此指令或 `up` 使用 |
| `personagent doctor` | 檢查設定、頁面、模型與其他服務 |

- **personagent 資料夾。** 所有內容都存放在同一個資料夾，預設為 `~/personagent`，在 Docker 中為 `/data`：設定（`.env`）、角色、`platforms/`（登入資訊）與 `runtime/`（記憶與記錄檔）。`--home DIR` 或 `AGENT_HOME` 可指定其他資料夾；每個角色應使用各自的資料夾。該資料夾必須可以寫入，且同一時間只能由一個 personagent 使用。
- **記錄檔。** personagent 資料夾的 `runtime/desktop/` 包含 `agent.log`、`direct.log`（personagent 直接連接的平台）、`astrbot.log`（其他平台）與 `service.log`。
- **設定。** 頁面與終端機指令會寫入 `.env`；手動修改後，重新啟動才會生效。`PAGE_` 開頭的設定與 `personagent run` 以環境變數為優先。透過頁面、`personagent up` 或 Docker 啟動的角色，凡是 `.env` 中已有的設定（包括留空的設定），一律以 `.env` 為準。其他內容請參閱 [personagent 資料夾中的檔案](#personagent-資料夾中的檔案)。

## 在伺服器、NAS 或 Docker 中執行

### 從零部署到伺服器

1. [安裝 personagent](guide.zh-TW.md#安裝與首次開啟)。一行安裝指令可透過 SSH 使用。安裝後請開啟新的終端機，或重新登入。
2. 設定頁面的密碼。密碼須輸入兩次，輸入時不會顯示，且僅儲存其雜湊值：

   ```
   personagent page password
   ```

   `personagent page password --random` 會產生一組密碼，並只顯示一次。
3. 允許其他裝置存取頁面。在 personagent 資料夾的 `.env` 中加入：

   ```
   PAGE_HOST=0.0.0.0
   ```

4. 執行 `personagent up`。終端機會顯示供其他裝置使用的網址；未設定 `PAGE_PORT` 時，連接埠為 8090。
5. 在另一台裝置上開啟該網址並登入，選擇角色，連接模型，再連接平台。QR 碼會顯示於頁面。
6. 按 Ctrl+C 停止，再執行 `personagent service install`。服務會立即啟動，並在每次重新開機後自動執行，請參閱[持續執行](#持續執行)。

也可以在終端機中連接平台，例如 `personagent connect telegram`；連接 QQ 與個人微信時，QR 碼會顯示於終端機。執行 `personagent connect` 而不指定名稱時，會列出所有平台。如果 personagent 已在執行，連接後請重新啟動；以服務方式執行時，請使用 `personagent service restart`。沒有瀏覽器時，`personagent init --terminal` 會在終端機中設定模型與角色。在指令碼中可使用：

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name 小夏 --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

可用的值請參閱 `personagent init --help` 與 `personagent connect --help`。

### 從其他裝置存取頁面

| 設定 | 說明 |
|---|---|
| `PAGE_HOST` | 頁面接受連線的位址。留空：僅限本機。`0.0.0.0` 或 `::`：所有網路。填寫本機的某個位址：該網路與本機 |
| `PAGE_PORT` | 留空：僅限本機時使用任一可用的連接埠；開放給其他裝置時使用 8090 |
| `PAGE_PASSWORD` | 至少 12 個字元，且至少包含 5 個不同的字元。`personagent page password` 僅儲存雜湊值 |
| `PAGE_ALLOWED_HOSTS` | 可用於存取頁面的主機名稱，例如 `nas.local`，以逗號分隔。數字位址與本機名稱一律可用 |

- 在本機上，「設定 > 存取權限 > 其他裝置」提供相同的功能，無須修改檔案：設定密碼後，頁面會立即開放給其他裝置，並顯示網址與已登入的裝置。
- 沒有密碼或密碼強度不足時，頁面不會開放給其他裝置，`personagent doctor` 會提出警告。
- 登入後 7 天內有效；選擇「登出」、變更密碼或重新啟動後即失效。同一位址在 15 分鐘內輸入錯誤密碼五次後，接下來 15 分鐘無法登入。
- 在本機上，透過帶有權杖的連結開啟頁面，無須輸入密碼。
- 開啟資料夾、桌面圖示、開機時自動啟動、結束與更新等操作，皆作用於執行 personagent 的電腦，在其他裝置上無法使用。備份、還原與「全部刪除」則可以使用，檔案儲存在該電腦上。還原後仍沿用該電腦目前的存取設定與密碼，不採用備份中的設定。

### 安全地存取頁面

頁面使用未加密的 HTTP；在不受你控制的網路中，密碼可能在傳輸途中遭到讀取。請使用下列任一方式：

- **SSH 通道。** 將 `PAGE_HOST` 留空，設定 `PAGE_PORT=8090`，再執行 `personagent up`。在你自己的電腦上執行：

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  再開啟 `personagent up` 顯示的連結；`personagent start --no-browser` 可再次顯示該連結。此方式無須密碼。
- **Tailscale、ZeroTier 或其他 VPN。** 設定 `PAGE_HOST=0.0.0.0` 與密碼，並將伺服器在該網路中的名稱加入 `PAGE_ALLOWED_HOSTS`。
- **使用 HTTPS 的反向代理伺服器。** 設定 `PAGE_HOST=127.0.0.1`、`PAGE_PORT=8090` 與密碼，並將對外的網域名稱加入 `PAGE_ALLOWED_HOSTS`。Caddy：

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx 必須轉送主機名稱與通訊協定：

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  代理伺服器位於同一台電腦時，會分別計算每位訪客輸入錯誤密碼的次數。personagent 在 Docker 中執行，或代理伺服器位於其他電腦時，所有訪客視為同一位址，會一併遭到拒絕。

### 持續執行

```
personagent service install     # 安裝並啟動；加上 --dry-run 僅顯示步驟
personagent service status
personagent service restart
personagent service remove
```

在 Linux 與 macOS 上，此服務會以目前的 personagent 資料夾執行 `personagent up`。安裝前請先完成設定，或設定頁面的密碼，並結束 personagent。如需在服務執行期間開啟頁面，請在 `.env` 中設定 `PAGE_PORT=8090`；之後執行 `personagent` 即會開啟該頁面。

| 系統 | 安裝的內容 |
|---|---|
| Linux | systemd 使用者單元 `~/.config/systemd/user/personagent.service`，發生錯誤後會自動重新啟動。如需在未登入時執行，必須啟用 lingering；`install` 沒有權限啟用時，會顯示應執行的 `sudo` 指令 |
| macOS | LaunchAgent `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`，在你登入期間執行 |
| Windows | 登入 Windows 時，personagent 會自動啟動。在「設定 > 一般」中開啟「在背景執行」後，只會在通知區域顯示圖示；否則會開啟視窗。不支援 `restart` |

在 Linux 與 macOS 上，服務會沿用安裝時所在終端機的 `PATH`。以 `uvx` 執行的版本為暫時性質，無法安裝為服務。

### Docker

使用儲存庫中的 [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml)：

```
docker compose up -d
docker compose logs personagent      # 顯示自動產生的頁面密碼
```

不使用 Compose：

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

開啟 `http://<伺服器>:8090/`，並以記錄中的密碼登入。映像檔支援 amd64 與 arm64，以使用者 1000 執行，personagent 資料夾為 `/data`；使用繫結掛載（bind mount）時，該使用者必須能夠寫入掛載的資料夾。

- **密碼。** 首次啟動時會產生一組密碼，並只顯示一次。如需自行指定，請在環境變數中設定 `PAGE_PASSWORD`，或執行 `docker compose exec personagent personagent page password`；不使用 Compose 時，請執行 `docker exec -it personagent personagent page password`。
- **時區。** 容器使用 UTC 時間。請在「設定 > 回覆 > 時區」中設定角色的時區；角色的時間與夜間時段以此為準。
- **其他設定**位於 `/data/.env`。例如，執行 `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` 可變更其中一項，再執行 `docker compose restart` 即可套用。
- **網路。** 使用 Docker Desktop 時，頁面會將所有裝置視為同一位址，因此輸入錯誤密碼的次數會合併計算。在不信任的網路中，請將連接埠發布為 `127.0.0.1:8090:8090`，並透過 SSH 通道或同一台電腦上的代理伺服器存取。
- **透過 AstrBot 連接的平台**也可以使用。AstrBot 會下載至磁碟區，佔用數百 MB。
- **你自己的連接器**須共用容器的網路：在 Compose 中使用 `network_mode: "service:personagent"`，或使用 `--network container:personagent`。連接器使用 `/data/.env` 中的 `CONNECTOR_TOKEN`，將訊息傳送至 `http://127.0.0.1:8080`。

## 更新

personagent 每天最多向 pypi.org 查詢一次是否有新版本；設定 `UPDATE_CHECK_ENABLED=false` 可關閉此功能。有新版本時，頁面與終端機會顯示適用於你的安裝方式的指令：

| 安裝方式 | 指令 |
|---|---|
| 一行安裝指令或 `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| 複製的儲存庫（clone） | 先執行 `git pull`，再執行 `python -m pip install -e .` |
| 使用 Compose 的 Docker | `docker compose pull && docker compose up -d` |
| 不使用 Compose 的 Docker | 依序執行 `docker pull ghcr.io/wangkant/personagent` 與 `docker stop personagent && docker rm personagent`，再以原本的參數執行 `docker run`；磁碟區會保留 |

請先在「設定 > 資料」中儲存備份；在 Docker 中，`docker compose cp personagent:/data/backups .` 可將備份複製出來。更新前請停止 personagent，更新後再啟動；在 Linux 或 macOS 上以服務方式執行時，更新後請執行 `personagent service restart`。

## 聊天平台

頁面的「聊天平台 > 所有平台」列出所有平台及其連接步驟。QQ、個人微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 與 Stoat 由 personagent 直接連接。其他平台透過 AstrBot 連接；AstrBot 是第三方程式，由 personagent 下載並執行。大多數平台不需要公開網址，也不需要其他程式；例外情況請參閱[下文](#需要公開網址或其他軟體的平台)。

### 回覆對象

在頁面上或以 `personagent connect` 連接的平台會要求核准：新的私訊對象會收到一組驗證碼，新的群組則會收到尚未核准的說明，請求會等待你處理。請在「聊天」最上方或終端機中處理：

```
personagent access                       # 等待處理的請求及其驗證碼，以及已處理的聊天
personagent access approve CODE          # 或 decline CODE
personagent access admin CODE            # 這是我的帳號
personagent access undo ID               # 復原核准或拒絕
personagent access policy telegram open  # 無須核准即可回覆；approve 恢復核准
```

請求會在三天後失效。「設定 > 存取權限」中的「允許清單」列出無須核准的群組與人員；在已關閉核准的平台上，角色只會回覆清單中該平台的群組與人員。你自己的帳號位於「聯絡人」中你的名稱下。如需停止在某個群組中回覆，請在「聊天」中該群組的「更多」選單選擇「將此群組靜音」；如需停止所有回覆，請在右上角的「更多」選單選擇「暫停」。

### 機器人使用的帳號

| 連接方式 | 登入身分 | 注意事項 |
|---|---|---|
| QQ、個人微信、Telegram、Discord、Zulip、VK、Stoat，以及大多數透過 AstrBot 連接的平台 | 平台的機器人，使用平台為機器人提供的介面 | 該平台的開發人員條款與限制 |
| Matrix、Twitch、IRC | 你為機器人建立的一般帳號 | 該伺服器與頻道的規定。例如，Libera.Chat 要求 AI 機器人須取得頻道管理員的許可 |
| OneBot v11（NapCat、LLBot、Lagrange）；透過 mautrix 橋接的 WhatsApp、Signal 等 | 由非官方用戶端操作的個人帳號 | 平台可能限制該帳號或將其停權。請使用分身帳號，切勿使用主要帳號 |

請讓聊天中的人知道，他們正在與 AI 聊天。使用指南說明了[會離開電腦的資料](guide.zh-TW.md#隱私與知情同意)。

### 需要公開網址或其他軟體的平台

前三個平台透過回呼連接埠接收訊息。連接時可變更連接埠；該連接埠必須能從網際網路存取，通常透過使用 HTTPS 的反向代理伺服器。

| 平台 | 所需項目 | 預設連接埠或位址 |
|---|---|---|
| 企業微信應用程式 | 企業 ID、Secret、回呼 Token、EncodingAESKey。僅支援私訊 | 6195 |
| 微信公眾號 | AppID、AppSecret、Token、EncodingAESKey。僅支援私訊 | 6194 |
| QQ（Webhook） | AppID、AppSecret。一般情況下請改用「QQ」掃描 QR 碼，無須公開網址 | 6196 |
| OneBot v11 | NapCat 等程式，以及一個 QQ 分身帳號，請參閱[下文](#透過-napcat-連接-qqonebot) | `ws://127.0.0.1:6199/ws` |
| Satori | Satori 伺服器，例如 Koishi | `http://localhost:5140/satori/v1` |

在 Docker 中，請一併發布回呼連接埠，例如 `-p 6195:6195`。

### 使用現有的 AstrBot

如果你已在執行 AstrBot，personagent 可以透過它回覆。在同一台電腦上：

```
personagent connect astrbot                  # 詢問資料夾、群組與使用者
personagent connect astrbot <data 資料夾>    # 不詢問
```

此指令會安裝外掛程式，並在兩端寫入相同的 `CONNECTOR_TOKEN`。請重新啟動 AstrBot，啟動 personagent，再將要轉送的聊天填入外掛程式的 `groups` 與 `dm_users`；兩者皆為空時，不會轉送任何訊息。每次更新 personagent 後，請再次執行此指令。

如果 AstrBot 在其他電腦或容器中執行，請從[最新版本](https://github.com/wangkant/personagent/releases/latest)下載 `astrbot_plugin_personagent.zip`，並在 AstrBot 中安裝。將 `personagent_url` 設為 personagent 的 HTTPS 位址，並將 `connector_token` 設為 `CONNECTOR_TOKEN` 的值；未加密的 HTTP 僅能在同一台電腦內使用。請參閱[對外開放端點](#對外開放端點)。容器位於同一台電腦時，也可以使用主機網路，詳見外掛程式的說明文件。

[外掛程式的說明文件](../integrations/astrbot/astrbot_plugin_personagent/README.zh-TW.md)列出所有選項。Koishi 與其他 Satori 伺服器也可以使用 [Satori 連接器](../integrations/satori/README.zh-TW.md)。加密的 Matrix 聊天室與 mautrix 橋接需要 [Matrix 連接器](../integrations/matrix/README.zh-TW.md)。

### 透過 NapCat 連接 QQ（OneBot）

以 QR 碼連接的官方 QQ 機器人無須參閱本節。NapCat 則是登入個人 QQ 的分身帳號，其風險請參閱[上文](#機器人使用的帳號)。

NapCat 專案已於 2026 年 11 月終止，無法再下載；下列步驟適用於你手邊已有的版本。[LLBot](https://luckylillia.com/guide/install_astrbot) 與 Lagrange 使用相同的 OneBot v11 通訊協定，但 personagent 尚未與這兩者搭配測試。

1. 以分身帳號登入 NapCat，並自行將該帳號加入群組。
2. 在「聊天平台」中連接 **OneBot v11**，連接埠維持 6199。
3. 在 NapCat 的網頁介面中新增 WebSocket 用戶端，URL 填寫 `ws://127.0.0.1:6199/ws`，並加以啟用。
4. 在 `.env` 中將該帳號的號碼填入 `QQ_BOT_ID`，再重新啟動 personagent。

使用你自己的 AstrBot 時，請以 `personagent connect astrbot <data 資料夾> --qq` 取代步驟 2。兩種方式都會設定 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`，使 QQ 號碼儲存時不帶前綴。請保留此設定：記憶以這些 ID 歸檔，缺少此設定時，所有聊天都會重新開始。

`QQ_ONEBOT_URL` 是 NapCat 的 HTTP 伺服器位址，可以不填。填寫後，對於最近一小時內提及角色、但因 personagent 離線而錯過的訊息，角色也會補上回覆。

由 NapCat 直接向 `/v1/onebot` 傳送訊息的方式已淘汰，在 1.x 版本中仍可使用。此方式需要 `QQ_BOT_ID` 與 `QQ_ONEBOT_URL`；NapCat 在其他電腦上執行時，還需要 `QQ_ONEBOT_SECRET`。請勿對同一帳號同時使用此方式與 AstrBot，否則每則訊息都會收到兩次。

## 連接多個平台

所有平台共用同一個角色。每個聊天各有獨立的記憶；你在私訊中告知角色的內容，會在你名下的帳號之間共用。請勿以兩種方式連接同一個聊天，否則每則訊息都會收到兩次回覆。

平台允許機器人主動傳訊時，角色可以主動傳訊。例如，`PROACTIVE_PLATFORMS=qq_official` 可將主動傳訊限定於官方 QQ 機器人。QQ 僅允許少量這類訊息，使用者也可以關閉。

## 對外開放端點

`personagent up` 僅允許從本機存取角色的端點。只有在連接器位於其他電腦時，才需要對外開放：

1. 確認 `.env` 中已設定 `CONNECTOR_TOKEN`。頁面與 `personagent up` 會自動建立；使用 `personagent run` 時，請填寫一個夠長的隨機值。
2. 在同一台電腦上設置使用 HTTPS 的反向代理伺服器，並轉送至 `127.0.0.1:8080`；`personagent up` 可以繼續執行。只有在代理伺服器位於其他電腦時，才設定 `SERVER_HOST=0.0.0.0` 並以 `personagent run` 啟動，因為 `up` 會忽略 `SERVER_HOST`。連接器只會傳送至本機，或在附上權杖的情況下傳送至 HTTPS 位址。
3. 請求內容附有簽章，請原樣轉送；兩端的時間相差不得超過五分鐘。

請在加入任何代理伺服器之前設定權杖，即使只有一台電腦也是如此：代理伺服器可能使外部的請求看似來自本機。

| 端點 | 用途 |
|---|---|
| `POST /v1/events`、`POST /v1/outbox` | 接收訊息，以及取得角色主動傳送的訊息，請參閱[連接器通訊協定](connectors.zh-TW.md) |
| `GET /health` | 服務是否正在執行；任何人皆可存取，且不耗用模型請求 |
| `GET /health/details` | 另外檢查模型與其他服務，每分鐘最多一次，會送出少量小型請求。請在 `X-Personagent-Token` 中附上權杖。模型沒有回應時傳回狀態碼 503 |

<a id="調校設定"></a>

## 設定

下表列出所有設定及其預設值。名稱以 `_S` 結尾的設定以秒為單位。首次設定時會填寫必要的項目，其餘可維持不變。[`.env.example`](../.env.example) 對常用設定有更詳細的說明。

| 設定 | 預設值 | 說明 |
|---|---|---|
| **模型** | | |
| `LLM_API_KEY` | | 模型服務的金鑰 |
| `LLM_BASE_URL` | `https://api.deepseek.com` | 任何相容 OpenAI 的服務位址，包括本機服務。首次設定時會寫入你選擇的服務 |
| `LLM_MODEL` | `deepseek-flash` | 該服務中的模型名稱 |
| `LLM_DM_MODEL` | `LLM_MODEL` | 私訊使用的其他模型 |
| `LLM_JUDGE_MODEL` | 備用模型，否則為 `LLM_MODEL` | 快速模型，用於快速判斷與整理記憶，宜選擇平價模型 |
| `LLM_FALLBACK_MODEL` | | 備用模型，在主要模型忙碌或發生錯誤時使用 |
| `LLM_FALLBACK_BASE_URL`、`LLM_FALLBACK_API_KEY` | 與主要模型相同 | 備用模型的服務位址與金鑰 |
| `LLM_FALLBACK_THINKING` | `false` | 不經測試，直接向備用服務傳送 DeepSeek 的 `thinking` 欄位 |
| `LLM_FALLBACK_DURATION_S` | `180` | 備用模型接替的時間，以及略過故障模型的時間 |
| `LLM_RATE_THRESHOLD`、`LLM_RATE_WINDOW_S` | `30`、`120` | 請求數與計算時間：在此時間內達到此請求數後，主動發言改用備用模型 |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | 收到狀態碼 429 後略過該模型的時間 |
| `LLM_TIMEOUT_S` | `120` | 單次請求的時間上限；一次回覆的總時間最多為其 1.5 倍 |
| `LLM_MAX_RETRIES` | `2` | 發生暫時性錯誤後的重試次數 |
| **角色** | | |
| `PERSONA_NAME` | | 角色的名稱，也用於呼叫角色 |
| `PERSONA_FILE` | `persona.txt` | 人設檔案，位於 personagent 資料夾 |
| `PERSONA_CARD_FILE` | `persona.card.json` | 回覆風格檔案，位於 personagent 資料夾 |
| `PERSONA_AVATAR` | | 頁面上的頭像：內建角色的代號，例如 `deepseek`；或使用 `own`，即 personagent 資料夾中你自己的圖片（`avatar.png`、`.jpg` 或 `.webp`） |
| `PERSONA_VERSION` | | 改用新的標籤時，從糾正中學到的內容會暫停使用；改回原標籤後即恢復 |
| `PERSONA_TZ_OFFSET_HOURS` | 與本機相同；中文為 `8` | 與 UTC 的時差（小時），從 `-12` 到 `14` |
| `AGENT_LANG` | `en` | `en`、`zh`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt-BR` 或 `ru` |
| **存取權限** | | ID 的格式為 `platform:id`，以逗號分隔 |
| `ADMIN_IDS` | | 你自己的帳號 |
| `ADMIN_NAME`、`ADMIN_RELATIONSHIP` | | 角色對你的稱呼，以及你與角色的關係 |
| `ACCESS_APPROVAL_PLATFORMS` | | 新聊天需要核准的平台 |
| `ACCESS_GROUPS`、`ACCESS_DM_USERS` | | 角色會回覆的群組與使用者；填寫某個平台的項目後，該平台僅限所列項目 |
| `ACCESS_PAUSED_GROUPS` | | 已靜音的群組 |
| `AGENT_ENABLED` | `true` | 設為 `false` 時不回覆任何訊息 |
| **聊天** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | 在群組中僅在被提及時回覆 |
| `CHAT_TRIGGER_COUNT` | `30` | 群組中累積多少則訊息後，角色會考慮是否發言 |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | 回覆後持續關注聊天的時間 |
| `CHAT_CONTEXT_MESSAGES` | `120` | 每個聊天保留的最近訊息數；一次回覆最多讀取 60 則 |
| `PROACTIVE_ENABLED` | `false`；新的 personagent 資料夾為 `me` | 主動傳訊：`false`（從不）、`me`（僅以私訊傳送給你）或 `true`（也傳送至已核准的聊天） |
| `PROACTIVE_PLATFORMS` | 全部 | 可主動傳訊的平台 |
| `PROACTIVE_INTERVAL_S` | `1500` | 考慮主動傳訊的間隔 |
| `PROACTIVE_MIN_SILENCE_S`、`PROACTIVE_DM_MIN_SILENCE_S` | `2700`、`14400` | 主動傳訊前須無人發言的時間，分別用於群組與私訊 |
| `PROACTIVE_COOLDOWN_S`、`PROACTIVE_DM_COOLDOWN_S` | `10800`、`86400` | 兩次主動傳訊之間的最短間隔，分別用於群組與私訊 |
| `PROACTIVE_PROB`、`PROACTIVE_DM_PROB` | `0.25`、`0.2` | 每次考慮時主動傳訊的機率，分別用於群組與私訊 |
| **記憶** | | |
| `MEMORY_SHARE_ROOMS` | `false` | 將從某個群組得知的成員資訊用於其他群組 |
| `MEMORY_CALLS_PER_DAY` | `40` | 每天用於整理記憶的模型請求數；`0` 表示關閉 |
| `MEMORY_KEEP_RECENT` | `true` | 重新啟動後仍保留最近 72 小時的訊息 |
| `MEMORY_LOG_DAYS` | `30` | 聊天紀錄的保留天數；`0` 表示不保留，並刪除現有紀錄 |
| `MEMORY_MAX_PER_CONVERSATION`、`MEMORY_EPISODES_MAX` | `50`、`120` | 每個聊天保留的事實數與事件數 |
| `MEMORY_PROMPT_CHARS` | `2400` | 每次回覆使用的記憶字元數 |
| `MEMORY_TIDY_EVERY` | `8` | 累積多少項新記憶後開始整理；`0` 表示關閉整理 |
| `MEMORY_FILE` | `memory.json` | 儲存事實的檔案，位於 `AGENT_RUNTIME_DIR` |
| **搜尋與圖片** | | |
| `TAVILY_API_KEY` | | 以 Tavily 搜尋；留空時使用 DuckDuckGo 等搜尋引擎 |
| `VISION_MODEL`、`VISION_BASE_URL`、`VISION_API_KEY` | | 描述圖片的模型；留空時不讀取圖片 |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | 圖片大小上限 |
| `EMBEDDING_MODEL` | | 除了字詞，也依語意搜尋記憶 |
| `EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY` | 與主要模型相同 | 嵌入模型的服務位址與金鑰 |
| **從糾正中學習** | | |
| `REACT_LEARN_ENABLED` | `true` | 讀取對方對回覆的反應 |
| `REACT_LEARN_ADMIN_ONLY` | `false` | 僅從你的糾正中學習 |
| `REACT_ELICIT_ENABLED` | `true` | 回覆遭到否定且未再回應對方時，詢問一次原因 |
| `REACT_ELICIT_DELAY_S`、`REACT_ELICIT_COOLDOWN_S` | `120`、`3600` | 詢問前的等待時間，以及兩次詢問之間的間隔 |
| `REACT_TTL_S`、`REACT_MAX_PENDING` | `900`、`4` | 一則回覆等待反應的時間，以及同時等待反應的回覆數 |
| `REACT_FIX_WINDOW_S` | `600` | 收到糾正後，下一則回覆視為改進版本的時限 |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | 讀取反應的模型 |
| `PROMOTE_AUTO_ENABLED` | `true` | 設為 `false` 時，不使用新學到的內容 |
| `PROMOTE_MIN_EVENTS`、`PROMOTE_MIN_STRONG`、`PROMOTE_MIN_SPEAKERS` | `2`、`1`、`1` | 所需的一致反應數、其中明確的反應數，以及不同的人數。預設值也是最小值 |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | 僅合併計算來自同一聊天的反應 |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`、`PROMOTE_OBSERVE_MAX_DAYS` | `30`、`30` | 反應的有效天數，以及未決項目在幾天後擱置；`0` 表示沒有期限 |
| `PROMOTE_JUDGE_ENABLED` | `true` | 反應無法決定時，由角色判斷 |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | 進行此判斷的模型 |
| `PROMOTE_JUDGE_INTERVAL_S`、`PROMOTE_JUDGE_BATCH` | `900`、`5` | 判斷的間隔，以及每次處理的項目數 |
| `PROMOTE_MAX_EXAMPLES`、`PROMOTE_MAX_FEEDBACK` | `500`、`500` | 使用中的學習回覆與糾正數量上限；`0` 表示沒有上限 |
| **頁面與服務** | | |
| `PAGE_HOST`、`PAGE_PORT`、`PAGE_PASSWORD`、`PAGE_ALLOWED_HOSTS` | | 請參閱[從其他裝置存取頁面](#從其他裝置存取頁面) |
| `SERVER_HOST`、`SERVER_PORT` | `127.0.0.1`、`8080` | 角色端點接受連線的位址與連接埠；`SERVER_HOST` 僅適用於 `personagent run` |
| `SERVER_MAX_BODY_BYTES` | `8000000` | 請求大小上限 |
| `SERVER_LOG_FILE` | | 將記錄同時寫入此檔案；其中可能包含聊天內容 |
| `UPDATE_CHECK_ENABLED` | `true` | 每天檢查一次更新 |
| `PERSONAGENT_MIRROR` | `auto` | 下載 AstrBot 時是否使用中國大陸的鏡像站：`auto`、`cn` 或 `off` |
| `AGENT_HOME` | `~/personagent` | personagent 資料夾；使用複製的儲存庫時，即為儲存庫本身 |
| `AGENT_RUNTIME_DIR` | `runtime` | 存放記憶與記錄檔的資料夾，位於 personagent 資料夾 |
| `DASHBOARD_ENABLED` | `true` | 設為 `false` 時，角色執行期間無法在頁面上變更記憶 |
| **連接器** | | |
| `CONNECTOR_TOKEN` | 自動產生 | 與連接器共用的權杖 |
| `CONNECTOR_QQ_PLATFORMS` | | 以 QQ 號碼作為 ID 的連接器平台，例如 `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | 透過連接器傳送角色主動發出的訊息 |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | 拒絕超過此時間的舊訊息 |
| `CONNECTOR_MAX_INFLIGHT` | `64` | 同時處理的訊息數 |
| **透過 NapCat 連接 QQ** | | |
| `QQ_BOT_ID` | | 機器人帳號的 QQ 號碼 |
| `QQ_ONEBOT_URL` | | NapCat 的 HTTP 伺服器位址 |
| `QQ_ONEBOT_IMAGE_DIR` | | NapCat 的圖片資料夾，在 NapCat 只提供檔案路徑時使用 |
| `QQ_ONEBOT_SECRET` | | 已淘汰的 `/v1/onebot` 所用的密鑰 |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | `/v1/onebot` 同時處理的請求數 |
| **維護** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`、`LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | 學習紀錄檔案達到此大小時發出警告 |
| `BENCH_JUDGE_MODEL`、`BENCH_JUDGE_BASE_URL`、`BENCH_JUDGE_API_KEY` | | [`tools/behavior_eval.py`](connectors.zh-TW.md#tools-中的指令碼) 使用的評分模型 |

## personagent 資料夾中的檔案

| 檔案或資料夾 | 內容 | 敏感資料 |
|---|---|---|
| `.env` | 以純文字儲存的設定與金鑰 | 金鑰 |
| `persona.txt`、`persona.card.json` | 人設與回覆風格 | |
| `data/` | 你自己的背景設定、過濾詞與範例對話 | |
| `platforms/` | 各平台的登入資訊，以及由 personagent 執行的 AstrBot | 登入資訊 |
| `runtime/` | 記憶、最近的訊息、從糾正中學到的內容與核准；聊天紀錄位於 `log/`，記錄檔位於 `desktop/` | 聊天內容 |
| `stickers/` | 從聊天中收集的貼圖 | 圖片 |
| `backups/` | 備份，未加密 | 金鑰、登入資訊、聊天內容 |

下列檔案可手動編輯，重新啟動後生效：

- **`persona.card.json`** 包含可用於呼叫角色的別名，以及兩項回覆規則：`{"aliases": ["夏夏"], "reply_style": {"emoji": true, "max_chars": 320}}`。
- **`data/lorebook.<lang>.json`、`data/output_filter.<lang>.json` 與 `data/examples.<lang>.jsonl`** 分別為背景設定、過濾詞與範例對話。`<lang>` 在中文為 `zh`，在其他語言一律為 `en`。personagent 僅內建過濾詞，你自己的檔案會取代內建內容。過濾詞的 `pattern` 是 Python 規則運算式；動作 `replace` 會替換符合的文字，`reject` 會捨棄整則回覆。依上述順序各舉一例：

  ```json
  {"entries": [{"keywords": ["健身房", "山洞"], "content": "群組成員把中山路的健身房稱為山洞。", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": "，"}]}
  {"context": ["阿傑：史上最扯的泡麵吃法"], "reply": "半夜看料理犯罪現場，你也太狠了吧"}
  ```
- **`persona.txt` 中的 `[style]` 區塊**可調整角色在私訊中的表現：

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  各項的第一個值為預設值：`length`，回覆長度（`short`、`medium`、`long`）；`vent`，對方傾訴時的反應（`hold`、`ask`、`solve`）；`recs`，對方請求推薦時的反應（`ask_back`、`offer`）；`good_news`，對方分享好消息時的反應（`cheer`、`deadpan`）；`particles`，語氣詞（`capped`、`free`、`none`）；`fatigue`，不想繼續聊天時的反應（`stock`、`own`）。

<a id="費用"></a>

## 費用與備份

- **模型請求。** 一則訊息通常耗用一到兩次請求；快速判斷、學習與記憶也會用到模型。「設定 > 模型 > 用量」與 `personagent doctor` 會顯示今天與最近 7 天的請求數。聊天品質主要取決於模型。
- **檢查。** `personagent doctor` 與 `/health/details` 會傳送少量小型請求。使用免費模型時，這些請求會計入每日上限；OpenRouter 的上限為 50 次。
- **降低費用。** 將 `LLM_JUDGE_MODEL` 設為平價模型，開啟 `CHAT_ONLY_WHEN_CALLED`，或降低 `MEMORY_CALLS_PER_DAY`。
- **備份。** 停止 personagent 並複製 personagent 資料夾，或在「設定 > 資料」中儲存備份。在頁面上建立的備份包含金鑰、登入資訊與各個聊天最近的訊息，但不包含完整的聊天紀錄（`runtime/log/`）與記錄檔。

## 機器人未回覆

請先執行 `personagent doctor`，其結果會指出大多數原因與處理方式。接著依下列順序檢查：

| 現象 | 原因與處理方式 |
|---|---|
| 沒有收到任何訊息 | 平台未連接：請查看「聊天平台」、`direct.log` 或 `astrbot.log`。個人微信不會傳送群組訊息。QQ 機器人只會收到提及它的群組訊息，除非群主允許其接收所有訊息 |
| 新聊天收到驗證碼，或尚未核准的說明 | 該聊天正在等待核准，請在「聊天」最上方或以 `personagent access` 處理 |
| `personagent run` 或記錄檔顯示 `OFF:` | 缺少金鑰（`LLM_API_KEY`），或已關閉回覆（`AGENT_ENABLED`） |
| 所有聊天都沒有回覆，且頁面顯示「已暫停」 | 請選擇「啟動」 |
| 記錄檔顯示模型服務拒絕金鑰或餘額不足 | 請更正金鑰，或在模型服務儲值。`LLM_FALLBACK_MODEL` 可因應短暫的故障 |
| 角色在私訊中會回覆，在群組中不會 | 「聊天」中該群組內的說明會顯示原因。常見原因包括未提及角色、群組不在 `ACCESS_GROUPS` 中，或群組已靜音（`ACCESS_PAUSED_GROUPS`） |
| 角色在夜間很少主動發言 | 在角色時區的 02:00 至 07:00 之間，角色大多僅在被提及時發言。請檢查 `PERSONA_TZ_OFFSET_HOURS` |
| 重新啟動期間傳送的訊息沒有回覆 | 超過 10 分鐘的群組訊息，角色只會閱讀，不會回覆 |
| 由 AstrBot 自己的模型回覆 | 外掛程式無法連線至 personagent，AstrBot 的記錄檔會說明原因。`403`：兩端的權杖不同，或時間相差超過五分鐘。`refusing unsafe personagent_url`：請使用本機的位址，或使用 HTTPS。`timed out`：請將 `timeout_s` 調高至 `LLM_TIMEOUT_S` 的三倍以上，因為一則訊息可能須先等待前一則處理完成 |
| 透過 NapCat 連接時，提及角色沒有反應 | `QQ_BOT_ID` 未填寫或不正確 |
| 角色學到的內容消失 | 已改用其他人設，或 `PERSONA_VERSION` 已變更；使用 NapCat 時，也可能是缺少 `CONNECTOR_QQ_PLATFORMS` |
| personagent 無法啟動 | 終端機會顯示原因：連接埠遭佔用；記憶檔案損毀，並指出可還原的副本；另一個 personagent 正在使用同一個資料夾；或使用 1.0 之前版本的設定名稱，可執行 `personagent doctor --fix` 重新命名 |

如果以上皆不適用，請[建立 issue](https://github.com/wangkant/personagent/issues/new/choose)，並附上 `personagent doctor` 的輸出。請先移除其中的金鑰與帳號 ID。
