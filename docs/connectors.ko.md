# 커넥터 프로토콜

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | 한국어 | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

커넥터는 채팅 플랫폼 하나, 또는 여러 플랫폼을 지원하는 프로그램을 personagent에 연결합니다. 각 메시지를 공통 형식의 이벤트로 변환하여 `POST /v1/events`로 전송하고, 응답에 담긴 답장을 채팅에 보냅니다. 대화를 시작하는 인사처럼 캐릭터가 먼저 보내는 메시지는 `POST /v1/outbox`에서 가져옵니다.

| 커넥터 | 플랫폼 | 코드 |
|---|---|---|
| 내장 | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [AstrBot 플러그인](../integrations/astrbot/astrbot_plugin_personagent/README.ko.md) | AstrBot이 지원하는 플랫폼 | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.ko.md) | Koishi 등 Satori 서버가 지원하는 플랫폼 | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.ko.md) | 암호화된 Matrix 방, mautrix 브리지를 통한 WhatsApp, Signal 등 | `integrations/matrix/` |

## 커넥터 작성하기

1. 메시지를 받습니다. 봇이 보낸 메시지와 메시지가 아닌 이벤트는 건너뜁니다.
2. [이벤트](#이벤트-post-v1events)를 만들어 전송합니다.
3. `replies`를 순서대로, 항목마다 별도의 메시지로 보냅니다. `owned`가 true이면 다른 봇이 답장하지 않게 합니다.
4. 플랫폼에서 봇이 먼저 메시지를 보낼 수 있으면 [아웃박스](#아웃박스-post-v1outbox) 루프도 실행합니다.

Python 도우미 [`integrations/sdk`](../integrations/sdk/README.ko.md)는 요청에 서명하고, 채팅별로 메시지 순서를 지키고, personagent가 다시 시작하는 동안 기다리며, 아웃박스 루프를 실행합니다. 이 도우미의 README에 완전한 커넥터 예제가 있습니다.

personagent에 내장된 플랫폼은 `persona_agent/direct/`에 있는 모듈 하나이며, `base.py`의 `Platform`을 구현합니다. `persona_agent/direct/__init__.py`에 등록하고, 페이지에 표시할 입력란과 연결 단계는 `persona_agent/connections.py`에 정의합니다. 간결한 예로 `zulip.py`를 참고하십시오.

커넥터를 시험하려면 실행 중인 `personagent up`을 사용하거나 `personagent run`으로 캐릭터만 실행하고 `curl http://127.0.0.1:8080/health`로 확인하십시오. 포트는 `.env`의 `SERVER_PORT`이며, 8080이 사용 중이면 `up`이 다른 포트를 기록합니다.

## 주소와 서명

루프백 주소로 전송하거나 토큰과 함께 HTTPS로 전송하고, 그 밖의 주소는 거부하십시오. 서버 쪽 설정은 [엔드포인트 공개하기](deploy.ko.md#엔드포인트-공개하기)에 설명되어 있습니다.

페이지와 `personagent up`은 `.env`에 `CONNECTOR_TOKEN`을 만듭니다. 이 값이 비어 있으면 같은 컴퓨터의 프로그램만 헤더 없이 사용할 수 있습니다. 값이 있으면 모든 요청에 다음 헤더가 필요합니다.

| 헤더 | 값 |
|---|---|
| `X-Personagent-Token` | 토큰 |
| `X-Personagent-Timestamp` | 초 단위 Unix 시각. personagent의 시계와 5분 넘게 차이 나지 않아야 합니다. |
| `X-Personagent-Nonce` | 매번 새로 만드는 임의의 값. 최대 128자 |
| `X-Personagent-Signature` | `sha256=`과, 토큰을 키로 사용하여 `timestamp + "." + nonce + "." + body`에서 계산한 HMAC-SHA256의 16진수 값 |

서명은 전송한 본문의 바이트를 그대로 대상으로 합니다. 토큰은 서명 키이기도 하므로 로그에 남기지 마십시오.

personagent는 ID를 `telegram:-1001234`와 같이 `platform:id` 형식으로 저장합니다. 원래 ID만 보내면 접두사는 personagent가 추가합니다. 플랫폼 이름은 `:`이 없는 소문자로 하나를 정하고 계속 사용하십시오. 기억이 이 이름을 기준으로 저장됩니다. `CONNECTOR_QQ_PLATFORMS`에 있는 플랫폼만 접두사 없는 ID를 사용하며, 이 ID는 QQ 번호입니다.

## 이벤트: `POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "Climbing",
  "sender_id": "42",
  "sender_name": "Alex",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "Nova, how was your day?"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| 필드 | 의미 |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | 필수. `conversation_type`은 `group` 또는 `dm`이고, `sent_at`은 초 단위 Unix 시각입니다. |
| `conversation_id` | 그룹이면 필수 |
| `conversation_name`, `sender_name`, `bot_id` | 사람들에게 보이는 이름과 봇의 ID |
| `conversation_link` | 그룹을 여는 `https://` 주소. 최대 512자입니다. 페이지에서 해당 채팅과 함께 표시하며, 이후 메시지에 이 필드가 없어도 유지됩니다. |
| `parent_id` | Discord의 스레드처럼 이 대화가 어떤 그룹의 스레드일 때 그 그룹의 ID. 스레드는 별도의 맥락과 기억을 유지하며, 목록에 따로 지정되지 않은 한 답장, 승인 대기, 거절, 음소거에는 그룹의 상태가 적용됩니다. `conversation_name`에는 그룹의 이름을 보내십시오. |
| `thread_name` | 스레드의 이름. 최대 127자이며 페이지에서 그룹 이름 뒤에 표시합니다. |
| `addressed` | 메시지가 봇을 멘션하거나 봇에게 답장한 것이면 true. 전달된 메시지 안의 멘션은 해당하지 않습니다. |
| `segments` | 순서대로 나열한 내용. 아래를 참고하십시오. |
| `connector_id`, `reply_handle` | 아웃박스에 필요한 문자열. `connector_id`는 커넥터마다 다른 고정 ID로 최대 128자이고, `reply_handle`은 나중에 이 채팅에 메시지를 보낼 때 필요한 값으로 최대 512자입니다. 조건에 맞지 않는 값은 오류 없이 무시됩니다. |
| `capabilities` | `outbox`: 아웃박스를 조회합니다. `quote_text`: 인용한 메시지의 텍스트를 보냅니다. `text_only`: 채팅에 이미지를 표시할 수 없습니다. |
| `prefiltered` | 기본값은 true이며, `ACCESS_GROUPS`나 `ACCESS_DM_USERS`에 이 플랫폼의 항목이 없으면 전달한 모든 사람에게 답장합니다. false이면 그 목록에 있는 대상에게만 답장합니다. 새 채팅에 승인이 필요하게 하려면 `.env`의 `ACCESS_APPROVAL_PLATFORMS`에 플랫폼 이름을 추가하십시오. |
| `proactive` | [아웃박스 없이 먼저 말 걸기](#아웃박스-없이-먼저-말-걸기)를 참고하십시오. |

| 세그먼트 | 필드 |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. `user_id`가 `bot_id`와 같으면 봇을 가리킵니다. |
| `image` | `url` 또는 `b64`. 이미지로 보낸 스티커이면 `sticker: true` |
| `emoji` | `name`, 사용자 지정 이모지나 플랫폼 스티커의 `id` |
| `media` | `kind`: `voice`, `video`, `file`, `photo`, `sticker` 중 하나. 파일의 `name`, 음성 메시지의 `transcript`, 스티커의 `emoji`. 캐릭터가 볼 수 없는 내용에 사용합니다. |
| `forward` | 원래 작성자의 `name`. 이 뒤의 세그먼트는 보낸 사람이 직접 쓴 말이 아니라 전달된 내용입니다. |
| `reply` | 인용한 메시지의 `message_id`, `text`, `sender_id`, `sender_name` |

미디어는 `media` 세그먼트로 표현하십시오. “(음성 메시지)”와 같은 문구를 넣으면 보낸 사람이 직접 입력한 것으로 읽힙니다.

응답은 다음과 같습니다.

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`: personagent가 메시지를 처리했음을 뜻합니다. 답장하지 않기로 하여 `replies`가 비어 있어도 true입니다. false이면 채팅이 목록에 없거나 답장할 수 없는 상태이므로 다른 봇이 답장해도 됩니다.
- `mention_user_id`: 이 사람을 멘션합니다. 값은 `platform:id` 형식이며, 사용하기 전에 접두사를 제거하십시오.
- `reason: "excuse"`는 모델 오류로 보내는 짧은 메시지를 나타냅니다. 다른 메시지와 똑같이 보내십시오.
- `handled`: 전달한 내용이 있음을 뜻합니다. 통계용입니다.

규칙:

- **제한 시간.** 요청은 한 차례의 처리가 끝날 때까지 유지됩니다. 메시지가 앞선 메시지의 처리를 먼저 기다릴 수 있으므로 `LLM_TIMEOUT_S`의 세 배 이상을 허용하십시오. 기본값으로는 360초입니다.
- **연달아 보낸 메시지**는 한 차례로 묶어 처리합니다. 마지막 메시지의 요청에만 답장이 담기고, 나머지는 답장 없이 `owned: true`를 반환합니다.
- **중복된 메시지**에는 다시 답장하지 않으며, 답장 없이 `owned: true`를 반환합니다. 시간이 초과된 메시지는 다시 보내지 마십시오. 다시 시작하는 동안처럼 연결에 실패한 경우에는 같은 이벤트를 같은 `message_id`로 다시 보내십시오.
- **기억 명령**이 다른 메시지를 처리하는 중에 도착하면 나중에 아웃박스를 통해, 또는 대기 중인 요청의 응답에서 답합니다.
- **오래된 메시지.** 시작 직후에 도착한, 10분이 지난 그룹 메시지는 읽기만 하고 답장하지 않습니다.

## 아웃박스: `POST /v1/outbox`

personagent는 보낼 메시지가 생기거나 `wait_s`(최대 30)가 지날 때까지 요청을 유지합니다. 이전 요청의 결과는 다음 요청에 담아 보냅니다.

```json
{"kind": "outbox.pull", "connector_id": "my-bot-1", "wait_s": 25, "max_deliveries": 10,
 "acks": [{"delivery_id": "d_5c1f", "status": "sent", "sent_items": 1}]}
```

```json
{"deliveries": [{
  "delivery_id": "d_9a07",
  "conversation_key": "telegram:-1001234",
  "reply_handle": "-1001234",
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "reason": "proactive",
  "expires_in_s": 300,
  "items": [{"type": "text", "text": "anyone still up?"}]
}], "next_wait_s": 25}
```

`items`의 형식은 `replies`와 같습니다. `reason`은 `proactive`, `follow_up`, `excuse` 중 하나입니다. `reply_handle`이 있는 메시지를 한 번이라도 보낸 채팅에만 메시지를 보낼 수 있습니다.

| `status` | 의미 |
|---|---|
| `sent` | 모두 보냄 |
| `partial` | 앞의 `sent_items`개만 보냄 |
| `failed` | 아무것도 보내지 못함 |
| `expired` | `expires_in_s` 안에 전송을 시작하지 못함 |
| `refused` | 커넥터가 더 이상 이 채팅을 담당하지 않음 |
| `unsupported` | 플랫폼이 이곳에서 허용하지 않음. personagent는 `reply_handle`이 바뀔 때까지 다시 시도하지 않습니다. |

- 전달 항목은 한 번만 제공됩니다. 같은 `delivery_id`를 두 번 보내지 마십시오.
- 같은 채팅의 전달 항목은 순서대로 보내고 곧바로 다시 요청하십시오. 결과가 확인된 메시지만 캐릭터가 말한 것으로 기록됩니다.
- 90초 동안 요청하지 않은 커넥터는 연결이 끊긴 것으로 보고 전달 항목을 대기열에 넣지 않습니다.
- `404`와 `outbox_disabled`를 받으면 약 10분 후에 다시 요청하십시오.

## 아웃박스 없이 먼저 말 걸기

직접 만든 스케줄러로 1:1 채팅을 시작할 수 있습니다. `dm` 이벤트에 `"proactive": true`와 새 `message_id`를 넣어 전송하십시오. 텍스트는 “오늘 아침에 시험을 봤음”처럼 캐릭터에게 주는 단서이며, 최대 500자이고 그 사람이 한 말로 저장되지 않습니다. 캐릭터는 메시지를 보내지 않을 수도 있습니다. 이 단서에도 `PROACTIVE_DM_COOLDOWN_S`가 적용됩니다. 그룹에서는 이 플래그의 효과가 없습니다.

## 오류

오류가 발생하면 `{"error": "...", "code": "..."}`로 응답합니다. `code`는 바뀌지 않지만 문장은 바뀔 수 있습니다.

| 상태 | `code` | 원인 |
|---|---|---|
| 400 | `invalid_schema` | 필드가 없거나 잘못되었거나, 본문이 다른 엔드포인트의 것입니다. 해당 항목은 `error`에 표시됩니다. |
| 400 | `client_disconnected` | 전송 중에 호출한 쪽에서 연결을 끊었습니다. |
| 403 | `unauthenticated` | `CONNECTOR_TOKEN`이 설정되지 않았고, 다른 컴퓨터에서 호출했습니다. |
| 403 | `non_local_request` | `CONNECTOR_TOKEN`이 설정되지 않았고, 요청이 브라우저, 프록시 또는 다른 호스트 이름을 거쳤습니다. |
| 403 | `invalid_envelope` | 토큰이나 서명이 잘못되었거나, 헤더가 없거나, 시계가 5분 넘게 차이 나거나, 이미 사용한 nonce입니다. |
| 403 | `forbidden` | `/health/details`: 토큰이 없거나 잘못되었습니다. |
| 403 | `stale_event` | `sent_at`이 `CONNECTOR_MAX_EVENT_AGE_S`보다 크게 차이 나거나 밀리초 단위입니다. |
| 404 | `outbox_disabled` | 아웃박스나 캐릭터가 꺼져 있습니다. |
| 408 | `body_timeout` | 본문을 받는 데 30초가 넘게 걸렸습니다. |
| 413 | `body_too_large` | `SERVER_MAX_BODY_BYTES`를 초과했습니다. 대부분 이미지 때문입니다. |
| 429 | `capacity_exceeded` | 동시에 들어온 요청이 너무 많습니다. `Retry-After`만큼 기다리십시오. |

## 기타 엔드포인트

- `GET /health`는 `{"status": "ok", "agent_enabled": true}`로 응답합니다. false이면 모델 키가 설정되지 않았거나 답장이 꺼져 있습니다. `GET /health/details`는 [엔드포인트 공개하기](deploy.ko.md#엔드포인트-공개하기)에 설명되어 있습니다.
- `/api/dashboard/`는 같은 컴퓨터에서 페이지와 `personagent memory`가 사용합니다. `runtime/dashboard.token`의 토큰이 필요하며, 공개 인터페이스가 아니므로 형식이 버전에 따라 바뀔 수 있습니다. 스크립트에서는 `personagent memory list --json`을 사용하십시오.

## `tools/`의 스크립트

저장소를 복제하여 작업하는 사람을 위한 스크립트입니다. 사용 방법은 각 파일의 첫 부분에 설명되어 있습니다.

| 스크립트 | 용도 | 모델 요청 |
|---|---|---|
| `behavior_eval.py` | `tools/evals/`의 사례로 캐릭터가 말하는 시점, 캐릭터를 유지하는 정도, 학습, 기억을 측정합니다. `persona`와 `learning` 모음에는 평가를 맡을 두 번째 모델(`BENCH_JUDGE_MODEL`)이 필요합니다. | 많음. `--suite memory`이면 없음 |
| `import_stickers_folder.py` | 폴더의 이미지를 스티커 모음에 추가합니다. | 이미지마다 1회. `--no-tag` 또는 `--dry-run`이면 없음 |
| `bootstrap_from_history.py` | NapCat을 통해 QQ 그룹에서 스티커와 메시지 길이를 수집합니다. | 없음 |
| `sticker_holdout_eval.py` | 스티커 선택을 직접 붙인 레이블과 비교하여 점검합니다. | 이미지마다 여러 번 |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | 설치된 패키지, 페이지, 앱 창, 이미지를 처음부터 끝까지 시험합니다. | 없음 |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | 누락된 번역, 릴리스 노트, 앱 아이콘, 캐릭터의 포즈 이미지 | 없음 |
