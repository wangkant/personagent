# 開始使用 personagent

[English](start.md) · [简体中文](start.zh-CN.md) · 繁體中文 · [日本語](start.ja.md) · [한국어](start.ko.md) · [Español](start.es.md) · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [完整手冊](guide.zh-TW.md)

## 開啟應用程式

無須事先安裝任何軟體：安裝程式自備 Python。在終端機中貼上一行指令即可。

在 Windows 上，按下 Windows 鍵，輸入 `PowerShell` 並按 Enter，然後貼上：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

在 macOS 上開啟「終端機」（位於「應用程式 > 工具程式」），在 Linux 上開啟任意終端機，然後貼上：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

首次執行需要幾分鐘。安裝程式會安裝並開啟 personagent；在 Windows 上還會在桌面和「開始」功能表中新增 personagent 圖示，在 macOS 上會在桌面放置 `personagent.command`，在 Linux 上會在應用程式選單中新增一個項目。安裝透過 [uv](https://docs.astral.sh/uv/) 完成；電腦上沒有 uv 0.8 或更新版本時，安裝程式會把 `uv` 放到使用者目錄下的 `.local/bin` 中。它還會把 `personagent` 指令所在的資料夾加入 `PATH`。PyPI 或 GitHub 連線緩慢時，安裝程式會自動改用中國大陸的鏡像站。如果無法連線到 `raw.githubusercontent.com`，可改用內容相同的 `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` 和 `.../install.sh`。再次執行同一行指令即可更新；解除安裝步驟請見[解除安裝 personagent](guide.zh-TW.md#解除安裝-personagent)。

安裝程式透過環境變數讀取設定：`PERSONAGENT_MIRROR`（`cn` 表示從一開始就使用鏡像站，`off` 表示一律不使用）、`PERSONAGENT_VERSION=1.5.0`（安裝指定的版本而非最新版本，也可用來退回較舊的版本；此後 personagent 會一直停留在該版本，直到不帶此變數再次執行這行指令）、`PERSONAGENT_NO_START=1`（安裝完成後不開啟 personagent）和 `PERSONAGENT_NO_MODIFY_PATH=1`（不修改 `PATH`）。變數必須讓執行指令碼的那個 shell 讀到：在 Windows 上先設定變數；在 macOS 和 Linux 上寫在 `sh` 之前，而不是 `curl` 之前。

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

若已安裝 Python 3.10 或更新版本，也可以改從 PyPI 安裝：

```sh
python -m pip install personagent
personagent
```

在 macOS 和 Linux 上，指令是 `python3`。如果 pip 回報 `externally-managed-environment`，請改用上面的安裝指令、`uv tool install personagent` 或 `pipx install personagent`。

若已安裝 [uv](https://docs.astral.sh/uv/)，`uvx personagent` 無須另行安裝即可執行。本頁的指令均寫作 `personagent ...`。未安裝時，請在前面加上 `uvx`。

在 Windows 上，頁面會在獨立的視窗中開啟。在 macOS 和 Linux 上，頁面會在瀏覽器中開啟；安裝選用相依套件 `app` 之後，也可以在視窗中開啟。所用的指令取決於 personagent 的安裝方式：

- 以上面的安裝指令或 `uv tool install` 安裝：`uv tool install --python 3.12 "personagent[app]"`。安裝指令所安裝的 personagent 不含這項選用相依套件，因此用它更新之後，請再執行一次這個指令。
- 以 pipx 安裝：`pipx inject personagent pywebview`；在 Linux 上為 `pipx inject personagent "pywebview[qt]"`。
- 以 uvx 執行：每次都以 `uvx --from "personagent[app]" personagent` 啟動。
- 以 pip 安裝：`python3 -m pip install "personagent[app]"`。

也可以交由 AI 程式設計助理處理：請它閱讀 [setup-for-agents.md](setup-for-agents.md)，再由它完成 personagent 的安裝與設定。

在 Windows 上，也可以下載原始碼 ZIP（[最新發布頁面](https://github.com/wangkant/personagent/releases/latest)上的「Source code (zip)」），解壓縮後按兩下 `start.bat`。它會在資料夾中建立專用的 Python 環境（電腦上沒有 Python 時會先自動取得），再開啟同一個本機頁面。首次執行時，還會在桌面和「開始」功能表中新增 personagent 圖示。解壓縮出來的資料夾同時也是 personagent 資料夾，設定、角色和記憶都儲存在其中，因此請解壓縮到可以長期保留的位置。

從 Git 儲存庫執行時，請為它另建一個虛擬環境：先執行 `python -m venv .venv`，再執行 `.venv/bin/python -m pip install -e .` 和 `.venv/bin/python -m persona_agent`。Windows 上的直譯器是 `.venv\Scripts\python.exe`，也可以直接按兩下 `start.bat`。

## 登入並開始聊天

首次開啟時，頁面會依序詢問三項：頁面的顯示語言、角色和模型；點選「全部設定」則直接開啟完整的設定。角色預設選取「溫和的傾聽者」，最後一步預設選取 OpenRouter 的免費模型。請在這一步點選「透過 OpenRouter 登入」，瀏覽器會開啟 OpenRouter 的頁面，請在其中登入或註冊帳號並核准存取。personagent 隨後會從 OpenRouter 取得一組金鑰，以一次很小的請求驗證後儲存，並進入聊天。該金鑰儲存在本機。在你於 [openrouter.ai/keys](https://openrouter.ai/keys) 刪除之前，它可以使用你 OpenRouter 帳號中的餘額；免費模型不需要餘額，每天限 50 次請求。如果沒有出現瀏覽器視窗，頁面會提供 OpenRouter 頁面的連結；「取消」可停止等候，十分鐘內未核准的登入將會失效。在終端機中，`personagent init --terminal` 提供相同的登入方式：它會顯示一個可在任一裝置上開啟的位址，並要求填寫 OpenRouter 頁面顯示的代碼。

也可以改為貼上金鑰：選擇模型服務，填入 API 金鑰，再點選「驗證並開始聊天」。「取得 API 金鑰」會開啟所選服務的金鑰頁面。驗證時傳送的一次很小的請求，只在付費服務上產生少量費用。金鑰驗證通過後，「模型名稱與服務位址」中的模型名稱會列出該服務提供的模型，並標示 OpenRouter 的免費模型；也可以直接填寫其他名稱。模型名稱和服務位址位於「模型名稱與服務位址」中。角色的名稱、個性和交談所用的語言位於「角色」這一步中，之後可在「角色與設定」的「角色」部分變更。頁面右上角的語言選單只切換頁面本身的顯示語言。

如果本機已在執行 Ollama 或 LM Studio 並已載入模型，或環境變數中已設定某個模型服務的金鑰（例如 `DEEPSEEK_API_KEY` 或 `OPENAI_API_KEY`），頁面會在模型服務上方顯示提示，點選一次「使用 Ollama」或「使用此金鑰」即可完成驗證並開始聊天。使用本機模型不需要金鑰，聊天內容不會離開本機。

金鑰只儲存在本機，點選「顯示」即可核對。聊天訊息會傳送至你選擇的模型服務，並依該服務的一般價格計費。

角色會直接在頁面中回覆，其傳送的貼圖和圖片也會顯示在頁面中。角色之後傳送的訊息（例如其主動發起的訊息）會在數秒內顯示在對話中。設定會自動儲存，下次開啟時將直接進入聊天。

設定完成後，「角色與設定」的「角色」部分有一個「人設」欄位，內容即為角色目前使用的人設。修改角色的身分與說話方式後點選「儲存人設」，變更將立即生效，角色已學到的內容也會保留。若想從一個構想開始，可在欄位上方用一句話描述角色，再點選「產生草稿」。若要匯入他人以 Tavern 角色卡（PNG、JSON 或 CHARX）形式分享的角色，請使用欄位下方的「匯入角色卡」；各部分會變成什麼，請參閱[使用手冊](guide.zh-TW.md#角色卡與草稿)。

在「更多功能」部分可以開啟網路搜尋、辨識圖片和偶爾主動發言。網路搜尋預設使用 DuckDuckGo，填入 Tavily 的金鑰可提升穩定性。「進階設定」部分集中了以往只能在 `.env` 中修改的設定。連接第一個平台之前，「開始聊天」頁面會顯示「開始使用」提示。

另有兩個檢視無須連接平台即可使用。「演練」會播放預先編寫的示範，並提供一個模擬群組，讓你查看角色回覆或保持沉默的原因。「應用程式」會逐項檢查角色所依賴的服務、顯示執行記錄，並提供版本更新、備份與桌面圖示等功能。

「動態」顯示角色所在的聊天、近期的發言、記住的內容以及學到的內容。學習什麼由角色自行決定，記憶也由角色自行保持最新，其中沒有任何內容需要你處理。你仍然可以撤銷角色學到的任何內容，也可以刪除或還原它記住的任何內容。

## 接入其他平台

1. 點選「連接平台」，選擇一個平台。連接後，角色會回覆該平台上的群組與私訊。
   - **掃描連接**：QQ 和個人微信。點選「取得 QR 碼」，然後在手機上確認。
     - QQ：使用手機 QQ 掃描。QQ 會新建一個機器人，或讓你選擇既有的機器人，金鑰由 personagent 自動取回。如果機器人是你自行在 [QQ 官方頁面](https://q.qq.com/qqbot/openclaw/login.html)建立的，請點選「改為手動填寫」，填入 AppID 和 AppSecret。
     - 微信：使用微信掃描。微信不會將群組訊息轉送給這類機器人，因此它僅限私訊。
   - **填寫幾項**：Telegram（向 @BotFather 申請 Token）、Discord（機器人 Token，並開啟 Message Content Intent）、KOOK、飛書、釘釘、Slack、企業微信智慧機器人、Mattermost、Misskey、Matrix、Twitch、IRC、Zulip、VK 和 Stoat。頁面會註明需要從平台後台複製哪幾項，其餘設定均使用預設值。Twitch 另需透過一個連結核准登入。
   - **進階**：企業微信應用、微信公眾號和 QQ（Webhook）需要一個可轉送至回呼連接埠的公開網址；OneBot v11（NapCat）和 Satori 需要在本機另外執行相應的軟體。
2. QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 和 Stoat 由 personagent 直接連線。其他平台透過第三方橋接程式 AstrBot 接入。首次連接這類平台時，personagent 會下載 AstrBot 和一個獨立的 Python 3.12 執行環境，下載完成前請保持頁面開啟。之後 AstrBot 會在背景執行，不需要另外登入管理後台。
3. 儲存之前，personagent 會先向平台驗證憑證。平台拒絕時，頁面會顯示提示，且不會儲存任何內容。
4. 已連接的平台會列在「連接平台」頁面頂端，可在該處重新設定或中斷連線。
5. 對於其他任何可填寫 OpenAI 相容位址的軟體（例如 Open WebUI、SillyTavern 或自己撰寫的程式），請在「連接平台」底部開啟「其他軟體」，將其位址、金鑰和模型複製到該軟體中。詳情請參閱[完整手冊](guide.zh-TW.md#其他軟體)。
6. 不使用頁面時（例如在沒有顯示器的伺服器上），可以在終端機中執行 `personagent connect <平台>`，連接 QQ、微信、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 或 Stoat，操作步驟和驗證方式與頁面相同。單獨執行 `personagent connect` 會列出這些平台。此指令的說明請參閱[完整手冊](guide.zh-TW.md#在終端機中連接平台)。

QQ 機器人連接完成後，可在手機 QQ 的「聯絡人 → 機器人」中找到它，既可以私訊，也可以將它加入你擔任群主的群組。此方式使用 QQ 官方機器人平台，不需要個人 QQ 次要帳號，也不需要安裝其他軟體。機器人可以加入哪些群組由 QQ 決定：通過認證之前，它只能加入管理員擔任群主的群組，也不需要設定沙箱。在群組中，它預設只會收到 @ 它的訊息，群主可以在該群組的機器人資料頁開啟「接收全量訊息」。認證及其他帳號相關事項，請參閱 [QQ 機器人官方指南](https://bot.q.qq.com/wiki/bot_new_product-intro/)。

QR 碼過期後可以重新取得；下載失敗時可以重試，無須重新填寫模型設定。連接某個平台時，只會對該平台的群組與私訊開放，其他配接器仍沿用原有的群組與私訊限制。目前不提供 LINE，因為 AstrBot 只能透過其管理後台接收 LINE 的回呼，而 personagent 不會執行該後台。

## 再次使用

再次開啟 personagent 即可。設定會保留，已連接的平台會自動恢復。如果它已在執行，再次開啟會將其視窗移至最前方。使用期間請保持它開啟：無論是點選「結束」還是關閉視窗，它啟動的處理程序都會一併結束；意外當機後殘留的處理程序會在下次啟動時清除。在 Windows 上，`personagent shortcut` 會在桌面和「開始」功能表中新增圖示，點選即可開啟，無須使用終端機。同樣在 Windows 上，「應用程式」頁面的「背景執行」可讓 personagent 在關閉視窗後繼續以通知區域圖示的形式執行，角色照常回覆。

設定（`.env`）、角色（`persona.txt`）、記憶和平台登入資訊都儲存在同一個 personagent 資料夾中。無論以哪種方式安裝（安裝指令、pip、pipx、uv 或 uvx），它都是使用者目錄下的 `personagent` 資料夾，即 `~/personagent`，在 Windows 上為 `C:\Users\你的使用者名稱\personagent`。從原始碼 ZIP 或 Git 儲存庫執行時，則是該資料夾本身；使用 Docker 映像檔時，則位於 `personagent-data` 磁碟區中。`--home 目錄` 或 `AGENT_HOME` 可指定其他資料夾；如果啟動 personagent 時所在的資料夾中已同時有 `.env` 和 `persona.txt`，則會使用該資料夾，而不是 `~/personagent`。「應用程式」頁面中的「你的資料」可開啟這個資料夾。確切的選用順序請參閱[完整手冊](guide.zh-TW.md#安裝和-personagent-資料夾)。

PyPI 上有新版本時，「開始聊天」頁面會顯示提示，並提供更新說明的連結，以及與目前安裝方式對應的更新指令；若是解壓縮原始碼 ZIP 後執行，提示會引導你前往發布頁面下載新版原始碼。對於大多數安裝方式，「應用程式」頁面的「更新並重新開啟」可以直接完成更新。personagent 每天最多向 pypi.org 查詢一次，請求中只包含其版本號。在 `.env` 中設定 `UPDATE_CHECK_ENABLED=false` 即可關閉此項檢查。

若是解壓縮原始碼 ZIP 後執行，更新時請先結束 personagent，將新 ZIP 中那個資料夾裡的內容複製到原資料夾並覆寫，再以 `start.bat` 重新啟動。`.env`、`persona.txt`、`runtime/`、`platforms/` 和 `backups/` 不在 ZIP 中，因此設定、角色、記憶和平台登入資訊都會保留。`data/` 中修改過的檔案會被新版本隨附的檔案取代，請先另存一份。

## 在終端機中使用

頁面上的功能在終端機中同樣可用：

- `personagent init --terminal`：在終端機中以問答方式完成與頁面相同的設定。
- `personagent chat`：與角色進行模擬群組聊天；`personagent chat --dm` 改為一對一私訊。在這裡學到的內容與正式運作的角色分開儲存。
- `personagent demo`：播放預先編寫的示範，不需要金鑰。
- `personagent doctor`：檢查設定及其所依賴的每個服務。遇到問題時請先執行它。

`personagent start --terminal` 以終端機選單取代頁面；`personagent up`、`run` 和 `connect` 用於不使用頁面的場合，例如在伺服器上執行。這些指令都會保留既有的 `.env`、修改過的人設和學到的記憶。所有指令以及其他平台的接入方式請參閱[完整手冊](guide.zh-TW.md#終端機指令)。

## 提問與回報

遇到問題時，請在頁面上開啟「應用程式」並點選「開始檢查」，或在終端機中執行 `personagent doctor`。常見原因請參閱手冊的[常見問題](guide.zh-TW.md#常見問題)。如需提問或回報，請[建立新的 issue](https://github.com/wangkant/personagent/issues/new/choose)，並從四個表單中選擇一個：「Question」（提問）、「Bug report」（功能異常）、「Persona report」（角色說了不該說的話）或「Feature request」（功能建議）。
