# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

이 플러그인은 [AstrBot](https://github.com/AstrBotDevs/AstrBot)을 [personagent](https://github.com/wangkant/personagent)에 연결합니다. 지정한 채팅을 캐릭터에게 전달하고 답장을 채팅에 보냅니다.

이미 AstrBot을 실행하고 있는 경우에만 필요합니다. personagent 페이지의 **채팅 앱**에서 추가하는 플랫폼은 이 플러그인 없이 연결되거나 플러그인을 자동으로 설치합니다.

## 설치

AstrBot을 한 번 이상 시작한 적이 있어야 하고, personagent가 설치되어 있어야 합니다.

**같은 컴퓨터에 있는 경우.** 다음을 실행합니다.

```bash
personagent connect astrbot                 # 폴더, 그룹, 사람을 묻습니다
personagent connect astrbot <data folder>   # 아무것도 묻지 않습니다. 목록은 비어 있습니다
```

`<data folder>`는 AstrBot의 `data` 폴더입니다. 이 명령은 플러그인을 복사하고 양쪽에 같은 토큰을 기록합니다. 다시 실행해도 목록은 유지됩니다. personagent를 업데이트할 때마다 실행하십시오. 주요 옵션은 다음과 같으며, 각각 data 폴더와 함께 지정합니다.

| 옵션 | 효과 |
|---|---|
| `--qq`, `--no-qq` | NapCat을 통한 QQ를 전달하거나 중단합니다. |
| `--platform <name> --token <token>` | AstrBot에서 Telegram, Discord, Slack, KOOK, Lark, QQ 중 하나도 함께 켭니다. |
| `--url https://...` | 다른 곳에서 실행되는 personagent의 주소 |

**다른 컴퓨터에 있는 경우.** [최신 릴리스](https://github.com/wangkant/personagent/releases/latest)에서 `astrbot_plugin_personagent.zip`을 다운로드하고, AstrBot의 플러그인 페이지에 있는 **Install from File**(파일에서 설치)에서 업로드합니다. 그런 다음 `personagent_url`과 `connector_token`을 설정합니다. 업데이트도 같은 방법으로 합니다. AstrBot 4.29 이전 버전에서는 먼저 이전 플러그인을 제거하되 설정 파일은 유지하십시오.

설치한 후 AstrBot을 다시 시작하고, personagent를 시작한 다음(`personagent up` 또는 `personagent run`), 목록에 있는 그룹에서 캐릭터의 이름을 불러 보십시오.

## 설정

| 키 | 기본값 | 의미 |
| --- | --- | --- |
| `groups` | `[]` | 전달할 그룹. 비어 있으면 그룹을 전달하지 않습니다. |
| `dm_users` | `[]` | 개인 메시지를 전달할 사람. 비어 있으면 전달하지 않습니다. |
| `personagent_url` | `http://127.0.0.1:8080` | personagent의 주소. 루프백 주소이거나 토큰을 사용하는 HTTPS여야 합니다. |
| `connector_token` | `""` | personagent의 `CONNECTOR_TOKEN` |
| `timeout_s` | `420` | 답장을 기다리는 시간(초). personagent의 `LLM_TIMEOUT_S`의 세 배보다 크게 유지하십시오. |
| `excluded_platforms` | `["aiocqhttp"]` | 전달하지 않을 어댑터. `aiocqhttp`는 NapCat을 통한 QQ입니다. |
| `block_default` | `true` | 캐릭터의 채팅에서 AstrBot의 자체 모델이 답하지 않게 합니다. |
| `forward_quoted_text` | `true` | 인용한 메시지의 텍스트와 작성자를 보냅니다. |
| `quote_max_chars` | `200` | 인용한 텍스트의 최대 길이 |
| `max_inline_image_bytes` | `4000000` | 함께 보내는 이미지의 최대 크기. 더 큰 이미지는 크기를 줄인 사본으로 보냅니다. |
| `outbox_enabled` | `true` | 캐릭터가 먼저 보내는 메시지를 전달합니다. |
| `outbox_wait_s` | `25` | 이러한 메시지를 조회하는 요청 하나가 기다리는 시간(초). 최대 30 |
| `connector_id` | `""` | 이 AstrBot의 이름. 비워 두면 한 번 생성하여 계속 사용합니다. AstrBot이 두 개이면 이름도 두 개여야 합니다. |

채팅에서 `/sid`를 입력하면 ID가 표시됩니다. `groups`와 `dm_users`에서 ID만 입력하면 모든 어댑터에, `telegram:ID`를 입력하면 그 어댑터에만 적용되고, `telegram:*`를 입력하면 그 어댑터의 해당 종류 채팅을 모두 전달합니다. `*`만 입력하면 모두 전달하며, 이 경우 personagent의 `ACCESS_GROUPS`와 `ACCESS_DM_USERS`로 결정합니다.

### personagent를 실행할 수 있는 곳

- **같은 컴퓨터:** 기본 주소를 그대로 사용합니다.
- **다른 컴퓨터:** HTTPS와 양쪽에 같은 토큰을 사용합니다. 다른 컴퓨터로 보내는 암호화되지 않은 HTTP는 거부됩니다.
- **Docker에서 실행하는 AstrBot:** 컨테이너 안에서 `127.0.0.1`은 컨테이너 자신입니다. 호스트 네트워크(`network_mode: host`, Docker Desktop 4.34 이상에서 호스트 네트워크를 켠 경우)를 사용하거나 HTTPS 주소를 사용하십시오.

## NapCat을 통한 QQ

QQ 공식 봇에는 AstrBot도 NapCat도 필요하지 않습니다. NapCat은 2026년 11월에 종료되어 더 이상 다운로드할 수 없습니다. 이미 보유한 NapCat으로 실행하는 QQ 계정은 다음과 같이 연결합니다.

1. `personagent connect astrbot <data folder> --qq`를 실행합니다. 이 명령은 `excluded_platforms`에서 `aiocqhttp`를 제거하고 personagent에 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`를 설정합니다. 두 설정을 모두 유지하십시오. 그렇지 않으면 QQ 채팅의 기억을 찾을 수 없게 됩니다.
2. personagent의 `.env`에 있는 `QQ_BOT_ID`에 계정의 번호를 설정합니다.
3. `groups`에 그룹을 나열합니다. personagent의 `ACCESS_GROUPS`에 QQ 그룹이 있으면 그곳에도 추가합니다. 개인 메시지에는 `ADMIN_IDS` 또는 `ACCESS_DM_USERS`에 있는 계정에만 답장합니다.
4. 메시지가 많은 그룹이 있으면 AstrBot의 `platform_settings.rate_limit`을 높이거나 끕니다. 기본값에서는 1분에 30개를 넘는 메시지가 지연됩니다.

NapCat에서의 설정 단계와 계정에 대한 위험은 [배포 가이드](https://github.com/wangkant/personagent/blob/main/docs/deploy.ko.md#napcatonebot을-통한-qq)에 설명되어 있습니다.

## 플랫폼

캐릭터는 플랫폼이 제공하는 범위에서 텍스트, 멘션, 인용, 이미지, 스티커, 음성 메시지를 받고, 플랫폼의 형식에 맞추어 답장합니다. 플랫폼과 AstrBot 어댑터의 제한은 다음과 같습니다.

| 어댑터 | 제한 |
| --- | --- |
| `aiocqhttp` | Markdown이 입력한 그대로 표시됩니다. |
| `qq_official`, `qq_official_webhook` | 그룹에서는 봇을 멘션한 메시지만 도착합니다. 이름은 QQ가 보내는 곳에서만 표시되고 멘션은 사용할 수 없습니다. 답장은 60분 이내에만 보낼 수 있으며, 먼저 메시지를 보낼 수 없습니다. |
| `telegram` | BotFather의 개인정보 보호 모드가 켜져 있으면 그룹에서는 명령, 멘션, 답장만 도착합니다. 움직이는 스티커는 볼 수 없습니다. 멘션된 사람은 메시지를 한 번 보낸 후부터 인식합니다. |
| `discord` | Message Content intent가 필요합니다. |
| `slack` | 먼저 보내는 메시지는 스레드가 아니라 채널로 갑니다. |
| `kook` | AstrBot 4.25.5는 이미지, 파일, 음성 메시지, 동영상만 있는 메시지를 버리며, 4.30.5는 전달합니다. |
| `lark` | 그룹의 모든 메시지를 읽는 권한이 없으면 봇을 멘션한 메시지만 도착합니다. 이름, 인용, 전달된 메시지, 이미지에는 각각 권한이 필요하며, 권한 목록은 personagent의 페이지에 있습니다. |
| `dingtalk` | 그룹에서는 봇을 멘션한 메시지만 도착합니다. 답장에 멘션과 인용을 사용할 수 없습니다. |
| `line` | 인용한 텍스트를 받을 수 없고 답장에 멘션을 사용할 수 없습니다. 이미지를 보내려면 공개 HTTPS 주소인 `callback_api_base`가 필요합니다. 먼저 보내는 메시지는 푸시 한도에 포함됩니다. |
| `mattermost` | 다른 봇과 웹훅의 메시지는 전달하지 않습니다. |
| `misskey` | 채팅과 방만 지원하며 공개 노트는 전달하지 않습니다. 새 계정은 개인정보 설정을 변경할 때까지 서로 팔로우하는 사람의 메시지만 받습니다. |
| `satori` | 서버의 모든 채널이 하나의 대화를 공유합니다. |
| `webchat` | 1:1 채팅만 지원합니다. |
| `wecom` | 1:1 채팅만 지원하며 인용은 지원하지 않습니다. 고객 서비스 모드에서는 먼저 메시지를 보낼 수 없습니다. |
| `wecom_ai_bot` | 그룹에서는 봇을 멘션한 메시지만 도착합니다. 멘션을 사용할 수 없고 먼저 메시지를 보낼 수 없습니다. 장기 연결을 사용할 때 이미지에는 `msg_push_webhook_url`이 필요합니다. AstrBot에서 `wecom_ai_bot_name`을 설정하십시오. |
| `weixin_official_account` | 1:1 채팅만 지원합니다. 수동 응답 모드에서는 메시지마다 5초 이내에 답장 하나만 보낼 수 있고 이미지는 보낼 수 없습니다. 먼저 메시지를 보낼 수 없습니다. |
| `weixin_oc` | 1:1 채팅만 지원합니다. |

## 문제 해결

AstrBot 로그에서 플러그인이 기록한 줄은 `personagent:`로 시작합니다.

| 로그 메시지 | 해결 방법 |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | 루프백 주소를 사용하거나, `connector_token`과 함께 HTTPS를 사용하십시오. |
| `agent refused the request (403): invalid request envelope` | 양쪽 토큰을 같게 하고, 양쪽 시계를 맞추고, 프록시가 본문을 변경하지 않게 하십시오. |
| `agent refused the request (403): stale or invalid sent_at` | 메시지가 personagent의 `CONNECTOR_MAX_EVENT_AGE_S`보다 오래되었습니다. 대부분 오랫동안 중지된 후에 발생합니다. |
| `agent refused the request (403): authentication required`, `only local requests accepted` | 양쪽에 같은 토큰을 설정하십시오. |
| `agent at capacity (429)` | personagent의 `CONNECTOR_MAX_INFLIGHT`를 높이십시오. |
| `agent rejected the body as too large (413)` | personagent의 `SERVER_MAX_BODY_BYTES`를 높이십시오. |
| `timed out waiting for the agent` | `timeout_s`를 높이거나 더 빠른 모델을 선택하십시오. |
| `agent request failed` | personagent가 실행 중이 아니거나 주소가 잘못되었습니다. `/v1/events`를 제외한 기본 주소를 입력하십시오. |
| `outbox: agent has no outbox` | personagent에서 `CONNECTOR_OUTBOX_ENABLED`가 꺼져 있습니다. |
| `outbox: no running platform` | AstrBot에서 어댑터가 꺼졌거나 이름이 바뀌었습니다. |

AstrBot의 자체 모델이 답하면 personagent에 연결되지 않았거나 채팅이 목록에 없는 것입니다. 아무도 답하지 않으면 캐릭터가 답장하지 않기로 했거나 채팅이 승인을 기다리고 있습니다(`personagent access`). `personagent doctor`를 실행한 후 personagent의 로그를 확인하십시오.

프로토콜은 [커넥터 프로토콜](https://github.com/wangkant/personagent/blob/main/docs/connectors.ko.md)에 설명되어 있습니다.
