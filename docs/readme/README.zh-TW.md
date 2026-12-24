<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent 與七個內建角色並排站立" width="100%">
</p>

<h3 align="center">像真人一樣的 AI 代理，可連接你使用的所有平台。</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <strong>繁體中文</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent 讓一個 AI 角色加入你的聊天：支援 QQ、微信、Telegram、Discord、Slack 等眾多平台，也可以在電腦上單獨與角色聊天。角色像真人一樣傳送簡短的訊息，記得與自己聊天的人，並自行判斷何時回覆。

personagent 免費，並在你自己的電腦上執行。語言模型由你選擇，其中也有免費的模型。personagent 開啟時，角色才會回覆。

[**安裝**](#安裝) | [平台](#平台) | [費用](#費用) | [使用指南](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md) | [更新內容](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文）

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.zh-TW.webp" alt="群組「週五桌遊」。阿傑說這週不能來，沒有說明原因；角色小夏記得週六早上是第四次路考，提醒阿傑看後照鏡，並說會留著位子。" width="920">
</p>

## 知道何時開口

在群組中，有人提及角色時會回覆，有話想說時會主動發言。其他時候保持安靜，並向你說明原因，其他人看不到這行說明。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.zh-TW.webp" alt="群組中的兩個片段。有人問備用鑰匙在誰那邊，已經有人回答，角色沒有發言，並顯示「未回覆：沒有要補充的內容」。接著大家表決火鍋能不能放芋頭，角色投了「可以」。" width="920">
</p>

## 記得每個人

對方說過的事、認識了多久，以及接下來有什麼計畫。角色記住的內容都可以查看、更正或移除。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.zh-TW.webp" alt="角色對思妤的記憶，每一項都附有日期，其中一項是對花生過敏。聊天中，角色因此提醒思妤，刈包不要加花生粉。" width="920">
</p>

## 七個角色，也可以自己建立

你可以選擇內建角色、用一句話描述想要的角色，或匯入角色卡。有人認真問起是否為 AI 時，每個角色都會承認。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.zh-TW.webp" alt="七個內建角色，各附一段說話範例：DeepSeek娘、Claude娘、GPT娘、溫和的傾聽者、愛書人、遊戲夥伴和冷面損友" width="920">
</p>

## 一個頁面管理所有內容

所有平台的聊天、聯絡人、角色與設定，都在你電腦上的同一個頁面中。各平台使用同一個角色，而且只回覆你核准的聊天。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/page-chats.zh-TW.webp" alt="personagent 的頁面：左側是所有平台的聊天，中間是開啟的群組，有一行文字說明角色沒有回覆的原因，右側是角色" width="920">
</p>

## 安裝

無須事先安裝其他軟體。一行指令即可安裝並開啟 personagent；之後執行同一行指令即可更新。

**Windows：** 按 Windows 鍵，輸入 `PowerShell` 並按 Enter 鍵，再貼上下列指令並按 Enter 鍵：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS 與 Linux：** 開啟終端機（在 macOS 上位於「應用程式 > 工具程式」），再貼上下列指令並按 Enter 鍵：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

接著選擇語言、角色與模型，即可開始與角色聊天。使用指南列有[其他安裝方式](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#安裝與首次開啟)，部署指南則說明如何在[伺服器、NAS 或 Docker](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md#在伺服器nas-或-docker-中執行) 中執行。

## 平台

| 連接方式 | 平台 |
|---|---|
| 掃描 QR 碼 | QQ、個人微信（僅限私訊） |
| 在平台上建立機器人，並貼上一到四項資料 | Telegram、Discord、KOOK、飛書（Lark）、釘釘、Slack、企業微信智慧機器人、Mattermost、Misskey、Matrix、Twitch、IRC、Zulip、VK、Stoat |
| 需要公開網址或其他軟體 | 企業微信應用程式、微信公眾號、QQ（Webhook）、OneBot v11、Satori |

開發人員可以[連接其他平台](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-TW.md)。

## 費用

personagent 本身免費。模型由你選擇的服務提供，費用依該服務的定價計算；聊天品質主要取決於模型。免費選項：

- OpenRouter 的免費模型：登入即可使用，無須付款；每天限 50 次請求，一則訊息會用掉一到兩次
- 智譜 GLM 的 `glm-4.7-flash`，需要帳號
- 在你自己的電腦上執行的 Ollama 或 LM Studio

也可以使用 DeepSeek、矽基流動 SiliconFlow、阿里雲百煉（通義千問）、月之暗面 Kimi、火山方舟（豆包）、OpenAI、Gemini，以及其他相容 OpenAI 的服務。哪些情況會用到請求，請參閱[費用與模型](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#費用與模型)。

## 隱私

設定、記憶與登入資訊都存放在你電腦上的同一個資料夾；personagent 沒有自己的伺服器。角色閱讀與回覆的訊息會傳送至你選擇的模型服務。角色上網查詢時，搜尋引擎會收到所搜尋的字詞；訊息中含有連結時，會開啟該網頁以讀取標題。personagent 每天向 pypi.org 查詢一次是否有新版本，此功能可以關閉。請讓與角色聊天的人知道角色是機器人，並徵得他們的同意：[隱私與知情同意](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md#隱私與知情同意)。

## 文件

| 文件 | 內容 |
|---|---|
| [使用指南](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-TW.md) | 安裝、角色、記憶、聊天平台、疑難排解 |
| [部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-TW.md) | 伺服器、Docker、從其他裝置存取、所有設定 |
| [連接器通訊協定](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-TW.md) | 連接其他平台 |
| [更新紀錄](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文） | 各版本的新內容 |
| [參與貢獻](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)（英文） | 參與開發與翻譯 |
| [免責聲明](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.zh-TW.md) | 帳號、隱私與授權 |

如果遇到問題，或角色的回覆不恰當，請[建立 issue](https://github.com/wangkant/personagent/issues/new/choose)，或在[討論區](https://github.com/wangkant/personagent/discussions)提問。安全性問題請透過[私密表單](https://github.com/wangkant/personagent/security/advisories/new)回報。

## 授權

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang。`integrations/` 中的連接器採用 MIT License。三個角色的圖片採用 [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md)，不得用於商業用途。[NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE) 列出所有另有授權條款的部分。

許多平台透過 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 連接；微信的連接方式依據騰訊 [openclaw-weixin](https://github.com/Tencent/openclaw-weixin) 的通訊協定說明。
