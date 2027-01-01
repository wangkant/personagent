# 배포 가이드

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | 한국어 | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

이 문서는 서버, NAS, Docker 등에서 창 없이 personagent를 실행하는 방법을 설명하며, 모든 설정을 정리합니다. 설치와 일상적인 사용 방법은 [사용 설명서](guide.ko.md)에 있습니다.

## 시작 방법

| 명령 | 실행되는 것 |
|---|---|
| `personagent` | 앱 창 또는 브라우저의 페이지, 캐릭터, 연결된 채팅 앱. 닫을 때까지 실행됩니다. |
| `personagent start --no-browser` | 위와 같지만 아무것도 열지 않고 페이지의 링크를 출력합니다. |
| `personagent up` | 페이지를 제외한 캐릭터와 연결된 채팅 앱. `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD` 중 하나를 설정하거나 `--page`를 붙이면 페이지도 제공합니다. |
| `personagent run` | 캐릭터만. 직접 실행하는 [커넥터](connectors.ko.md)는 이 명령이나 `up`과 함께 사용합니다. |
| `personagent doctor` | 설정, 페이지, 모델, 그 밖의 서비스를 점검합니다. |

- **personagent 폴더.** 모든 내용은 폴더 하나에 보관됩니다. 기본 위치는 `~/personagent`이고 Docker에서는 `/data`입니다. 설정(`.env`), 캐릭터, `platforms/`(로그인 정보), `runtime/`(기억과 로그)이 들어 있습니다. `--home DIR` 또는 `AGENT_HOME`으로 다른 폴더를 지정할 수 있으며, 캐릭터마다 별도의 폴더를 사용하십시오. 쓰기가 가능한 폴더여야 하고, 한 번에 하나의 personagent만 사용할 수 있습니다.
- **로그.** personagent 폴더의 `runtime/desktop/`에 `agent.log`, `direct.log`(personagent가 직접 연결하는 채팅 앱), `astrbot.log`(그 밖의 채팅 앱), `service.log`가 있습니다.
- **설정.** 페이지와 터미널 명령은 `.env`에 설정을 저장합니다. 파일을 직접 수정한 경우 다시 시작하면 적용됩니다. `PAGE_`로 시작하는 설정과 `personagent run`에서는 환경 변수가 우선합니다. 페이지나 `personagent up`으로 시작하거나 Docker에서 실행하는 캐릭터는 `.env`에 있는 설정을 값이 비어 있더라도 모두 그 파일에서 읽습니다. 폴더의 나머지 내용은 [personagent 폴더의 파일](#personagent-폴더의-파일)에 정리되어 있습니다.

## 서버, NAS 또는 Docker에서 실행하기

### 처음부터 서버에 설치하기

1. [personagent를 설치](guide.ko.md#설치와-첫-실행)합니다. 한 줄 설치 명령은 SSH에서도 사용할 수 있습니다. 설치한 후 새 터미널을 열거나 다시 로그인합니다.
2. 페이지 비밀번호를 설정합니다. 비밀번호는 두 번 입력하며 화면에 표시되지 않고 해시로 저장됩니다.

   ```
   personagent page password
   ```

   `personagent page password --random`을 실행하면 비밀번호를 생성하여 한 번만 출력합니다.
3. 다른 기기에서 페이지에 접속할 수 있게 합니다. personagent 폴더의 `.env`에 다음을 추가합니다.

   ```
   PAGE_HOST=0.0.0.0
   ```

4. `personagent up`을 실행합니다. 다른 기기에서 사용할 주소가 출력되며, `PAGE_PORT`를 설정하지 않으면 포트는 8090입니다.
5. 다른 기기에서 그 주소를 열어 로그인한 후 캐릭터를 선택하고 모델과 채팅 앱을 차례로 연결합니다. QR 코드는 페이지에 표시됩니다.
6. Ctrl+C로 중지하고 `personagent service install`을 실행합니다. 서비스는 바로 시작되며 재부팅할 때마다 다시 시작됩니다. [계속 실행하기](#계속-실행하기)를 참고하십시오.

채팅 앱은 터미널에서도 연결할 수 있습니다(예: `personagent connect telegram`). QQ와 WeChat은 터미널에 QR 코드를 출력합니다. 이름 없이 `personagent connect`를 실행하면 채팅 앱 목록이 표시됩니다. personagent가 이미 실행 중이면 연결한 후 다시 시작하십시오. 서비스로 실행 중이면 `personagent service restart`를 사용합니다. 브라우저가 없으면 `personagent init --terminal`이 터미널에서 모델과 캐릭터를 설정합니다. 스크립트에서는 다음과 같이 사용합니다.

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

지정할 수 있는 값은 `personagent init --help`와 `personagent connect --help`에 표시됩니다.

### 다른 기기에서 페이지 열기

| 설정 | 의미 |
|---|---|
| `PAGE_HOST` | 페이지에 접속할 수 있는 범위. 비워 두면 이 컴퓨터에서만, `0.0.0.0` 또는 `::`이면 모든 네트워크에서, 이 컴퓨터의 주소 중 하나를 지정하면 해당 네트워크와 이 컴퓨터에서 접속할 수 있습니다. |
| `PAGE_PORT` | 비워 두면 이 컴퓨터에서만 사용할 때는 빈 포트, 다른 기기에서도 사용할 때는 8090입니다. |
| `PAGE_PASSWORD` | 12자 이상이며 서로 다른 문자가 5개 이상이어야 합니다. `personagent page password`는 해시만 저장합니다. |
| `PAGE_ALLOWED_HOSTS` | 페이지가 응답할 호스트 이름(예: `nas.local`). 쉼표로 구분합니다. IP 주소와 이 컴퓨터의 이름은 항상 사용할 수 있습니다. |

- personagent가 실행 중인 컴퓨터에서는 파일을 수정하는 대신 **설정 > 접근 권한 > 다른 기기**를 사용할 수 있습니다. 비밀번호를 입력하면 다른 기기의 접속이 바로 허용되고, 접속 주소와 로그인된 기기가 표시됩니다.
- 조건에 맞는 비밀번호가 없으면 다른 기기용 페이지가 시작되지 않으며, `personagent doctor`가 이를 알려 줍니다.
- 로그인은 7일 동안 유지되며, **로그아웃**하거나 비밀번호를 변경하거나 personagent를 다시 시작하면 끝납니다. 15분 안에 비밀번호를 다섯 번 잘못 입력한 주소는 15분 동안 거부됩니다.
- personagent가 실행 중인 컴퓨터에서는 토큰이 포함된 링크로 비밀번호 없이 페이지를 열 수 있습니다.
- 폴더 열기, 바탕 화면 아이콘, Windows와 함께 시작, 종료, 업데이트 등 personagent가 실행 중인 컴퓨터를 조작하는 기능은 다른 기기에서 사용할 수 없습니다. 백업, 복원, **모두 삭제**는 사용할 수 있으며 파일은 그 컴퓨터에 남습니다. 복원해도 접속 허용 설정과 비밀번호는 백업의 내용으로 바뀌지 않고, 그 컴퓨터에 설정된 대로 유지됩니다.

### 페이지에 안전하게 접속하기

페이지는 암호화되지 않은 HTTP를 사용하므로 직접 관리하지 않는 네트워크에서는 전송 중에 비밀번호가 노출될 수 있습니다. 다음 중 한 가지 방법을 사용하십시오.

- **SSH 터널.** `PAGE_HOST`를 비워 두고 `PAGE_PORT=8090`을 설정한 후 `personagent up`을 실행합니다. 사용하는 컴퓨터에서 다음을 실행합니다.

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  그런 다음 `personagent up`이 출력한 링크를 엽니다. 이 링크는 `personagent start --no-browser`로 다시 출력할 수 있습니다. 비밀번호는 필요하지 않습니다.
- **Tailscale, ZeroTier 등의 VPN.** `PAGE_HOST=0.0.0.0`과 비밀번호를 설정합니다. 해당 네트워크에서 사용하는 서버 이름을 `PAGE_ALLOWED_HOSTS`에 추가합니다.
- **HTTPS 리버스 프록시.** `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090`과 비밀번호를 설정하고, 공개 이름을 `PAGE_ALLOWED_HOSTS`에 추가합니다. Caddy의 예는 다음과 같습니다.

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx에서는 호스트와 프로토콜을 전달해야 합니다.

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  프록시가 같은 컴퓨터에 있으면 잘못된 비밀번호를 접속자별로 셉니다. personagent가 Docker에서 실행되거나 프록시가 다른 컴퓨터에 있으면 모든 접속자를 하나의 주소로 보므로 함께 거부됩니다.

### 계속 실행하기

```
personagent service install     # 설치하고 바로 시작합니다. --dry-run을 붙이면 단계만 출력합니다
personagent service status
personagent service restart
personagent service remove
```

Linux와 macOS에서 서비스는 현재 personagent 폴더로 `personagent up`을 실행합니다. 먼저 초기 설정을 마치거나 페이지 비밀번호를 설정하고 personagent를 종료하십시오. 서비스가 실행되는 동안 페이지를 열려면 `.env`에 `PAGE_PORT=8090`을 설정하십시오. 그러면 `personagent`가 그 페이지를 엽니다.

| 시스템 | 설치되는 것 |
|---|---|
| Linux | systemd 사용자 유닛 `~/.config/systemd/user/personagent.service`. 오류로 중지되면 다시 시작합니다. 로그인하지 않은 상태에서 실행하려면 lingering이 필요하며, `install`에 이를 켤 권한이 없으면 필요한 `sudo` 명령을 출력합니다. |
| macOS | LaunchAgent `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. 로그인해 있는 동안 실행됩니다. |
| Windows | 로그인하면 personagent가 시작됩니다. **설정 > 일반**에서 **백그라운드 실행**을 켜면 알림 영역에 아이콘만 표시되고, 그렇지 않으면 창이 열립니다. `restart`는 사용할 수 없습니다. |

Linux와 macOS의 서비스는 설치할 때 사용한 터미널의 `PATH`를 유지합니다. `uvx`로 실행한 personagent는 임시로 설치된 것이므로 서비스로 사용할 수 없습니다.

### Docker

저장소의 [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml)을 사용하는 경우:

```
docker compose up -d
docker compose logs personagent      # 생성된 페이지 비밀번호를 표시합니다
```

Compose를 사용하지 않는 경우:

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

`http://<server>:8090/`을 열고 로그에 표시된 비밀번호로 로그인하십시오. 이미지는 amd64와 arm64용으로 제공되고 사용자 1000으로 실행되며, personagent 폴더는 `/data`입니다. 바인드 마운트를 사용하는 경우 이 사용자에게 쓰기 권한이 있어야 합니다.

- **비밀번호.** 처음 시작할 때 비밀번호를 생성하여 한 번만 출력합니다. 직접 정하려면 환경 변수에 `PAGE_PASSWORD`를 설정하거나 `docker compose exec personagent personagent page password`를 실행하십시오. Compose를 사용하지 않으면 `docker exec -it personagent personagent page password`를 실행합니다.
- **시간대.** 컨테이너는 UTC로 실행됩니다. **설정 > 답장**에서 캐릭터의 시간대를 설정하십시오. 캐릭터의 시각과 메시지를 보내지 않는 시간은 이 설정을 따릅니다.
- **그 밖의 설정**은 `/data/.env`에 있습니다. 예를 들어 `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env`로 설정 하나를 변경하고 `docker compose restart`로 적용합니다.
- **네트워크.** Docker Desktop에서는 모든 기기가 페이지에 하나의 주소로 보이므로, 잘못된 비밀번호도 모든 기기를 합쳐서 셉니다. 신뢰할 수 없는 네트워크에서는 포트를 `127.0.0.1:8090:8090`으로 공개하고, 같은 컴퓨터의 SSH 터널이나 프록시를 사용하십시오.
- **AstrBot을 통해 연결하는 채팅 앱**도 사용할 수 있습니다. AstrBot은 볼륨에 다운로드되며 수백 MB를 차지합니다.
- **직접 만든 커넥터**는 컨테이너의 네트워크를 함께 사용합니다. Compose에서는 `network_mode: "service:personagent"`, 그 밖에는 `--network container:personagent`를 지정합니다. 커넥터는 `/data/.env`에 있는 `CONNECTOR_TOKEN`을 사용하여 `http://127.0.0.1:8080`으로 전송합니다.

## 업데이트

personagent는 많아야 하루에 한 번 pypi.org에서 새 버전이 있는지 확인하며, `UPDATE_CHECK_ENABLED=false`로 이 기능을 끌 수 있습니다. 새 버전이 있으면 페이지와 터미널에 설치 방법에 맞는 명령이 표시됩니다.

| 설치 방법 | 명령 |
|---|---|
| 한 줄 설치 명령 또는 `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| 복제한 저장소 | `git pull`을 실행한 후 `python -m pip install -e .` |
| Docker(Compose 사용) | `docker compose pull && docker compose up -d` |
| Docker(Compose 미사용) | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent`를 차례로 실행한 후 이전과 같은 `docker run` 명령을 실행합니다. 볼륨은 유지됩니다. |

먼저 **설정 > 데이터**에서 백업을 저장하십시오. Docker에서는 `docker compose cp personagent:/data/backups .`로 백업을 컨테이너 밖에 복사할 수 있습니다. 업데이트하기 전에 personagent를 중지하고 완료한 후 다시 시작하십시오. Linux와 macOS에서 서비스로 실행 중이면 업데이트한 후 `personagent service restart`를 실행합니다.

## 채팅 앱

페이지의 **채팅 앱 > 모든 앱**에 전체 채팅 앱과 앱별 연결 단계가 표시됩니다. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat는 personagent가 직접 연결합니다. 그 밖의 앱은 personagent가 다운로드하여 실행하는 타사 프로그램 AstrBot을 통해 연결됩니다. 대부분은 공개 주소나 다른 프로그램이 필요하지 않습니다. 예외는 [아래](#공개-주소나-다른-소프트웨어가-필요한-앱)에 있습니다.

### 답장 대상

페이지나 `personagent connect`로 연결한 채팅 앱에서는 승인이 필요합니다. 새로운 사람은 짧은 인증 코드를 받고, 새로운 그룹에는 아직 승인되지 않은 그룹이라는 안내가 전송되며, 요청은 처리될 때까지 대기합니다. 요청은 **채팅** 맨 위나 터미널에서 처리합니다.

```
personagent access                       # 대기 중인 요청과 인증 코드, 이미 처리한 채팅
personagent access approve CODE          # 거절하려면 decline CODE
personagent access admin CODE            # 내 계정으로 등록
personagent access undo ID               # 승인 또는 거절을 취소
personagent access policy telegram open  # 승인 없이 답장. approve로 되돌림
```

요청은 3일 후 만료됩니다. **설정 > 접근 권한**의 **허용 목록**에 있는 그룹과 사람은 승인이 필요하지 않습니다. 승인을 끈 앱에서는 목록에 있는 그룹과 사람에게만 답장합니다. 본인 계정은 **연락처**의 **나**에 있습니다. **채팅**에 있는 그룹의 **더보기** 메뉴에서 **이 그룹 음소거**를 선택하면 그 그룹에서만, 오른쪽 위의 **더보기** 메뉴에서 **일시 중지**를 선택하면 모든 곳에서 답장을 중단합니다.

### 봇이 사용하는 계정

| 연결 방식 | 로그인하는 계정 | 유의 사항 |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat와 AstrBot을 통해 연결하는 대부분의 앱 | 해당 앱의 봇. 봇용으로 제공되는 인터페이스를 사용합니다. | 해당 앱의 개발자 약관과 한도 |
| Matrix, Twitch, IRC | 봇용으로 직접 만든 일반 계정 | 서버와 채널의 규칙. 예를 들어 Libera.Chat에서 AI 봇을 사용하려면 채널 운영자의 허가가 필요합니다. |
| OneBot v11(NapCat, LLBot, Lagrange), mautrix 브리지를 통한 WhatsApp, Signal 등 | 비공식 클라이언트로 구동되는 개인 계정 | 운영사가 계정을 제한하거나 정지할 수 있습니다. 주 계정이 아닌 보조 계정을 사용하십시오. |

채팅에 있는 사람들에게 AI와 대화하고 있음을 알리십시오. [컴퓨터 외부로 전송되는 내용](guide.ko.md#개인정보와-동의)은 사용 설명서에 설명되어 있습니다.

### 공개 주소나 다른 소프트웨어가 필요한 앱

처음 세 가지는 콜백 포트로 메시지를 받습니다. 이 포트는 연결할 때 변경할 수 있으며, 인터넷에서 접속할 수 있어야 합니다. 보통 HTTPS 리버스 프록시를 사용합니다.

| 채팅 앱 | 필요한 것 | 기본 포트 또는 주소 |
|---|---|---|
| WeCom 앱 | Corp ID, Secret, 콜백 토큰, EncodingAESKey. 1:1 채팅만 지원합니다. | 6195 |
| WeChat 공식 계정 | AppID, AppSecret, Token, EncodingAESKey. 1:1 채팅만 지원합니다. | 6194 |
| QQ(웹훅) | AppID, AppSecret. 대부분의 경우 공개 주소가 필요 없는 QQ 항목의 QR 코드를 대신 사용하는 것이 좋습니다. | 6196 |
| OneBot v11 | QQ 보조 계정으로 실행하는 NapCat 등의 프로그램. [아래](#napcatonebot을-통한-qq)를 참고하십시오. | `ws://127.0.0.1:6199/ws` |
| Satori | Koishi 등의 Satori 서버 | `http://localhost:5140/satori/v1` |

Docker에서는 콜백 포트도 공개하십시오(예: `-p 6195:6195`).

### 이미 실행 중인 AstrBot 사용하기

이미 AstrBot을 실행하고 있다면 personagent가 그 AstrBot을 통해 답장할 수 있습니다. 같은 컴퓨터에서는 다음을 실행합니다.

```
personagent connect astrbot                 # 폴더, 그룹, 사람을 묻습니다
personagent connect astrbot <data folder>   # 아무것도 묻지 않습니다
```

이 명령은 플러그인을 설치하고 양쪽에 같은 `CONNECTOR_TOKEN`을 저장합니다. AstrBot을 다시 시작하고 personagent를 시작한 후, 전달할 채팅을 플러그인의 `groups`와 `dm_users`에 입력하십시오. 두 목록이 모두 비어 있으면 아무것도 전달되지 않습니다. personagent를 업데이트할 때마다 이 명령을 다시 실행하십시오.

AstrBot이 다른 컴퓨터나 컨테이너에 있으면 [최신 릴리스](https://github.com/wangkant/personagent/releases/latest)의 `astrbot_plugin_personagent.zip`을 AstrBot에 설치하십시오. `personagent_url`에는 personagent의 HTTPS 주소를, `connector_token`에는 `CONNECTOR_TOKEN`의 값을 입력합니다. 암호화되지 않은 HTTP는 한 컴퓨터 안에서만 사용할 수 있습니다. [엔드포인트 공개하기](#엔드포인트-공개하기)를 참고하십시오. 같은 컴퓨터의 컨테이너에서는 플러그인의 README에 설명된 대로 호스트 네트워크를 사용할 수도 있습니다.

모든 옵션은 [플러그인의 README](../integrations/astrbot/astrbot_plugin_personagent/README.ko.md)에 있습니다. Koishi와 그 밖의 Satori 서버에는 [Satori 커넥터](../integrations/satori/README.ko.md)도 사용할 수 있습니다. 암호화된 Matrix 방과 mautrix 브리지에는 [Matrix 커넥터](../integrations/matrix/README.ko.md)가 필요합니다.

### NapCat(OneBot)을 통한 QQ

QR 코드로 연결하는 QQ 공식 봇에는 이 절의 내용이 필요하지 않습니다. NapCat은 봇이 아니라 개인 QQ 보조 계정으로 로그인하며, 이에 따른 위험은 [위](#봇이-사용하는-계정)에 설명되어 있습니다.

NapCat은 2026년 11월에 종료되어 더 이상 다운로드할 수 없으므로, 아래 단계는 이미 보유한 NapCat에만 해당합니다. [LLBot](https://luckylillia.com/guide/install_astrbot)과 Lagrange도 같은 프로토콜인 OneBot v11을 사용하지만 personagent와 함께 시험하지는 않았습니다.

1. 보조 계정으로 NapCat에 로그인합니다. 이 계정을 그룹에 직접 추가합니다.
2. **채팅 앱**에서 **OneBot v11**을 연결하고 포트 6199를 그대로 둡니다.
3. NapCat의 웹 화면에서 URL이 `ws://127.0.0.1:6199/ws`인 WebSocket 클라이언트를 추가하고 켭니다.
4. `.env`의 `QQ_BOT_ID`에 이 계정의 번호를 입력하고 personagent를 다시 시작합니다.

직접 실행하는 AstrBot을 사용한다면 2단계 대신 `personagent connect astrbot <data folder> --qq`를 실행하십시오. 두 방법 모두 QQ 번호를 접두사 없이 저장하는 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`를 설정합니다. 이 설정을 유지하십시오. 기억은 이 ID를 기준으로 보관되므로 설정이 없으면 모든 채팅이 새로 시작됩니다.

NapCat의 HTTP 서버 주소인 `QQ_ONEBOT_URL`은 선택 사항입니다. 설정하면 personagent가 중지된 동안 놓친 최근 1시간의 멘션에도 답장합니다.

NapCat이 `/v1/onebot`으로 직접 전송하는 방식은 사용이 중단될 예정이며 1.x에서는 계속 지원됩니다. 이 방식에는 `QQ_BOT_ID`와 `QQ_ONEBOT_URL`이 필요하고, NapCat이 다른 컴퓨터에서 실행되면 `QQ_ONEBOT_SECRET`도 필요합니다. 같은 계정에 AstrBot과 함께 사용하지 마십시오. 모든 메시지가 두 번 도착합니다.

## 여러 채팅 앱 사용하기

모든 채팅 앱에서 하나의 캐릭터를 사용합니다. 기억은 채팅마다 따로 보관되며, 1:1 채팅에서 캐릭터에게 말한 내용은 본인 계정으로 등록된 계정 사이에서 함께 사용됩니다. 같은 채팅을 두 가지 연결로 동시에 연결하지 마십시오. 모든 메시지에 두 번 답장합니다.

채팅 앱이 허용하는 곳에서는 캐릭터가 먼저 메시지를 보낼 수 있습니다. 예를 들어 `PROACTIVE_PLATFORMS=qq_official`은 이를 QQ 공식 봇으로 제한합니다. QQ는 이러한 메시지를 소량만 허용하며 사용자가 받지 않도록 설정할 수 있습니다.

## 엔드포인트 공개하기

`personagent up`은 캐릭터의 엔드포인트를 이 컴퓨터에서만 제공합니다. 다른 컴퓨터의 커넥터를 사용할 때만 공개하면 됩니다.

1. `.env`에 `CONNECTOR_TOKEN`이 설정되어 있는지 확인합니다. 페이지와 `personagent up`은 토큰을 자동으로 만듭니다. `personagent run`을 사용하는 경우 긴 임의의 값을 입력합니다.
2. 같은 컴퓨터에 HTTPS 리버스 프록시를 두고 `127.0.0.1:8080`으로 전달합니다. `personagent up`은 그대로 실행해도 됩니다. 프록시가 다른 컴퓨터에 있는 경우에만 `SERVER_HOST=0.0.0.0`을 설정하고 `personagent run`으로 시작합니다. `up`은 `SERVER_HOST`를 사용하지 않습니다. 커넥터는 같은 컴퓨터로만 전송하거나, 토큰과 함께 HTTPS로만 전송합니다.
3. 본문은 서명되어 있으므로 변경하지 않고 전달하고, 두 컴퓨터의 시계 차이를 5분 이내로 유지합니다.

컴퓨터가 한 대뿐이더라도 프록시를 추가하기 전에 토큰을 설정하십시오. 프록시를 거치면 외부의 요청이 같은 컴퓨터의 요청처럼 보일 수 있습니다.

| 엔드포인트 | 용도 |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | 메시지를 받고, 캐릭터가 먼저 보내는 메시지를 전달합니다. [커넥터 프로토콜](connectors.ko.md)을 참고하십시오. |
| `GET /health` | 서비스가 실행 중인지 확인합니다. 누구나 비용 없이 사용할 수 있습니다. |
| `GET /health/details` | 모델과 그 밖의 서비스에도 작은 요청을 몇 번 보내 확인하며, 많아야 1분에 한 번 실행됩니다. 토큰을 `X-Personagent-Token`으로 보내십시오. 모델이 응답하지 않으면 상태 코드는 503입니다. |

<a id="조정용-설정"></a>

## 설정

모든 설정과 기본값입니다. 이름이 `_S`로 끝나는 설정의 단위는 초입니다. 필요한 값은 초기 설정에서 입력되며 나머지는 그대로 두어도 됩니다. 자주 사용하는 설정은 [`.env.example`](../.env.example)에 더 자세히 설명되어 있습니다(영어).

| 설정 | 기본값 | 의미 |
|---|---|---|
| **모델** | | |
| `LLM_API_KEY` | | 모델 서비스의 키 |
| `LLM_BASE_URL` | `https://api.deepseek.com` | 로컬 서비스를 포함한 OpenAI 호환 서비스의 주소. 초기 설정에서 선택한 서비스의 주소가 입력됩니다. |
| `LLM_MODEL` | `deepseek-flash` | 해당 서비스의 모델 이름 |
| `LLM_DM_MODEL` | `LLM_MODEL` | 1:1 채팅에 사용할 다른 모델 |
| `LLM_JUDGE_MODEL` | 예비 모델, 없으면 `LLM_MODEL` | 간단한 판단과 기억 정리에 사용하는 저렴한 모델(빠른 모델) |
| `LLM_FALLBACK_MODEL` | | 기본 모델이 혼잡하거나 오류가 있을 때 사용하는 예비 모델 |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | 기본 모델과 같음 | 예비 모델의 서비스 주소와 키 |
| `LLM_FALLBACK_THINKING` | `false` | 지원 여부를 먼저 확인하지 않고 DeepSeek의 `thinking` 필드를 예비 모델 서비스로 보냅니다. |
| `LLM_FALLBACK_DURATION_S` | `180` | 예비 모델을 사용하는 시간이자, 응답에 실패한 모델을 건너뛰는 시간 |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | 이 시간 안에 요청 횟수가 이 값에 이르면, 말을 걸지 않았을 때의 답장에 예비 모델을 사용합니다. |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | 상태 코드 429를 반환한 모델을 건너뛰는 시간 |
| `LLM_TIMEOUT_S` | `120` | 요청 하나의 제한 시간. 한 차례의 처리 전체는 이 값의 1.5배까지 걸릴 수 있습니다. |
| `LLM_MAX_RETRIES` | `2` | 일시적인 오류가 발생한 후 다시 시도하는 횟수 |
| **캐릭터** | | |
| `PERSONA_NAME` | | 캐릭터의 이름. 이 이름으로 부르면 답장합니다. |
| `PERSONA_FILE` | `persona.txt` | 페르소나 파일(personagent 폴더 기준) |
| `PERSONA_CARD_FILE` | `persona.card.json` | 답장 형식 파일(personagent 폴더 기준) |
| `PERSONA_AVATAR` | | 페이지에 표시할 프로필 이미지. `deepseek` 등 기본 캐릭터의 키, 또는 personagent 폴더의 이미지(`avatar.png`, `.jpg`, `.webp`)를 사용하는 `own` |
| `PERSONA_VERSION` | | 새 레이블을 지정하면 교정을 통해 학습한 내용이 사용되지 않으며, 이전 레이블로 되돌리면 다시 사용됩니다. |
| `PERSONA_TZ_OFFSET_HOURS` | 이 컴퓨터의 시간대, 중국어이면 `8` | UTC와의 시차. `-12`부터 `14`까지 |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR`, `ru` 중 하나 |
| **접근 권한** | | ID는 `platform:id` 형식으로 쓰고 쉼표로 구분합니다. |
| `ADMIN_IDS` | | 본인 계정 |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | 캐릭터가 본인을 부르는 이름과 본인과의 관계 |
| `ACCESS_APPROVAL_PLATFORMS` | | 새 채팅에 승인이 필요한 채팅 앱 |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | 답장할 그룹과 사람. 항목이 있는 채팅 앱에서는 그 항목에만 답장합니다. |
| `ACCESS_PAUSED_GROUPS` | | 음소거한 그룹 |
| `AGENT_ENABLED` | `true` | `false`이면 아무에게도 답장하지 않습니다. |
| **대화** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | 그룹에서 말을 걸 때만 답장합니다. |
| `CHAT_TRIGGER_COUNT` | `30` | 그룹에서 스스로 참여할지 판단하기까지의 메시지 수 |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | 답장한 후 대화를 계속 따라가는 시간 |
| `CHAT_CONTEXT_MESSAGES` | `120` | 채팅별로 유지하는 최근 메시지 수. 답장 하나는 최대 60개를 읽습니다. |
| `PROACTIVE_ENABLED` | `false`, 새 personagent 폴더에서는 `me` | 먼저 메시지를 보냅니다. `false`(안 함), `me`(1:1 채팅으로 본인에게만), `true`(승인된 채팅에도) |
| `PROACTIVE_PLATFORMS` | 전체 | 먼저 메시지를 보낼 수 있는 채팅 앱 |
| `PROACTIVE_INTERVAL_S` | `1500` | 먼저 보낼지 검토하는 간격 |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | 먼저 보내기 전에 대화가 없어야 하는 시간(그룹, 1:1 채팅) |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | 먼저 보내는 메시지 사이의 최소 간격(그룹, 1:1 채팅) |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | 검토할 때마다 보낼 확률(그룹, 1:1 채팅) |
| **기억** | | |
| `MEMORY_SHARE_ROOMS` | `false` | 한 그룹에서 알게 된 사람에 대한 기억을 다른 그룹에서도 사용합니다. |
| `MEMORY_CALLS_PER_DAY` | `40` | 기억 정리에 사용하는 하루 모델 요청 수. `0`이면 정리하지 않습니다. |
| `MEMORY_KEEP_RECENT` | `true` | 다시 시작해도 최근 메시지를 72시간 동안 유지합니다. |
| `MEMORY_LOG_DAYS` | `30` | 채팅 기록을 보관하는 일수. `0`이면 보관하지 않으며 기존 기록도 삭제합니다. |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | 채팅별로 보관하는 사실과 사건의 수 |
| `MEMORY_PROMPT_CHARS` | `2400` | 답장 하나에 포함하는 기억의 글자 수 |
| `MEMORY_TIDY_EVERY` | `8` | 정리를 시작하는 새 기억의 수. `0`이면 정리하지 않습니다. |
| `MEMORY_FILE` | `memory.json` | 사실을 저장하는 파일(`AGENT_RUNTIME_DIR` 기준) |
| **검색과 이미지** | | |
| `TAVILY_API_KEY` | | Tavily로 검색합니다. 비워 두면 DuckDuckGo 등의 검색 엔진을 사용합니다. |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | 이미지를 설명하는 모델. 비워 두면 이미지를 인식하지 않습니다. |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | 이미지의 최대 크기 |
| `EMBEDDING_MODEL` | | 단어뿐 아니라 의미로도 기억을 찾는 모델 |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | 기본 모델과 같음 | 임베딩 모델의 서비스 주소와 키 |
| **교정을 통한 학습** | | |
| `REACT_LEARN_ENABLED` | `true` | 답장에 대한 반응을 읽습니다. |
| `REACT_LEARN_ADMIN_ONLY` | `false` | 본인의 교정만 학습합니다. |
| `REACT_ELICIT_ENABLED` | `true` | 답장에 부정적인 반응을 받고 아직 다시 답하지 않았으면 무엇이 잘못되었는지 한 번 묻습니다. |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | 묻기 전에 기다리는 시간과 질문 사이의 간격 |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | 답장이 반응을 기다리는 시간과 동시에 기다리는 답장의 수 |
| `REACT_FIX_WINDOW_S` | `600` | 교정 후 다음 답장을 개선된 답장으로 보는 시간 |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | 반응을 읽는 모델 |
| `PROMOTE_AUTO_ENABLED` | `true` | `false`이면 새로 학습한 내용을 사용하지 않습니다. |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | 학습에 필요한 서로 일치하는 반응의 수, 그중 분명한 반응의 수, 반응한 사람의 수. 기본값은 최솟값이기도 합니다. |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | 같은 채팅의 반응만 합산합니다. |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | 반응을 반영하는 일수와 결정되지 않은 항목을 유지하는 일수. `0`은 제한 없음 |
| `PROMOTE_JUDGE_ENABLED` | `true` | 반응으로 결정되지 않는 항목을 캐릭터가 결정합니다. |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | 이 결정에 사용하는 모델 |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | 결정하는 간격과 한 번에 결정하는 항목 수 |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | 사용하는 학습된 답장과 교정의 최대 수. `0`은 제한 없음 |
| **페이지와 서비스** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | [다른 기기에서 페이지 열기](#다른-기기에서-페이지-열기)를 참고하십시오. |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | 캐릭터의 엔드포인트가 연결을 받는 주소와 포트. `SERVER_HOST`는 `personagent run`에만 적용됩니다. |
| `SERVER_MAX_BODY_BYTES` | `8000000` | 요청의 최대 크기 |
| `SERVER_LOG_FILE` | | 이 파일에도 로그를 기록합니다. 대화 내용이 포함될 수 있습니다. |
| `UPDATE_CHECK_ENABLED` | `true` | 하루에 한 번 업데이트를 확인합니다. |
| `PERSONAGENT_MIRROR` | `auto` | AstrBot을 다운로드할 때 중국 본토의 미러를 사용할지 정합니다. `auto`, `cn`, `off` |
| `AGENT_HOME` | `~/personagent` | personagent 폴더. 복제한 저장소에서는 저장소 폴더 |
| `AGENT_RUNTIME_DIR` | `runtime` | 기억과 로그의 폴더(personagent 폴더 안) |
| `DASHBOARD_ENABLED` | `true` | `false`이면 캐릭터가 실행되는 동안 페이지에서 기억을 변경할 수 없습니다. |
| **커넥터** | | |
| `CONNECTOR_TOKEN` | 자동 생성 | 커넥터와 공유하는 비밀 값 |
| `CONNECTOR_QQ_PLATFORMS` | | ID가 QQ 번호인 커넥터 플랫폼(예: `aiocqhttp`) |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | 캐릭터가 먼저 보내는 메시지를 커넥터로 전달합니다. |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | 이보다 오래된 메시지를 거부합니다. |
| `CONNECTOR_MAX_INFLIGHT` | `64` | 동시에 처리하는 메시지 수 |
| **NapCat을 통한 QQ** | | |
| `QQ_BOT_ID` | | 봇 계정의 QQ 번호 |
| `QQ_ONEBOT_URL` | | NapCat의 HTTP 서버 주소 |
| `QQ_ONEBOT_IMAGE_DIR` | | NapCat이 파일 경로를 전달하는 경우의 이미지 폴더 |
| `QQ_ONEBOT_SECRET` | | 사용이 중단될 예정인 `/v1/onebot`의 비밀 값 |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | `/v1/onebot`에서 동시에 처리하는 요청 수 |
| **유지 관리** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | 학습 파일의 크기가 이 값에 이르면 경고합니다. |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | [`tools/behavior_eval.py`](connectors.ko.md#tools의-스크립트)의 평가 모델 |

## personagent 폴더의 파일

| 파일 또는 폴더 | 내용 | 비공개 정보 |
|---|---|---|
| `.env` | 일반 텍스트로 저장된 설정과 키 | 키 |
| `persona.txt`, `persona.card.json` | 페르소나와 답장 형식 | |
| `data/` | 직접 만든 배경 설정, 단어 필터, 예시 대화 | |
| `platforms/` | 채팅 앱의 로그인 정보, personagent가 실행하는 AstrBot | 로그인 정보 |
| `runtime/` | 기억, 최근 메시지, 교정을 통해 학습한 내용, 승인. `log/`에는 채팅 기록, `desktop/`에는 로그가 있습니다. | 대화 |
| `stickers/` | 채팅에서 모은 이미지 | 이미지 |
| `backups/` | 암호화되지 않은 백업 | 키, 로그인 정보, 대화 |

다음 파일은 직접 작성할 수 있으며 다시 시작하면 적용됩니다.

- **`persona.card.json`** 파일에는 캐릭터를 부르는 별명과 답장에 관한 두 가지 규칙을 적습니다: `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json`, `data/examples.<lang>.jsonl`** 파일은 차례로 배경 설정, 단어 필터, 예시 대화입니다. `<lang>`은 중국어이면 `zh`, 그 밖의 모든 언어에서는 `en`입니다. 기본으로 제공되는 것은 필터뿐이며, 직접 만든 파일이 이를 대신합니다. 필터의 `pattern`은 Python 정규식입니다. `replace` 동작은 일치하는 부분을 바꾸고, `reject` 동작은 답장 전체를 버립니다. 위의 순서대로 예를 하나씩 들면 다음과 같습니다.

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **`persona.txt`의 `[style]` 블록**은 1:1 채팅에서 캐릭터가 행동하는 방식을 바꿉니다.

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  각 항목의 첫 번째 값이 기본값입니다. `length`는 답장 길이(`short`, `medium`, `long`)입니다. `vent`는 상대가 푸념할 때(`hold`, `ask`, `solve`), `recs`는 추천을 부탁받았을 때(`ask_back`, `offer`), `good_news`는 좋은 소식을 들었을 때(`cheer`, `deadpan`)의 반응입니다. `particles`는 감탄사와 추임새를 사용하는 정도(`capped`, `free`, `none`)이고, `fatigue`는 대화에 지쳤을 때의 반응(`stock`, `own`)입니다.

<a id="비용"></a>

## 비용과 백업

- **모델 요청.** 메시지 하나에는 보통 요청 1~2회가 사용되며, 간단한 판단, 학습, 기억에도 모델을 사용합니다. 오늘과 최근 7일의 요청 횟수는 **설정 > 모델**과 `personagent doctor`에 표시됩니다. 대화의 품질은 주로 모델에 따라 달라집니다.
- **점검.** `personagent doctor`와 `/health/details`는 작은 요청을 몇 번 보냅니다. 무료 모델에서는 이 요청도 하루 한도에 포함되며, OpenRouter의 한도는 50회입니다.
- **비용 절감.** `LLM_JUDGE_MODEL`에 저렴한 모델을 지정하거나, `CHAT_ONLY_WHEN_CALLED`를 켜거나, `MEMORY_CALLS_PER_DAY`를 낮추십시오.
- **백업.** personagent를 중지하고 personagent 폴더를 복사하거나 **설정 > 데이터**에서 백업을 저장하십시오. 페이지에서 만든 백업에는 키, 로그인 정보, 각 채팅의 최근 메시지가 포함되며 전체 채팅 기록(`runtime/log/`)과 로그는 포함되지 않습니다.

## 봇이 조용해졌을 때

먼저 `personagent doctor`를 실행하십시오. 대부분의 원인과 해결 방법이 표시됩니다. 그런 다음 아래 순서대로 확인하십시오.

| 증상 | 원인과 해결 방법 |
|---|---|
| 메시지가 도착하지 않음 | 채팅 앱이 연결되어 있지 않습니다. **채팅 앱**, `direct.log`, `astrbot.log`를 확인하십시오. WeChat은 그룹 메시지를 전달하지 않습니다. QQ 봇은 방장이 모든 메시지를 허용하지 않는 한 봇을 멘션한 그룹 메시지만 받습니다. |
| 새 채팅에 인증 코드나 아직 승인되지 않았다는 메시지가 전송됨 | **채팅** 맨 위 또는 `personagent access`에서 승인을 기다리고 있습니다. |
| `personagent run`이나 로그에 `OFF:`가 표시됨 | 키(`LLM_API_KEY`)가 없거나 답장이 꺼져 있습니다(`AGENT_ENABLED`). |
| 어떤 채팅에도 답장하지 않고 페이지에 **일시 중지됨**이 표시됨 | **시작**을 선택하십시오. |
| 모델이 키를 거부했거나 잔액이 소진되었다고 로그에 표시됨 | 모델 서비스에서 키나 잔액을 확인하십시오. `LLM_FALLBACK_MODEL`을 설정하면 일시적인 장애에 대비할 수 있습니다. |
| 1:1 채팅에서는 답장하지만 그룹에서는 답장하지 않음 | **채팅**에서 해당 그룹을 열면 이유가 표시됩니다. 대부분 말을 건 사람이 없거나, 그룹이 `ACCESS_GROUPS`에 없거나, 음소거되어 있습니다(`ACCESS_PAUSED_GROUPS`). |
| 밤에 대화에 거의 참여하지 않음 | 캐릭터의 시각으로 02:00부터 07:00까지는 대부분 말을 걸 때만 답장합니다. `PERSONA_TZ_OFFSET_HOURS`를 확인하십시오. |
| 다시 시작하는 동안 보낸 메시지에 답장하지 않음 | 10분이 지난 그룹 메시지는 읽기만 하고 답장하지 않습니다. |
| AstrBot의 자체 모델이 답장함 | 플러그인이 personagent에 연결하지 못했으며, 이유는 AstrBot의 로그에 있습니다. `403`: 토큰이 서로 다르거나 시계가 5분 넘게 차이 납니다. `refusing unsafe personagent_url`: 같은 컴퓨터의 주소나 HTTPS를 사용하십시오. `timed out`: 앞선 메시지의 처리를 먼저 기다릴 수 있으므로 `timeout_s`를 `LLM_TIMEOUT_S`의 세 배보다 크게 설정하십시오. |
| NapCat을 통한 멘션을 알아차리지 못함 | `QQ_BOT_ID`가 없거나 잘못되었습니다. |
| 학습한 내용이 사라짐 | 다른 페르소나를 선택했거나 `PERSONA_VERSION`이 바뀌었거나, NapCat에 필요한 `CONNECTOR_QQ_PLATFORMS`가 없습니다. |
| personagent가 시작되지 않음 | 이유가 출력됩니다. 사용 중인 포트, 손상된 기억 파일과 복원할 사본, 같은 폴더를 사용하는 다른 personagent, 1.0 이전 버전의 설정 이름 등입니다. 설정 이름은 `personagent doctor --fix`로 바꿀 수 있습니다. |

해당하는 항목이 없으면 `personagent doctor`의 출력과 함께 [이슈를 등록](https://github.com/wangkant/personagent/issues/new/choose)하십시오. 먼저 키와 계정 ID를 삭제하십시오.
