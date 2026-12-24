<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="나란히 서 있는 캐릭터 일곱 명과 personagent 로고" width="100%">
</p>

<h3 align="center">사용하는 모든 채팅 앱에서 사람처럼 행동하는 에이전트</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="License: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <strong>한국어</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent는 AI 캐릭터를 채팅에 참여시키는 프로그램입니다. QQ, WeChat, Telegram, Discord, Slack을 비롯한 여러 채팅 앱에서 대화할 수 있으며, 컴퓨터에서 캐릭터와 일대일로 대화할 수도 있습니다. 캐릭터는 사람처럼 짧은 메시지를 쓰고, 대화한 사람을 기억하며, 언제 답장할지 스스로 판단합니다.

personagent는 무료이며 사용자의 컴퓨터에서 실행됩니다. 언어 모델은 직접 선택하며, 무료 모델도 있습니다. 캐릭터는 personagent가 열려 있는 동안 답장합니다.

[**설치**](#설치) | [채팅 앱](#채팅-앱) | [비용](#비용) | [사용 설명서](https://github.com/wangkant/personagent/blob/main/docs/guide.ko.md) | [변경 사항](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)(영어)

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.ko.webp" alt="그룹 채팅 ‘금요 보드게임’. 재민이 이유를 밝히지 않고 이번 주에는 못 온다고 합니다. 캐릭터 노바는 토요일 아침에 네 번째 도로주행 시험이 있다는 것을 기억하고, 사이드미러를 꼭 보라고 하며 자리를 비워 두겠다고 답합니다." width="920">
</p>

## 답장할 때를 스스로 판단

그룹에서는 누군가 말을 걸면 답장하고, 할 말이 있으면 대화에 참여합니다. 그 밖에는 조용히 있으며, personagent가 그 이유를 보여 줍니다. 이 설명은 다른 사람에게 보이지 않습니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.ko.webp" alt="그룹 채팅의 두 장면. 비상 열쇠가 어디 있는지 묻는 말에 다른 사람이 답하자 캐릭터는 말하지 않고, ‘답장 없음: 덧붙일 말이 없음’이라고 표시됩니다. 이어서 탕수육을 부어 먹을지 찍어 먹을지 투표하고, 캐릭터는 부먹을 고릅니다." width="920">
</p>

## 사람을 기억

상대가 한 이야기, 알고 지낸 기간, 앞으로의 일정을 기억합니다. 기억한 내용은 확인하고 수정하거나 삭제할 수 있습니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.ko.webp" alt="캐릭터가 유나에 대해 기억하는 내용. 항목마다 날짜가 있으며, 그중 하나는 땅콩 알레르기입니다. 채팅에서 캐릭터는 이 때문에 유나의 닭강정은 땅콩을 빼고 주문하라고 알려 줍니다." width="920">
</p>

## 기본 캐릭터 일곱 명과 나만의 캐릭터

기본 캐릭터를 선택하거나, 원하는 캐릭터를 한 문장으로 설명하거나, 캐릭터 카드를 가져올 수 있습니다. 누군가 AI냐고 진지하게 물으면 모든 캐릭터는 그렇다고 답합니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.ko.webp" alt="기본 캐릭터 일곱 명과 각자의 말투 예시: DeepSeek쨩, Claude쨩, GPT쨩, 따뜻한 경청자, 애서가, 게이머, 재치 있는 친구" width="920">
</p>

## 모든 것을 한 페이지에서

모든 앱의 채팅, 연락처, 캐릭터, 설정이 컴퓨터의 한 페이지에 모여 있습니다. 캐릭터는 어느 앱에서나 같으며, 승인한 채팅에만 답장합니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/page-chats.ko.webp" alt="personagent 페이지. 왼쪽에는 모든 채팅 앱의 채팅 목록, 가운데에는 캐릭터가 답장하지 않은 이유가 표시된 그룹 채팅, 오른쪽에는 캐릭터가 있습니다" width="920">
</p>

## 설치

미리 설치해야 할 프로그램은 없습니다. 명령 한 줄이면 personagent가 설치되고 바로 열립니다. 나중에 같은 명령을 다시 실행하면 업데이트됩니다.

**Windows:** Windows 키를 누르고 `PowerShell`을 입력한 후 Enter 키를 누르십시오. 열린 창에 다음 명령을 붙여 넣고 Enter 키를 누르십시오.

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS 및 Linux:** 터미널을 열고(macOS에서는 응용 프로그램 > 유틸리티) 다음 명령을 붙여 넣은 후 Enter 키를 누르십시오.

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

그런 다음 언어, 캐릭터, 모델을 선택하고 캐릭터에게 메시지를 보내십시오. [다른 설치 방법](https://github.com/wangkant/personagent/blob/main/docs/guide.ko.md#설치와-첫-실행)은 사용 설명서에, [서버, NAS 또는 Docker에서 실행하는 방법](https://github.com/wangkant/personagent/blob/main/docs/deploy.ko.md#서버-nas-또는-docker에서-실행하기)은 배포 가이드에 있습니다.

## 채팅 앱

| 연결 방법 | 채팅 앱 |
|---|---|
| QR 코드 스캔 | QQ, WeChat(1:1 채팅) |
| 해당 앱에서 봇을 만들고 값 1~4개 붙여 넣기 | Telegram, Discord, KOOK, Feishu / Lark, DingTalk, Slack, WeCom AI 봇, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat |
| 공개 주소 또는 다른 소프트웨어 필요 | WeCom 앱, WeChat 공식 계정, QQ(웹훅), OneBot v11, Satori |

개발자는 [다른 채팅 앱을 연결](https://github.com/wangkant/personagent/blob/main/docs/connectors.ko.md)할 수 있습니다.

## 비용

personagent는 무료입니다. 모델 요금은 선택한 서비스에 직접 지불하며, 대화의 품질은 주로 모델에 따라 달라집니다. 무료로 사용하는 방법은 다음과 같습니다.

- OpenRouter의 무료 모델: 로그인만 하면 결제 없이 하루 50회 요청할 수 있으며, 메시지 하나에 요청 1~2회가 사용됩니다.
- Zhipu GLM의 `glm-4.7-flash`: 계정이 필요합니다.
- 컴퓨터에서 실행하는 Ollama 또는 LM Studio

DeepSeek, SiliconFlow, Qwen, Kimi, Doubao, OpenAI, Gemini와 그 밖의 OpenAI 호환 서비스도 사용할 수 있습니다. 언제 요청이 사용되는지는 [비용과 모델](https://github.com/wangkant/personagent/blob/main/docs/guide.ko.md#비용과-모델)에 설명되어 있습니다.

## 개인정보

설정, 기억, 로그인 정보는 컴퓨터의 폴더 하나에 보관됩니다. personagent는 자체 서버를 운영하지 않습니다. 캐릭터가 읽고 답장하는 메시지는 선택한 모델 서비스로 전송됩니다. 캐릭터가 웹에서 무언가를 찾을 때는 검색어가 검색 엔진으로 전송되며, 메시지에 링크가 있으면 제목을 읽기 위해 해당 페이지에 접속합니다. personagent는 하루에 한 번 pypi.org에서 새 버전을 확인하며, 이 기능은 끌 수 있습니다. 캐릭터와 대화하는 사람에게는 상대가 봇임을 알리고 동의를 받으십시오. 자세한 내용은 [개인정보와 동의](https://github.com/wangkant/personagent/blob/main/docs/guide.ko.md#개인정보와-동의)를 참고하십시오.

## 문서

| 문서 | 내용 |
|---|---|
| [사용 설명서](https://github.com/wangkant/personagent/blob/main/docs/guide.ko.md) | 설치, 캐릭터, 기억, 채팅 앱, 문제 해결 |
| [배포 가이드](https://github.com/wangkant/personagent/blob/main/docs/deploy.ko.md) | 서버, Docker, 다른 기기에서 접속, 모든 설정 |
| [커넥터 프로토콜](https://github.com/wangkant/personagent/blob/main/docs/connectors.ko.md) | 다른 채팅 앱 연결 |
| [변경 기록](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)(영어) | 버전별 변경 사항 |
| [기여 안내](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)(영어) | 코드와 번역 작업 |
| [면책 조항](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.ko.md) | 계정, 개인정보, 라이선스 |

작동하지 않는 부분이 있거나 캐릭터가 잘못된 말을 했다면 [이슈를 등록](https://github.com/wangkant/personagent/issues/new/choose)하거나 [토론](https://github.com/wangkant/personagent/discussions)에서 문의하십시오. 보안 문제는 [비공개 양식](https://github.com/wangkant/personagent/security/advisories/new)으로 신고하십시오.

## 라이선스

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang. `integrations/`의 커넥터에는 MIT 라이선스가 적용됩니다. 세 캐릭터의 이미지에는 상업적 이용을 허용하지 않는 [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md)이 적용됩니다. 별도의 라이선스가 있는 구성 요소는 모두 [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE)에 나와 있습니다.

여러 채팅 앱은 [AstrBot](https://github.com/AstrBotDevs/AstrBot)을 통해 연결됩니다. WeChat 연결은 Tencent의 [openclaw-weixin](https://github.com/Tencent/openclaw-weixin) 프로토콜 문서를 따릅니다.
