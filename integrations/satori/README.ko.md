# Satori 커넥터

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

이 커넥터는 [personagent](https://github.com/wangkant/personagent)를 [Satori](https://satori.chat) 서버에 연결합니다. Satori는 여러 플랫폼을 위한 채팅 프로토콜입니다. [Koishi](https://koishi.chat)(`server-satori` 플러그인 사용)나 LuckyLilliaBot과 같은 서버가 채팅 플랫폼에 로그인하고, 이 커넥터와 같은 클라이언트는 모든 로그인 계정의 메시지를 WebSocket 하나로 받습니다. 따라서 커넥터 프로세스 하나로 서버에 어댑터가 있는 모든 플랫폼에 캐릭터를 연결할 수 있습니다.

Satori와 Koishi는 타사 소프트웨어입니다. personagent가 직접 연결하는 QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat와 페이지가 AstrBot을 통해 설정하는 플랫폼에는 필요하지 않습니다. 이미 Koishi를 실행하고 있거나 Koishi로만 연결할 수 있는 플랫폼을 사용하려는 경우에 이 커넥터를 사용하십시오. 페이지의 **채팅 앱 > Satori**에서도 이러한 서버를 연결할 수 있지만, 서버 하나의 모든 채널이 하나의 대화로 묶입니다. 이 커넥터는 채널을 각각 구분하며 전달할 채팅을 선택할 수 있습니다.

커넥터는 허용된 메시지를 모두 플랫폼 중립적인 이벤트로 변환하여 personagent의 `POST /v1/events`로 전달하고([커넥터 프로토콜](../../docs/connectors.ko.md)), 답장을 Satori를 통해 보냅니다. personagent의 아웃박스도 조회하므로 캐릭터가 먼저 보내는 메시지, 후속 질문, 오류 시의 짧은 메시지도 채팅에 전달됩니다.

Satori 쪽의 WebSocket, 로그인 목록, HTTP API는 [satori-python](https://github.com/RF-Tar-Railt/satori-python)이 처리합니다. 이 커넥터는 Satori와 personagent의 이벤트 형식을 서로 변환하며, 서명과 아웃박스 루프에는 [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py)를 사용합니다.

## Koishi를 사용한 설치

1. **Koishi.** 데스크톱 실행 프로그램이나 `npm init koishi@latest`로 Koishi를 설치합니다. 콘솔에서 `adapter-telegram`이나 `adapter-discord`와 같이 사용할 플랫폼의 어댑터를 추가하여 설정하고 봇이 온라인인지 확인합니다. `server`와 `server-satori` 플러그인을 켭니다. 그러면 Koishi가 `http://127.0.0.1:5140/satori`에서 Satori를 제공합니다. 이 컴퓨터가 아닌 곳에서 이 포트에 접속할 수 있으면 `server-satori`에 `token`을 설정하십시오.

   Koishi의 다른 플러그인은 계속 실행됩니다. 채팅 모델이나 자동 답장 플러그인처럼 메시지에 답하는 플러그인이 있으면 캐릭터와 함께 답하며, 커넥터는 이를 막을 수 없습니다. 이러한 플러그인을 끄거나, 전달하는 대화에서는 작동하지 않도록 범위를 제한하십시오.

2. **personagent.** `personagent up`으로 personagent를 실행합니다. [배포 가이드](../../docs/deploy.ko.md)를 참고하십시오. 커넥터와 personagent가 서로 다른 컴퓨터에 있으면 personagent의 `.env`에 `CONNECTOR_TOKEN`을 설정하고 personagent를 HTTPS로 제공하십시오. 컴퓨터가 한 대뿐이더라도 프록시나 터널을 추가하기 전에 토큰을 설정하십시오.

3. **커넥터.** 커넥터는 이 저장소에 있는 스크립트이므로 저장소의 사본(복제한 저장소 또는 GitHub의 ZIP)과 별도의 Python 환경이 필요합니다. `satori-python`은 personagent와 함께 설치되지 않습니다. 복제한 저장소에 personagent의 `.venv`가 이미 있으면 그 환경에 설치하십시오.

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   PyPI에서 pip로 personagent를 설치했거나 uvx로 실행하는 경우에는 사본 옆에 별도의 venv를 만드십시오.

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Windows에서 인터프리터는 `.venv\Scripts\python.exe` 또는 `connector-venv\Scripts\python.exe`입니다. 그런 다음 설정 파일을 복사합니다.

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   `integrations/satori/.env`에 Satori 서버의 URL과 토큰, personagent의 기본 URL과 `CONNECTOR_TOKEN`, 전달할 대화([허용 목록](#허용-목록) 참고)를 설정합니다. 그런 다음 같은 인터프리터로 커넥터를 시작합니다.

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE`을 사용하면 다른 설정 파일을 읽습니다. 모든 설정은 환경 변수로도 지정할 수 있으며, 환경 변수가 파일보다 우선합니다.

4. **작동 확인.** 서버에 있는 봇마다 로그에 `Satori login telegram:7000 is ONLINE`과 같은 줄이 표시됩니다. 전달하는 그룹에서 봇을 멘션하십시오. personagent의 로그에 처리 내용이 표시되고 답장이 채팅에 나타납니다. 아무 반응이 없으면 `SATORI_LOG_LEVEL=DEBUG`를 설정하십시오.

## 설정

| 설정 | 기본값 | 의미 |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | Satori 서버. 끝의 `/v1`은 생략할 수 있습니다. LuckyLilliaBot의 기본값은 `http://127.0.0.1:5600`입니다. |
| `SATORI_TOKEN` | | 서버의 토큰(Koishi에서는 `server-satori`의 `token`) |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | personagent의 기본 URL. 뒤에 `/v1/events`와 `/v1/outbox`가 추가됩니다. |
| `CONNECTOR_TOKEN` | | personagent의 `CONNECTOR_TOKEN` |
| `SATORI_GROUPS` | | 전달할 그룹의 채널 ID 또는 길드 ID. `platform:id` 형식도 사용할 수 있습니다. 비워 두면 전달하지 않고, `*`이면 모두 전달합니다. |
| `SATORI_DM_USERS` | | 개인 메시지를 전달할 사람의 사용자 ID. `platform:id` 형식도 사용할 수 있습니다. 비워 두면 전달하지 않고, `*`이면 모두 전달합니다. |
| `SATORI_PLATFORMS` | 전체 | 커넥터를 이 Satori 플랫폼으로 제한합니다. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | personagent에 표시되는 플랫폼 이름을 바꿉니다: `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | personagent의 아웃박스를 조회합니다. |
| `SATORI_CONNECTOR_ID` | `SATORI_URL`에서 생성 | personagent에서 이 커넥터를 구분하는 ID. 바꾸지 마십시오. |
| `SATORI_TIMEOUT_S` | `420` | 한 차례의 처리에 허용하는 시간. personagent의 `LLM_TIMEOUT_S`의 세 배보다 크게 유지하십시오. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | 공개 이미지의 URL을 personagent에 넘기지 않고 커넥터가 이미지를 다운로드합니다. |
| `SATORI_LOG_LEVEL` | `INFO` | |

personagent의 URL은 루프백 주소이거나, `CONNECTOR_TOKEN`을 설정한 HTTPS여야 합니다. 그렇지 않으면 커넥터가 시작되지 않습니다. `SATORI_TOKEN`이 암호화되지 않은 `http`로 다른 컴퓨터에 전송되는 설정이면 커넥터가 로그에 경고를 기록합니다.

## 허용 목록

커넥터는 지정한 대상만 전달합니다. 목록이 비어 있으면 아무것도 전달하지 않습니다.

- 그룹은 Satori 채널입니다. 채널 ID나 길드 ID가 `SATORI_GROUPS`에 있으면 전달합니다. 따라서 Discord나 KOOK에서는 길드 ID 하나로 그 길드의 모든 채널이 허용되며, 각 채널은 별개의 대화로 유지됩니다.
- 개인 메시지는 보낸 사람의 사용자 ID가 `SATORI_DM_USERS`에 있으면 전달합니다.
- `telegram:-1001234`나 `discord:4242`처럼 항목에 플랫폼을 지정하면 그 플랫폼에서만 일치합니다. 플랫폼을 지정하지 않은 항목은 모든 플랫폼에서 일치합니다.
- `*`는 모든 그룹(또는 모든 개인 메시지)을 전달하고 이벤트에 `prefiltered: false`를 표시합니다. 이 경우 personagent의 `ACCESS_GROUPS`와 `ACCESS_DM_USERS`로 결정하며, 두 목록에 항목이 없는 플랫폼은 거부됩니다.

메시지의 플랫폼, 채널, 길드, 사용자 ID는 Koishi의 `inspect` 플러그인으로 확인할 수 있습니다.

## 플랫폼 이름과 QQ

personagent는 ID를 `<platform>:<id>` 형식으로 저장하며, 플랫폼은 Satori 로그인의 플랫폼(`telegram`, `discord`, `onebot` 등)입니다. 이 이름은 4단계의 로그에 표시됩니다. 다음 두 경우는 다릅니다.

- **OneBot을 통한 QQ**(Koishi의 `adapter-onebot`과 NapCat 또는 LuckyLilliaBot)는 QQ 번호를 ID로 사용합니다. 기존 QQ 환경에서 personagent가 학습한 내용을 유지하려면 personagent의 `CONNECTOR_QQ_PLATFORMS`에 이 플랫폼을 추가하십시오(`CONNECTOR_QQ_PLATFORMS=onebot`). 그러면 ID가 NapCat의 QQ 번호처럼 접두사 없이 저장되고, `ACCESS_GROUPS`와 `ACCESS_DM_USERS`의 QQ 항목이 적용됩니다. ID가 실제로 QQ 번호인 플랫폼에만 사용하십시오. LuckyLilliaBot의 Satori 서버는 플랫폼 이름이 `ntqq`이며, 이 ID도 QQ 번호입니다.
- **QQ 공식 봇 API**(Koishi의 `adapter-qq`)는 플랫폼 이름이 `qq`이지만 ID는 QQ 번호가 아니라 openid입니다. 커넥터는 이 플랫폼 이름을 `qqbot`으로 바꾸며, `SATORI_PLATFORM_NAMES`로 다르게 지정할 수 있습니다. Koishi를 통하면 그룹에서만 답장합니다. `server-satori`가 1:1 채팅의 답장을 그룹용 엔드포인트로 보내고 QQ가 이를 거부하기 때문입니다. personagent는 Koishi 없이 QQ 공식 봇에 직접 연결할 수도 있습니다.

## 지원 기능

| 기능 | 상태 |
|---|---|
| 그룹 채팅과 1:1 채팅 | 지원합니다. 1:1 채팅은 `DIRECT` 채널이거나 길드가 없는 메시지입니다. Telegram의 주제는 해당 그룹의 대화에 속하며, 답장은 그 메시지에 대한 답장으로 도착합니다. |
| 말을 걸었는지 감지(`addressed`) | 봇을 가리키는 `<at>`(ID로 확인하며, 서버가 ID를 제공하지 않으면 봇의 이름으로 확인)과 봇의 메시지에 대한 답장을 감지합니다. `@all`은 멘션이 아니라 텍스트로 처리합니다. |
| 인용한 메시지 | `<quote>` 요소나 `message.quote`에서 텍스트, 보낸 사람, ID를 가져옵니다. ID만 있는 인용은 서버에서 조회합니다. |
| 전달된 메시지 | 서버가 제공한 이름과 함께 다른 사람의 말로 표시합니다. 서버가 가져오지 않은 채팅 기록은 채팅 기록이라는 사실만 알립니다. |
| 받은 이미지 | `data:` 이미지, `internal:` 이미지, Satori 서버의 이미지는 이벤트에 직접 포함합니다. 공개 URL은 personagent가 가져오도록 그대로 넘깁니다. 사설 네트워크의 이미지나 다운로드할 수 없는 이미지는 URL 없이 `photo` 미디어 세그먼트로 보냅니다. 메시지마다 최대 4개를 다운로드하고 합계 4MB까지 포함합니다. |
| 스티커와 이모지 | 서버가 이미지를 보내는 스티커는 스티커로 표시된 이미지로 도착합니다. `<emoji>`와 QQ의 `<face>`는 이모지로 도착하며, 캐릭터는 이를 볼 수 없다는 사실을 압니다. |
| 음성, 동영상, 파일 | `media` 세그먼트(`voice`, `video`, 이름이 있는 `file`)로 보냅니다. 캐릭터에게 어떻게 알릴지는 personagent가 결정합니다. |
| 답장 | 텍스트와 `data:` URI 형식의 이미지를 각각 별도의 메시지로 짧은 간격을 두고 보냅니다. 그룹에서는 personagent가 요청한 멘션을 `<at>`으로 보냅니다. Discord가 2,000자까지만 받으므로 1,950자를 초과하는 텍스트는 나누어 보냅니다. |
| 받은 메시지에만 답장할 수 있는 플랫폼 | 답장에 이벤트의 `referrer`를 포함합니다. Koishi의 QQ 공식 봇 API 어댑터는 이를 읽지 않으므로, 이 어댑터에는 답장 대상 메시지를 `<passive>` 요소로 알립니다. QQ는 그 밖의 메시지를 거의 허용하지 않습니다. |
| 아웃박스 | 먼저 보내는 메시지, 후속 질문, 오류 시의 짧은 메시지는 그 대화를 받은 로그인 계정을 통해 채널로 보냅니다. 커넥터는 `SATORI_TOKEN`과 `CONNECTOR_TOKEN`에서 만든 키로 각 reply handle에 서명하고, 직접 서명한 대상에만 보냅니다. 두 토큰 중 하나를 변경하면 해당 대화에서 메시지가 한 번 온 후에 다시 보낼 수 있습니다. `CONNECTOR_OUTBOX_ENABLED=false`인 personagent는 404로 응답하며, 커넥터는 10분마다 다시 시도합니다. |
| 입력 중 표시 | 지원하지 않습니다. Satori에는 이를 위한 API가 없습니다. |
| 전달하지 않는 것 | 다른 봇의 메시지, 수정과 삭제, 서버와의 연결이 끊긴 동안 온 메시지(Koishi는 다시 보내지 않습니다). 커넥터는 계속 다시 연결을 시도합니다. |
| `owned` | 적용됩니다. 커넥터는 그 밖의 메시지를 보내지 않습니다. Koishi의 다른 플러그인은 막을 수 없습니다(1단계 참고). |

플랫폼의 규칙은 그대로 적용됩니다. 예를 들어 QQ 공식 봇 API는 봇이 먼저 보내는 메시지를 엄격하게 제한하므로, 아웃박스 전달 결과가 `failed`일 수 있습니다.

## 테스트

`tests/test_satori_connector.py`는 요소 객체, 계정, personagent를 모의 객체로 대신하므로 satori-python과 네트워크 없이 실행됩니다.
