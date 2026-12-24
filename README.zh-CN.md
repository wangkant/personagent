<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent 与七个内置角色并排站立" width="100%">
</p>

<h3 align="center">像人一样的智能体，可连接你使用的所有平台。</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <strong>简体中文</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent 让一个 AI 角色加入你的聊天：QQ、微信、飞书、钉钉、Telegram、Discord 等众多平台，也可以在电脑上单独与它聊天。它像真人一样用简短的消息说话，记得与它聊天的人，并自行判断何时回复。

personagent 免费，在你自己的电脑上运行。语言模型由你选择，其中也有免费的。personagent 处于打开状态时，角色才会回复。

[**安装**](#安装) | [支持的平台](#支持的平台) | [费用](#费用) | [使用指南](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md) | [更新内容](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文）

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.zh-CN.webp" alt="群聊「周五桌游」。阿杰说这周来不了，没有说明原因；角色小夏记得周六上午是第四次考科目三，提醒看后视镜，并说会留着位子。" width="920">
</p>

## 知道何时开口

在群聊中，被提到时会回复，有话可说时会加入。其余时候保持安静，并向你说明原因，该说明仅你可见。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.zh-CN.webp" alt="群聊中的两个片段。有人问备用钥匙在哪里，已经有人回答，角色没有说话，并显示「未回复：没有需要补充的」。随后大家投票选豆花的甜咸，角色投了甜的。" width="920">
</p>

## 记得每个人

对方说过什么、彼此相识多久、接下来有什么安排。它记住的内容均可查看、更正和移除。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.zh-CN.webp" alt="角色记住的关于小林的内容，每条附有日期，其中一条是对花生过敏。聊天中，角色因此提醒小林那份不要放花生碎。" width="920">
</p>

## 七个角色，也可以自己创建

可以选择内置角色，用一句话描述想要的角色，或导入角色卡。有人认真询问是否为 AI 时，角色会如实承认。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.zh-CN.webp" alt="七个内置角色，各附一段说话示例：DeepSeek娘、Claude娘、GPT娘、温和的倾听者、爱书人、游戏伙伴和冷面损友" width="920">
</p>

## 一个页面管理全部内容

所有平台的聊天、认识的人、角色和设置都在电脑上的同一个页面中。各平台使用同一个角色，只回复经你允许的聊天。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.zh-CN.jpg" alt="personagent 的页面：左侧为所有平台的聊天，中间为打开的群聊，其中一行说明角色未回复的原因，右侧为角色" width="920">
</p>

## 安装

无需事先安装任何软件。一行命令即可完成安装并打开；以后再次运行同一行命令即可更新。

**Windows：** 按 Windows 键，输入 `PowerShell` 并按回车键，然后粘贴以下命令并按回车键：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS 与 Linux：** 打开终端（macOS 上位于「应用程序 > 实用工具」），然后粘贴以下命令并按回车键：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

上述地址无法访问时，请将其中的 `https://raw.githubusercontent.com/wangkant/personagent/main/` 替换为 `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`。

随后依次选择语言、角色和模型，即可开始聊天。[其他安装方式](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#安装与首次打开)见使用指南；[在服务器、NAS 或 Docker 中运行](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md#在服务器nas-或-docker-中运行)见部署指南。

## 支持的平台

| 连接方式 | 平台 |
|---|---|
| 扫描二维码 | QQ、微信（仅私聊） |
| 在平台创建机器人，再填写一至四项信息 | Telegram、Discord、KOOK、飞书 / Lark、钉钉、Slack、企业微信智能机器人、Mattermost、Misskey、Matrix、Twitch、IRC、Zulip、VK、Stoat |
| 需要公网地址或其他软件 | 企业微信应用、微信公众号、QQ（Webhook）、OneBot v11、Satori |

开发者可[自行接入其他平台](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-CN.md)。

## 费用

personagent 本身免费。模型由你选择的服务提供，按该服务的价格计费；对话质量主要取决于模型。免费的选项有：

- OpenRouter 的免费模型：登录即可使用，无需付费，每天 50 次请求，一条消息使用一至两次
- 智谱 GLM 的 `glm-4.7-flash`：需注册账号
- 在自己电脑上运行的 Ollama 或 LM Studio

DeepSeek、硅基流动、通义千问、Kimi、豆包、OpenAI、Gemini 及其他兼容 OpenAI 接口的服务同样可用。哪些操作会产生请求，见[费用与模型](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#费用与模型)。

## 隐私

设置、记忆和登录信息保存在你电脑上的一个文件夹中，personagent 没有自己的服务器。你选择的模型服务会收到角色所阅读和回复的消息。角色联网查询时，搜索引擎会收到所搜索的词语；消息中含有链接时，会访问该网页以读取标题。personagent 每天向 pypi.org 查询一次是否有新版本，可以关闭。请告知与角色聊天的人这是机器人，并征得其同意，详见[隐私与知情同意](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md#隐私与知情同意)。

## 文档

| 文档 | 内容 |
|---|---|
| [使用指南](https://github.com/wangkant/personagent/blob/main/docs/guide.zh-CN.md) | 安装、角色、记忆、聊天平台、常见问题 |
| [部署指南](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md) | 服务器、Docker、从其他设备访问、全部设置 |
| [连接器协议](https://github.com/wangkant/personagent/blob/main/docs/connectors.zh-CN.md) | 接入其他平台 |
| [更新日志](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英文） | 各版本的变化 |
| [参与贡献](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)（英文） | 参与代码与翻译工作 |
| [免责声明](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.zh-CN.md) | 账号、隐私与许可 |

无法正常使用，或角色的回复不妥时，请[提交 issue](https://github.com/wangkant/personagent/issues/new/choose)，或在[讨论区](https://github.com/wangkant/personagent/discussions)提问。安全问题请通过[私密表单](https://github.com/wangkant/personagent/security/advisories/new)报告。

## 许可

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang。`integrations/` 中的连接器采用 MIT 许可。其中三个角色的图片采用 [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md)，不可用于商业用途。采用其他许可的部分均列于 [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE)。

许多平台经由 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 接入；微信连接依据腾讯的 [openclaw-weixin](https://github.com/Tencent/openclaw-weixin) 协议说明。
