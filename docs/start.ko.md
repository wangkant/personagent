# personagent 시작하기

[English](start.md) · [简体中文](start.zh-CN.md) · [繁體中文](start.zh-TW.md) · [日本語](start.ja.md) · 한국어 · [Español](start.es.md) · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [전체 가이드](guide.ko.md)

## 열기

미리 설치할 것은 없습니다. 설치 프로그램이 자체 Python을 함께 가져옵니다. 터미널에 한 줄을 붙여 넣으십시오.

Windows에서는 Windows 키를 누르고 `PowerShell`을 입력한 후 Enter 키를 누르고 다음을 붙여 넣으십시오.

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS에서는 터미널(응용 프로그램 > 유틸리티)을, Linux에서는 아무 터미널이나 열고 다음을 붙여 넣으십시오.

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

처음 실행할 때는 몇 분 걸립니다. personagent를 설치하고 연 뒤, Windows에서는 바탕 화면과 시작 메뉴에 personagent 아이콘을, macOS에서는 바탕 화면에 `personagent.command`를, Linux에서는 애플리케이션 메뉴에 항목을 만듭니다. 설치에는 [uv](https://docs.astral.sh/uv/)를 사용합니다. 컴퓨터에 uv 0.8 이상이 없으면 `uv`를 사용자 폴더의 `.local/bin`에 둡니다. 또한 `personagent` 명령이 있는 폴더를 `PATH`에 추가합니다. PyPI나 GitHub 접속이 느리면 설치 프로그램이 자동으로 중국 본토의 미러를 사용합니다. `raw.githubusercontent.com` 자체에 접속할 수 없다면 같은 두 파일이 `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1`과 `.../install.sh`에서도 제공됩니다. 업데이트하려면 같은 줄을 다시 실행하고, 프로그램을 제거하려면 `uv tool uninstall personagent`를 실행하십시오. personagent 폴더는 그대로 남습니다.

설치 프로그램의 설정은 환경 변수로 지정합니다. `PERSONAGENT_MIRROR`(`cn`이면 처음부터 미러를 사용하고, `off`이면 사용하지 않습니다), `PERSONAGENT_VERSION=1.5.0`(최신 버전 대신 지정한 버전을 설치하며, 이전 버전으로 되돌릴 때도 씁니다. 그 뒤로는 이 변수 없이 같은 줄을 다시 실행할 때까지 그 버전에 머뭅니다), `PERSONAGENT_NO_START=1`(끝난 뒤 personagent를 열지 않습니다), `PERSONAGENT_NO_MODIFY_PATH=1`(`PATH`를 바꾸지 않습니다)이 있습니다. 변수는 스크립트를 실행하는 셸에 전달되어야 합니다. Windows에서는 변수를 먼저 설정하고, macOS와 Linux에서는 `curl` 앞이 아니라 `sh` 앞에 적으십시오.

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

Python 3.10 이상이 이미 설치되어 있다면 대신 PyPI에서 설치할 수도 있습니다.

```sh
python -m pip install personagent
personagent
```

macOS와 Linux에서는 명령이 `python3`입니다. pip가 `externally-managed-environment`라고 답하면 대신 위의 설치 줄, `uv tool install personagent` 또는 `pipx install personagent`를 사용하십시오.

[uv](https://docs.astral.sh/uv/)가 있으면 `uvx personagent`로 따로 설치하지 않고 실행할 수 있습니다. 이 페이지는 명령을 `personagent ...`로 적습니다. 설치하지 않았다면 앞에 `uvx`를 붙이십시오.

Windows에서는 페이지가 전용 창에서 열립니다. macOS와 Linux에서는 브라우저에서 열리고, 선택적 의존성 `app`을 설치하면 거기서도 창으로 열립니다. 이를 위한 명령은 personagent를 설치한 방식에 따라 다릅니다.

- 위의 설치 줄 또는 `uv tool install`로 설치한 경우: `uv tool install --python 3.12 "personagent[app]"`. 설치 줄은 이 선택적 의존성 없이 personagent를 설치하므로, 그 줄로 업데이트한 뒤에는 이 명령을 다시 실행하십시오.
- pipx로 설치한 경우: `pipx inject personagent pywebview`. Linux에서는 `pipx inject personagent "pywebview[qt]"`.
- uvx로 실행하는 경우: 매번 `uvx --from "personagent[app]" personagent`로 시작하십시오.
- pip로 설치한 경우: `python3 -m pip install "personagent[app]"`.

코딩 어시스턴트에게 설정을 맡길 수도 있습니다. [setup-for-agents.md](setup-for-agents.md)를 읽고 personagent를 설정해 달라고 요청하십시오.

Windows에서는 소스 ZIP([최신 릴리스](https://github.com/wangkant/personagent/releases/latest)의 **Source code (zip)**)을 내려받아 압축을 풀고 `start.bat`을 더블 클릭해도 됩니다. 폴더 안에 전용 Python 환경을 만들고(컴퓨터에 Python이 없으면 먼저 Python을 가져옵니다) 같은 페이지를 엽니다. 처음 실행할 때는 바탕 화면과 시작 메뉴에 personagent 아이콘도 만듭니다. 압축을 푼 폴더가 곧 personagent 폴더이며 설정, 캐릭터, 기억이 그 안에 저장되므로, 계속 둘 수 있는 위치에 압축을 푸십시오.

클론에서 실행하려면 전용 venv를 만드십시오. `python -m venv .venv`를 실행한 다음 `.venv/bin/python -m pip install -e .`와 `.venv/bin/python -m persona_agent`를 실행합니다. Windows의 인터프리터는 `.venv\Scripts\python.exe`이고, `start.bat`을 더블 클릭해도 됩니다.

## 로그인하고 채팅하기

처음 열면 페이지의 표시 언어, 캐릭터, 모델 세 가지를 차례로 묻습니다. **모든 설정**을 선택하면 대신 전체 설정이 열립니다. 캐릭터는 따뜻한 경청자가, 마지막 단계에서는 OpenRouter의 무료 모델이 미리 선택되어 있습니다. 이 단계에서 **OpenRouter로 로그인**을 클릭하면 브라우저에서 OpenRouter 페이지가 열립니다. 그곳에서 로그인하거나 계정을 만들고 접근을 승인하십시오. personagent가 OpenRouter에서 키를 받아 작은 요청 한 번으로 확인한 뒤 저장하고 채팅을 엽니다. 키는 이 컴퓨터에 보관됩니다. [openrouter.ai/keys](https://openrouter.ai/keys)에서 삭제하기 전까지 이 키로 OpenRouter 계정의 크레딧을 사용할 수 있습니다. 무료 모델에는 크레딧이 필요 없으며 한도는 하루 50회 요청입니다. 브라우저 창이 나타나지 않으면 페이지에 OpenRouter 페이지로 가는 링크가 표시됩니다. **취소**로 기다리기를 멈출 수 있으며, 10분 안에 승인하지 않은 시도는 만료됩니다. 터미널에서는 `personagent init --terminal`이 같은 로그인을 제공합니다. 아무 기기에서나 열 수 있는 주소를 출력하고, OpenRouter 페이지에 표시된 코드를 입력하도록 요청합니다.

대신 키를 붙여 넣을 수도 있습니다. 모델 서비스를 고르고 API 키를 붙여 넣은 뒤 **확인 후 채팅 시작**을 클릭하십시오. **API 키 발급**은 선택한 서비스의 키 페이지를 엽니다. 키를 확인할 때 보내는 작은 요청 한 번은 유료 서비스에서만 요금이 발생합니다. 키가 작동하면 **모델 이름 및 주소**의 모델 이름에 그 서비스가 제공하는 모델이 표시되며, OpenRouter의 무료 모델에는 표시가 붙습니다. 다른 이름을 직접 입력할 수도 있습니다. **모델 이름 및 주소**에는 모델 이름과 API 주소가 있습니다. 캐릭터의 이름, 성격, 대화에 쓰는 언어는 **캐릭터** 단계에 있으며, 나중에는 **캐릭터 및 설정**의 **캐릭터** 섹션에서 바꿀 수 있습니다. 페이지 오른쪽 위의 언어 메뉴는 페이지 자체의 표시 언어만 바꿉니다.

Ollama나 LM Studio가 이미 이 컴퓨터에서 실행 중이고 모델이 로드되어 있거나, 모델 서비스의 키가 환경 변수(예: `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`)에 이미 설정되어 있으면 페이지가 모델 서비스 위에 이를 알려 줍니다. **Ollama 사용** 또는 **이 키 사용**을 한 번 클릭하면 확인을 거쳐 채팅이 시작됩니다. 로컬 모델은 키가 필요 없으며, 어떤 데이터도 이 컴퓨터 밖으로 나가지 않습니다.

키는 사용자의 컴퓨터에만 저장됩니다. 확인하려면 **표시**를 클릭하십시오. 채팅 메시지는 선택한 모델 서비스로 전송되고, 해당 서비스의 일반 요금이 적용됩니다.

캐릭터는 페이지 안에서 답하며, 스티커와 이미지를 보내면 그것도 페이지에 표시됩니다. 캐릭터가 나중에 보내는 메시지(캐릭터가 먼저 시작하는 메시지 등)는 몇 초 안에 채팅에 표시됩니다. 설정이 저장되므로 다음 실행부터는 바로 채팅으로 들어갑니다.

설정이 끝나면 **캐릭터 및 설정**의 **캐릭터** 섹션에 **페르소나** 칸이 생기고, 캐릭터의 바탕이 되는 글이 들어 있습니다. 캐릭터가 어떤 사람이고 어떻게 말하는지 고쳐 쓴 뒤 **페르소나 저장**을 클릭하십시오. 변경은 바로 적용되고, 캐릭터가 배운 내용은 유지됩니다. 아이디어에서 시작하려면 칸 위에서 캐릭터를 한 문장으로 설명하고 **초안 작성**을 클릭하십시오. 다른 사람이 Tavern 캐릭터 카드(PNG, JSON 또는 CHARX)로 공유한 캐릭터를 가져오려면 칸 아래의 **캐릭터 카드 가져오기**를 사용하십시오. 각 부분이 무엇이 되는지는 [가이드](guide.ko.md#캐릭터-카드와-초안)에서 설명합니다.

**추가 기능** 섹션에서 웹 검색, 이미지 이해, 가끔 먼저 발언하는 기능을 켤 수 있습니다. 검색은 기본적으로 DuckDuckGo를 쓰고, Tavily 키가 있으면 더 안정적입니다. **고급 설정** 섹션에는 이전에는 `.env`에서만 변경할 수 있던 설정이 모여 있습니다. 플랫폼을 연결하기 전까지 **채팅** 화면에는 짧은 시작 안내 표시줄이 나타납니다.

플랫폼을 연결하지 않아도 사용할 수 있는 보기가 두 개 더 있습니다. **연습**에서는 스크립트 데모를 재생하고 연습용 그룹 채팅을 진행할 수 있으며, 캐릭터가 답장하거나 침묵하는 이유를 확인할 수 있습니다. **앱**에서는 캐릭터가 사용하는 모든 서비스를 점검하고 로그를 확인할 수 있으며, 업데이트, 백업, 바탕 화면 아이콘도 관리합니다.

**활동**은 캐릭터가 있는 채팅, 최근에 한 말, 기억하는 것, 배운 것을 보여 줍니다. 캐릭터는 무엇을 배울지 스스로 결정하고 기억을 스스로 최신 상태로 유지하므로, 그 안의 어떤 항목도 사용자를 기다리지 않습니다. 그래도 사용자는 캐릭터가 배운 것을 무엇이든 되돌릴 수 있고, 기억하는 것을 무엇이든 삭제하거나 복원할 수 있습니다.

## 다른 플랫폼에 연결하기

1. **플랫폼 연결**을 클릭하고 플랫폼을 고르십시오. 연결하면 캐릭터가 그 플랫폼의 그룹 채팅과 개인 메시지에 답합니다.
   - **스캔하여 연결**: QQ와 개인 WeChat. **QR 코드 받기**를 클릭하고 휴대폰에서 확인하십시오.
     - QQ: 모바일 QQ로 스캔하십시오. QQ가 봇을 만들거나 이미 있는 봇을 고르게 해 주고, personagent가 그 키를 가져옵니다. [QQ 봇 페이지](https://q.qq.com/qqbot/openclaw/login.html)에서 직접 봇을 만들었다면 **직접 입력으로 전환**을 클릭하고 AppID와 AppSecret을 입력하십시오.
     - WeChat: WeChat으로 스캔하십시오. WeChat이 이런 봇에는 그룹 메시지를 넘기지 않기 때문에 봇은 일대일 채팅만 합니다.
   - **값 몇 개 붙여넣기**: Telegram(@BotFather의 토큰), Discord(봇 토큰, Message Content Intent를 켜 두십시오), KOOK, Feishu, DingTalk, Slack, WeCom AI 봇, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat. 플랫폼 콘솔에서 어떤 값을 복사할지는 페이지가 알려 줍니다. 나머지는 기본값을 씁니다. Twitch는 링크를 통해 로그인을 승인하는 절차도 필요합니다.
   - **고급**: WeCom 앱, WeChat 공식 계정, QQ 웹훅에는 콜백 포트로 전달하는 공개 주소가 필요합니다. OneBot v11(NapCat)과 Satori에는 이 컴퓨터에서 실행되는 다른 소프트웨어가 필요합니다.
2. personagent는 QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat에 직접 연결합니다. 다른 플랫폼은 서드파티 브리지인 AstrBot을 거칩니다. 그중 하나를 처음 연결할 때 personagent가 AstrBot과 별도의 Python 3.12 런타임을 내려받으니, 끝날 때까지 페이지를 열어 두십시오. 그 뒤 AstrBot은 백그라운드에서 실행되고, 로그인할 대시보드는 없습니다.
3. personagent는 저장하기 전에 플랫폼에 자격 증명을 확인합니다. 플랫폼이 거부하면 페이지에 알려 주고 아무것도 저장하지 않습니다.
4. 연결된 플랫폼은 **플랫폼 연결** 맨 위에 표시되고, 거기서 다시 설정하거나 연결을 끊을 수 있습니다.
5. Open WebUI, SillyTavern, 스크립트 등 OpenAI 호환 주소를 입력할 수 있는 기타 소프트웨어에서는 **플랫폼 연결** 맨 아래의 **기타 소프트웨어**를 켜고, 그 주소, 키, 모델을 해당 앱에 복사하십시오. 자세한 내용은 [전체 가이드](guide.ko.md#기타-소프트웨어)에서 설명합니다.
6. 페이지를 쓰지 않을 때(예: 디스플레이가 없는 서버)는 터미널에서 `personagent connect <platform>`으로 QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat를 같은 단계와 확인을 거쳐 연결할 수 있습니다. `personagent connect`만 실행하면 이 플랫폼들을 나열합니다. 이 명령은 [전체 가이드](guide.ko.md#터미널에서-플랫폼-연결하기)에서 설명합니다.

QQ 봇을 찾으려면 모바일 QQ에서 연락처 → 봇으로 이동하십시오. 일대일로 채팅하거나 사용자가 소유한 그룹에 추가하면 됩니다. 이 방법은 QQ 공식 봇 플랫폼을 쓰므로 개인 QQ 계정도 추가 소프트웨어도 필요 없습니다. 봇이 어디에 갈 수 있는지는 QQ가 정합니다. 봇이 인증되기 전에는 관리자가 소유한 그룹에만 들어갈 수 있고, 따로 설정할 샌드박스는 없습니다. 그룹 소유자가 그 그룹에 있는 봇의 프로필에서 모든 메시지 받기를 켜지 않으면, 그룹에서는 봇을 @한 메시지만 보입니다. 인증을 비롯한 계정 쪽 내용은 [QQ 봇 가이드](https://bot.q.qq.com/wiki/bot_new_product-intro/)에 있습니다.

QR 코드가 만료되면 새로 요청하십시오. 다운로드가 실패하면 모델 설정을 반복하지 않고 다시 시도할 수 있습니다. 플랫폼을 연결해도 캐릭터에게 열리는 것은 그 플랫폼의 그룹과 개인 메시지뿐이고, 다른 어댑터의 허용 목록은 그대로입니다. LINE은 제공하지 않습니다. AstrBot은 대시보드를 통해서만 LINE 콜백을 받는데, personagent는 대시보드를 실행하지 않기 때문입니다.

## 다음에 쓸 때

personagent를 다시 여십시오. 설정은 그대로 있고, 연결된 플랫폼은 자동으로 다시 시작됩니다. 이미 실행 중이면 다시 열면 그 창이 다시 앞으로 나옵니다. 쓰는 동안에는 열어 두십시오. **종료**를 클릭하든 창을 닫든 시작한 프로세스는 함께 멈추고, 충돌로 남은 것은 다음 시작 때 정리됩니다. Windows에서는 `personagent shortcut`으로 바탕 화면과 시작 메뉴에 아이콘을 만들 수 있고, 그 아이콘으로 터미널 없이 열 수 있습니다. 또한 Windows에서는 앱 보기의 **백그라운드 실행**을 사용하면 창을 닫아도 personagent가 알림 영역의 아이콘으로 계속 실행되며, 캐릭터도 계속 답장합니다.

설정(`.env`), 캐릭터(`persona.txt`), 기억, 플랫폼 로그인 정보는 하나의 personagent 폴더에 저장됩니다. 설치 프로그램, pip, pipx, uv, uvx 중 무엇으로 설치했든 이 폴더는 사용자 폴더 안의 `personagent` 폴더, 즉 `~/personagent`(Windows에서는 `C:\Users\<사용자 이름>\personagent`)입니다. 소스 ZIP이나 클론에서 실행하는 사본은 그 폴더 자체를 사용하고, Docker 이미지는 `personagent-data` 볼륨을 사용합니다. `--home DIR` 또는 `AGENT_HOME`으로 다른 폴더를 지정할 수 있으며, `.env`와 `persona.txt`가 모두 이미 있는 폴더에서 personagent를 시작하면 `~/personagent` 대신 그 폴더를 사용합니다. 앱 보기의 **데이터**에서 이 폴더를 열 수 있습니다. 정확한 순서는 [전체 가이드](guide.ko.md#설치와-personagent-폴더)에 있습니다.

PyPI에 새 버전이 나오면 **채팅** 화면에 릴리스 노트 링크와, 이 사본을 설치한 방식에 맞는 업데이트 명령이 표시됩니다. 소스 ZIP에서 푼 사본에는 대신 릴리스 페이지에서 새 소스를 내려받는 링크가 나옵니다. 대부분의 설치 방식에서는 앱 보기의 **업데이트 후 다시 열기**로 업데이트를 설치할 수 있습니다. personagent는 pypi.org에 많아야 하루 한 번 물어보고, 요청에는 버전 번호만 담깁니다. 확인을 끄려면 `.env`에 `UPDATE_CHECK_ENABLED=false`를 설정하십시오.

소스 ZIP에서 푼 사본을 업데이트하려면 personagent를 종료하고, 새 ZIP 안에 있는 폴더의 내용을 기존 폴더에 덮어써서 복사한 다음 `start.bat`으로 다시 시작하십시오. `.env`, `persona.txt`, `runtime/`, `platforms/`, `backups/`는 ZIP에 들어 있지 않으므로 설정, 캐릭터, 기억, 플랫폼 로그인 정보는 그대로 남습니다. `data/`에서 수정한 파일은 함께 제공되는 파일로 바뀌므로 먼저 다른 곳에 복사해 두십시오.

## 터미널에서 사용하기

페이지에서 하는 일은 터미널에서도 모두 할 수 있습니다.

- `personagent init --terminal`은 페이지와 같은 설정 질문을 터미널에서 묻습니다.
- `personagent chat`은 캐릭터와 하는 연습용 그룹 채팅이고, `personagent chat --dm`은 일대일 채팅입니다. 여기서 학습한 내용은 실제로 운영하는 캐릭터와 따로 보관됩니다.
- `personagent demo`는 스크립트 데모를 재생하며 키가 필요 없습니다.
- `personagent doctor`는 설정과 의존하는 모든 서비스를 확인합니다. 문제가 생기면 먼저 이 명령을 실행하십시오.

`personagent start --terminal`은 페이지 대신 터미널에 메뉴를 보여 줍니다. `personagent up`, `run`, `connect`는 서버처럼 페이지 없이 실행할 때 씁니다. 어느 명령이든 기존 `.env`, 수정한 페르소나, 학습한 기억은 유지됩니다. 모든 명령과 다른 플랫폼은 [전체 가이드](guide.ko.md#터미널-명령)에서 다룹니다.

## 질문과 문제 보고

문제가 생기면 페이지에서 **앱**을 열고 **점검 시작**을 클릭하거나, 터미널에서 `personagent doctor`를 실행하십시오. 흔한 원인은 가이드의 [문제 해결](guide.ko.md#문제-해결)에 있습니다. 질문하거나 보고하려면 [새 issue](https://github.com/wangkant/personagent/issues/new/choose)를 열고 네 가지 양식 중 하나를 고르십시오. **Question**(질문), **Bug report**(작동하지 않는 문제), **Persona report**(캐릭터가 하지 말았어야 할 말을 한 경우), **Feature request**(기능 제안)가 있습니다.
