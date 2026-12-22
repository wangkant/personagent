<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">像人一樣的 AI 代理，可連接你使用的所有平台。<br>它擁有自己的個性與記憶，從與人的交流中學習，並自行判斷何時發言。</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <strong>繁體中文</strong> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

*本頁譯自英文版與簡體中文版，以英文版為準，英文版可能較新。*

personagent 在你自己的電腦上執行，儲存的所有內容都留在本機。它可在你使用的各處運作：QQ、微信、Telegram、Discord 及另外十八個平台的群組與私訊，你電腦上的視窗，以及 Claude Code、Codex 等程式設計助理。角色可選用現成的，也可自行撰寫；接上任何相容 OpenAI 的模型即可使用。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.zh-CN.jpg" alt="本機頁面中的聊天（範例對話）：角色以幾則短訊息作答，並記得對方不吃什麼。側邊欄最上方是角色，其下是「動態」、「連接平台」和「演練」，底部是「應用程式」、「角色與設定」和「結束」" width="960">
</p>

<p align="center"><em>本機頁面中的聊天，圖中為範例對話。</em></p>

## 為何選用

<table>
<tr>
<td width="220" valign="top"><strong>擁有自己的個性</strong></td>
<td valign="top">
提供七種現成個性。其中三個是社群中早已有人繪製的角色：DeepSeek 娘（鯨魚）、GPT 娘（白龍）和 Claude 娘，立繪會眨眼、思考與開口說話。<br>
人設可隨時改寫，角色學到的內容會予以保留。<br>
可直接匯入一個 Tavern 角色卡檔案，或用一句話描述角色，由它代為起草人設。你自己的角色也能儲存為角色卡與他人分享。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>像人一樣說話</strong></td>
<td valign="top">
它像人在聊天時那樣寫字：用對話所使用的語言，句子短而平實，不列清單、不加標題、不說客服套話，不知道的事會直說。<br>
在多數平台上，回覆會分成幾則短訊息，每則之間留出打字的間隔；Telegram、Discord 與 Matrix 還會同步顯示輸入狀態。<br>
它會收集大家傳過的貼圖並在合適時使用；深夜裡除非被叫到，通常不參與對話。<br>
開啟後，它會在長時間無人發言時主動開啟話題，也會回頭跟進大家提過的安排。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>有記憶</strong></td>
<td valign="top">
每個聊天都有獨立的記憶：重新啟動後仍在的近期訊息、此前對話的摘要、附日期的事件，以及關於成員的事實，均由它自行保持最新。<br>
摘要、事件和事實都列在「動態」中，其中任何一項都可以刪除或還原。<br>
能辨識出的密碼、一次性驗證碼、銀行卡號和中國大陸身分證號碼不會存為記憶；該聊天的紀錄中仍保留原訊息，除非你更改設定，否則保留 30 天。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>只從有充分依據的糾正中學習</strong></td>
<td valign="top">
從糾正中學到的事（例如群組中如何稱呼健身房）會套用於該聊天此後的每一則回覆。<br>
蓄意搗亂者或旁觀者都無法讓它學壞。<br>
反應無法確定的變更由角色自行判斷並記錄理由，任何內容都無須他人核准。<br>
每一項變更都有紀錄，且均可撤回。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>懂得適時保持安靜</strong></td>
<td valign="top">
在群組中，被點名時即會回覆；無人點名時，由一個模型判斷真人此時是否會接話。<br>
有人連續洗版時，它只回覆一則。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>連接你的所有平台</strong></td>
<td valign="top">
二十二個聊天平台都能在同一個頁面中連接，只需以手機掃描一次或填寫幾項；其中多數同時支援群組與私訊。<br>
已連接的平台只回覆你核准過的對話：陌生人會收到一組簡短代碼，由你在頁面上核准；在那裡點選「這是我」，還會讓你成為管理員。<br>
同一個 AI 代理也會在你電腦上的視窗中回覆，並可在 Claude Code、Codex 和 DeepSeek Harness 中使用。<br>
任何可填寫 OpenAI 相容位址的軟體（例如 Open WebUI 或 SillyTavern）都能與同一個角色對話。<br>
其他平台可透過 AstrBot、Koishi 或 Matrix 橋接接入，也可自行撰寫聯結器。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>沿用你現有的資源</strong></td>
<td valign="top">
可使用任何相容 OpenAI 的模型：OpenRouter 的免費模型、付費服務，或以 Ollama 在你電腦上執行的模型。<br>
在未安裝任何軟體的電腦上，一行指令即可完成安裝，並自備 Python。頁面提供中文、英文及另外八種語言；在瀏覽器中透過 OpenRouter 登入，或填入一個模型金鑰，即可開始聊天，若已在執行 Ollama 或 LM Studio，只需點選一次。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>會查資料</strong></td>
<td valign="top">
訊息涉及需要查證的內容時，它會先搜尋網路再回覆。無須金鑰；填入 Tavily 金鑰後，搜尋更穩定。<br>
搜尋或工具沒有傳回結果時，它會得知這一點，並可直說沒能查到，而不是裝作知道。<br>
貼上 MCP 伺服器 README 中的設定，角色即可透過該伺服器的工具查詢資料或執行操作，每則回覆使用一個工具，並以自己的口吻回答。<br>
每個工具都有開關，並可選擇誰能觸發使用：只有你，或角色回覆的任何人。伺服器標記為破壞性的工具只能由你觸發。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>在你需要的地方執行</strong></td>
<td valign="top">
可以在你自己的電腦上以視窗執行，也可以在伺服器、NAS 或 Docker 中執行，並以 <code>personagent service install</code> 保持執行。<br>
設定頁面密碼後，同一個頁面也能從手機或另一台電腦登入開啟。
</td>
</tr>
</table>

