# Matrix 커넥터

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

이 커넥터는 [personagent](https://github.com/wangkant/personagent)를 Matrix 방에 연결하고, [mautrix 브리지](https://docs.mau.fi/bridges/)를 통해 WhatsApp, Signal, Messenger, Instagram, Google Messages 등의 네트워크에도 연결합니다. 브리지는 직접 관리하는 홈서버에서 사용자가 실행하는 타사 소프트웨어입니다. personagent가 페이지에서 연결하는 플랫폼에는 필요하지 않습니다.

personagent는 이 커넥터 없이 Matrix에 직접 연결할 수도 있습니다. 페이지의 **채팅 앱** 화면이나 `personagent connect matrix`에서 홈서버 주소, 봇 계정의 비밀번호 또는 액세스 토큰, 본인의 Matrix ID를 입력하면 됩니다. 이 내장 연결은 종단 간 암호화를 사용하지 않는 방만 읽으며, 입력한 Matrix ID로 봇을 초대한 방에만 참여합니다. 봇이 암호화된 방을 읽어야 하거나, 브리지의 포털 또는 다른 사람이 초대한 방에서 답장해야 하거나, 방과 사람을 허용 목록으로 지정하려면 이 커넥터를 사용하십시오.

커넥터는 libolm 없이 종단 간 암호화를 지원하는 [matrix-nio](https://github.com/matrix-nio/matrix-nio)로 만든 작은 독립 프로세스입니다. 일반 Matrix 사용자로 홈서버에 로그인하고, 허용된 방의 메시지를 모두 플랫폼 중립적인 이벤트로 변환하여 personagent의 `POST /v1/events`로 전달하며([커넥터 프로토콜](../../docs/connectors.ko.md)), personagent의 답장을 방에 보냅니다. personagent의 아웃박스도 조회하므로 캐릭터가 먼저 보내는 메시지, 후속 질문, 오류 시의 짧은 메시지도 Matrix로 전달됩니다.

## 기능

허용된 방에서 메시지를 받으면 다음과 같이 처리합니다.

- 이벤트의 플랫폼은 `matrix`이고 원래의 Matrix ID를 사용하므로, personagent는 `matrix:@alex:example.org`와 `matrix:!room:example.org`로 저장합니다.
- 봇의 `m.direct`에 있는 방, 또는 봇과 `MATRIX_IGNORE_USERS`의 사용자를 제외한 구성원이 정확히 한 명인 방은 1:1 채팅으로 봅니다. 1:1 채팅은 사람을 기준으로, 그룹은 방을 기준으로 구분합니다. `MATRIX_GROUPS`에 ID로 지정한 방은 항상 그룹입니다.
- 메시지가 봇을 멘션하거나, 봇의 메시지에 답장하거나, 봇의 메시지에서 시작된 스레드에 있으면 `addressed`가 true입니다. 멘션은 `m.mentions`이며, 오래되어 `m.mentions`를 보내지 못하는 클라이언트에서는 텍스트에 있는 사용자 링크(pill)나 봇의 사용자 ID입니다.
- 답장에는 인용한 메시지의 작성자와 텍스트가 포함됩니다. 커넥터는 이를 최근 이벤트의 캐시에서 찾거나 원본 이벤트를 가져옵니다. 오래된 클라이언트가 앞에 붙이는 대체 텍스트(`> <@alex:example.org> ...`)는 제거하므로, personagent가 다른 사람의 말을 보낸 사람의 말로 읽지 않습니다.
- 4MB 이하의 이미지와 스티커는 다운로드하고, 암호화된 방에서는 복호화한 후 바이트로 personagent에 보냅니다. 음성 메시지, 동영상, 파일, 다운로드할 수 없는 이미지는 `media` 세그먼트로 보내며, 파일의 이름은 유지됩니다. 암호화되지 않은 방의 더 큰 이미지는 홈서버의 미리 보기를 보냅니다.
- 한 방의 메시지는 보낸 순서대로 personagent에 도착합니다. 이미지 다음에 보낸 메시지는 이미지가 다운로드될 때까지 기다립니다. personagent는 그동안에도 여러 메시지를 동시에 처리할 수 있습니다.
- 타임스탬프는 홈서버의 `origin_server_ts`입니다.
- 봇이 보낸 메시지, `m.notice` 메시지(봇이 보내는 유형), 수정, 반응, `MATRIX_IGNORE_USERS`의 메시지, 시작 시 첫 동기화가 반환하는 이전 메시지, 그리고 브리지가 새 방에 채우는 기록과 같이 `MATRIX_MAX_EVENT_AGE_S`보다 오래된 메시지는 건너뜁니다.

메시지를 보낼 때는 다음과 같이 처리합니다.

- 텍스트 답장은 `m.text`입니다. personagent가 그룹에서 누군가를 멘션하도록 요청하면 답장이 사용자 링크로 시작하고 그 사람이 `m.mentions`에 포함됩니다. 그 밖의 답장에는 빈 `m.mentions`가 포함되므로, 텍스트에 있는 이름이 클라이언트에서 알림으로 바뀌지 않습니다.
- 이미지 답장은 업로드되며, 암호화된 방에서는 암호화됩니다.
- personagent가 개인 메시지나 봇에게 말을 건 메시지를 처리하는 동안 입력 중 표시가 나타납니다.
- 스레드의 메시지에는 해당 스레드에서 답장합니다.
- personagent가 대화를 처리하면 봇이 메시지를 읽음으로 표시합니다(`MATRIX_READ_RECEIPTS_ENABLED`). 브리지를 통하면 상대 네트워크에 읽음 표시로 나타납니다.
- 아웃박스의 메시지는 그 대화의 메시지가 마지막으로 온 방으로 보냅니다. 이벤트의 `reply_handle`은 방 ID입니다.

## 설치

실행 중인 personagent와 봇용 Matrix 계정이 필요합니다. 사람과 계정을 함께 사용하지 말고 전용 계정을 만드십시오.

커넥터는 이 저장소에 있는 스크립트이므로 저장소의 사본(복제한 저장소 또는 GitHub의 ZIP)과 별도의 Python 환경이 필요합니다. `matrix-nio`는 personagent와 함께 설치되지 않습니다. 복제한 저장소에 personagent의 `.venv`가 이미 있으면 그 환경에 설치하십시오.

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

PyPI에서 pip로 personagent를 설치했거나 uvx로 실행하는 경우에는 사본 옆에 별도의 venv를 만드십시오.

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Windows에서 인터프리터는 `.venv\Scripts\python.exe` 또는 `connector-venv\Scripts\python.exe`입니다. 그런 다음 설정 파일을 복사합니다.

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

`integrations/matrix/.env`를 편집합니다.

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

personagent가 있는 컴퓨터에서 같은 인터프리터로 커넥터를 시작합니다.

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# 또는 .venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

`MATRIX_GROUPS`에 있는 방에 봇을 초대하면 봇이 참여합니다. Element에서 방 ID는 방 설정의 고급 항목에 있습니다.

### 로그인

처음에는 비밀번호로 로그인하는 것이 가장 쉽습니다. 커넥터는 받은 세션(사용자 ID, 기기 ID, 액세스 토큰)을 `MATRIX_STORE_DIR/session.json`에 저장하고 다음에 시작할 때 다시 사용하므로, 다시 시작해도 새 기기가 만들어지지 않습니다. 다시 로그인하려면 이 파일을 삭제하십시오.

기존 액세스 토큰을 사용하려면 `MATRIX_ACCESS_TOKEN`을 설정하십시오. 커넥터가 홈서버에 이 토큰의 계정을 확인합니다. 본인이 사용하는 세션의 토큰은 사용하지 마십시오. 그 세션에서 로그아웃하면 봇도 로그아웃됩니다.

홈서버가 봇을 로그아웃시키면(`M_UNKNOWN_TOKEN`) 커넥터는 이 사실을 알리는 오류를 표시하고 중지합니다. 비밀번호로 로그인한 경우에는 다시 시작하면 다시 로그인합니다. `MATRIX_ACCESS_TOKEN`을 사용하는 경우에는 먼저 새 토큰을 설정하십시오. 그 밖의 이유로 동기화에 실패하면 잠시 후 다시 시도하며, 대기 시간은 두 배씩 최대 1분까지 늘어납니다.

### personagent를 실행할 수 있는 곳

프로토콜에서 정한 규칙이 적용됩니다. `PERSONAGENT_URL`은 루프백 주소이거나 HTTPS여야 하며, HTTPS인 경우 `CONNECTOR_TOKEN`을 personagent의 `CONNECTOR_TOKEN`과 같게 설정해야 합니다. 그렇지 않으면 커넥터가 시작되지 않습니다. 컴퓨터가 한 대뿐이더라도 personagent 앞에 프록시나 터널을 두기 전에 양쪽에 토큰을 설정하십시오.

## 설정

모든 설정은 [.env.example](.env.example)에 있습니다. 목록은 쉼표로 구분하며 와일드카드를 사용할 수 있으므로, `@*:example.org`는 서버 전체와 일치합니다. 목록이 비어 있으면 아무에게도 답장하지 않습니다. `*`만 입력하면 모두와 일치하고 이벤트에 `prefiltered: false`가 표시됩니다. 이 경우 personagent의 `ACCESS_GROUPS`와 `ACCESS_DM_USERS`만으로 결정하며, 두 목록에 항목이 없는 플랫폼은 거부됩니다.

| 설정 | 기본값 | 의미 |
|---|---|---|
| `MATRIX_GROUPS` | | 답장할 그룹 방의 ID. `*`는 봇이 참여한 모든 방을 뜻합니다. |
| `MATRIX_DM_USERS` | | 봇과 1:1로 채팅할 수 있는 사람. `*`는 모든 사람을 뜻합니다. |
| `MATRIX_INVITE_FROM` | | 봇이 초대를 수락할 사용자. `MATRIX_GROUPS`에 지정한 방의 초대와 `MATRIX_DM_USERS`에 있는 사람의 1:1 채팅 초대는 항상 수락합니다. 그 밖의 초대는 대기 상태로 둡니다. |
| `MATRIX_IGNORE_USERS` | | 답장하지 않을 사용자. 1:1 채팅과 그룹을 구분할 때 구성원으로 세지 않습니다. |
| `MATRIX_E2EE_ENABLED` | `false` | 종단 간 암호화. 아래를 참고하십시오. |
| `MATRIX_TIMEOUT_S` | `420` | 한 차례의 처리에 허용하는 시간. personagent의 `LLM_TIMEOUT_S`의 세 배보다 크게 유지하십시오. |
| `MATRIX_OUTBOX_ENABLED` | `true` | personagent의 아웃박스를 조회합니다. |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | personagent가 대화를 처리하면 메시지를 읽음으로 표시합니다. |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | 이보다 오래된 메시지는 건너뜁니다. |

## 브리지: WhatsApp, Signal, Messenger, Instagram 등

mautrix 브리지는 다른 네트워크에 그 네트워크의 계정으로 로그인하고, 채팅을 포털이라고 하는 Matrix 방에 그대로 옮깁니다. 상대 네트워크의 사람은 모두 `@whatsapp_4912345:example.org`와 같은 가상 사용자로 Matrix에 나타납니다. 봇의 Matrix 계정으로 브리지에 로그인하면 캐릭터가 그 네트워크에서 활동하게 됩니다. WhatsApp의 누군가가 캐릭터의 번호로 메시지를 보내면 브리지가 이를 포털에 올리고, 이 커넥터가 전달하며, 답장은 같은 경로로 돌아갑니다.

| 네트워크 | 브리지 |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger, Instagram DM | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages(Android 휴대전화를 통한 RCS와 SMS) | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice, LinkedIn, Twitter/X DM, Bluesky DM, Google Chat, iMessage | 그 밖의 [mautrix 브리지](https://github.com/mautrix) |
| Telegram, Discord, Slack, Zulip, IRC | 브리지가 있지만 없어도 연결할 수 있습니다. Telegram, Discord, Zulip, IRC는 personagent가 직접 연결하고, Slack은 personagent의 페이지가 실행하는 AstrBot을 통해 연결합니다. |

연결 방법은 다음과 같습니다.

1. 직접 관리하는 홈서버(Synapse 또는 애플리케이션 서비스를 지원하는 다른 서버)를 실행하고, [mautrix 문서](https://docs.mau.fi/bridges/)에 따라 브리지를 설치합니다. 브리지의 `permissions`에서 봇의 계정에 `user` 권한 수준을 부여합니다.
2. 봇 계정으로 Element에 로그인하고 브리지 봇(예: `@whatsappbot:example.org`)과의 채팅을 열어 `login`을 보냅니다. 캐릭터가 사용할 네트워크 계정을 연결합니다. WhatsApp, Signal, Google Messages는 캐릭터의 휴대전화로 QR 코드를 스캔하고, Messenger와 Instagram은 Meta 로그인 정보를 입력합니다. [브리지 사용 방법](https://docs.mau.fi/bridges/general/using-bridges.html)(영어)을 참고하십시오.
3. 커넥터가 포털에 참여하게 하고, 브리지 자체의 메시지는 제외합니다.

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   `MATRIX_IGNORE_USERS`의 두 번째 항목은 캐릭터의 번호에 해당하는 브리지의 가상 사용자입니다. [double puppeting](https://docs.mau.fi/bridges/general/double-puppeting.html)을 사용하지 않으면, 캐릭터의 휴대전화에서 입력한 메시지가 이 가상 사용자의 메시지로 Matrix에 도착하여 봇이 자신에게 답장하게 됩니다. `MATRIX_GROUPS=*`는 봇이 있는 모든 그룹 포털을 전달하며, 이 경우 personagent는 `ACCESS_GROUPS`에 `matrix:!room:server` 형식으로 지정된 방에서만 답장합니다. 커넥터에서 방을 선택하려면 여기에 방 ID를 나열하십시오.

### 연결된 계정의 특성

- 브리지는 네트워크의 비공식 클라이언트이며, 일반 사용자 계정으로(연결된 기기 또는 웹 세션으로) 로그인합니다. 봇 API를 사용하지 않으므로 네트워크에서 이 계정은 봇으로 표시되지 않습니다.
- 캐릭터에는 별도의 계정이 필요하고, 대부분 별도의 전화번호도 필요합니다. 휴대전화는 계속 연결되어 있어야 합니다. WhatsApp은 휴대전화가 약 2주 동안 오프라인이면 연결된 기기를 해제하며, Google Messages는 Android 휴대전화가 온라인일 때만 작동합니다.
- 그룹 채팅에서 캐릭터의 계정은 다른 구성원과 똑같이 보입니다. 사람들에게 봇과 대화하고 있음을 알리십시오.
- 반응, 수정, 삭제, 투표, 통화는 personagent에 전달되지 않습니다.

### 네트워크별 약관

네트워크를 연결하기 전에 약관을 읽으십시오.

- [WhatsApp](https://www.whatsapp.com/legal/terms-of-service)은 자동 메시지 전송을 허용되지 않는 통신으로 분류하고, 승인하지 않은 비개인적 이용을 금지하며, 이를 위반한 계정을 차단할 수 있습니다. 공식적으로 허용되는 자동화 방법은 WhatsApp Business Platform이며, 브리지는 이를 사용하지 않습니다.
- [Signal](https://signal.org/legal/)도 자동 메시지 전송을 허용하지 않습니다.
- [Facebook](https://www.facebook.com/terms.php)과 [Instagram](https://help.instagram.com/581066165581870)은 Meta의 허가 없는 자동 접근을 금지하며, 인식하지 못하는 클라이언트로 로그인한 계정을 Meta가 잠글 수 있습니다.
- Google Messages에는 [Google 약관](https://policies.google.com/terms)과 SMS 및 RCS에 관한 이동통신사의 약관이 적용됩니다. 이동통신사는 자동 메시지에 요금을 부과하거나 자동 메시지를 제한할 수 있습니다.

잃어도 문제가 없는 전용 계정을 사용하고, 사람들이 봇과 대화하고 있음을 아는 대화에서만 사용하십시오. [봇이 사용하는 계정](../../docs/deploy.ko.md#봇이-사용하는-계정)도 참고하십시오.

## 종단 간 암호화

`MATRIX_E2EE_ENABLED=false`(기본값)이면 봇은 암호화되지 않은 방만 읽습니다. 암호화된 방에서는 메시지를 복호화할 수 없다고 로그에 기록하며, 암호화하지 않은 답장은 보내지 않습니다.

`MATRIX_E2EE_ENABLED=true`이면 다음과 같이 작동합니다.

- `MATRIX_STORE_DIR`에 기기의 키와 동기화 토큰을 저장합니다. 기본값은 스크립트 옆의 `runtime/`이며 git에서 제외됩니다. 이 폴더를 보존하십시오. 폴더가 없어지면 봇은 새 기기가 되어 그 이전에 암호화된 내용을 읽을 수 없습니다.
- 다시 시작해도 기기가 같아야 합니다. 비밀번호로 로그인한 경우에는 저장된 세션이 기기를 유지합니다. 액세스 토큰을 사용하는 경우에는 `MATRIX_DEVICE_ID`에 그 토큰의 기기를 설정하십시오.
- 봇은 확인 여부와 관계없이 방에 있는 모든 기기와 키를 공유합니다. 봇은 대화형 확인을 할 수 없으므로 사람들에게는 봇의 기기가 확인되지 않은 것으로 표시됩니다. 키 백업과 교차 서명은 지원하지 않습니다.
- 키가 도착하지 않은 메시지는 로그에 기록하고 건너뛰며, 다시 시도하지 않습니다.
- mautrix 브리지는 포털을 암호화할 수 있습니다([종단과 브리지 간 암호화](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)). 이 키는 사용자의 서버에 있는 브리지가 보관하므로 보호는 브리지까지만 적용되고, 상대 네트워크에서는 그 네트워크의 암호화로 메시지가 전송됩니다. 브리지가 포털을 암호화하는 경우 `MATRIX_E2EE_ENABLED`를 켜십시오.

## 테스트

`tests/test_matrix_connector.py`는 Matrix 클라이언트와 personagent를 모의 객체로 대신하므로 matrix-nio와 네트워크 없이 실행됩니다.

```bash
python -m pytest tests/test_matrix_connector.py
```