也可以在聊天中要求它記住或忘記指定的內容（小夏是預設角色的名字）：`小夏，記住 阿傑不吃辣`、`小夏 忘掉 不吃辣`（[記憶指令](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#教導角色)）。會保留哪些內容、保留多久，請參閱使用手冊的[記憶](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#記憶)一節。

## 從這裡開始

無須事先安裝任何軟體，在終端機中貼上一行指令即可。

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS 和 Linux：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

安裝程式自備 Python，會安裝 personagent 並將其開啟；在 Windows 上還會在桌面新增圖示。PyPI 或 GitHub 連線緩慢時，安裝程式會自動改用中國大陸的鏡像站。再次執行同一行指令即可更新 personagent。

若已安裝 Python 3.10 或更新版本，也可以執行 `python -m pip install personagent`，再執行 `personagent`；若已安裝 [uv](https://docs.astral.sh/uv/)，`uvx personagent` 無須另行安裝即可執行。在 macOS 和 Linux 上，指令通常是 `python3`；若 pip 以 `externally-managed-environment` 拒絕安裝，請改用 `uvx personagent`、`uv tool install personagent` 或 `pipx install personagent`。在 Windows 上，也可以下載原始碼 ZIP，再按兩下 `start.bat`；電腦上沒有 Python 時，它也會一併取得。

在 Windows 上，它會在獨立的視窗中開啟；在 macOS 和 Linux 上則在瀏覽器中開啟。首次開啟時，頁面分三個步驟詢問頁面語言、角色和模型。在最後一步點選「透過 OpenRouter 登入」並在瀏覽器中核准，或貼上模型 API 金鑰，再點選「驗證並開始聊天」。預設選取的 OpenRouter 免費模型同樣需要帳號或金鑰，兩者都無須付費。`personagent demo` 無須金鑰，會播放三段預先編寫的場景。[入門指南](https://github.com/wangkant/personagent/blob/main/docs/start.zh-TW.md)逐一說明了頁面中的各個畫面。

也可以不開啟頁面，直接在終端機中完成設定和試用。`personagent init --terminal` 會在終端機中逐項詢問設定。`personagent chat` 是與角色的演練聊天，預設為模擬群組，加上 `--dm` 則為一對一；其中學到的內容與實際的聊天分開存放。出現問題時，`personagent doctor` 會檢查各項設定。未安裝時，請在每行指令前加上 `uvx`。所有指令請見使用手冊的[終端機指令](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#終端機指令)。

personagent 本身免費。費用支付給你選擇的模型服務，依該服務的價格計算。一則訊息可能產生不只一次模型請求：除了回覆本身，角色有時還會判斷是否在群組中發言、評估回覆得到的反應，或整理記憶。OpenRouter 的免費模型每天可請求 50 次，部分免費服務商會保留收到的內容；Ollama 在你自己的電腦上執行模型，不需要金鑰。

## 連接你的平台

在本機頁面開啟「連接平台」：

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.zh-CN.jpg" alt="本機頁面的「連接平台」：可掃描連接或填寫幾項即可連接的平台、已收合的進階平台，以及可接入的程式設計助理" width="960">
</p>

| 頁面分組 | 平台 | 需要準備的項目 |
|---|---|---|
| 掃描連接 | QQ、個人微信 | 手機。微信機器人僅限一對一聊天 |
| 填寫幾項 | Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat、KOOK、飛書、釘釘、Slack、企業微信智慧機器人、Mattermost、Misskey | 從平台後台複製，頁面會註明需要複製的項目 |
| 進階 | 企業微信應用程式、微信公眾號、QQ（Webhook）、OneBot v11（NapCat）、Satori | 公開網址，或本機的其他軟體 |

已連接的平台在此後每次啟動 personagent 時都會自動連線。掃描連接的平台，以及 Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK 和 Stoat 由 personagent 直接連線；其餘平台透過它在背景下載並執行的 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 接入。在沒有顯示器的伺服器上，可以在終端機中執行 `personagent connect <平台>`，連接上述十個平台中的任何一個，操作步驟和驗證方式與頁面相同；執行 `personagent up` 即可在不開啟瀏覽器的情況下全部啟動。各平台的設定方式請參閱[使用手冊](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#接入聊天平台)；從頭接入 QQ 的步驟請參閱[部署教學](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md)。

其他軟體則可使用同一頁面上的「其他軟體」：開啟後，將位址、金鑰和模型名稱複製到任何可填寫 OpenAI 相容位址的軟體中，該軟體即可與你的角色對話，記憶與其他各處相同。詳情請參閱[使用手冊](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#其他軟體)；在終端機中執行 `personagent connect api` 也可完成相同設定。

若已在執行 AstrBot、Koishi 或 Matrix，personagent 可以接在其後方，僅作為 AI 代理運作：請參閱[你自己執行的橋接](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#你自己執行的橋接)、[Satori 聯結器](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.zh-TW.md)和 [Matrix 聯結器](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.zh-TW.md)。

## 在伺服器上執行

```sh
personagent page password --random   # 產生並顯示頁面密碼
# 然後在 ~/personagent/.env 中設定 PAGE_HOST=0.0.0.0
personagent up                        # 啟動服務、已連接的平台和頁面（連接埠 8090）
personagent service install           # 重新開機後自動執行（Linux、macOS）
```

在任一裝置上開啟 `http://<伺服器位址>:8090/`，並以頁面密碼登入。沒有密碼時，頁面不會在本機以外的位址監聽。未加密的 HTTP 會讓密碼暴露在所經過的網路上，因此在家用網路以外，請使用 SSH 通道、Tailscale 或啟用 HTTPS 的反向代理伺服器。使用 Docker 時，在儲存庫的複本中執行 `docker compose up -d` 會拉取已發布的映像檔並啟動（改用 `docker compose up -d --build` 則從複本建置），`docker compose logs` 會顯示首次啟動時產生的密碼；每次發布都會將映像檔推送至 `ghcr.io/wangkant/personagent`。各步驟請見[部署教學](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md#在伺服器nas-或-docker-中執行)。

## 程式設計助理

**由程式設計助理代為安裝。** 將下列這句話傳送給能在你的電腦上執行指令的 AI 程式設計助理。模型金鑰由你自行填入本機頁面，不經過助理。

```text
讀 https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md ，然後幫我把 personagent 安裝並設定好
```

**撰寫程式時與角色對話。** Claude Code、Codex 和 DeepSeek Harness（`dsh`）都能找到你的角色，聊天內容與記憶和本機頁面共用同一份：

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` 可將其移除；在頁面「連接平台」的「程式設計助理」中，也可以完成串接與移除。權限，以及讓角色在每輪結束時發表一句評論的 `--react`，請參閱[手冊](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#程式設計助理)。

## 更新與解除安裝

PyPI 上有新版本時，頁面會顯示提示，並列出與你的安裝方式對應的更新指令；在終端機中，`personagent up`、`personagent chat` 和 `personagent doctor` 也會顯示這行指令（使用原始碼 ZIP 時則顯示發布頁面的連結）。以 pip 安裝時，指令為 `python -m pip install -U personagent`；使用 uvx 時並未安裝任何東西，執行 `uvx personagent@latest` 即可啟動新版本。其他安裝方式的更新方法請見使用手冊的[各安裝方式的更新與解除安裝](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#各安裝方式的更新與解除安裝)。對於大多數安裝方式，頁面「應用程式」檢視中的「更新並重新開啟」可代為執行。設定、角色、學到的內容和已連接的平台都會保留。

這些內容都存放在 personagent 資料夾中，與程式本身分開。personagent 資料夾是 `~/personagent`（Windows 上為 `C:\Users\你的使用者名稱\personagent`），以下情況除外：從原始碼 ZIP 或複本執行時，就是該資料夾本身；在已包含 `.env` 和 `persona.txt` 的資料夾中啟動時，使用該資料夾；以 `--home` 或 `AGENT_HOME` 指定時，使用指定的資料夾。使用 Docker 時，它是 `personagent-data` 磁碟區。頁面「應用程式」檢視中的「你的資料」會顯示這個資料夾的路徑，並可直接開啟。如需解除安裝，請依照使用手冊中的[解除安裝 personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#解除安裝-personagent)操作。

## 隱私

personagent 儲存的所有內容都位於你自己電腦上的一個 personagent 資料夾中。你選擇的模型服務商會看到它所回覆的對話；personagent 每天會向 pypi.org 查詢一次是否有新版本（設定 `UPDATE_CHECK_ENABLED=false` 即可關閉）。與真人互動之前，請告知對方這是機器人，並徵得其同意；哪些內容會傳送至何處，[手冊](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#隱私與知情同意)中均有列出。

## 文件

- [使用手冊](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md)：設定、聯結器、教導角色、「動態」頁面、疑難排解。
- [部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md)：正式上線須知、費用，以及機器人沒有回應時的檢查項目。
- [聯結器協定](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-TW.md)：供自行撰寫聯結器的開發者參考。
- [工具腳本](https://github.com/wangkant/personagent/blob/main/docs/tools.zh-TW.md)：`tools/` 中的腳本，從複製的原始碼執行時使用。
- [更新紀錄](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文） · [貢獻指南](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)（英文） · [安全性政策](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md)（英文） · [免責宣告](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.zh-TW.md)

## 說明與意見回饋

歡迎回報問題、提問和提出想法，再小的也歡迎。每一類都有對應的表單：請[建立新的 issue](https://github.com/wangkant/personagent/issues/new/choose)，再選擇合適的一種。表單為英文。

- 功能無法正常運作：選「Bug report」。請寫明版本（`personagent --version`）、安裝方式，並附上 `personagent doctor` 的輸出。未安裝時，請在這兩行指令前加上 `uvx`。
- 角色說錯了話：選「Persona report」。請附上回覆之前的幾則訊息、回覆本身，以及它原本該怎麼說。
- 有想法，或希望新增某項功能：選「Feature request」，每個 issue 只寫一項。
- 有疑問：選「Question」，也可以在[討論區](https://github.com/wangkant/personagent/discussions)提問。
- 安全性問題：請透過[安全性公告表單](https://github.com/wangkant/personagent/security/advisories/new)私下回報，不要發在公開的 issue 中。

issue 中請勿包含 API 金鑰和權杖，貼上的內容請先改掉其中的姓名和帳號。回覆失敗時，本機頁面中的聊天和終端機中的 `personagent chat` 會盡量說明原因。提交 Bug report 之前，可以先在頁面「應用程式」檢視中點選「開始檢查」（在終端機中則執行 `personagent doctor`），並查看使用手冊的[常見問題](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#常見問題)，通常就能找到原因；之後點選「複製結果」，即可複製檢查結果，直接貼到回報中。機器人沒有回應時，請對照[機器人未回覆](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md#機器人未回覆)逐項檢查。「應用程式」檢視中還有使用手冊、問題表單和討論區的連結。[SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md)（英文）也列出了同樣的管道。

## 授權條款

personagent 以 [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) 發布，© 2026 Qiankang (Kant) Wang：可免費使用、修改和分享，包括用於商業目的。`integrations/` 下的聯結器採用 MIT 授權。1.4.0 及更早的版本以 MIT 授權發布，1.4.1 至 1.5.0 以 PolyForm Noncommercial License 1.0.0 發布。三張角色立繪採用 CC BY-NC-SA 4.0 授權，不可用於商業目的，姓名標示見 [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md)。

## 致謝

- 其他聊天平台的接入仰賴 [AstrBot](https://github.com/AstrBotDevs/AstrBot)、[NapCat](https://github.com/NapNeko/NapCatQQ)、[Koishi](https://koishi.chat) 與 [satori-python](https://github.com/RF-Tar-Railt/satori-python)、[matrix-nio](https://github.com/matrix-nio/matrix-nio) 與 [mautrix 橋接](https://docs.mau.fi/bridges/)；微信連接依據騰訊的 [openclaw-weixin 協定說明](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md)。
- 從反應中學習借鑑了 [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415)、[Alexa self-learning](https://arxiv.org/abs/1911.02557) 和 [BlenderBot 3x](https://arxiv.org/abs/2306.04707)；世界書參考了 [SillyTavern](https://github.com/SillyTavern/SillyTavern) 的 World Info。
