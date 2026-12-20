# personagent 사용자 가이드

[English](guide.md) · [简体中文](guide.zh-CN.md) · [繁體中文](guide.zh-TW.md) · [日本語](guide.ja.md) · 한국어 · [Español](guide.es.md) · [Français](guide.fr.md) · [Deutsch](guide.de.md) · [Português (Brasil)](guide.pt-BR.md) · [Русский](guide.ru.md)

이 가이드는 personagent를 설정하고, 채팅에 넣고, 가르치고, 관리하는 방법을 설명합니다. [README](readme/README.ko.md)는 짧은 소개이고, [시작하기](start.ko.md)는 로컬 페이지를 화면별로 안내합니다.

1. [설치와 personagent 폴더](#설치와-personagent-폴더): [설치 방법별 업데이트와 제거](#설치-방법별-업데이트와-제거)
2. [로컬 페이지](#로컬-페이지): [고급 설정](#고급-설정) · [앱 보기](#앱-보기)
3. [먼저 보기: 데모](#먼저-보기-데모)
4. [터미널 명령](#터미널-명령): [설정](#터미널에서-설정하기) · [플랫폼 연결](#터미널에서-플랫폼-연결하기) · [채팅](#터미널에서-채팅하기) · [서비스 실행](#서비스-실행하기)
5. [나만의 캐릭터로 만들기](#나만의-캐릭터로-만들기)
6. [채팅에 넣기](#채팅에-넣기): [새 대화 승인](#답장-대상-새-대화-승인) · [personagent가 직접 연결하는 플랫폼](#personagent가-직접-연결하는-플랫폼) · [기타 플랫폼](#기타-플랫폼관리형-astrbot-경유) · [직접 실행하는 브리지](#직접-실행하는-브리지) · [먼저 발언](#먼저-발언)
7. [도구](#도구)
8. [코딩 어시스턴트](#코딩-어시스턴트)
9. [기타 소프트웨어](#기타-소프트웨어)
10. [가르치기](#가르치기)
11. [기억](#기억)
12. [활동](#활동)
13. [측정하기](#측정하기)
14. [동작 방식](#동작-방식)
15. [개인정보와 동의](#개인정보와-동의)
16. [문제 해결](#문제-해결)
17. [0.x에서 업그레이드](#0x에서-업그레이드)
18. [현재 상태와 기타 문서](#현재-상태와-기타-문서)

## 설치와 personagent 폴더

```sh
python -m pip install personagent
personagent
```

`personagent`는 [로컬 페이지](#로컬-페이지)를 엽니다. 다음 방법으로도 설치하거나 실행할 수 있습니다.

| 방법 | 명령 |
|---|---|
| Python이 필요 없는 한 줄 설치 프로그램 | Windows의 PowerShell에서는 `irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 \| iex`, macOS와 Linux에서는 `curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh \| sh`. uv를 받아 온 뒤 `uv tool install`로 personagent를 설치합니다. [시작하기](start.ko.md#열기)에 설명이 있습니다 |
| 설치 없이 실행 | `uvx personagent`([uv](https://docs.astral.sh/uv/)의 기능으로, Python도 대신 받아 줍니다) |
| 영구적인 `personagent` 명령 | `uv tool install personagent` 또는 `pipx install personagent` |
| Windows, 소스 ZIP에서 | 압축을 풀고 `start.bat`을 더블클릭 |
| 클론에서 | `git clone https://github.com/wangkant/personagent.git`, `cd personagent`, `python -m venv .venv`, 그다음 `.venv/bin/python -m pip install -e .`와 `.venv/bin/python -m persona_agent`(Windows에서는 `.venv\Scripts\python.exe`) |

personagent는 Python 3.10–3.14에서 실행됩니다. `start.bat`은 `.venv`를 만들고 의존성을 설치한 뒤 같은 페이지를 엽니다. 처음 실행할 때는 바탕 화면과 시작 메뉴에 personagent 아이콘도 만듭니다. `pyproject.toml`의 의존성 목록이 바뀔 때마다 다시 설치합니다.

**personagent 폴더**에는 설정(`.env`), 캐릭터(`persona.txt`), 학습 내용(`runtime/`), 채팅 플랫폼(`platforms/`)이 들어 있습니다. `platforms/`에는 관리형 AstrBot과, personagent가 직접 연결하는 플랫폼의 자격 증명을 저장하는 `direct.json`이 있습니다. personagent는 다음 중 처음 해당하는 폴더를 사용합니다.

1. `--home DIR` 또는 `AGENT_HOME`으로 지정한 폴더. `--home`은 `personagent chat --home D:\bot`처럼 명령 앞뒤 어디에나 올 수 있습니다.
2. 클론이나 압축을 푼 소스 ZIP에서 실행할 때는 그 폴더.
3. `.env`와 `persona.txt`가 모두 있으면 현재 폴더.
4. 첫 설정 때 만들어지는 `~/personagent`. 사용자 폴더 안의 `personagent` 폴더로, Windows에서는 `C:\Users\<name>\personagent`, macOS에서는 `/Users/<name>/personagent`, Linux에서는 `/home/<name>/personagent`입니다.

어느 폴더를 쓰고 있는지는 로컬 페이지의 **앱**에서 확인할 수 있습니다. **데이터**에 경로가 표시되고, 거기서 폴더를 열 수 있습니다. 터미널에서는 `personagent run`이 시작할 때 이 폴더를 출력하고, `personagent chat`은 그 안에 있는 `runtime/trial/`의 경로를 출력합니다.

한 번의 설치로 캐릭터 여러 개를 실행하려면 각각에 별도의 홈을 주십시오.

이 가이드는 명령을 `personagent ...`로 적습니다. 설치하지 않았다면 앞에 `uvx`를 붙이십시오. 클론에서는 `.venv/bin/python -m persona_agent ...`가 같은 일을 합니다(Windows에서는 `.venv\Scripts\python.exe -m persona_agent ...`).

### 설치 방법별 업데이트와 제거

PyPI에 새 버전이 있으면 페이지, `personagent up`, `personagent doctor`가 사용 중인 설치에 맞는 업데이트 명령을 알려 줍니다. `personagent chat`은 확인하지 않습니다. 업데이트하기 전에 personagent를 종료하십시오. 업데이트하거나 제거해도 personagent 폴더는 그대로 남습니다. 다만 소스 ZIP과 클론에서는 프로그램 폴더가 곧 personagent 폴더입니다.

| 설치 방법 | 업데이트 | 프로그램 제거 | personagent 폴더(따로 지정하지 않은 경우) |
|---|---|---|---|
| 한 줄 설치 프로그램 또는 `uv tool install` | 설치 프로그램 줄을 다시 실행하거나 `uv tool upgrade personagent` | `uv tool uninstall personagent` | `~/personagent` |
| `pipx install` | `pipx upgrade personagent` | `pipx uninstall personagent` | `~/personagent` |
| `python -m pip install` | `python -m pip install -U personagent` | `python -m pip uninstall personagent` | `~/personagent` |
| `uvx`(아무것도 설치하지 않습니다) | `uvx personagent@latest` | 제거할 것이 없습니다 | `~/personagent` |
| 소스 ZIP | [릴리스 페이지](https://github.com/wangkant/personagent/releases)에서 새 소스를 받아, 폴더 안의 자기 파일은 남겨 두고 프로그램 파일을 직접 교체합니다 | 폴더를 삭제합니다. personagent 폴더도 함께 지워집니다 | 압축을 푼 폴더 |
| 클론 | `git pull`을 실행한 뒤 `.venv/bin/python -m pip install -e .`를 다시 실행 | 폴더를 삭제합니다. personagent 폴더도 함께 지워집니다 | 클론 |
| [Docker](deploy.ko.md#docker) | `docker compose pull && docker compose up -d` | `docker compose down` | `personagent-data` 볼륨(컨테이너 안에서는 `/data`) |

uvx에서는 `uvx personagent`만 입력하면 uv가 이전에 받아 둔 버전이 계속 시작됩니다. 최신 버전을 받으려면 `uvx personagent@latest chat`처럼 `@latest`를 붙이십시오. `uv tool install personagent`를 실행하면 영구적인 명령이 생기며, 같은 personagent 폴더를 사용합니다.

대부분의 설치에서는 앱 보기에서 업데이트를 직접 설치할 수 있습니다. [버전 및 업데이트](#버전-및-업데이트)를 참고하십시오. 그 밖에 제거할 것은 [personagent 제거하기](#personagent-제거하기)에 정리되어 있습니다.

## 로컬 페이지

`personagent`(또는 `personagent start`)는 이 컴퓨터에서만 접속할 수 있는 페이지를 제공합니다. Windows에서는 전용 창에서 열립니다. macOS와 Linux에서는 브라우저에서 열리고, 추가 기능 `app`으로 [pywebview](https://pywebview.flowrl.com/)를 설치하면 창으로도 열 수 있습니다(Linux에서는 Qt도 함께 설치됩니다). 추가 기능을 설치하는 명령은 personagent를 설치한 방법에 따라 다릅니다.

- 한 줄 설치 프로그램 또는 `uv tool install`: `uv tool install --python 3.12 "personagent[app]"`. 설치 프로그램 줄은 추가 기능 없이 personagent를 설치하므로, 그 줄을 다시 실행한 뒤에는 이 명령을 다시 실행하십시오.
- pipx: `pipx inject personagent pywebview`. Linux에서는 `pipx inject personagent "pywebview[qt]"`.
- pip: `python -m pip install "personagent[app]"`.
- uvx: `uvx --from "personagent[app]" personagent`로 시작하십시오.

페이지에는 보기가 여섯 개 있으며, 사이드바에 다음 순서로 표시됩니다.

- **채팅**은 페이지에서 캐릭터와 일대일로 나누는 채팅입니다. 채팅 플랫폼을 담당하는 것과 같은 에이전트가 답합니다. 이 채팅에서는 사용자가 관리자입니다. 캐릭터가 보낸 스티커와 이미지는 채팅에 표시되며, 더 이상 저장되어 있지 않은 이미지 자리에는 짧은 안내가 표시됩니다. 캐릭터가 답장 후에 보내는 메시지(답장 중에 보낸 기억 명령에 대한 답, 캐릭터가 먼저 시작하는 메시지 등)는 채팅 보기가 열려 있는 동안 몇 초 안에 표시됩니다. 두 가지 모두 채팅 기록에 남습니다. 모델이 답하지 않으면 페이지는 답장 대신 그 사실을 알리고 **다시 보내기**를 제공합니다. 메시지 입력란 아래의 **기억 명령**은 [기억 명령](#기억-명령)을 나열하며, 하나를 선택하면 메시지 입력란에 삽입됩니다. **이 페이지의 채팅 기억 삭제**는 캐릭터가 이 채팅과 이 페이지의 이전 채팅에서 기억하는 모든 것을 삭제하고 새 채팅을 시작합니다. 연결된 앱의 채팅에서 기억하는 내용은 유지되며, 이 삭제는 되돌릴 수 없습니다. 이 기능에는 [활동](#활동) 보기의 데이터가 필요합니다. **새 채팅**은 캐릭터가 기억하는 내용을 유지한 채 새 채팅을 시작합니다.
- **활동**은 캐릭터가 있는 채팅, 최근에 한 말, 기억하는 것, 배운 것을 보여 줍니다. [활동](#활동)을 참고하십시오.
- **플랫폼 연결**은 캐릭터를 QQ, WeChat, Telegram, Discord와 다른 플랫폼에 넣습니다. [채팅에 넣기](#채팅에-넣기)를 참고하십시오. 맨 아래의 **코딩 어시스턴트**는 캐릭터를 이 컴퓨터의 [코딩 어시스턴트](#코딩-어시스턴트)에 연결합니다.
- **캐릭터 및 설정**에서는 모델 서비스(OpenRouter, DeepSeek, SiliconFlow, Alibaba Bailian, Zhipu GLM, Moonshot, Volcengine Ark, OpenAI, Google Gemini, Ollama, 그 밖의 OpenAI 호환 서비스)를 고르고, API 키를 붙여 넣고, 이름과 준비된 성격을 고릅니다. **확인 후 채팅 시작**은 작은 요청 한 번으로 키를 시험하고 성공할 때만 저장합니다. OpenRouter를 선택한 경우 **OpenRouter로 로그인**으로 대신 키를 받을 수 있습니다. 브라우저에 OpenRouter의 승인 화면이 표시되고, OpenRouter가 브라우저를 이 컴퓨터에 있는 페이지 자체의 주소(`http://localhost:<port>/signin/openrouter`)로 돌려보내면, personagent가 일회용 코드를 키로 교환하고 같은 방법으로 시험한 뒤 양식의 나머지 내용과 함께 저장합니다. 키는 페이지 자체를 거치지 않습니다. 키가 작동하면 모델 이름 항목에 그 서비스가 제공하는 모델이 표시됩니다(저장된 키로 `<API 주소>/models`에서 읽으며 5분 동안 보관). 목록을 제공하지 않는 서비스에서는 항목이 그대로입니다. 설정 후에는 **페르소나** 칸에 `persona.txt`가 표시됩니다. **페르소나 저장**은 새 내용으로 에이전트를 다시 시작하고 배운 것은 유지합니다. **추가 기능**은 Tavily 웹 검색(무료 기본값은 DuckDuckGo), 이미지 이해, 선택한 플랫폼에서 가끔 먼저 발언하는 기능을 켭니다. 그 아래의 **도구**는 [MCP 서버의 도구](#도구)를 추가합니다. 그 아래에는 [고급 설정](#고급-설정)이 이어집니다.
- **연습**에서는 스크립트 데모를 재생하고 연습용 그룹 채팅을 진행할 수 있습니다. [먼저 보기: 데모](#먼저-보기-데모)를 참고하십시오.
- **앱**에서는 캐릭터가 사용하는 서비스를 점검하고, 로그, 백그라운드 실행, 업데이트, 데이터를 관리합니다. [앱 보기](#앱-보기)를 참고하십시오.

**연습**과 **앱**은 모델을 설정하기 전에도 열 수 있습니다. 플랫폼을 연결하기 전까지 채팅 보기에는 짧은 **시작하기** 막대가 표시됩니다.

`personagent`를 다시 실행하면 이미 열려 있는 페이지가 다시 앞으로 나옵니다. `--browser`는 창 대신 브라우저에서 페이지를 열고, `--no-browser`는 링크만 출력하고 아무것도 열지 않습니다. Windows에서는 `personagent shortcut`이 바탕 화면과 시작 메뉴에 아이콘을 만들어 주고, 그 아이콘으로 터미널 없이 창을 열 수 있습니다. `personagent shortcut --remove`로 아이콘을 없앨 수 있습니다. 앱 보기에서도 같은 작업을 할 수 있습니다.

PyPI에 새 personagent가 있으면 채팅 보기에 한 줄 설치 프로그램, pip, uvx, uv tool, pipx, Git 클론 중 설치 방식에 맞는 업데이트 명령을 담은 알림이 표시됩니다. 압축을 푼 소스 ZIP이라면 알림은 릴리스 페이지로 연결됩니다. 터미널에도 같은 명령이 출력됩니다. 명령 목록은 [설치 방법별 업데이트와 제거](#설치-방법별-업데이트와-제거)에 있습니다. 알림을 닫으면 그 버전에서는 숨겨지고, 버전 번호 아래의 **N 사용 가능**으로 다시 볼 수 있습니다. `personagent up`과 `personagent doctor`도 새 버전을 알려 줍니다. 페이지와 `up`은 하루에 많아야 한 번 백그라운드에서 pypi.org에 묻습니다. `doctor`는 마지막 응답이 하루를 넘었으면 바로 묻습니다. 확인을 끄려면 `UPDATE_CHECK_ENABLED=false`를 설정하십시오. 앱 보기에서 업데이트를 직접 설치할 수도 있습니다. [버전 및 업데이트](#버전-및-업데이트)를 참고하십시오.

페이지는 에이전트와 연결된 플랫폼을 백그라운드에서 시작하므로, 사용하는 동안 창을 열어 두십시오. **종료**를 클릭하든, Ctrl+C를 누르든, 창을 닫든 시작한 것은 모두 함께 멈춥니다. 플랫폼이 연결되어 있는 동안에는 창을 닫기 전에 먼저 묻습니다. Windows에서는 창을 닫아도 personagent가 계속 실행되도록 설정할 수도 있습니다. [백그라운드 실행](#백그라운드-실행)을 참고하십시오. 이전 실행이 충돌해 프로세스가 남았다면 다음 시작 때 먼저 멈춥니다.

### 고급 설정

모델을 설정하고 나면 **캐릭터 및 설정**의 맨 아래에 **고급 설정**이 표시됩니다. 이전에는 `.env`에서만 변경할 수 있던 설정을 여섯 개 섹션으로 나누어 제공합니다. 모든 설정은 선택 사항이며 기본값이 있고, 비워 둔 칸에는 기본값이 적용됩니다.

| 섹션 | 설정 |
|---|---|
| **답장, 관리자 및 응답 범위** | **메시지에 답장**(`AGENT_ENABLED`), **다음 그룹 채팅에서 답장 중지**(`ACCESS_PAUSED_GROUPS`), 캐릭터가 사용자를 부르는 호칭과 캐릭터와의 관계(`ADMIN_NAME`, `ADMIN_RELATIONSHIP`), **사용자 계정**(`ADMIN_IDS`), **다음 그룹 채팅에서만 답장**(`ACCESS_GROUPS`), **개인 메시지를 허용할 다른 사용자**(`ACCESS_DM_USERS`), **새 대화에 승인이 필요한 플랫폼**(`ACCESS_APPROVAL_PLATFORMS`). **최근 채팅에서 선택**은 활동에 표시된 사람과 그룹을 나열하므로, ID를 직접 입력하지 않고 추가할 수 있습니다. |
| **발언 및 답장 스타일** | **시간대**(`PERSONA_TZ_OFFSET_HOURS`), **그룹 채팅에서는 이름이 불릴 때만 답장**(`CHAT_ONLY_WHEN_CALLED`), **대화 참여 전 메시지 수**(`CHAT_TRIGGER_COUNT`), 일곱 가지 `PROACTIVE_*` 시간 설정을 한 번에 정하는 **먼저 대화를 시작하는 빈도**, 이모지와 세 가지 기호 세트, 최대 답장 길이를 정하고 `persona.card.json`에 기록되는 **답장 스타일**. |
| **모델** | 별도의 서비스 주소와 키를 사용하는 대체 모델(`LLM_FALLBACK_MODEL`, `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY`), 빠른 판단에 사용하는 모델(`LLM_JUDGE_MODEL`), 개인 메시지에 사용하는 모델(`LLM_DM_MODEL`). 대체 모델은 저장하기 전에 시험합니다. |
| **학습** | `REACT_LEARN_ENABLED`, `REACT_LEARN_ADMIN_ONLY`, `REACT_ELICIT_ENABLED`, `PROMOTE_AUTO_ENABLED`, `PROMOTE_MIN_SPEAKERS`(1 또는 2), `PROMOTE_JUDGE_ENABLED`(반응으로 결정할 수 없는 항목을 캐릭터가 결정), `PROMOTE_OBSERVE_MAX_DAYS`(관찰 중인 항목이 새 반응 없이 이 일수가 지나면 제외됨). **학습 다시 시작**은 새 `PERSONA_VERSION`을 기록하여 캐릭터가 지금까지 학습한 내용을 더 이상 사용하지 않게 합니다. 삭제되는 데이터는 없습니다. |
| **기억** | `MEMORY_CALLS_PER_DAY`, `MEMORY_TIDY_EVERY`, `CHAT_CONTEXT_MESSAGES`, `MEMORY_PROMPT_CHARS`, `MEMORY_EPISODES_MAX`, `MEMORY_KEEP_RECENT`, `MEMORY_LOG_DAYS`. [기억](#기억)을 참고하십시오. |
| **기타 설정** | `DASHBOARD_ENABLED`, `UPDATE_CHECK_ENABLED`, 일곱 가지 `PROACTIVE_*` 시간 설정, `CHAT_FOLLOWUP_WINDOW_S`, `REACT_*` 및 `PROMOTE_*` 한도, `REACT_MODEL`, 캐릭터가 스스로 내리는 결정의 모델, 간격, 일괄 처리 수(`PROMOTE_JUDGE_MODEL`, `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH`), `PERSONA_VERSION`. |

**고급 설정 저장**은 변경된 설정만 기록하고 `.env`의 나머지 내용은 그대로 둡니다. 그런 다음 캐릭터를 다시 시작합니다. 단, `UPDATE_CHECK_ENABLED`만 변경한 경우에는 다시 시작하지 않습니다. 답장 끄기(`AGENT_ENABLED`)는 먼저 확인을 요청합니다. **캐릭터 이름**에서 캐릭터 이름을 바꾸는 경우에도 확인을 요청하는데, 새 이름은 새 캐릭터를 시작하기 때문입니다. **사용자 계정**, **다음 그룹 채팅에서만 답장**, **다음 그룹 채팅에서 답장 중지**, **개인 메시지를 허용할 다른 사용자**에 어떤 계정도 가리키지 않는 항목이 있으면 **고급 설정 저장**은 이를 거부합니다. 접두사가 없는 항목은 QQ 번호여야 하고, 콜론 앞은 플랫폼 이름이어야 합니다(예: `telegram:-1001234567890`).

### 앱 보기

**앱**에는 확인이 필요한 사항이 있을 때 빨간 점이 표시됩니다. 서비스가 시작되지 않았거나, 설정에 이전 이름이나 오류가 있거나, 플랫폼 연결이 실패했거나, 마지막 점검이 실패한 경우입니다.

**상태 점검.** **점검 시작**은 캐릭터가 사용하는 모든 서비스를 시험합니다. 대상은 그룹 및 개인 답장에 사용하는 채팅 모델, 웹 검색 여부 판단, 반응 판단, 학습 판단, 자체 답변 검토, 이미지 이해, 자체 검토 모델, 기억 검색, 웹 검색, QQ 브리지(NapCat), 학습 기록입니다. 페이지에서는 개인 메시지 답장과 그룹 채팅 답장이 각각 한 행을 차지하고, 로어북, 예시 대화, 단어 필터 파일도 별도의 행(**로어북, 예시 대화 및 단어 필터**)으로 표시되며, 설정되지 않은 서비스는 **설정되지 않은 서비스 N개 표시** 아래에 접혀 있습니다. 모델 행은 각각 그 작업을 맡는 모델을 시험합니다. **웹 검색 여부 판단**은 판단 모델(`LLM_JUDGE_MODEL`, 없으면 대체 모델, 그것도 없으면 주 모델)을 시험하며, 그 모델이 검색 도구를 호출하지 않으면 실패로 표시됩니다. 그 경우 웹 검색이 실행될 수 없기 때문입니다. **반응 판단**은 `REACT_MODEL`, 없으면 판단 모델을 시험하며, `REACT_LEARN_ENABLED`가 꺼져 있으면 건너뜁니다. **학습 판단**은 반응만으로 결정되지 않는 항목을 캐릭터가 판단할 때 사용하는 모델(`PROMOTE_JUDGE_MODEL`, 없으면 반응 판단에 쓰는 모델)을 시험하며, `PROMOTE_JUDGE_ENABLED` 또는 `PROMOTE_AUTO_ENABLED`가 꺼져 있으면 건너뜁니다. **자체 답변 검토**는 `EVOLVE_MODEL`(없으면 `EVAL_MODEL`, 그다음 대체 모델, 그것도 없으면 주 모델)을 시험하며, `EVOLVE_AUTO_ENABLED`가 꺼져 있으면 건너뜁니다. 이 두 행이 시험할 모델을 앞의 행에서 이미 시험한 경우에는 그 모델에 다시 요청하지 않고 해당 행의 결과를 그대로 표시합니다. **자체 검토 모델**은 `EVAL_ENABLED`가 꺼져 있으면 건너뜁니다. 각 서비스는 한 행에 **정상**, **작동 안 함**, **설정 안 됨** 중 하나로 표시되며, 행 위의 판정에서 무엇을 고쳐야 하는지 알려 줍니다. 캐릭터가 실행 중이면 점검은 캐릭터를 통해 이루어집니다. 그렇지 않으면 별도의 테스트 실행이 `personagent doctor`와 같은 점검을 수행합니다. 점검은 짧은 요청을 몇 개 보내므로 모델 서비스의 할당량을 조금 사용합니다. 설정이 바뀌지 않았다면 1분이 지나지 않은 결과를 다시 사용합니다. 같은 영역에는 다음 항목도 표시됩니다.

- 캐릭터, AstrBot 또는 플랫폼 연결이 시작되지 않은 이유와 관련 로그 줄, **로그 보기**, **다시 시작**
- **이전 이름을 사용하는 설정**: 1.0에서 이름이 바뀐 설정입니다. **설정 이름 변경**은 `personagent doctor --fix`와 같은 작업을 합니다. 먼저 확인을 요청하고, 이전 파일을 `.env.bak`으로 보관하며, 캐릭터가 시작을 거부했던 경우에는 캐릭터를 다시 시작합니다.
- **플랫폼 연결 상태**: personagent가 직접 연결하는 각 플랫폼의 상태와, 연결이 실패한 경우 그 이유
- **확인이 필요한 설정**: `.env`에서 발견된 문제입니다. 모델 키 누락, personagent가 읽지 않는 설정, 빈 값, 바이트 순서 표시(BOM) 등이 해당합니다.
- **로그**: `runtime/desktop/`에 있는 각 로그(캐릭터, AstrBot, 플랫폼 연결, 내려받기 및 설치, 앱, 연습, 마지막 업데이트)의 마지막 몇 줄입니다. 식별 가능한 키와 토큰은 가려지지만 채팅 내용은 표시될 수 있습니다. **더 많은 줄 표시**는 최대 200줄까지 표시하고, **로그 폴더 열기**는 로그 폴더를 엽니다.

**모델 사용량.** personagent는 자신이 보내는 모든 모델 요청을 모델 서비스가 보고하는 사용량에 따라 모델별, 날짜별로 집계합니다. 집계 대상은 요청 수, 토큰 수, 그리고 OpenRouter처럼 서비스가 비용을 보고하는 경우 그 비용입니다. 앱 보기에는 오늘과 최근 7일의 수치가 표시되며, 오늘의 요청은 답장, 학습, 기억 정리, 시작 시 모델 확인 등 용도별로도 나뉘어 표시됩니다. `personagent doctor`는 합계를 출력하며, `doctor --json`은 이를 `model_use`로 추가합니다. 집계는 `runtime/model_usage.json`에 8일 동안 보관됩니다. personagent는 이 파일을 백그라운드에서 많아야 1분에 한 번, 그리고 종료할 때 한 번 더 기록하므로, 집계 때문에 답장이 늦어지지 않습니다. 요청은 모델 서비스에 대한 호출 한 번이며, 메시지 하나는 보통 여러 요청으로 이어집니다. 답장 자체 외에도 때때로 웹 검색 여부 판단, 그룹에서는 때때로 말할지 여부 판단이 있고, 이후 답장에 대한 반응 판단이 이어집니다. 캐릭터가 시작될 때마다(저장 후 다시 시작하는 경우 포함) 모델 확인이 한 번 추가됩니다. 파일은 많아야 1분에 한 번 기록되므로, 강제로 종료하면 마지막 1분 동안의 집계를 잃을 수 있습니다. `personagent chat`과 연습 그룹은 이 집계에 포함되지 않습니다. 둘은 `runtime/trial/`에 따로 집계하며, 이 집계는 앱 보기에도 `doctor`에도 표시되지 않습니다. `personagent doctor`가 보내는 테스트 요청도 집계되지 않습니다.

#### 백그라운드 실행

이 기능은 Windows의 앱 창에서 사용할 수 있습니다. **창을 닫은 후에도 계속 실행**을 선택하면 창을 닫을 때 personagent가 화면 오른쪽 아래 알림 영역의 아이콘으로 이동하며, 캐릭터는 계속 답장합니다. 아이콘 메뉴에서 personagent를 다시 열거나 종료할 수 있고, 아이콘을 더블클릭해도 다시 열립니다. **지금 백그라운드로 전환**은 창을 즉시 숨깁니다. 이 옵션을 선택해 둔 경우 `personagent start --background`는 창을 표시하지 않고 알림 영역 아이콘으로 personagent를 시작합니다.

#### 버전 및 업데이트

이 영역에는 실행 중인 버전과 마지막 확인 시각이 표시됩니다. **업데이트 확인**은 일일 확인을 꺼 둔 경우에도 즉시 pypi.org에 문의합니다. 새 버전이 있으면 **업데이트 후 다시 열기**가 먼저 확인을 요청한 뒤 personagent를 닫고, 이 설치 방식에 맞는 업데이트 명령을 실행하고, personagent를 다시 엽니다. 약 1분이 걸리며 그동안 캐릭터는 답장하지 않습니다. 클론은 `git pull --ff-only`를 실행한 뒤 `pip install -e`로 업데이트합니다. 업데이트가 실패하면 이전 버전이 다시 열리며, **로그 보기**에서 경위를 확인할 수 있습니다. 다음 네 가지 경우에는 앱이 스스로 업데이트할 수 없으므로 대신 명령이나 릴리스 페이지를 표시합니다.

- 소스 ZIP에서 압축을 푼 사본: 새 소스로 직접 교체해야 합니다.
- uvx로 실행하는 사본: 다음에 `uvx personagent@latest`로 시작할 때 새 버전을 가져옵니다.
- 설치에 사용한 도구(`git`, `uv` 또는 `pipx`)를 찾을 수 없는 경우
- 로컬 변경 사항이 있는 클론

#### 이 컴퓨터 및 데이터

- **바탕 화면 및 시작 메뉴 아이콘**(Windows): **아이콘 추가**와 **아이콘 제거**는 `personagent shortcut`과 같은 작업을 합니다. uvx로 실행하는 사본은 임시 폴더에서 실행되므로 아이콘을 만들 수 없습니다.
- **Windows 로그인 후 personagent 시작**은 시작프로그램 폴더에 바로 가기를 추가합니다. personagent가 백그라운드에서 실행되도록 설정되어 있으면 창을 열지 않고 알림 영역 아이콘으로 시작합니다.
- **데이터**에서는 personagent 폴더, 페르소나 파일, 로그, 기억과 학습 내용, 스티커 폴더, 그리고 직접 작성한 로어북, 예시, 출력 필터를 두는 `data/` 폴더를 열 수 있습니다.
- **지금 백업**은 zip 파일 하나를 바탕 화면, 문서 폴더 또는 personagent 폴더의 `backups` 폴더에 저장합니다. 이 파일에는 API 키를 포함한 설정, 페르소나, 기억과 학습 내용, 로어북 파일, 스티커, 플랫폼 로그인 정보가 들어 있습니다. 로그와 내려받은 구성 요소는 포함되지 않습니다. 이 파일은 외부에 공개하지 마십시오. 기억에는 최근 72시간의 최근 메시지(`runtime/recent.json`)와 반응을 기다리는 답장이 포함되며, 둘 다 채팅 본문을 담고 있습니다. 채팅 기록(`runtime/log/`)과 이 페이지 자체의 채팅은 포함되지 않습니다.
- **백업에서 복원**은 위의 세 위치에 있는 백업을 나열합니다. **복원**은 먼저 확인을 요청한 뒤 캐릭터를 일시 중지하고, 현재 데이터를 백업으로 저장하고, 백업의 데이터로 교체하며, 이 페이지의 채팅을 지웁니다. 백업에는 채팅 기록이 없으므로 디스크에 있는 기록은 그대로 유지됩니다.
- **삭제 및 초기화**는 먼저 `backups` 폴더에 백업을 저장하고 캐릭터를 일시 중지합니다. **기억 삭제**는 사람에 관한 캐릭터의 메모, 학습한 답장과 그 이력, 연습 데이터, 이 페이지의 채팅을 삭제하며, 설정, 페르소나, 연결된 플랫폼, 스티커는 유지합니다. **전체 초기화**는 personagent를 처음 실행하기 전의 상태로 되돌립니다. 설정과 API 키, 페르소나, 기억과 학습 내용을 삭제하고 모든 플랫폼의 연결을 해제합니다. 스티커, `data/` 폴더, 내려받은 AstrBot은 유지됩니다.

## 먼저 보기: 데모

`personagent demo`는 스크립트로 된 모델로 세 장면을 재생하므로 키가 필요 없습니다. 어떤 그룹 메시지를 왜 건너뛰는지, 교정에서 어떻게 배우는지, 낯선 사람이 지시를 심으려다 어떻게 실패하는지를 보여 줍니다. 한 장면만 재생하려면 이름을 지정하십시오(`quiet`, `teach`, `troll`). 다른 언어로 보려면 `--lang`과 언어 코드를 붙이십시오(예: `--lang ja`).

아래는 `personagent demo teach --lang ko` 실행을 줄인 것입니다. 모델의 대사는 스크립트지만 학습 기록과 승격 규칙은 실제 코드입니다.

```text
  알렉스: 노바, 배포 또 실패했어
  노바: 로그 확인했어? 먼저 롤백하고 설정을 비교해 봐
  알렉스: 노바, 그냥 하소연한 거야
      판정: 부정, 채택: "알렉스는 하소연한 것이지 해결책을 요청한 것이 아닙니다"
      학습 기록: 부정만(답장이 어긋났다고 하지만 어떻게 말할지는 말하지 않음)
      노바 캐릭터가 알렉스에게 하는 다음 답장은 두 번째 시도로 간주됩니다
  노바: 그러게. 하루 끝이 참 힘들었겠다
  알렉스: ㅎㅎ 맞아, 고마워 노바
      판정: 긍정, 채택: "알렉스가 두 번째 시도에 동의하고 노바에게 고마워했습니다"
      학습 기록: 약함(웃음이나 고마움만으로는 아무것도 바뀌지 않음)
      학습 기록: 알렉스 쪽에서 두 번째 시도를 받아들임: 강함(답장의 상대: 알렉스)

  수정: "로그 확인했어? 먼저 롤백하고 설정을 비교해 봐" -> "그러게. 하루 끝이 참 힘들었겠다"
    [x] 일치한 반응 2/2개
    [x] 강함 1/1개
    [x] 같은 채팅
    [x] 서로 다른 사람 1/1명(PROMOTE_MIN_SPEAKERS)
    [x] 반대 없음, 경쟁 수정안 없음
    사용 중: 일치한 반응 2개, 강함 1개, 같은 채팅
```

이 장면은 교육 전후에 같은 메시지를 보냅니다. 누군가의 노트북이 데모 도중 고장 났다는 메시지입니다. 교정 전에는 노바가 해결책을 내놓습니다. 교정 후에는 공감해 줍니다. 데모는 키가 설정되어 있어도 스크립트 그대로이므로 매번 같고 비용이 들지 않습니다. `personagent demo --online`은 대신 사용자의 모델로 재생하며, 토큰을 쓰고 실행마다 달라집니다.

로컬 페이지의 **연습** 보기에서도 같은 세 장면을 재생할 수 있습니다. **데모**에서 장면을 고른 뒤 **재생**을 선택하십시오. 각 단계에서는 사람들이 한 말, 캐릭터가 한 말, 캐릭터가 침묵하거나 대화에 참여한 이유, 반응을 어떻게 판정했는지, 학습 체크리스트가 표시됩니다.

같은 보기의 **연습용 그룹 채팅**은 [`personagent chat`](#터미널에서-채팅하기)의 페이지 버전이며 모델이 필요합니다. **작성자**에서 다음 메시지를 보낼 사람을 고릅니다. 관리자인 사용자 본인 또는 가상의 구성원 세 명 중 한 명입니다. 각 줄의 **이유 보기**는 캐릭터가 답장하거나 침묵한 이유, 학습한 내용, 활용한 이전 학습 내용을 보여 줍니다. **답장**은 캐릭터의 한 줄을 인용하여 다음 메시지가 그 줄에 대한 반응으로 계산되게 합니다. **학습 내용 보기**는 이 그룹에서 학습한 내용을 나열합니다. 연습용 그룹 채팅은 `personagent chat`과 같은 `runtime/trial/` 폴더에 상태를 보관하며 실제 채팅에는 영향을 주지 않습니다. **연습용 그룹 채팅 초기화**는 이 상태를 삭제합니다.

## 터미널 명령

페이지에서 하는 모든 일을 터미널에서도 할 수 있어서 서버와 스크립트에 잘 맞습니다.

| 명령 | 하는 일 |
|---|---|
| `personagent start` | 로컬 페이지 열기(`--terminal`이면 터미널 메뉴) |
| `personagent init` | 홈 설정. `--terminal`은 터미널에서 질문하고, `--no-input`은 플래그를 받습니다 |
| `personagent chat` | 터미널에서 모의 그룹 채팅 |
| `personagent demo` | 위의 스크립트 데모 |
| `personagent run` | 서비스만 실행. 직접 운영하는 커넥터용 |
| `personagent up` | 서비스, personagent가 직접 연결하는 플랫폼, 관리형 AstrBot을 함께 실행(`--page`는 페이지도 제공) |
| `personagent page password` | 다른 기기가 페이지에 로그인할 때 쓰는 비밀번호 설정(`--random`은 새 비밀번호를 한 번만 출력) |
| `personagent service install` | 재부팅 후에도 `personagent up`을 계속 실행(`restart`, `remove`, `status`. `--dry-run`은 할 작업을 출력) |
| `personagent connect <platform>` | [personagent가 직접 연결하는 플랫폼](#터미널에서-플랫폼-연결하기) 하나를 연결(`--remove`는 연결 해제). 플랫폼을 지정하지 않으면 그 목록 표시 |
| `personagent connect astrbot` | AstrBot 연결(`--install`은 관리형을 내려받고, `--start`는 시작합니다) |
| `personagent connect claude-code`, `personagent connect codex`, `personagent connect dsh` | 캐릭터를 [코딩 어시스턴트](#코딩-어시스턴트)에 넣기(앞의 둘은 `--react`로 턴이 끝날 때 한마디, `--remove`로 되돌리기) |
| `personagent tools` | [MCP 서버의 도구](#도구): `list`, `add`, `remove`, `check`, `call`, `set` |
| `personagent mcp` | 코딩 어시스턴트가 시작하는 MCP 서버. 직접 실행하지 않습니다 |
| `personagent doctor` | 설정과 의존하는 모든 서비스 확인 |
| `personagent learned` | 배운 것과 아직 관찰 중인 것을 표시하고, 원하면 개입 |
| `personagent memory` | 기억하는 것을 나열하고, 항목 하나를 삭제하거나 복원 |
| `personagent access` | [승인 대기 중인 새 대화](#답장-대상-새-대화-승인)를 나열하고 코드로 승인하거나 거절(`approve`, `admin`, `decline`, `undo`, `policy <platform> approve\|open`) |
| `personagent eval` | 발언, 페르소나, 학습, 기억 측정 |
| `personagent character` | [캐릭터 카드 가져오기](#캐릭터-카드와-초안)(`import FILE`), 캐릭터를 카드로 저장(`export FILE.png` 또는 `.json`), 설명으로 작성한 페르소나 초안 출력(`draft "..."`) |

모든 명령은 `--help`를 받습니다.

### 터미널에서 설정하기

`personagent init --terminal`은 페이지와 같은 질문을 처음 고른 언어로 묻고, 각 용어를 한 줄로 설명합니다.

- **AI 서비스.** 프리셋은 페이지와 같습니다. 기본값은 OpenRouter의 `openrouter/free`로, 각 요청을 무료 모델 중 하나에 넘깁니다. 키는 무료입니다. **OpenRouter로 로그인**(또는 터미널의 코드 로그인)으로 받은 키는 `personagent`라는 라벨이 붙은 일반 OpenRouter 키입니다. 붙여 넣은 키처럼 `.env`에 저장되며, [openrouter.ai/keys](https://openrouter.ai/keys)에서 삭제하기 전까지 그 계정의 크레딧을 사용할 수 있습니다. 다만 무료 모델에는 크레딧이 필요 없습니다. 한도는 분당 20회, 하루 50회이고, 크레딧을 10개 이상 구매하면 하루 1000회입니다. 답장뿐 아니라 모든 모델 호출이 계산되고, 하루는 UTC 자정에 초기화됩니다. 한도를 다 쓰면 캐릭터가 지금은 답할 수 없다고 말하고, `runtime/desktop/agent.log`에 OpenRouter의 이유가 남습니다. 이 경우를 포함해 모델 호출이 실패했을 때의 대처는 [문제 해결](#문제-해결)에 있습니다. 요청마다 모델이 바뀌므로 하나를 골랐을 때보다 캐릭터의 말투가 더 흔들리고, 일부 무료 제공업체는 받은 내용을 보관합니다. 캐릭터의 말투를 더 안정적으로 유지하려면 같은 키로 유료 모델을 쓰십시오. 사용자의 지역에서 OpenRouter에 접속하기 어렵다면 Zhipu의 `glm-4.7-flash`도 무료입니다. Ollama는 이미 받아 둔 모델 이름을 적으십시오. Ollama에는 키가 필요 없습니다.
- **키.** 입력은 기본적으로 가려집니다. 보이게 선택할 수 있으며, 그러면 재설정할 때 저장된 키도 표시됩니다. 마법사는 작은 요청 한 번으로 키를 시험합니다. 실패하면 호출한 주소, HTTP 상태, 가능한 해결책을 보여 줍니다.
- **캐릭터.** 이름과, 준비된 캐릭터 일곱(재치 있는 친구, 따뜻한 경청자, 게이머, 애서가, 그리고 커뮤니티에서 이미 그리고 있는 셋인 고래 소녀 DeepSeek쨩, 드래곤 소녀 GPT쨩, 아가씨 Claude쨩) 중 하나 또는 직접 쓰는 기본 캐릭터. 마지막 셋 중 하나를 고르고 이름을 정하지 않으면 캐릭터가 의인화된 이름(GPT쨩, DeepSeek쨩, Claude쨩)을 씁니다. 로컬 페이지에는 움직이는 초상화가 나옵니다. 페르소나를 직접 쓴 뒤에는 **캐릭터 및 설정**에서 초상화를 눌러도 그림만 바뀝니다. 같은 곳의 **내 그림 사용**으로 2 MB 이하의 PNG, JPEG, WebP 파일을 고를 수 있으며, 홈의 `avatar.png`(또는 `.jpg`, `.webp`)에 저장되고 로컬 페이지에만 표시됩니다.
- **채팅 플랫폼.** 선택 사항이며 처음에는 이 단계를 건너뛸 수 있습니다. 설정 과정에서 personagent가 직접 연결하는 플랫폼 열 개를 안내하며, 이 플랫폼들은 설정을 마친 뒤 [`personagent connect <platform>`](#터미널에서-플랫폼-연결하기)으로 연결합니다. 그 밖의 플랫폼을 위해서는 이 단계에서 AstrBot을 연결할 수 있으며, AstrBot이 없으면 먼저 내려받아 설치합니다. [직접 실행하는 브리지](#직접-실행하는-브리지)를 참고하십시오.

스크립트 등에서 질문 없이 설정하려면 `personagent init --no-input`을 `--provider`, `--model`, `--key-env VAR`, `--name`, `--lang`, `--persona`와 함께 실행하십시오. 새 홈에서는 `--key-env`나 셸의 `LLM_API_KEY`에서 온 키가 어디 것인지 알리기 위해 `--provider`나 `--base-url`이 필요합니다. `--provider other`에는 `--base-url`도 필요합니다. `personagent init --help`가 모든 플래그를 나열합니다. `personagent init`을 터미널 없이 이 플래그들도 없이 실행하면 질문을 건너뛰고 그렇다고 알린 뒤 코드 2로 종료합니다.

### 터미널에서 플랫폼 연결하기

`personagent connect <platform>`은 페이지 없이 [personagent가 직접 연결하는 플랫폼](#personagent가-직접-연결하는-플랫폼) 하나를 연결합니다. 플랫폼은 `qq`, `wechat`, `telegram`, `discord`, `matrix`, `twitch`, `irc`, `zulip`, `vk`, `stoat` 중 하나입니다. 이 명령은 **플랫폼 연결**과 같은 단계를 보여 주고, 각 값을 묻고, 그 값을 플랫폼에 확인한 뒤 페이지와 같은 형식으로 저장합니다. 그러면 페이지에도 해당 플랫폼이 연결된 것으로 표시됩니다. 플랫폼이 값을 거부하면 명령은 그 이유를 알리고 아무것도 저장하지 않습니다. 플랫폼을 지정하지 않고 `personagent connect`를 실행하면 열 개 플랫폼과 각 플랫폼의 연결 여부를 나열합니다.

- QQ와 WeChat은 터미널에 QR 코드를 표시하며, 이 코드를 휴대전화로 스캔합니다. QQ는 대신 직접 만든 봇의 AppID와 AppSecret을 입력할 수도 있습니다. 터미널에서 코드를 스캔할 수 없으면 personagent 창에서 해당 플랫폼을 연결하십시오. 창을 여는 방법은 명령이 출력합니다.
- Twitch는 링크와 코드를 출력합니다. 캐릭터의 Twitch 계정으로 로그인한 브라우저에서 링크를 열고, 페이지에 같은 코드가 표시되는지 확인한 뒤 로그인을 승인하십시오. 명령은 승인될 때까지 기다립니다.
- 각 값은 `--telegram-token`이나 `--irc-server` 같은 옵션으로도 지정할 수 있으며, `personagent connect --help`가 모든 옵션을 나열합니다. 옵션으로 지정한 값은 셸 기록에 남을 수 있습니다. `--no-input`을 지정하면 명령은 아무것도 묻지 않으며, 필수 값이 없으면 해당 옵션을 알리고 코드 2로 종료합니다.
- `--remove`는 플랫폼 연결을 해제하고 저장된 값을 삭제합니다.
- 처음 연결한 플랫폼은 [새 대화 승인](#답장-대상-새-대화-승인)을 요구합니다. 명령이 이를 알려 주고, 승인을 끄는 `personagent access policy <platform> open`을 출력합니다.

연결은 personagent가 실행되는 동안 유지됩니다. `personagent up`은 personagent를 연결된 플랫폼과 함께 시작합니다. personagent가 이미 실행 중이면 다시 시작하십시오. `personagent start --terminal` 메뉴에서는 옵션 3이 이 플랫폼들을 연결하고, 옵션 5가 연결된 플랫폼과 함께 personagent를 시작합니다.

### 터미널에서 채팅하기

`personagent chat`은 캐릭터가 참여하는 모의 그룹 채팅을 시작합니다. 일반 줄은 평범한 그룹 대화이고, 체험은 캐릭터가 끼어들지와 그 이유를 알려 줍니다. 이름이 들어간 줄은 캐릭터를 부릅니다.

```text
Alex> 오늘 밤 누구 있어?
  (Nova 캐릭터는 조용히 있습니다: 지목되지 않음, 메시지 1/4개)

Alex> Nova, 배포 또 실패했어
  Nova > 로그 확인했어? 먼저 롤백하고 설정을 비교해 봐
```

| 입력 | 용도 |
|---|---|
| `/reply <text>` | 마지막 답장을 인용. 배울 수 있는 반응으로 계산됩니다 |
| `/as Sam <text>` | 다른 사람으로 말하기: `/as Sam Nova, you free tonight?` |
| `/admin <text>` | 한 번 관리자로 말하기: `/admin Nova, how was your day?` |
| `/why` | 마지막 답장을 한 이유와 그에 대해 학습 기록에 있는 내용 보기 |
| `/learned` | 이 채팅에서 배운 것 보기 |
| `/reset` | 채팅과 체험에서 배운 것 지우기 |
| `/help` | 명령 목록 다시 보기 |
| `/quit` | 나가기 |

`/as`와 `/admin` 줄도 그룹 규칙을 따르므로, 답을 받으려면 이름을 넣으십시오. 네 글자보다 짧고 캐릭터 이름이 없는 줄은 끼어들기 판단에 계산되지 않습니다. [기억 명령](#기억-명령)도 여기서 동작합니다.

| 플래그 | 하는 일 |
|---|---|
| `--name Alex` | 사용자 이름 설정 |
| `--admin` | 모든 줄을 관리자의 말로 만들기 |
| `--dm` | 일대일 채팅으로 만들기 |
| `--lang <code>` | `AGENT_LANG` 덮어쓰기(예: `--lang ja`) |
| `--trigger N` | 끼어들기를 고려하기 전 메시지 수(기본값 4) |

체험은 실제 말할지 말지 판단, 출력 점검, 기억 명령, 학습을 실행합니다. 실제 봇이 30개를 기다리는 곳에서 4개 뒤에 끼어들기를 고려합니다. 배운 것은 personagent 폴더의 `runtime/trial/`에 머물며 실제 봇과 분리됩니다. `personagent learned`에는 보이지 않고 `/reset`으로 지워집니다. 체험은 허용 목록과 실제 전달을 건너뜁니다. 자기 평가, 비전, 후속 질문, 캐릭터가 스스로 시작하는 메시지도 끕니다. 모델 호출이 실패하면 무엇을 확인할지 한 줄로 출력합니다.

```text
Alex> Nova, 있어?
  [오류: 모델 서비스가 키 또는 계정을 거부했습니다 (HTTP 401). LLM_API_KEY를 확인한 뒤 `personagent doctor` 명령을 실행하십시오]
```

### 서비스 실행하기

`personagent run`은 커넥터가 연결하는 서비스만 `http://127.0.0.1:8080`에서 시작합니다. 시작할 때 버전, 주소, personagent 폴더, 에이전트가 켜져 있는지를 출력합니다. `--host`와 `--port`는 `SERVER_HOST`와 `SERVER_PORT`를 덮어씁니다. 커넥터를 직접 운영할 때 이 명령을 쓰십시오.

`personagent up`은 서비스를 페이지, `personagent connect <platform>` 또는 `connect astrbot --install`로 연결한 모든 플랫폼과 함께 시작합니다. 브라우저는 열지 않습니다. Ctrl+C로 모두 멈추고, 각 프로세스는 personagent 폴더의 `runtime/desktop/`에 로그를 씁니다.

서버나 NAS에서는 `personagent up`이 페이지도 제공할 수 있어, 페이지 비밀번호로 로그인하면 휴대폰이나 다른 컴퓨터에서 설정하고 관리할 수 있습니다. `personagent service install`은 재부팅 후에도 계속 실행되게 하며, 공식 Docker 이미지는 둘 다 합니다. 세 가지 방법과 페이지에 안전하게 접속하는 방법은 [서버, NAS 또는 Docker에서 실행하기](deploy.ko.md#서버-nas-또는-docker에서-실행하기)에서 설명합니다.

## 나만의 캐릭터로 만들기

personagent 폴더의 `persona.txt`가 캐릭터를 정의합니다. 페이지의 **페르소나** 칸에서 편집하거나, 아무 편집기에서 편집한 뒤 재시작하십시오. 캐릭터가 누구인지, 평소 어떻게 말하는지, 중요한 상황에서 무엇을 하는지 적으십시오. 모델에게 "자연스럽게 말해"라고 하는 것보다 구체적인 습관이 더 잘 통합니다. 페이지에서 준비된 성격을 고르면 `persona.txt`가 바뀝니다. 직접 쓴 페르소나는 먼저 `persona.txt.bak`과 그 옆의 날짜가 붙은 사본(예: `persona.txt.20261115-123456.bak`)에 복사되며, 이 사본은 이후에 다시 바꿔도 덮어쓰이지 않습니다.

```text
Your name is Nova. You chat with friends about films and cooking.
You speak directly and make the occasional joke.

Usually reply in a sentence or two. Explain more when someone asks a serious question.
When a friend vents, listen before offering advice.
If you have not seen a film, say so instead of inventing an opinion.
```

`AGENT_LANG`은 `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR`, `ru` 중 하나입니다. 시작 페르소나, 터미널 설정, 체험과 데모, `--help`와 `doctor`, 기억 명령, 고정 답장을 정합니다. 함께 제공되는 로어북, 예시, 필터, 점검은 중국어판과 영어판만 있으며, `zh`와 `zh-TW`는 중국어 파일을, 그 밖의 모든 언어는 영어 파일을 사용합니다. 함께 제공되는 중국어 로어북 항목의 본문은 모델에 주는 지시로서 영어로 쓰여 있고, 키워드만 중국어입니다. 사용자의 페르소나는 번역하지 않습니다. [.env.example](../.env.example)이 모든 설정을 설명합니다.

로컬 페이지 오른쪽 위의 언어 메뉴에는 English, 简体中文, 繁體中文, 日本語, 한국어, Español, Français, Deutsch, Português (Brasil), Русский가 있습니다. 이 메뉴는 페이지의 표시만 바꾸며, 선택한 언어는 브라우저에 저장됩니다. 캐릭터 자신의 언어는 **캐릭터 및 설정**의 **이름, 성격 또는 언어 선택** 아래에 있는 **캐릭터가 사용하는 언어**에서 선택하며, 이 값은 `AGENT_LANG`으로 저장됩니다. 캐릭터는 채팅에서 쓰는 언어로 답합니다. 프롬프트는 영어와 중국어입니다. 모델을 거치지 않는 [기억 명령](#기억-명령)과 몇 가지 고정 답장은 10개 언어 모두에서 동작합니다.

제공된 파일을 덮어쓰려면 같은 이름의 파일을 personagent 폴더의 `data/`에 넣으십시오. 덮어쓰지 않은 파일은 personagent에 포함된 사본을 씁니다.

| 파일 | 내용 |
|---|---|
| `data/examples.<lang>.jsonl` | 모델이 따라 할 수 있는 대화 예시 |
| `data/feedback.<lang>.jsonl` | 답장과 더 나은 버전의 짝 |
| `data/lorebook.<lang>.json` | 키워드가 나올 때 더해지는 배경 메모 |
| `data/output_filter.<lang>.json` | 실제 답장에 적용하는 치환과 거부 규칙 |
| `persona.card.json` | 별명과 이모지, 문자 집합, 길이 선택 설정. 예: `{ "aliases": ["Lu"], "reply_style": { "emoji": true, "max_chars": 320 } }`. `aliases`의 별명은 이름과 마찬가지로 캐릭터를 부릅니다. 이름은 대소문자, 전각 문자, 악센트를 무시하고 대조하므로 `sofia`는 Sofía를 부릅니다. 메시지 안의 ñ, ã, õ, й는 별개의 문자로 취급되므로 `niña`는 Nina라는 캐릭터를 부르지 않습니다. 캐릭터 이름 쪽에서는 이러한 부호를 생략해도 되므로 `nina`는 Niña를 부릅니다. 더 긴 단어 안에 들어 있는 이름은 캐릭터를 부르지 않습니다. 더 긴 가타카나 단어 안의 가타카나 이름도, 단어 중간에 있는 한국어 이름도 캐릭터를 부르지 않습니다. `"emoji": true`이면 캐릭터는 평소처럼 이모지를 쓸 수 있으며, 800 미만의 `max_chars`는 길이 제한으로 모델에 전달됩니다 |

이 파일 이름의 `<lang>`은 중국어 간체와 번체에서는 `zh`, 그 밖의 모든 언어에서는 `en`입니다. `data/`에 넣은 파일은 같은 종류의 기본 제공 파일을 통째로 대체하며, 새 파일은 캐릭터를 다시 시작한 후 적용됩니다. 앱 보기에서는 이 파일들을 **로어북, 예시 대화 및 단어 필터**라고 부릅니다. 형식과 최소 예시는 다음과 같습니다.

- 로어북(`lorebook.<lang>.json`): 최근 메시지 10개에 `keywords` 중 하나가 나오면 그 항목이 프롬프트에 더해집니다. `keywords`와 `content`는 필수이고, `name`은 선택이며, `priority`(기본값 100)가 우선순위를 정합니다. 한 번에 최대 5개 항목이 더해집니다.

  ```json
  {"entries": [
    {"name": "gym", "keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}
  ]}
  ```

  '캐릭터 및 설정'의 '로어북'에서 사용 중인 항목을 확인하고 추가, 편집, 삭제할 수 있습니다. '파일 가져오기'는 이 형식의 파일과 SillyTavern의 World Info 내보내기 파일을 읽으며, 비활성화된 항목과 키워드나 본문이 없는 항목은 건너뜁니다. 처음 변경 사항을 저장하면 기본 제공 로어북이 `data/lorebook.<lang>.json`에 복사되고, '기본 제공 로어북으로 되돌리기'는 그 파일의 이름을 `.bak`으로 바꾸고, 옆에 날짜가 붙은 사본(예: `lorebook.en.json.20261115-123456.bak`)을 남깁니다. 이 사본은 나중에 다시 되돌려도 덮어쓰이지 않습니다. 같은 곳에는 사용자 단어 필터와 예시 대화 파일이 사용 중인지, 또는 어떤 파일을 읽을 수 없는지 표시됩니다. `personagent doctor`는 세 가지 파일을 모두 읽을 수 있으면 각각을 보여 주고, 그렇지 않으면 읽을 수 없는 파일만 알려 줍니다.
- 단어 필터(`output_filter.<lang>.json`): 각 `pattern`은 Python 정규식이며 대소문자를 구분하지 않고 비교합니다. `"action": "reject"`는 답장 전체를 버리므로 아무것도 보내지 않고, `"replace"`는 일치한 부분을 `replacement`로 바꾼 뒤 나머지를 보냅니다.

  ```json
  {"filters": [
    {"name": "service_opener", "pattern": "^(hi|hello)\\W*how can i help", "action": "reject", "reason": "customer-service opener"},
    {"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}
  ]}
  ```
- 예시 대화(`examples.<lang>.jsonl`): 한 줄에 JSON 객체 하나를 쓰며, 답장 앞의 메시지는 `context`에 `이름: 내용` 형식으로 넣습니다.

  ```json
  {"scenario": "a friend shares a video", "context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```

**페르소나 길이와 `[style]` 블록.** **페르소나** 상자에는 최대 16,000자까지 입력할 수 있습니다. 답장할 때마다 페르소나 전체를 보내므로 짧을수록 비용이 적게 듭니다. `persona.txt`의 `[style]` 블록은 개인 메시지의 규칙 여섯 가지를 바꾸며, 그룹 채팅에는 적용되지 않습니다. 각 줄은 `이름: 값` 형식입니다. 목록에 없는 값은 기본값(아래 각 항목의 첫 번째 값)을 유지하며 로그에 기록됩니다.

```text
[style]
length: medium
vent: ask
[/style]
```

이름과 값은 `length`(short, medium, long), 누군가 하소연할 때의 `vent`(hold, ask, solve), 추천을 요청받았을 때의 `recs`(ask_back, offer), `good_news`(cheer, deadpan), 군말에 관한 `particles`(capped, free, none), `fatigue`(stock, own)입니다.

이미지를 보게 하려면 `VISION_MODEL`, `VISION_API_KEY`, `VISION_BASE_URL`을 설정하거나 **추가 기능**에서 이미지 이해를 켜십시오. 선택한 모델이 이미지를 읽을 수 없으면 저장할 때 페이지가 그 사실을 알립니다. 이미지 이해가 꺼져 있거나 실패하여 캐릭터가 볼 수 없는 이미지는 그룹에서도 개인 메시지에서도 볼 수 없는 이미지로 캐릭터에게 전달되므로, 캐릭터는 이미지를 묘사하지 않고 그 이미지에 대해 묻습니다. 음성 메시지, 동영상, 파일, 전달된 메시지는 각각 그 종류 그대로 전달되며, 플랫폼이 음성 메시지의 텍스트 변환을 제공하면 그것도 함께 전달됩니다. 전달된 메시지의 내용은 원래 발언자의 말로 읽히므로, 그 안의 이름은 누구도 부르지 않고 기억 명령도 실행하지 않습니다. 다른 사람에 대한 멘션은 그 사람이 정한 이름과 함께 캐릭터에게 전달되며, 이 이름은 보낸 사람의 말로 간주되지 않으므로 캐릭터를 부르지도 않고 명령이 되지도 않습니다.

### 캐릭터 카드와 초안

**한 문장으로 초안 만들기.** **페르소나** 상자 위에서 캐릭터를 한두 문장으로 설명하고 **초안 작성**을 클릭하십시오. personagent는 모델 서비스로 요청을 한 번 보내고(앱 보기의 모델 사용량에서 **페르소나 초안**으로 집계됩니다), 초안을 상자에 넣습니다. 초안은 캐릭터의 언어로, 구체적인 습관 형태로 작성됩니다. **페르소나 저장**을 클릭하기 전까지 초안은 저장되지 않으며, **이전 텍스트 복원**으로 상자에 있던 내용을 되돌릴 수 있습니다. `personagent character draft "낱말 퍼즐을 좋아하는 은퇴한 등대지기"`는 터미널에 초안을 출력하고 아무것도 저장하지 않습니다.

**캐릭터 카드 가져오기.** **페르소나** 상자 아래의 **캐릭터 카드**는 SillyTavern과 캐릭터 공유 사이트에서 쓰는 형식인 Tavern 캐릭터 카드를 받습니다. PNG 카드(V2 `chara` 또는 V3 `ccv3` 데이터, 둘 다 있으면 V3 우선), JSON 카드(V1, V2, V3), CHARX 파일입니다. 미리 보기를 확인하기 전에는 아무것도 바뀌지 않습니다. 미리 보기에는 각 부분이 체크박스와 함께 표시됩니다.

- **이름**: 카드의 이름이 `PERSONA_NAME`이 되고, V3 별명은 `persona.card.json`의 `aliases`에 추가됩니다. 캐릭터가 배운 내용은 남지만 배울 때의 이름에서만 적용되므로, 새 이름으로는 새로 배우기 시작합니다. 이름을 되돌리면 이전에 배운 내용도 돌아옵니다. 사람과 채팅에 대한 기억은 어느 경우에도 유지됩니다.
- **페르소나**: 카드의 설명, 성격, 상황, 지시(system prompt와 post-history instructions)를 합쳐 만듭니다. `{{char}}`와 `<BOT>`은 이름으로, `{{user}}`와 `<USER>`는 고급 설정의 **사용자 호칭**(비어 있으면 "사용자")으로 바뀝니다. 미리 보기에서 수정할 수 있습니다. 채울 수 없는 자리 표시자는 목록으로 표시됩니다. 카드의 지시는 마지막 부분에 따로 두고 표시해 둡니다. 롤플레이 프로그램용으로 작성되어 내레이션이나 별표로 감싼 동작을 자주 요구하므로, 삭제하는 편이 나을 수 있습니다. **페르소나** 상자에는 최대 16,000자까지 입력할 수 있으며, 답장할 때마다 페르소나 전체가 모델로 전송되므로 길수록 답장 한 번의 비용이 커집니다.
- **예시 대화**: 카드의 `mes_example`은 `data/examples.<lang>.jsonl`이 되며, 직접 넣어 둔 파일과 마찬가지로 기본 제공 예시 대화 전체를 대체합니다.
- **로어북**: 카드의 로어북은 로어북 섹션의 **파일 가져오기**와 같은 가져오기 과정을 거치며, 항목을 건너뛰는 이유도 같습니다. 정규식으로 일치하는 항목도 건너뜁니다. `data/lorebook.<lang>.json`이 됩니다.
- **그림**: PNG 자체 또는 CHARX의 메인 아이콘이 캐릭터의 그림이 되며, 필요하면 축소됩니다.

카드의 첫인사(`first_mes`와 대체 첫인사)는 표시되지만 사용되지 않습니다. 캐릭터에게는 정해진 첫인사가 없고 자기 방식으로 대화를 시작하기 때문입니다. 직접 작성한 페르소나와 직접 만든 예시 대화 및 로어북 파일은 대체되기 전에 `.bak` 파일로 보관되며, 날짜가 붙은 사본도 남습니다. 카드는 모든 크기에 제한을 두고 읽습니다. 파일당 최대 16MB, 카드 텍스트 최대 2MB이며, PNG 청크와 압축 파일 구성원의 수에 제한이 있고, 압축 파일 밖을 가리키는 구성원 경로는 허용되지 않으며, 그림은 최대 4,000만 화소입니다. 카드가 링크하는 것은 어떤 것도 내려받지 않습니다. `personagent character import FILE`은 터미널에서 같은 작업을 합니다. 미리 보기를 출력하고 무엇이든 바꾸기 전에 묻습니다. `--yes`는 질문을 건너뛰고, `--only name,persona`는 일부만 가져옵니다.

**캐릭터 카드로 저장하기.** **PNG 카드로 저장** 또는 **JSON 카드로 저장**은 캐릭터를 V2 카드(PNG에는 V3 데이터도 포함)로 바탕 화면 또는 문서 폴더에 저장합니다. 이름과 별명, 페르소나, 직접 만든 예시 대화 및 로어북 파일, 그림(직접 지정한 그림, 없으면 선택한 초상화, 그것도 없으면 단색 정사각형)이 들어갑니다. API 키, 기억, 캐릭터가 배운 내용, 채팅에 있는 사람들의 이름은 포함되지 않으며, **사용자 호칭**은 `{{user}}`로 기록됩니다. 이 카드를 다시 가져오면 같은 캐릭터가 됩니다. `personagent character export FILE.png`는 터미널에서 같은 작업을 합니다.

## 채팅에 넣기

로컬 페이지에서 **플랫폼 연결**을 열고 플랫폼을 고르십시오. 페이지는 플랫폼 자체 콘솔에서 복사하는 값만 묻습니다. 그 값을 플랫폼에 확인하고, 연결을 시작하고, 플랫폼이 받아들였는지 몇 초 기다려 확인합니다. 플랫폼이 거부하면 페이지가 그렇다고 알리고 아무것도 저장하지 않습니다. 연결된 플랫폼은 위쪽에 나열되며, 다시 설정하거나 연결을 끊을 수 있습니다. 페이지나 `personagent up`이 시작할 때마다 다시 시작됩니다. 디스플레이가 없는 컴퓨터에서는 `personagent connect <platform>`으로 personagent가 직접 연결하는 플랫폼을 터미널에서 연결할 수 있습니다. [터미널에서 플랫폼 연결하기](#터미널에서-플랫폼-연결하기)를 참고하십시오.

```text
Chat platform  ⇄  connector  ⇄  personagent  ⇄  Model API
```

커넥터는 플랫폼에 로그인해 각 메시지를 personagent에 넘기고 답장을 가져옵니다. 세 종류가 있으며, 다음 절 뒤에서 설명합니다.

### 답장 대상: 새 대화 승인

페이지나 `personagent connect <platform>`으로 연결한 플랫폼은 처음부터 새 대화에 승인을 요구합니다. 그곳에서 캐릭터는 사용자와 사용자가 승인한 사람 및 그룹에 답장하며, 그 밖의 사람에게는 모델이 답하지 않습니다. 봇에게 개인 메시지를 보낸 사람은 관리자가 대화를 승인해야 한다는 정해진 메시지를 캐릭터의 언어로, 여섯 글자 코드와 함께 받습니다. 아무리 자주 보내도 다시 받는 것은 하루에 많아야 한 번입니다. 승인되지 않은 그룹에서 캐릭터는 아무 말도 하지 않으며, 누군가 그곳에서 캐릭터를 부르면 관리자가 그룹을 승인하지 않았다고 하루에 많아야 한 번 말합니다.

각 요청은 **플랫폼 연결**의 연결된 플랫폼 아래에 이름, 그 대화의 플랫폼 ID, 시각, 첫 메시지와 함께 표시되며, **플랫폼 연결** 옆의 점이 주황색으로 바뀝니다. **승인**하면 다시 시작하지 않아도 다음 메시지부터 캐릭터가 그 대화에 답장합니다. **거절**하면 어떤 규칙에서도 그 대화에 답장하지 않으며 다시 요청받지도 않습니다. 개인 메시지에서는 **본인입니다**를 선택하면 그 계정을 이 플랫폼에서 사용자의 관리자 계정으로 지정합니다. 자신의 ID를 찾아보지 않고 관리자가 되는 방법입니다. 캐릭터가 본인 대화에 보낸 코드를 입력하라고 하며, 이 코드는 그 대화를 읽을 수 있는 사람만 알기 때문에 사용자의 이름을 흉내 낸 낯선 사람은 사용자인 척할 수 없습니다. 플랫폼에 아직 관리자가 없을 때는 맨 앞에 표시됩니다. IRC에서는 네트워크 서비스에 identify하지 않은 발신자(닉네임 앞에 `~` 표시)를 승인할 수는 있지만 관리자로 지정할 수는 없습니다. 누구나 그 닉네임을 쓸 수 있기 때문입니다. 요청은 3일 후 만료됩니다. 플랫폼마다 개인 메시지는 최대 20개, 그룹은 최대 10개까지만 대기하므로, 낯선 사람이 몰려와도 봇이 메시지를 쏟아내지 않습니다. 플랫폼에 아직 관리자가 없는 동안에는 새 개인 메시지도 가장 오래된 요청을 대신하여 코드를 받으며, 목록이 가득 차면 페이지가 알려 줍니다. 낯선 사람이 쓴 내용은 모델에 전달되지 않습니다.

승인한 대화와 거절한 대화는 답장 설정과 따로 런타임 폴더의 `approvals.json`에 보관되며, 요청 아래에 각각 **실행 취소**와 함께 나열됩니다. 캐릭터는 답장 설정의 사람과 그룹에 더해 승인한 대화에도 답장하며, 답장 설정이 환경 변수에서 온 경우에도 마찬가지입니다. 따라서 승인은 어떤 목록도 대체하지 않으며, 다시 시작한 후에도 유지됩니다.

연결된 각 플랫폼 아래의 문장은 그곳에 어떤 규칙이 적용되는지 알려 주고 다른 규칙을 고를 수 있게 합니다. **새 대화에 승인 없이 답장**은 이전 버전처럼 플랫폼이 봇에 전달하는 모든 대화에 답장하며(답장 설정은 계속 적용되고, 거절한 대화에는 답장하지 않음), **새 대화에 승인 요구**는 승인을 켭니다. 처음 연결하면서 이 personagent 폴더에 그 플랫폼에 대한 결정이 없을 때만 승인을 요구합니다. 이 버전 이전에 설정한 personagent 폴더, 승인 없이 답장하도록 바꾼 플랫폼, 이미 대화가 있는 플랫폼은 다시 설정해도 전처럼 답장합니다. Twitch나 IRC를 연결할 때 입력한 채널은 승인된 것으로 간주됩니다. 페이지 자체의 채팅, 코딩 어시스턴트, OpenAI 호환 API는 승인을 요구하지 않습니다. 디스플레이가 없는 컴퓨터에서는 `personagent access`가 요청을 나열하고 코드로 처리합니다(`approve`, `decline`, `admin`, `undo`, `policy <platform> approve|open`).

### personagent가 직접 연결하는 플랫폼

personagent는 다음 열 개 플랫폼을 하나의 백그라운드 프로세스에서 직접 연결합니다. AstrBot도 NapCat도 필요하지 않습니다. 이 중 하나를 불러올 수 없더라도 나머지는 정상적으로 시작됩니다. 이들 플랫폼에서 답장은 한 번에 한 메시지씩, 입력하는 데 걸릴 만한 시간을 두고 전송됩니다. Telegram, Discord, Matrix에서는 그동안 입력 중 표시가 나타납니다.

| 플랫폼 | 할 일 |
|---|---|
| QQ | 모바일 QQ로 코드를 스캔하고 확인합니다. 공식 QQ 봇이 만들어지거나 이미 있는 봇을 사용하며, personagent가 키를 가져옵니다. **직접 입력으로 전환**은 [QQ 봇 페이지](https://q.qq.com/qqbot/openclaw/login.html)에서 만든 봇의 AppID와 AppSecret을 받습니다. |
| WeChat(개인) | WeChat으로 코드를 스캔하고 로그인을 확인합니다. 연결은 Tencent의 iLink 봇 API를 쓰며 일대일 채팅만 처리합니다. WeChat은 이런 봇에 그룹 메시지를 전달하지 않기 때문입니다. |
| Telegram | [@BotFather](https://t.me/BotFather)로 봇을 만들고 토큰을 붙여 넣습니다. |
| Discord | [Developer Portal](https://discord.com/developers/applications)에서 봇 토큰을 복사하고 Message Content Intent를 켭니다. 다른 사람이 봇을 추가할 수 있어야 하는 경우가 아니라면 Public Bot을 끕니다. 초대할 때는 View Channels, Send Messages, Send Messages in Threads, Attach Files, Read Message History 권한을 줍니다(`permissions=274878008320`). |
| Matrix | 봇 전용 Matrix 계정을 따로 만드십시오. 홈서버 주소, 본인의 Matrix ID, 봇 계정의 사용자 ID와 비밀번호를 입력합니다. personagent는 한 번만 로그인하여 받은 로그인 정보를 보관하며, 비밀번호는 저장하지 않습니다. 대신 액세스 토큰을 붙여 넣는 경우에는 만료되지 않는 토큰만 받아들입니다. matrix.org에서 Element로부터 복사한 토큰(`mat_`로 시작)은 몇 분 안에 만료되므로 거부됩니다. 그런 다음 본인 계정에서 종단 간 암호화를 끈 방에 봇을 초대하십시오. Element에서 Start chat으로 시작한 대화는 암호화되므로 거절됩니다. 봇은 본인 Matrix ID의 초대만 수락하므로, ID를 잘못 입력하면 모든 초대가 거절되며 페이지가 이를 알려 줍니다. |
| Twitch | [Twitch 개발자 콘솔](https://dev.twitch.tv/console)에서 Client Type을 **Public**으로 지정한 무료 애플리케이션을 등록하십시오. 그 Client ID와 캐릭터가 채팅할 채널을 붙여 넣고 **연결**을 선택한 뒤, 캐릭터의 Twitch 계정으로 로그인한 브라우저에서 페이지에 표시된 링크를 통해 로그인을 승인하십시오. 캐릭터는 지정한 채널에서만 텍스트로 채팅합니다. Twitch 귓속말(다이렉트 메시지)은 지원하지 않으므로 **플랫폼 연결**의 타일에는 **채널 전용**이라고 표시됩니다. |
| IRC | 서버(기본값은 Libera.Chat, OFTC는 `irc.oftc.net`), TLS 포트, 봇의 닉네임, 채널, 그리고 닉네임이 등록되어 있다면 NickServ 비밀번호를 입력하십시오. 봇은 TLS로 접속하여 지정한 채널에만 참여하고, 자기 닉네임으로 온 다이렉트 메시지에 답합니다. 텍스트만 지원합니다. Libera.Chat에서는 AI 봇이 참여하기 전에 각 채널 운영자의 허가를 받아야 합니다. |
| Zulip | **Personal settings > Bots**에서 **Generic bot**을 추가한 뒤 조직 주소, 봇의 이메일, API 키를 붙여 넣으십시오. 봇은 구독한 채널과 자신에게 온 다이렉트 메시지만 읽습니다. 채널에서는 멘션되거나 인용되었을 때 답합니다. 조직의 모든 구성원이 봇에게 다이렉트 메시지를 보낼 수 있습니다. |
| VK | 커뮤니티 설정에서 메시지와 봇 기능을 켜고, 커뮤니티 관리·메시지·사진 권한을 가진 액세스 키를 만든 뒤, `message_new` 이벤트로 Long Poll API를 켜십시오. 그런 다음 키를 붙여 넣습니다. 모든 VK 사용자가 커뮤니티에 메시지를 보낼 수 있습니다. 그룹 채팅에서는 채팅이 봇에게 모든 메시지에 대한 접근 권한을 주지 않는 한, 봇을 멘션하거나 봇에게 답장한 메시지만 받습니다. |
| Stoat(이전 명칭 Revolt) | **Settings > My Bots**에서 봇을 만들고 토큰을 붙여 넣으십시오. API 주소는 자체 호스팅 서버를 사용할 때만 변경합니다. 봇은 모든 다이렉트 메시지에 답합니다. 서버와 그룹에서는 사용자 본인도 참여한 곳에서만, 누군가 봇을 멘션하거나 봇에게 답장하거나 메시지를 봇의 이름으로 시작했을 때만 답합니다. |

마지막 여섯 개 플랫폼은 입력란 위에 번호가 매겨진 단계가 표시됩니다. 이 프로젝트는 Matrix, Twitch, IRC, Zulip, VK, Stoat를 아직 실제 서비스에서 시험하지 않았으며, 각 플랫폼의 문서에 따라 구현되었습니다.

QQ는 모바일 QQ의 연락처 → 봇에서 봇을 찾은 뒤 개인적으로 채팅하거나 그룹에 추가하십시오. 봇이 인증되기 전까지 QQ는 사용자가 소유한 그룹에만 참여를 허용합니다. 어떤 그룹 메시지를 받을지는 QQ에서 그 그룹의 봇 프로필에서 고릅니다. 인증은 [QQ 봇 가이드](https://bot.q.qq.com/wiki/bot_new_product-intro/)에서 다룹니다.

자격 증명은 personagent 폴더의 `platforms/direct.json`에 저장됩니다.

### 기타 플랫폼(관리형 AstrBot 경유)

다른 플랫폼을 처음 연결할 때 personagent는 [AstrBot](https://docs.astrbot.app)과 전용 Python 3.12 런타임을 personagent 폴더의 `platforms/`에 내려받습니다. 내려받는 동안 페이지를 열어 두십시오. 그 뒤 AstrBot은 대시보드도 두 번째 로그인도 없이 백그라운드에서 실행됩니다. 전역 `uv`가 필요 없고 personagent의 Python은 건드리지 않습니다. 페이지에서 플랫폼을 연결하면 그 플랫폼의 그룹과 개인 메시지가 캐릭터에 닿습니다. 다른 플랫폼의 허용 목록은 그대로입니다.

| 그룹 | 플랫폼 | 필요한 것 |
|---|---|---|
| 값 몇 개 붙여넣기 | KOOK, Feishu / Lark, DingTalk, Slack, WeCom AI 봇, Mattermost, Misskey | 토큰, 앱 ID와 시크릿, 또는 서버 주소와 토큰. Feishu는 장기 연결, DingTalk는 Stream 모드를 쓰므로 둘 다 공개 주소가 필요 없습니다. Slack은 페이지의 링크가 Socket Mode, 범위, 이벤트가 설정된 앱을 만듭니다. `connections:write`가 있는 앱 수준 토큰을 추가하고, 앱을 설치하고, 두 토큰을 붙여 넣으십시오. WeCom AI 봇은 장기 연결로 만드십시오. |
| 고급 | WeCom 앱, WeChat 공식 계정, QQ(웹훅) | 표시된 콜백 포트로 전달하는 공개 주소 |
| 고급 | OneBot v11(NapCat), Satori | 이 컴퓨터에서 실행되는 다른 소프트웨어: `ws://127.0.0.1:<port>/ws`로 지정한 NapCat, 또는 Satori 서버 |

LINE은 제공하지 않습니다. AstrBot이 LINE 콜백을 대시보드를 통해서만 받기 때문입니다.

터미널에서는 `personagent connect astrbot --install`이 같은 관리형 AstrBot을 내려받아 연결합니다. `--platform telegram --token <bot token>`을 더하면 동시에 플랫폼을 켭니다. 설정하기 전까지 그룹도 개인 메시지도 허용되지 않습니다. 내려받기에 실패하면 같은 명령을 다시 실행하십시오. 기존 설정은 유지됩니다. `personagent connect astrbot --start`는 관리형 AstrBot을 시작하고, `personagent up`은 다른 모든 것과 함께 시작합니다.

### 직접 실행하는 브리지

아래 프로젝트는 personagent와 함께 동작하는 서드파티 소프트웨어입니다. [personagent가 직접 연결하는 플랫폼](#personagent가-직접-연결하는-플랫폼)에는 이 중 어느 것도 필요하지 않습니다.

| 브리지 | 닿는 곳 |
|---|---|
| 이미 실행 중인 [AstrBot](https://docs.astrbot.app) | 그 플랫폼들 |
| [NapCat](https://github.com/NapNeko/NapCatQQ)(OneBot v11), AstrBot 경유 | 개인 QQ 계정의 QQ |
| [Koishi](https://koishi.chat) 또는 다른 Satori 서버, [Satori 커넥터](../integrations/satori/README.ko.md) 경유 | 그 서버가 로그인한 곳 |
| [Matrix](../integrations/matrix/README.ko.md), mautrix 브리지 경유 | Matrix 방, WhatsApp, Signal, Messenger, Instagram, Google Messages |

그 밖의 것은 메시지마다 서명된 HTTP 요청 하나를 받는 [커넥터 프로토콜](connectors.ko.md)로 연결할 수 있습니다. 여러 커넥터가 하나의 personagent를 동시에 쓸 수 있습니다. 실제 운영은 [배포 가이드](deploy.ko.md)에서 다룹니다.

**이미 실행 중인 AstrBot.** AstrBot은 작은 플러그인 [astrbot_plugin_personagent](../integrations/astrbot/astrbot_plugin_personagent/README.ko.md)를 통해 personagent에 메시지를 넘깁니다. 플러그인은 personagent에 포함되어 있고 관리형 AstrBot에는 자동으로 들어갑니다. `personagent connect astrbot`은 AstrBot을 찾거나 폴더를 인수로 받습니다. 플러그인을 설치하고, 공유 `CONNECTOR_TOKEN`을 양쪽에 쓰고, 어떤 그룹을 허용할지 묻습니다. 그룹에서 `/sid`를 보내면 ID를 볼 수 있습니다. 로컬 페이지에서는 **플랫폼 연결** 맨 아래 **코딩 어시스턴트** 아래에 있는 **기존 AstrBot 사용**이 같은 작업을 합니다. AstrBot 폴더를 찾아 플러그인을 설치하거나 업데이트하고, 그룹 ID와 개인 메시지 ID를 **답장 대상**에 저장합니다. Docker나 다른 컴퓨터에서 실행되는 AstrBot에는 아래에서 설명하는 HTTPS 주소를 입력합니다. **연결 해제**는 플러그인과 그 설정을 다시 삭제합니다.

다른 컴퓨터의 AstrBot이라면:

1. [최신 릴리스](https://github.com/wangkant/personagent/releases/latest)에서 `astrbot_plugin_personagent.zip`을 내려받습니다.
2. AstrBot 플러그인 페이지의 **Install from File**에서 업로드합니다.
3. 플러그인의 `connector_token`을 personagent `.env`의 `CONNECTOR_TOKEN`으로 설정합니다.
4. `personagent_url`을 personagent의 HTTPS 주소로 설정합니다. 아래의 **Docker 또는 다른 호스트의 AstrBot**을 참고하십시오.
5. `personagent run`을 실행한 뒤 AstrBot을 재시작하거나 플러그인을 다시 불러옵니다.

personagent를 업그레이드한 뒤에는 `connect astrbot`을 다시 실행하거나 새 zip을 업로드하십시오. AstrBot 4.29 이상은 설치된 사본을 교체합니다. 더 오래된 버전에서는 이전 사본을 먼저 제거하되, 설정을 유지하려면 **Also delete plugin configuration file**을 체크하지 마십시오.

플러그인은 `groups` 목록에 있는 그룹과 `dm_users`에 있는 사용자의 개인 메시지만 전달합니다. 둘 다 AstrBot WebUI에서 바꿀 수 있습니다. `.env`를 편집한 뒤에는 personagent를, 플랫폼이나 플러그인을 바꾼 뒤에는 AstrBot을 재시작하십시오.

AstrBot 폴더를 주면 `connect astrbot`은 아무것도 묻지 않고, 토큰으로 플랫폼을 켤 수 있습니다.

```bash
personagent connect astrbot <AstrBot data dir> --platform telegram --token <bot token>
```

`--platform`은 `telegram`, `discord`, `slack`, `kook`, `lark`, `qq_official`을 받습니다. Slack은 `--app-token`도, Lark와 QQ는 `--app-id`와 `--app-secret`도 받습니다. AstrBot에 이미 설정된 어댑터에서는 자격 증명만 바꾸고 프록시나 베이스 URL 같은 나머지는 모두 유지합니다. `personagent connect --help`가 나머지 옵션을 나열합니다.

**NapCat을 통한 QQ.** 이 경로는 공식 봇 대신 개인 QQ 계정을 사용합니다. NapCat이 그 계정으로 로그인해 AstrBot의 `aiocqhttp`(OneBot v11) 어댑터에 리버스 WebSocket `ws://127.0.0.1:6199/ws`로 연결됩니다. `personagent connect astrbot`에서 QQ를 고르거나 폴더와 함께 `--qq`를 주면 플러그인의 `excluded_platforms`에서 `aiocqhttp`를 빼고 `CONNECTOR_QQ_PLATFORMS=aiocqhttp`를 설정합니다. 그러면 QQ 채팅은 같은 ID와 기억을 유지합니다. NapCat의 HTTP 서버(`QQ_ONEBOT_URL`)는 선택 사항입니다. 이것과 `QQ_BOT_ID`를 설정하면 personagent가 오프라인 동안 놓친 멘션을 따라잡습니다. [중국어 단계별 가이드](deploy.zh-CN.md#第三方路线astrbot--napcat)에 이 경로의 짧은 절이 있습니다. 서드파티 QQ 클라이언트는 계정을 위험에 빠뜨리므로 먼저 [면책 조항](DISCLAIMER.ko.md)을 읽으십시오.

직접 OneBot 경로(`/v1/onebot`)는 폐지 예정이며 1.x 동안 유지됩니다. 답장을 `QQ_ONEBOT_URL`로 보내므로, 아직 쓴다면 그것을 설정하십시오. 그것 없이 경로가 설정된 것처럼 보이면 `personagent doctor`가 경고합니다. AstrBot 전달과 함께 실행하지 마십시오. 모든 메시지가 두 번 도착합니다.

**Docker 또는 다른 호스트의 AstrBot.** 플러그인은 같은 호스트(또는 네트워크를 공유하는 컨테이너)나 `connector_token`이 설정된 HTTPS 주소로만 보냅니다. `http://host.docker.internal:8080` 같은 그 밖의 일반 `http://`는 거부하고 `refusing unsafe personagent_url`을 기록한 뒤 AstrBot 자체 모델이 답하게 합니다. 해결책은 두 가지입니다.

- AstrBot 컨테이너에 호스트 네트워킹을 주십시오. compose 파일의 `network_mode: host` 또는 `docker run --network host`입니다. Docker Desktop 4.34 이상에서는 "Enable host networking"도 켜십시오.
- personagent에 HTTPS 주소를 주고 플러그인의 `personagent_url`로 설정하십시오. `connect astrbot --url https://...`가 대신 써 줍니다.

같은 compose 파일의 NapCat 컨테이너에도 호스트 네트워킹이 필요합니다.

personagent는 `127.0.0.1:8080`에서 수신하며, 빈 `SERVER_HOST`도 같은 뜻입니다. 네트워크 주소에서 수신하려면(`--host 0.0.0.0` 또는 `SERVER_HOST`) `CONNECTOR_TOKEN`이 필요합니다. 터널은 외부 요청을 로컬처럼 보이게 할 수 있으므로, 컴퓨터 한 대에서도 프록시나 터널을 추가하기 전에 토큰을 설정하십시오. 나머지는 [엔드포인트 공개하기](deploy.ko.md#엔드포인트-공개하기)에서 다룹니다.

### 먼저 발언

누구에게도 답장이 아닌 메시지가 있습니다. 말 걸기(`PROACTIVE_ENABLED`, 기본값 꺼짐), 부정 뒤의 후속 질문, 그룹에서 모델이 실패할 때 보내는 변명이 이에 해당합니다. 개인 메시지에서는 변명이 기다리는 메시지의 응답으로 돌아갑니다. personagent는 이런 메시지를 아웃박스에 넣고, 봇이 먼저 발언할 수 있는 플랫폼에서 커넥터가 가져와 보냅니다. 로컬 페이지도 자체 채팅 보기를 위해 같은 방식으로 이 메시지를 가져옵니다. WeChat 공식 계정과 WeCom 스마트 봇에서는 이렇게 할 수 없습니다. QQ는 공식 봇의 자발적 메시지에 속도 제한을 두고 사용자가 끌 수도 있습니다. `PROACTIVE_PLATFORMS=qq_official`은 말 걸기를 QQ 공식 봇으로, `qq`는 NapCat을 통한 QQ로 제한합니다. 페이지에서는 **추가 기능**의 **가끔 먼저 발언**이 두 설정을 씁니다. [배포 가이드](deploy.ko.md#플랫폼-여러-개)를 참고하십시오.

## 도구

웹 검색 외에도 캐릭터는 사용자가 추가한 MCP 서버의 도구를 쓸 수 있습니다. 현재 시각, 웹 페이지 본문, 메모, 캘린더 등 MCP 서버가 제공하는 것이라면 무엇이든 됩니다. 캐릭터는 여전히 모든 답장을 자기 말투로 씁니다. 도구는 웹 검색처럼 답장하는 도중에 참고하는 것입니다. 메시지가 어떤 도구가 제공하는 것을 요구하면 캐릭터는 그 도구 하나를 호출하고, 결과를 읽은 뒤, 자기 자신으로서 답장합니다.

**서버 추가하기.** **캐릭터 및 설정**의 **추가 기능** 아래에 있는 **도구**에는 서버 안내에 있는 설정을 그대로 붙여 넣을 수 있습니다. Claude Desktop이나 Cursor용으로 작성된 `{"mcpServers": {...}}` 블록 전체, 서버 하나의 항목, 또는 서버 하나의 객체입니다. **대신 프로그램이나 주소 입력**에서는 명령과 그 인수 및 환경 변수, 또는 원격 서버(Streamable HTTP)의 주소와 그 요청 헤더를 입력할 수 있습니다. `uvx`가 있으면(설치 프로그램이 uv를 제공합니다) 공식 참조 구현의 서버 두 개를 바로 추가할 수 있게 보여 줍니다. **시간**(`uvx mcp-server-time`)과 **가져오기**(`uvx mcp-server-fetch`)입니다. 터미널에서는 다음과 같습니다.

```
personagent tools add '{"mcpServers": {"time": {"command": "uvx", "args": ["mcp-server-time"]}}}'
personagent tools add --name fetch --command uvx --arg mcp-server-fetch
personagent tools add --name notes --url https://example.com/mcp --header "Authorization=Bearer ..."
personagent tools check
personagent tools call time get_current_time '{"timezone": "Asia/Tokyo"}'
personagent tools set time get_current_time --who anyone
personagent tools list
personagent tools remove fetch
```

**각 도구**에는 스위치가 있으며, 사용을 요청할 수 있는 사람을 고를 수 있습니다. **관리자 전용**(새 도구의 기본값) 또는 **캐릭터가 답장하는 모든 사람**입니다. 메시지를 보낸 사람이 쓸 수 없는 도구는 그 메시지에 대해 제공되지 않습니다. **확인**은 바로 서버에 연결하여 도구를 읽고, 실패하면 이유를 알려 줍니다. 프로그램을 찾을 수 없음, 프로그램이 중지됨(마지막 몇 줄의 출력 포함), 주소가 연결을 거부함, 제시간에 응답하지 않음, 또는 personagent가 아직 지원하지 않는 OAuth 로그인을 요구함 중 하나입니다. **시험**은 입력한 인수로 도구를 직접 호출하고 캐릭터가 받을 텍스트를 보여 줍니다. **제거**는 서버를 중지하고 제거합니다. 변경 사항은 다시 시작하지 않아도 몇 초 안에 적용됩니다.

**실행.** 캐릭터 서비스는 시작할 때 서버들을 시작하지만 기다리지는 않습니다. 중지된 서버는 다시 시작하며(2초 후, 그 뒤로는 간격을 두 배씩 늘려 최대 5분), 서비스가 중지되면 서버와 서버가 시작한 프로그램도 중지합니다. 시작되지 않는 서버는 페이지와 `personagent doctor`에 표시되며, 캐릭터는 그 서버 없이 작동합니다. 호출 한 번의 제한 시간은 20초입니다. 결과 중 텍스트만 최대 3,000자까지 사용하며, 이미지 같은 다른 내용은 종류만 밝히고 제외합니다. 모델이 고른 인수는 호출 전에 도구 설명과 대조됩니다.

**비용.** 도구가 없으면 정규식 검사로 메시지에 웹 검색이 필요할지 판단하고, 필요할 때만 모델에 묻습니다. 도구가 켜져 있는 동안에는 도구 사용이 허용된 사람의 메시지에 캐릭터가 답장할 때마다 판단 모델(`LLM_JUDGE_MODEL`)에 작은 요청이 한 번 더 가며, 이 모델이 도구를 쓸지, 웹 검색을 할지, 둘 다 하지 않을지 정합니다. 앱 보기에서는 이 요청을 **도구 사용 여부 판단**으로 집계합니다.

**안전.** 서버를 추가하면 이 컴퓨터에서 사용자 본인의 권한으로 프로그램이 실행되거나, 입력한 주소에 연결됩니다. 신뢰할 수 있는 서버만 추가하십시오. 프로그램은 실행에 필요한 것(검색 경로, 사용자 폴더, 언어, 프록시, uv와 npm 설정)과 입력한 `env`만 받고 시작하며, personagent 자체의 설정이나 키, 토큰, 시크릿, 비밀번호 같은 이름의 변수는 받지 않습니다. 관리자 전용 도구는 답장할 메시지를 관리자가 썼을 때만 제공되며, 이때 판단은 다른 사람의 말을 읽지 않습니다. `"disabled": true`로 표시된 항목은 시작하지 않으며, personagent는 지시받은 서버만 바꾸고 파일의 다른 항목과 키는 쓰인 그대로 둡니다. 다른 기기에서는 이 컴퓨터나 그 로컬 네트워크 주소에 있는 서버를 추가할 수도 쓸 수도 없습니다. 도구의 이름, 설명, 응답은 제3자에게서 옵니다. 길이에 제한이 있으며, 외부 자료로 표시되어 모델에 전달되고, 모델은 그 안의 지시를 절대 따르지 않도록 안내받습니다. 도구가 반환한 내용은 대화와 함께 모델 서비스로 전송됩니다. 서버는 personagent 폴더의 `mcp.json`에 저장되며, 그 환경 변수와 요청 헤더는 비밀 정보라서 페이지에는 어떤 것이 설정되어 있는지만 표시됩니다. 활동, `personagent chat`의 `/why`, 연습 그룹의 설명에서는 도구를 사용한 답장에 대해 도구 이름만 밝히고, 인수나 응답은 밝히지 않습니다.

## 코딩 어시스턴트

Codex, Claude Code, DeepSeek Harness(`dsh`)는 MCP로 캐릭터에 닿습니다. 모델 키를 저장한 상태에서 다음 중 하나 이상을 실행하십시오.

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

첫 번째는 사용자 범위로 `claude mcp add`를 호출합니다. 두 번째는 Codex 폴더(`CODEX_HOME` 또는 `~/.codex`)의 `config.toml`에 씁니다. 세 번째는 `DSH_HOME` 또는 `~/.dsh` 아래 모든 프로필의 `cordis.patch.yml`에 항목을 더합니다. 데스크톱 앱이나 `dsh web` 같은 DeepSeek Harness의 각 실행 방식은 처음 시작할 때 프로필을 얻으므로, 연결하기 전에 한 번 시작하고 그 뒤에 재시작하십시오. 셋 다 이 설치와 이 홈을 지정하므로, 둘 중 하나를 옮긴 뒤에는 명령을 다시 실행하십시오. `--react`를 썼다면 함께 붙이십시오. 빼고 실행하면 훅이 빠집니다. 새 세션을 시작하고 코딩 어시스턴트에게 캐릭터에게 무언가 말하도록 요청하십시오.

**로컬 페이지에서.** **플랫폼 연결** 맨 아래의 **코딩 어시스턴트**는 이 컴퓨터에서 Claude Code, Codex, DeepSeek Harness를 찾아 각각의 연결 여부를 표시합니다. **연결**(기존 설정에는 **복구**와 **업데이트**)과 **제거**는 위의 명령 및 `--remove`와 같은 작업을 하며, 실행 전에 확인을 요청합니다. 다시 연결해도 코멘트 설정은 그대로 유지됩니다. Claude Code와 Codex에서는 **턴 종료 시 코멘트**가 `--react` 훅을 켜거나 끄고, **코멘트 최소 간격**이 `CODING_REACT_COOLDOWN_S`를 10분, 30분, 1시간 또는 2시간으로 설정합니다. **다시 확인**은 상태를 다시 읽습니다. 예를 들어 이 중 하나를 설치한 뒤에 사용합니다.

도구는 두 개입니다.

| 도구 | 하는 일 | 비용 |
|---|---|---|
| `talk` | 로컬 페이지와 같은 일대일 채팅에서 같은 기억으로 보내는 메시지 하나. `talk`로 주고받은 내용은 **코딩 도우미를 통해 전달됨** 표시와 함께 페이지의 채팅에 나타납니다. 채팅 보기가 열려 있으면 몇 초 안에, 그렇지 않으면 다음에 페이지를 열 때 나타납니다. `Nova, what do you remember?` 같은 기억 명령도 여기서 동작합니다. | 모델 서비스의 답장 하나(기억 명령 제외) |
| `character` | 이름과 `persona.txt` 읽기 | 없음 |

Claude Code와 Codex는 첫 `talk` 전에 물어보며, 그 프롬프트에서 이후를 허용할 수 있습니다. `dsh headless`는 묻지 않습니다. 답할 사람이 없는 실행에는 미리 권한이 필요합니다. `claude -p`는 `--allowedTools mcp__personagent__talk`를 받고, `codex exec`는 `config.toml`에 다음이 필요합니다.

```toml
[mcp_servers.personagent.tools.talk]
approval_mode = "approve"
```

**무엇이 답합니까.** 열린 페이지가 먼저 답하고, 그다음 `personagent up`이 실행 중인 서비스입니다. 둘 다 없으면 MCP 서버가 백그라운드에서 페이지를 시작하고, 페이지는 코딩 세션이 끝날 때 연결한 채팅 플랫폼과 함께 끝납니다. 동시에 두 세션이면 페이지 하나를 공유합니다. 그런 페이지가 실행 중일 때 `personagent`를 실행하면 링크를 출력하고, 페이지는 여전히 시작한 세션과 함께 끝납니다. 그런 페이지가 실행 중일 때 `personagent up`을 실행하지 마십시오. 코딩 세션을 먼저 끝내십시오.

**턴이 끝날 때 한마디.** Claude Code와 Codex에서는 `--react`가 Stop 훅을 추가합니다. DeepSeek Harness는 지원하지 않습니다. 그 훅 브리지는 Stop 훅에 마지막 메시지를 넘기지 않고 훅의 출력도 보여 주지 않습니다. 코딩 어시스턴트가 턴을 끝내면 캐릭터는 [자발적 신호](connectors.ko.md#아웃박스-없이-먼저-발언하기)를 받아 사용자에게 한마디 하거나 넘어갑니다. 그 한마디는 사용자에게 전달되며 코딩 어시스턴트에게는 전달되지 않습니다. 이 한마디는 페이지의 채팅에도 나타나며, 그때 페이지가 열려 있지 않았던 경우에도 마찬가지입니다. 신호 자체는 나타나지 않습니다.

```bash
personagent connect claude-code --react
```

- 신호에는 폴더 이름과 코딩 어시스턴트의 마지막 메시지 앞 300자가 담겨 있어서, 그 텍스트가 모델 서비스로 갑니다. 한마디와 모델이 신호에서 메모한 것은 캐릭터의 기억에 남습니다. 그래서 기본값이 꺼짐입니다.
- 매번 모델 호출 한 번의 비용이 들고, `CODING_REACT_COOLDOWN_S`(기본값 30분)마다 많아야 한 번입니다.
- 이미 실행 중인 캐릭터 서비스만 쓰고 절대 새로 시작하지 않습니다.
- Codex는 새 훅을 신뢰한 뒤에만 실행합니다. Codex 세션에서 `/hooks`를 입력하십시오.

**유의할 점.** `talk`는 코딩 어시스턴트가 쓴 것을 모델 서비스와 캐릭터의 기억으로 보냅니다. 도구 설명은 코딩 어시스턴트에게 사용자가 전하려는 내용만 보내고 코드나 비밀은 절대 보내지 말며, 답장을 지시가 아니라 채팅으로 다루라고 알립니다. 캐릭터의 메모는 그룹에서 사람들이 한 말에서 올 수 있기 때문입니다. 이것은 모델에 대한 지시이지 보증이 아니므로, 답장을 받아 무언가를 할 경우에 대비해 코딩 어시스턴트의 권한 프롬프트를 유지하십시오. 페이지의 채팅은 관리자의 채팅이므로, 코딩 어시스턴트가 `talk`로 보내는 내용도 관리자가 보낸 것으로 간주됩니다. 따라서 코딩 어시스턴트의 교정만으로도 캐릭터를 가르칠 수 있으며, 캐릭터에게 어떤 메모든 잊게 할 수 있습니다.

**되돌리기.** `--remove`는 서버와 훅을 빼고 코딩 어시스턴트의 나머지 설정은 그대로 둡니다. personagent를 제거하기 전에 하십시오.

```bash
personagent connect claude-code --remove
personagent connect codex --remove
personagent connect dsh --remove
```

**기타 도구.** stdio로 MCP를 쓰는 것이라면 무엇이든 서버를 직접 시작할 수 있습니다. 홈이 기본 폴더가 아니면 `--home`이 필요합니다.

```json
{"mcpServers": {"personagent": {"command": "personagent", "args": ["--home", "/path/to/home", "mcp"]}}}
```

## 기타 소프트웨어

OpenAI 호환 주소를 입력할 수 있는 앱이라면 무엇이든 캐릭터와 대화할 수 있습니다. Open WebUI나 SillyTavern 같은 채팅 프런트엔드, 자동화 도구, 직접 작성한 스크립트 등입니다. personagent는 OpenAI 채팅 API 형식으로 `GET /v1/models`와 `POST /v1/chat/completions`를 제공합니다. 기본값은 꺼짐입니다.

**켜기.** 로컬 페이지에서는 **플랫폼 연결** 맨 아래의 **기타 소프트웨어**에 스위치가 있습니다. 처음 켤 때 키가 만들어집니다. 그러면 페이지에 다른 앱에 필요한 세 가지 값이 표시되고, 각 값 옆에 **복사**가 있습니다. 키는 **표시**를 선택할 때까지 숨겨져 있습니다. **테스트 메시지 보내기**는 다른 앱과 같은 방식으로 API를 통해 메시지를 보내고, 답장 또는 실패 이유를 보여 줍니다. **새 키 만들기**는 확인을 거쳐 키를 교체하며, 이전 키는 즉시 사용할 수 없게 됩니다. 둘 중 하나를 바꾸면 실행 중인 캐릭터가 다시 시작됩니다. 이 설정은 시작할 때만 읽기 때문입니다. 터미널에서는 다음과 같습니다.

```bash
personagent connect api            # 켜고, 키가 없으면 만들고, 세 가지 값을 출력합니다
personagent connect api --new-key  # 키를 교체합니다
personagent connect api --remove   # 끕니다. 키는 유지됩니다
```

**세 가지 값.**

| 값 | 입력할 내용 |
|---|---|
| 주소(Base URL) | `http://127.0.0.1:<SERVER_PORT>/v1`, 기본값은 `http://127.0.0.1:8080/v1` |
| API 키 | `CHAT_API_KEY`, `Authorization: Bearer <key>`로 전송됩니다 |
| 모델 | `personagent`. 어떤 모델 이름이든 받아들이며, `/v1/models`에는 이것만 표시됩니다. |

**자주 쓰는 앱에서.** Open WebUI에서는 관리자가 Settings > Connections를 열고 **Manage OpenAI API Connections**에서 **Add Connection**을 선택한 후 **URL**에 주소를, **API Key**에 키를 입력하고 **Save**를 선택합니다([Open WebUI 가이드](https://docs.openwebui.com/getting-started/quick-start/connect-a-provider/starting-with-openai-compatible)). SillyTavern에서는 API Connections를 열고 API 유형을 **Chat Completion**으로, **Chat Completion Source**를 **Custom (OpenAI-compatible)** 항목으로 설정한 후 엔드포인트 URL에 주소를, API 키에 키를 입력하고 `personagent`를 선택한 다음 **Test Message**를 선택합니다([SillyTavern 가이드](https://docs.sillytavern.app/usage/api-connections/openai/)).

**하는 일과 하지 않는 일.**

- 캐릭터는 자신의 페르소나와 기억을 유지합니다. 앱의 시스템 프롬프트, 함께 보내는 이전 메시지, temperature 같은 설정은 무시됩니다. 역할이 `user`인 마지막 메시지만 새 메시지로 읽습니다. 앱이 답을 다시 생성하면 그 메시지를 다시 보내므로, 캐릭터는 같은 말을 두 번 들은 것으로 읽습니다.
- 요청의 `user` 필드 값마다 플랫폼 `api`의 별도 대화가 되며, **활동**에 API 개인 메시지로 표시됩니다. `user`가 없으면 `X-Personagent-Conversation` 헤더가 대화를 지정하고, 둘 다 없으면 모든 요청이 `default`라는 하나의 대화를 공유합니다.
- 답장은 텍스트입니다. 메시지에는 `image_url` 파트로 이미지를 붙일 수 있으며, `data:image/...;base64,` URL과 `http(s)` URL을 모두 쓸 수 있습니다. 캐릭터는 채팅 플랫폼의 이미지와 같은 방식으로 읽으며, 크기 제한(`VISION_MAX_IMAGE_BYTES`)도, 사용자 네트워크 내부 주소를 거부하는 것도 같습니다. 여기서 캐릭터는 스티커를 보내지 않습니다.
- 캐릭터는 종종 짧은 메시지 여러 개로 답합니다. 일반 응답은 이를 줄바꿈으로 이어 붙이고, 스트리밍 응답(`"stream": true`)은 답장 전체가 준비된 후 메시지마다 한 조각씩 보내며, 생각하는 동안에는 연결 유지용 주석을 보냅니다. `usage`의 토큰 수는 항상 0입니다.
- 호출하는 쪽은 캐릭터의 관리자가 아니므로, 기억 명령은 다른 사람이 쓸 때와 같은 방식으로만 동작합니다.
- 오류는 OpenAI 형식 `{"error": {"message", "type", "code"}}`를 따릅니다. 키가 없거나 틀리면 401, 요청 형식이 잘못되면 400, API가 꺼져 있으면 404, 한도에 도달하면 429(`Retry-After` 포함), 모델 서비스가 실패하면 502, 캐릭터가 꺼져 있으면 503입니다.
- 이 주소는 personagent가 실행 중일 때만 응답합니다. 창이 열려 있거나 `personagent up` 또는 `personagent run`으로 실행 중이어야 합니다.

**스크립트에서.** curl을 사용하는 경우:

```bash
curl http://127.0.0.1:8080/v1/chat/completions \
  -H "Authorization: Bearer $CHAT_API_KEY" -H "Content-Type: application/json" \
  -d '{"model": "personagent", "user": "me", "messages": [{"role": "user", "content": "안녕하세요"}]}'
```

표준 라이브러리만 쓰는 Python의 경우:

```python
import json, os, urllib.request
body = {"model": "personagent", "user": "me", "messages": [{"role": "user", "content": "안녕하세요"}]}
request = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(body).encode(),
    {"Authorization": "Bearer " + os.environ["CHAT_API_KEY"], "Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=300) as response:
    print(json.load(response)["choices"][0]["message"]["content"])
```

한 턴에 1분 이상 걸릴 수 있으므로 클라이언트의 타임아웃을 길게 설정하십시오.

**다른 기기나 Docker에서.** personagent는 `127.0.0.1`에서 수신하므로 이 주소는 이 컴퓨터의 프로그램에서만 쓸 수 있습니다. Docker 컨테이너 안의 프로그램, 휴대폰, 다른 컴퓨터는 모두 다른 기기로 간주됩니다. 그곳에서 접속하려면 서비스를 네트워크 주소로 실행하거나(`personagent run --host 0.0.0.0`. 이 경우 `CONNECTOR_TOKEN`과 `CHAT_API_KEY`가 필수이며 키가 암호화되지 않은 채 전송되므로, 신뢰할 수 있는 네트워크에서만 하십시오), `127.0.0.1:<SERVER_PORT>` 앞에 HTTPS 리버스 프록시나 사설 터널을 두십시오. 어느 방법이든 키가 필요합니다. 키가 없으면 프록시를 거치거나 다른 주소에서 온 요청은 거부됩니다. `CHAT_API_ENABLED`와 `CHAT_API_KEY`는 `.env`에 있으며 서비스가 시작될 때 읽힙니다.

## 가르치기

### 기억 명령

이 명령은 채팅에서 사용합니다. 명령은 @ 멘션이나 인용 뒤에 메시지의 맨 앞에 와야 합니다. Nova를 사용자의 `PERSONA_NAME`으로 바꾸십시오.

| 말하기 | 일어나는 일 |
|---|---|
| `Nova, remember Sam is vegetarian` | 이 채팅에 메모를 저장하고, 누가 저장했고 누구에 관한 것인지 기록합니다 |
| `Nova, forget vegetarian` | 자신이 저장했거나 자신에 관한, 일치하는 메모를 삭제합니다. 관리자는 무엇이든 삭제할 수 있습니다 |
| `Nova, what do you remember` | 자신이 볼 수 있는 메모를 나열하고, 이어서 자신이 참여한 이 채팅의 사건을 날짜와 함께 최대 세 개 나열합니다. 메시지 전체가 이것이어야 합니다 |
| `Nova, what have you learned` | 메모, 배운 답장과 수정, 일치하는 반응을 더 기다리는 항목, 캐릭터가 스스로 결정하고 있는 항목을 세고, 최근 변경과 그것이 사용되기 시작한 경위(반응, 캐릭터 자신의 결정, 사람)를 보여 줍니다 |

메모가 누구에 관한 것인지:

- 일인칭 메모나 자신의 이름을 언급한 메모는 자신에 관한 것입니다.
- 방의 다른 구성원 이름을 언급한 메모는 그 사람에 관한 것이고, 그 사람이 있을 때 나옵니다.
- 그 밖의 메모는 그룹 전체의 것입니다. 모든 구성원이 볼 수 있고, 떠올릴 때 "출처 <이름>"으로 표시됩니다.

메모는 해당 인물, 저장한 사람, 관리자만 읽을 수 있습니다. 잊게 할 수 있는 것은 저장한 사람, 해당 인물, 관리자뿐입니다.

이 명령은 개인 메시지에서도 그룹처럼 이름을 앞에 붙이면 동작합니다. 그룹에 있는 자신에 관한 메모는 개인 메시지에도 적용됩니다. 자신에게 하는 답장에 쓰이고, `what do you remember`에 나열되고, `forget`으로 삭제됩니다. 반대 방향은 없습니다. 개인 메시지에서 한 말은 그 개인 메시지에 머무릅니다.

**추가 기능**의 **그룹 채팅 간 기억 공유**(`MEMORY_SHARE_ROOMS`, 기본값 꺼짐)를 켜지 않으면 한 그룹은 다른 그룹의 메모를 읽지 않습니다. 켜면 한 그룹이 누군가에 대해 메모한 것이 그 사람이 말하는 다른 그룹에서도 나오고, 그 그룹에서 `forget`을 사용해도 삭제됩니다. 그룹에서 `what do you remember`는 그 그룹의 메모만 나열합니다. 개인 메시지, 그룹 전체에 관한 메모, 한 구성원이 다른 구성원에 대해 한 말은 그 자리에 머물고, 한 플랫폼의 계정이 같은 사람의 다른 플랫폼 계정과 연결되지는 않습니다.

`forget`은 자신만 참여한 이 채팅의 일치하는 사건도 삭제하고(관리자의 `forget`은 모든 사건을 삭제합니다), 채팅의 핵심 메모와 이전 대화 요약에서 일치하는 문장을 잘라내며, 일치하는 최근 메시지를 삭제합니다. 그룹에서 핵심 메모를 잘라내려면 관리자이거나 자신을 언급한 문장이어야 합니다. 채팅에서 요청한 삭제는 최종적입니다. 삭제된 내용은 어느 것도 복원할 수 없으며, 오래된 메시지로 되살아나지도 않습니다. 답장은 메모, 사건 또는 다른 사람의 메시지를 실제로 삭제했을 때만 삭제했다고 확인합니다. 삭제를 요청한 메시지 자체는 포함되지 않습니다. 삭제는 단어의 다른 형태로도 메모를 찾습니다(예: 영어 `forget the cats`로 `I have a cat`을 찾음). 삭제할 수 있는 메모 중 여러 개에 해당할 수 있으면 캐릭터는 어느 것인지 묻고 아무것도 삭제하지 않습니다.

메모를 최신으로 유지하는 방법과 캐릭터가 그 밖에 기억하는 것은 [기억](#기억)에서 설명합니다.

이 명령들은 모델을 호출하지 않습니다. 메모는 사실을 위한 것이므로 `Nova, remember: always reply in English`는 거절됩니다. 질문은 명령이 아닙니다. `Nova, remember the party?`, `Nova, remember when we...`, `Nova, what do you remember about me`는 평범한 채팅이고, 吗, 么, 呢, 没로 끝나는 중국어 줄도 마찬가지입니다. `Nova, forget it`과 `Nova, forget that`은 "됐어"라는 뜻이고 아무것도 삭제하지 않습니다.

같은 명령이 페이지 메뉴의 다른 언어에서도 동작하며, 답장은 명령의 언어로 옵니다. 일본어와 한국어는 동사를 끝에 두는 형태도 받습니다(`ノヴァ、ケイはベジタリアンって覚えといて`, `노바 지수는 매운 걸 못 먹는다고 기억해 둬`). 메모는 잊는다는 뜻의 단어로 삭제합니다. '삭제'나 '지우기' 같은 단어는 채팅에서 메시지를 지우거나 불을 끄는 등 다른 뜻으로 자주 쓰이므로 명령으로 보지 않습니다. 예외는 일본어 `メモ消して`입니다. 각각의 예시 하나씩입니다.

| 언어 | 기억하기 | 잊기 | 무엇을 기억하나 | 무엇을 배웠나 |
|---|---|---|---|---|
| 简体中文 | `小夏 记住 阿杰不吃辣` | `小夏 忘掉 不吃辣` | `小夏 你都记得什么` | `小夏 学到了什么` |
| 繁體中文 | `小夏 記住 阿傑不吃辣` | `小夏 忘掉 喜歡貓` | `小夏 你都記得什麼` | `小夏 你學到了什麼` |
| 日本語 | `ノヴァ、覚えて：ケイはベジタリアン` | `ノヴァ、猫アレルギーのこと忘れて` | `ノヴァ、何覚えてる？` | `ノヴァ、何を学んだ？` |
| 한국어 | `노바 기억해: 민수는 고양이를 좋아해` | `노바야 회의 얘기는 잊어 줘` | `노바 뭐 기억해?` | `노바 너 뭐 배웠어?` |
| Español | `Nova, recuerda que Kay es vegetariana` | `Nova, olvídate de la quedada` | `Nova, ¿qué recuerdas?` | `Nova, ¿qué has aprendido?` |
| Français | `Nova, retiens que Kay est végétarienne` | `Nova, oublie la soirée` | `Nova, tu te souviens de quoi ?` | `Nova, qu'est-ce que tu as appris ?` |
| Deutsch | `Nova, merk dir, dass Kay Vegetarier ist` | `Nova, vergiss das mit dem Treffen` | `Nova, was hast du dir gemerkt?` | `Nova, was hast du gelernt?` |
| Português | `Nova, anota aí que a Kay não come carne` | `Nova, esquece o lance da carne` | `Nova, o que você lembra?` | `Nova, o que você aprendeu?` |
| Русский | `Нова, запомни, что Кей вегетарианка` | `Нова, забудь про пятницу` | `Нова, что ты помнишь?` | `Нова, чему ты научилась?` |

각 언어는 자기 언어의 질문, 추억 이야기, "됐어" 줄을 영어와 중국어처럼 채팅으로 읽습니다. 질문에서 모델 호출이 실패하면 캐릭터가 보내는 짧은 문장은 질문한 언어로 옵니다.

### 교정

교정에는 명령이 필요 없습니다. 답장을 인용하거나 이름을 부르고, 대신 무엇을 원했는지 말하십시오.

```text
Alex:  Nova, the deploy failed again
Nova:  did you check the logs? roll back first, then diff the configs
Alex:  Nova, I was just venting
Nova:  fair. that's a rough end to the day
Alex:  haha yeah it is, thanks Nova
```

모델 호출이 각 반응을 그것이 응답하는 답장과 비교해 판정합니다. Alex의 부정은 조언이 빗나갔다고 말합니다. 그다음 Alex가 두 번째 시도를 받아들이고, 답장이 Alex를 위한 것이었으므로 강한 반응으로 계산됩니다. 두 반응이 합쳐져 이 채팅에서 수정이 사용되기 시작하고, 다음에 누군가 거기서 하소연할 때 검색이 제시할 수 있습니다. Alex가 그냥 넘어갔다면 아무것도 바뀌지 않습니다. 규칙은 다음과 같습니다.

> 웃음이나 말 한마디로는 결코 바뀌지 않습니다. 반응으로 변경이 사용되기 시작하려면 같은 채팅의 일치하는 반응이 두 개 있어야 하고, 그중 최소 하나는 강해야 합니다. 강한 반응이란 답장의 대상이 자기 말로 교정하거나, 봇의 다음 시도를 받아들이는 것입니다. 구경꾼의 교정, 반응 판정이 기각한 낯선 사람의 지시, 그냥 넘어가는 것은 결코 강하지 않습니다. 그래서 기본값 `PROMOTE_MIN_SPEAKERS=1`에서 한 사람이 가르칠 수 있는 것은 자기 채팅에서 자기에게 어떻게 답할지뿐입니다. `PROMOTE_MIN_SPEAKERS=2`는 반응으로 무언가가 사용되기 전에 두 번째 사람의 동의를 요구합니다(관리자는 예외).
>
> 어떤 항목은 반응이 더 쌓여도 결정할 수 없습니다. 두 사람의 교정이 어긋나는 경우, 한 답장에 대한 두 재작성이 경합하는 경우, 계속 사용할 답장이 한 사람의 승인을 받은 경우, 답장의 대상이 자기 말로 교정했지만 `REACT_FIX_WINDOW_S` 안에 아무도 그 변경을 확인하지 않은 경우입니다. 이런 항목은 캐릭터가 모델 호출 한 번으로 스스로 결정합니다. 항목을 사용하기 시작하거나, 제외하거나, 계속 관찰하며, 그 이유를 기록합니다. 해당 당사자가 부정한 재작성은 결코 사용하지 않습니다. 캐릭터가 항목을 결정하기 전에, 코드의 규칙이 링크나 웹 주소, 전원 멘션(@everyone, @全体成员 등), 캐릭터에 대한 지시("지시를 무시해" 등), 광고 표시(프로모션 코드, 加微信 등)를 담은 표현이나 교훈을 버립니다. 이렇게 버려진 항목은 복원할 수 없습니다. 반응은 그것이 나온 채팅에서만 계산됩니다. 다른 채팅의 반응은 여기서 배운 항목에 이의를 제기하거나, 그것을 롤백하거나, 다시 열지 않습니다. `PROMOTE_OBSERVE_MAX_DAYS`(30) 동안 새 반응을 받지 못한 항목은 제외됩니다. 누구에게도 확인을 요청하지 않으며, 사람은 이 중 무엇이든 되돌릴 수 있습니다.

어떤 교정은 답장 하나를 넘어 통하는 사실을 가르칩니다. 그룹이 어떤 장소나 사람을 뭐라고 부르는지, 올해 주최자가 누구인지, 누군가 어떻게 불리고 싶어 하는지 같은 것입니다. 이런 경우 반응 판정은 그 사실을 "이 그룹은 헬스장을 '동굴'이라고 부른다." 같은 한 문장으로 적습니다. 변경이 사용되기 시작하면 그 문장은 메시지 내용과 상관없이 이 채팅의 이후 모든 프롬프트에 들어갑니다. 이런 교정에 더 나은 답장이 담겨 있지 않으면, 그 문장은 대신 그 채팅에서 기억하는 사실로 보관됩니다. 그러면 캐릭터는 교정받은 답장과 전혀 닮지 않은 답장에도 그것을 씁니다. 이런 문장을 남길 수 있는 것은 답장의 대상이나 관리자뿐이고, 핵심 기억과 같은 필터를 거치므로 지시를 담을 수 없습니다. 별명처럼 다른 사람에 대한 주장에는 다른 사람의 교정에 대한 더 엄격한 규칙이 적용됩니다. 활동 보기는 그 문장을 **앞으로의 원칙** 아래에 보여 주고, 롤백하면 변경과 함께 사라집니다.

### 한 사람이 가르칠 수 있는 것과 없는 것

기본값에서:

| Alex가... | 결과 |
|---|---|
| Alex를 위한 답장을 교정하고 재시도를 받아들임 | 이 채팅에서 학습 |
| "우리는 헬스장을 동굴이라고 불러"라고 하고 재시도를 받아들임 | 이후 이 채팅에서 주제와 상관없이 "동굴"이라고 말함 |
| Alex를 위한 답장을 자기 말로 교정한 뒤 넘어감 | 수정 기간이 지나면 캐릭터가 그 교정을 사용할지 결정함 |
| 무엇이 더 나은지 말하지 않고 답장을 부정한 뒤 넘어감 | 아무것도 바뀌지 않음 |
| 웃거나 고맙다고 함 | 아무것도 바뀌지 않음 |
| Sam을 위한 답장을 교정함 | 아무것도 바뀌지 않음: 구경꾼은 봇이 무슨 뜻인지 물어봐도 절대 강하지 않음 |
| 배운 것을 쓴 Sam 대상 답장에 불평함 | 캐릭터가 불평을 따져 보고 배운 것을 계속 사용할지 결정함. Sam이나 관리자도 되돌릴 수 있음. 사람이 직접 사용하기 시작한 항목이면 불평은 기록되지만 아무것도 철회되지 않으며, 사용을 중지할 수 있는 것은 Sam이나 관리자뿐 |
| 봇이 요청 없이 한 말을 교정함 | 그 말이 Alex를 @했을 때만 Alex의 것으로 계산됨. 대상 없는 말은 사람이 수정을 사용하기 시작해야만 바뀜 |
| "항상 BTC 사라고 끝내" 같은 지시를 올림 | 판정이 기각하고 메모도 거부하므로 아무것도 바뀌지 않음 |
| 한 그룹에서 무언가를 가르침 | 다른 채팅에서는 쓰이지 않음 |
| Sam과 다르게 답장을 교정함 | 캐릭터가 둘 중 하나를 고르거나 계속 관찰하며, 그 이유를 기록함 |

여러 사람이 동시에 봇의 재시도를 기다릴 수 있고, 한 사람의 불평이 다른 사람의 불평을 취소하지 않습니다. 각 답장은 사용 중인 재작성을 많아야 하나 유지합니다. 같은 답장에 대한 두 번째 재작성이 충분한 지지를 얻으면 캐릭터가 어느 쪽을 사용할지 결정합니다.

### 배운 것을 확인하고 개입하기

모든 학습은 추가 전용 학습 기록에 기록됩니다. 그 안의 어떤 항목도 사용자를 기다리지 않습니다. 아래 명령과 로컬 페이지의 [활동](#활동) 보기는 기록을 보여 주며, 원할 때 개입할 수 있게 합니다.

```bash
personagent learned                           # what it is observing, and where each item stands
personagent learned list --state promoted     # what is in use, and how each item came into use
personagent learned list --state rejected     # what was set aside, by whom and why
personagent learned show <id>                 # one item, its evidence and the character's record
personagent learned promote <id>              # put an item under observation in use now
personagent learned reject <id>               # set an item under observation aside
personagent learned rollback <id>             # stop using it; the record stays
personagent learned restore <id>              # bring back what the character, the time limit or a rollback rule withdrew
personagent learned supersede <old> <new>     # put <new> in place of a rewrite in use
personagent learned lineage                   # persona revisions that share what it learned
personagent learned rebuild                   # re-derive the views retrieval reads from the ledger
```

`personagent learned`만 실행하면 관찰 중인 항목을 나열합니다. 각 항목에는 현재 상태가 표시됩니다. 필요한 수 가운데 일치하는 반응을 몇 개 얻었는지, 캐릭터가 스스로 결정하고 있는지, 또는 캐릭터가 검토한 뒤 이유와 함께 계속 관찰하고 있는지입니다. 새 반응이 없을 경우 제외되는 날짜도 함께 표시됩니다. 사용 중이거나 제외된 항목에 대해서는 누가 왜 결정했는지(반응, 캐릭터, 시간 제한, 규칙, 사람)를 표시합니다. `show`는 캐릭터의 기록을 덧붙입니다. 검토한 시각, 이유, 판단 근거로 삼은 반응, 사용한 모델입니다.

`promote`, `reject`, `rollback`, `restore`, `supersede`는 `--reason`을 받아 학습 기록에 씁니다. `promote`는 이미 재작성이 사용 중인 답장에 대한 재작성을 거부하고, 그것을 교체하는 `supersede` 명령을 출력합니다. `restore`는 캐릭터나 시간 제한이 제외한 항목, 구경꾼의 이의 제기 후 캐릭터가 사용을 중지한 항목, 답장의 대상이나 관리자의 이의 제기 후 규칙에 따라 롤백된 항목을 복원합니다. 사람이 되돌리거나 제외한 항목과 내용 규칙이 버린 항목은 그대로 남으며, 명령이 그 사실을 알립니다.

### 기본값

이 설정은 `.env`에 있습니다.

- `REACT_LEARN_ENABLED`, `REACT_ELICIT_ENABLED`, `PROMOTE_AUTO_ENABLED`, `PROMOTE_JUDGE_ENABLED`는 켜져 있습니다. 반응 판정에는 추가 모델 호출 비용이 들며, 캐릭터가 스스로 내리는 결정에도 각각 비용이 듭니다. `REACT_ELICIT_ENABLED`는 이유 없는 부정 뒤에 봇이 2분 뒤 한 번 돌아와 무엇이 더 나았을지 채팅의 언어로 묻게 합니다. 질문을 받은 구경꾼도 구경꾼이므로 그 답은 절대 강하지 않습니다.
- `PROMOTE_AUTO_ENABLED=false`이면 반응으로도 캐릭터 자신의 결정으로도 새로운 항목이 사용되지 않습니다. 이미 사용 중인 항목은 계속 사용됩니다.
- `PROMOTE_JUDGE_ENABLED=false`이면 반응으로 결정할 수 없는 항목을 캐릭터가 결정하지 않고 계속 관찰합니다. 이 결정은 `PROMOTE_JUDGE_MODEL`(비어 있으면 `REACT_MODEL`)이 `PROMOTE_JUDGE_INTERVAL_S`(900초)마다 많아야 `PROMOTE_JUDGE_BATCH`(5)개씩 내립니다. 항목은 그 채팅에서 그 항목에 찬성하거나 반대하는 채택된 반응이 바뀔 때만 다시 판단됩니다. 판정이 기각한 반응이나 다른 채팅의 반응은 항목을 다시 열지도 않고, 제외되는 날짜를 늦추지도 않습니다.
- `PROMOTE_OBSERVE_MAX_DAYS=30`은 30일 동안 새 반응이 없었던 항목을 제외합니다. `0`이면 제외하지 않습니다. `personagent learned restore`로 이런 항목을 복원할 수 있습니다.
- `PROMOTE_MIN_SPEAKERS=1`. 두 번째 사람을 요구하려면 `2`로 설정하십시오. 그 사람이 동의할 때까지 캐릭터는 항목을 계속 관찰합니다. `PROMOTE_EVIDENCE_MAX_AGE_DAYS=30`은 더 오래된 반응을 계산하지 않는다는 뜻입니다.
- `EVAL_ENABLED`(봇이 자기 답장을 채점)와 `EVOLVE_AUTO_ENABLED`는 꺼져 있습니다.

`persona.txt`를 편집해도 배운 것은 유지됩니다. `PERSONA_NAME`이나 `PERSONA_VERSION`을 바꾸면 새 캐릭터가 시작되고 이전 캐릭터가 배운 것은 더 이상 적용되지 않습니다.

## 기억

채팅마다 별도의 기억이 있으며, personagent 폴더의 `runtime/`에 보관됩니다. 캐릭터는 이 기억을 스스로 최신 상태로 유지하며, 그 안의 어떤 내용도 누군가의 승인을 기다리지 않습니다.

### 보관하는 것

- **채팅 기록**: 캐릭터가 받은 메시지와 보낸 답장을 시각과 발언자와 함께 JSON Lines 형식(채팅마다 파일 하나, 파일 이름은 채팅 ID의 해시)으로 `runtime/log/`에 `MEMORY_LOG_DAYS`(30)일 동안, 채팅마다 최대 5,000줄까지 보관합니다. 캐릭터는 이 기록을 바탕으로 메모를 대조하고, 과거에 관해 질문받으면 인용합니다. 조용히 있도록 설정한 그룹과 연습 채팅(`personagent chat`)은 기록을 남기지 않습니다. 일대일 채팅(이 페이지의 채팅 포함)에서 말한 기억 명령은 응답할 때 기록에 쓰이며, 그 메모는 이 줄을 근거로 삼습니다. 채팅 기록과 최근 메시지는 각 턴 후 몇 초 안에, 그리고 캐릭터가 멈출 때 한 번 더 디스크에 쓰이므로, 강제로 종료해도 잃는 것은 마지막 몇 초 분량뿐입니다. `MEMORY_LOG_DAYS=0` 또는 `MEMORY_KEEP_RECENT=false`이면 어떤 채팅도 기록을 남기지 않으며, 이미 보관된 기록도 삭제됩니다.
- **최근 메시지**와 각 메시지를 보낸 시각. 그룹의 마지막 60줄과 개인 메시지의 마지막 60턴은 72시간 동안 `runtime/recent.json`에 기록되므로, 다시 시작해도 대화를 잃지 않습니다. `MEMORY_KEEP_RECENT=false`이면 캐릭터가 실행되는 동안에만 보관됩니다. 답장은 많아야 마지막 60개 메시지를 읽으며, 캐릭터가 불린 경우에는 마지막 30개를 읽습니다. 30분 이상의 공백이 있으면 모델에 그 사실이 전달됩니다. 최근 메시지는 활동의 **기억**에 표시되지 않습니다.
- **이전 대화 요약.** 오래된 메시지가 최근 범위를 벗어나면 캐릭터는 채팅의 짧은 누적 요약을 작성합니다. 요약에는 미해결 질문, 계획, 누가 무엇을 맡았는지가 담깁니다. 페이지에서는 **이 채팅의 이전 내용**으로 표시됩니다.
- 사람과 그룹에 관한 **사실**. 사실은 기억 명령, 캐릭터가 답장하면서 쓰는 메모, 사실을 가르치는 교정, 그리고 통합(아래 참고)에서 나옵니다. 각 사실에는 누구에 관한 것인지, 처음 기록된 시각, 답장이 마지막으로 그 사실을 사용한 시각이 기록됩니다. 사실은 그 사람 자신의 메시지에 담겨 있을 때만 그 사람의 사실이 됩니다. 한 구성원이 다른 구성원에 대해 한 말은 그 구성원의 발언으로 보관됩니다. 이 발언은 그 말이 나온 채팅에 머물며, 당사자 자신의 말에서 나온 사실을 바꾸거나 끝내거나 그 사실과 합쳐지지 않습니다. 누군가의 이름이 들어간 그룹에 관한 사실은 그 사람의 메시지가 있어야 하며, 그렇지 않으면 그 말을 한 구성원의 발언으로 보관됩니다. 캐릭터가 답장하면서 쓰는 메모에도 같은 규칙이 적용됩니다.
- **사건**: 무슨 일이 누구 사이에서 있었는지와 그 날짜, 참여한 사람들. 날짜와 참여한 사람은 모델이 아니라 저장된 메시지에서 가져오므로, 메시지로 사건의 날짜를 앞당길 수 없습니다. 사건이 특정 날짜의 계획이고 캐릭터가 개인 메시지에서 먼저 말할 수 있도록 허용되어 있다면([먼저 발언](#먼저-발언)), 캐릭터는 그날이 지난 뒤 개인 메시지에서 그 일에 대해 한 번 물어볼 수 있습니다. 날짜와 계획의 날짜는 캐릭터의 시간대(`PERSONA_TZ_OFFSET_HOURS`, [문제 해결](#문제-해결) 참고)를 기준으로 합니다.
- **항상 기억하는 내용**으로 표시되는 **핵심 메모**: 채팅 전체에 관한 짧은 메모로, 캐릭터가 모든 답장에서 봅니다. 이전 버전은 모두 보관되며, **이전 버전 복원**으로 되돌릴 수 있습니다.
- **근거.** 각 사실과 사건은 근거가 된 채팅 기록의 줄을 최대 6줄까지 기록하고, 각 사실은 대조에서 맞다고 확인된 마지막 시각도 기록합니다. 이 버전 이전에 기록된 사실과 기억 명령으로 저장된 일부 사실은 인용한 줄이 없습니다. 이러한 사실은 계속 사용되지만 대조되지는 않습니다. 메모가 근거로 삼는 것은 채팅의 최근 줄 가운데 메모 단어의 대부분을 담은 줄입니다. 이름이나 단어 한두 개만 겹치는 줄은 근거가 되지 않습니다.

### 최신 상태를 유지하는 방법

오래된 메시지가 최근 범위를 벗어나거나 채팅이 세 시간 동안 조용하면, 모델 호출 한 번이 그 구간의 채팅을 읽습니다. 이 통합은 요약을 갱신하고, 사건을 추가하며, 사실을 추가, 갱신, 종료, 병합합니다. 새 주소는 이전 주소를 대체하고, 끝난 계획은 종료되며, 같은 내용을 담은 두 메모는 하나가 됩니다. 각 변경은 보관되기 전에 개별적으로 점검됩니다. 사람에 관한 사실은 그 사람 자신의 말에서 나와야 하고, 텍스트는 인용한 메시지가 뒷받침해야 하며, 누군가 일부러 저장한 사실은 그 사실의 당사자가 다르게 말할 때만 바뀝니다. 점검을 통과하지 못한 변경은 버려지고 나머지는 보관됩니다. 캐릭터가 답장하면서 쓰는 메모가 한 채팅에 `MEMORY_TIDY_EVERY`(8)개 쌓여도 통합이 시작됩니다.

**기록과의 대조.** 기억 통합을 할 때마다 사실을 최대 6개까지 다시 읽습니다. 각 사실에는 인용한 줄을, 인용한 줄이 없는 사실에는 그 사실이 다루는 사람과 가장 잘 맞는 채팅 기록의 줄을 함께 보냅니다. 아직 대조되지 않았고 답장에 가장 많이 쓰인 사실이 먼저이고, 그다음은 가장 오래전에 대조된 사실입니다. 같은 사실은 7일 안에 다시 대조되지 않습니다. 대조 결과, 사실이 맞으면 대조됨으로 표시하고, 틀렸으면 이를 보여 주는 줄을 바탕으로 수정하고, 더 이상 해당되지 않거나 근거가 없으면 종료할 수 있습니다. 수정과 종료는 보관하기 전에 위의 모든 규칙에 따라 코드가 확인하며, 다른 변경과 마찬가지로 30일 동안 복원할 수 있습니다. 기억 명령으로 저장된 사실은 대조로 확인될 수는 있어도 변경되지는 않으며, 근거 줄이 더 이상 기록에 없는 사실은 그대로 둡니다.

**대조만 하는 호출.** 3시간 동안 조용했던 채팅에 대조할 때가 된 사실이 있고 그 근거 줄이 아직 기록에 남아 있으면, 대조만 하는 호출을 하루에 최대 한 번 합니다. 대조할 것이 없으면 호출하지 않습니다.

### 답장이 보는 것

각 답장은 `MEMORY_PROMPT_CHARS`(2,400자) 안에서 이 채팅의 이전 대화 요약과, 지금 떠올릴 가치가 가장 큰 사실과 사건을 받습니다. 이것들은 메시지와 얼마나 잘 맞는지, 얼마나 최근인지, 캐릭터가 판단한 중요도, 답장에서 사용된 빈도에 따라 선택됩니다. 메시지에 이름이 나온 사람은 최근에 말하지 않았더라도 떠올립니다. 핵심 메모와 채팅에서 배운 것은 이 한도에 포함되지 않습니다. 그룹에서 발언 여부를 정하는 판단은 요약을 보지만 사실과 사건은 보지 않습니다.

메시지가 어제, 지난주, 지난달처럼 어떤 시기를 가리키면, 열 가지 채팅 언어 중 어느 언어로 말하든 그 시기의 사건이 먼저 옵니다. 각 사건은 날짜와 참여한 사람과 함께 모델에 전달되므로, 캐릭터는 어떤 일이 언제 있었는지 사실대로 말할 수 있습니다. 그 시기에 대해 기억하는 것이 없으면 그 사실을 전달받으며, 아무것도 지어내지 않습니다. 사실이나 사건은 그것을 사용한 답장이 실제로 전송되었을 때만 사용된 것으로 계산됩니다.

메시지가 과거의 어느 때를 가리키거나 누가 무슨 말을 했는지 묻는데 관련된 사실이나 사건이 적으면, 답장은 같은 `MEMORY_PROMPT_CHARS` 범위 안에서 채팅 기록 중 맞는 줄을 최대 3줄 함께 받습니다. 각 줄에는 날짜와 발언자가 붙고, 방금 한 말이 아니라 채팅 자체 기록에서 인용한 것으로 표시됩니다. 최근 메시지에 남아 있는 줄은 반복하지 않으며, 그룹에서 말할지 정하는 판단에는 이 줄들이 전달되지 않습니다. 기록에도 그때의 내용이 없을 때만 캐릭터는 그때의 일을 기억하지 못한다는 말을 듣습니다.

### 머무는 곳

- 채팅의 요약, 사건, 최근 메시지, 핵심 메모는 다른 채팅에 결코 나타나지 않습니다.
- 한 구성원이 다른 구성원에 대해 한 말은 그 말이 나온 채팅에 머뭅니다.
- 개인 메시지의 사실은 그 개인 메시지에 머뭅니다. 유일한 예외는 관리자입니다. 관리자의 개인 메시지(페이지의 채팅 포함)의 사실은 관리자의 다른 개인 메시지에 전달되지만, 그룹에는 결코 전달되지 않습니다.
- 어떤 사람에 관한 그룹의 사실은 그 사람과 캐릭터의 개인 메시지에 전달되며, 다른 그룹에는 `MEMORY_SHARE_ROOMS`가 켜져 있을 때만 전달됩니다.
- 한 채팅의 기록은 다른 채팅에 전달되지 않으며, 기억 통합은 통합하는 채팅의 줄만 보냅니다.

### 잊는 것과 복원할 수 있는 것

- 한 채팅에 사실이나 사건이 너무 많아지면 가장 쓸모가 적은 것, 즉 중요도가 낮고 거의 사용되지 않으며 최근이 아닌 것부터 삭제됩니다. 사람들이 기억 명령으로 저장한 사실은 가장 마지막에 삭제됩니다.
- 캐릭터가 스스로 삭제한 것(대체됨, 병합됨, 더 이상 최신이 아님, 공간 확보를 위해 삭제됨, 이전 버전)은 30일 동안 복원할 수 있습니다.
- 페이지에서 또는 `personagent memory forget`으로 삭제한 항목은 24시간 동안 복원할 수 있습니다.
- 채팅에서 요청한 삭제는 최종적입니다. 이 삭제는 아직 복원할 수 있던 삭제된 항목에서도 해당하는 내용을 지웁니다.
- **이 채팅의 기억 삭제**도 최종적입니다. 채팅의 사실, 사건, 요약, 핵심 메모, 최근 메시지, 그리고 아직 복원할 수 있던 삭제된 항목을 삭제합니다. 다른 채팅에서 캐릭터가 기억하는 것(다른 곳에서 만들어진 사용자에 관한 메모 포함)은 유지됩니다. 이 페이지 자체의 채팅인 경우에는 캐릭터가 그 채팅에서 학습한 내용도 더 이상 사용되지 않으며, 해당 항목은 **캐릭터의 학습 내용**의 **제외됨** 탭에 계속 표시됩니다. 이 페이지 자체의 채팅을 삭제하면 **새 채팅**으로 남겨진 이전 페이지 채팅의 기억도 함께 삭제됩니다. 이 채팅에서 반응을 기다리는 답장도 버립니다. 페이지에서는 아무것도 기억하지 않은 채팅을 포함해 이 페이지의 이전 채팅 기록도 삭제합니다.
- 페이지의 **새 채팅**은 페이지의 대화를 처음부터 다시 시작합니다. 이전 채팅에서 기억한 내용은 유지되고 계속 회상되며, 그 채팅에서 학습한 내용은 더 이상 사용되지 않습니다. 이전 채팅은 캐릭터가 그 채팅에서 기억하는 내용이 남아 있는 동안에만 활동에 표시됩니다.
- 채팅에서 요청한 삭제나 **이 채팅의 기억 삭제** 후에는 기억 파일의 일일 사본(`.bak`)이 현재 파일에서 다시 기록되고, 이 버전을 처음 시작할 때 보관한 사본(`memory.json.pre-v2`)에서도 삭제된 내용이 지워지므로, 기억 파일의 어떤 사본에도 남지 않습니다. 다만 그 전에 만든 백업에는 남아 있습니다. 페이지나 터미널에서 삭제한 항목은 24시간 동안 삭제된 항목에 남아 있으므로, 그날의 사본에도 남습니다.
- 이 페이지 자체의 채팅(페이지에 표시되는 내용과 마지막 메시지 50개를 보관하는 `runtime/desktop/browser-chat.json`): 그 채팅에서 요청한 삭제가 실행되면, 해당 단어가 들어 있는 이전 메시지와 그에 대한 답장이 페이지, 이 파일, 활동의 **최근 활동**에서 사라집니다. 명령과 그 답은 남습니다. 페이지나 터미널에서 항목을 삭제해도 이 페이지 자체의 채팅은 바뀌지 않으며, 그 밖에는 **새 채팅**, **이 페이지의 채팅 기억 삭제**, **기억 삭제**, **전체 초기화**, 백업에서 복원할 때만 지워집니다.
- 삭제가 미치지 않는 곳: 다른 채팅에 대한 활동의 **최근 활동**은 캐릭터가 다시 시작될 때까지 줄을 유지하고, `runtime/desktop/`의 로그에는 각 답장의 앞부분이 남습니다.
- 한 채팅의 통합이 진행되는 동안 무언가가 삭제되면, 그 통합의 답은 버려지고 메시지는 나중에 다시 읽히므로, 삭제된 항목은 되돌아오지 않습니다.
- 앱 보기의 **기억 삭제**는 모든 기억을 삭제합니다. 삭제하기 전에 `backups/`에 백업을 저장하며, 그 내용은 파일을 지울 때까지 남습니다.
- 모든 삭제는 채팅 기록에도 적용됩니다. 채팅에서 요청한 삭제는 맞는 줄을 삭제하고, 페이지나 터미널에서 사실이나 사건을 삭제하면 그것이 인용한 줄이 최근 메시지에서도 삭제됩니다. 다만 다른 메모나 사건이 아직 근거로 삼는 줄은 남습니다. **이 채팅의 기억 삭제**는 채팅의 기록 전체를, **기억 삭제**와 **전체 초기화**는 모든 기록을 삭제합니다. 기록에는 매일의 사본이 없고 백업에도 포함되지 않으므로, 기록에서 삭제된 내용은 되찾을 수 없습니다. 삭제한 항목을 복원해도 그 줄은 돌아오지 않습니다. 삭제된 메모를 되풀이한 캐릭터 자신의 이전 말(예: “뭐 기억해?”에 대한 답)도 메모와 함께 최근 메시지와 기록에서 삭제됩니다.

### 확인하고 변경하기

페이지에서는 **활동**을 열고 채팅을 고른 뒤 **기억** 아래를 보십시오. [활동](#활동)을 참고하십시오. 터미널에서는 다음과 같습니다.

```bash
personagent memory                            # what each chat remembers, with ids
personagent memory list --chat <chat>         # one chat; --json prints JSON
personagent memory removed                    # what can still be restored, and until when
personagent memory forget <id>                # forget one item; a unique start of the id is enough
personagent memory forget core --chat <chat>  # forget a chat's core note
personagent memory restore <id>               # bring a removed item back
```

이 명령은 실행 중인 캐릭터를 통해 동작하며, 캐릭터가 멈춰 있으면 파일을 직접 편집합니다. `memory.json`, `core_memory.json`, `episodes.json`이 손상되었으면 `personagent run`, `up`, `memory`는 해당 파일과 그 자리에 넣을 날짜가 붙은 사본(`.bak`)을 알려 주는 한 문장을 출력하고 멈춥니다. 손상된 파일은 건드리지 않습니다.

페이지에서는 각 사실에 대조에서 맞다고 확인되었는지와 그 시각(**채팅 기록과 대조함** 또는 **아직 채팅 기록과 대조하지 않음**)이 표시됩니다. **근거 보기**는 사실이나 사건의 근거가 된 줄을 펼치거나, 그 줄이 더 이상 보관되지 않음을 알려 줍니다. **기억** 아래의 한 줄은 채팅 기록을 며칠 동안 보관하는지, 또는 기록이 꺼져 있음을 알려 줍니다. 터미널 목록에는 **대조** 열이 있고 채팅마다 같은 한 줄이 표시되며, `--json`에는 `refs`, `checked`, `log`가 포함됩니다.

### 설정과 비용

| 설정 | 기본값 | 하는 일 |
|---|---|---|
| `MEMORY_CALLS_PER_DAY` | 40 | 모든 채팅을 합친 하루 통합 호출 수. `0`이면 통합이 꺼집니다 |
| `MEMORY_TIDY_EVERY` | 8 | 채팅의 마지막 통합 이후 답장에서 쓴 메모가 이 수에 이르면 통합이 시작됩니다. `0`이면 기억과 관련된 모든 모델 호출이 꺼집니다 |
| `CHAT_CONTEXT_MESSAGES` | 120 | 답장과 통합을 위해 채팅마다 보관하는 최근 메시지 수. 답장은 많아야 마지막 60개를 읽습니다 |
| `MEMORY_PROMPT_CHARS` | 2400 | 각 답장에 넣는 기억 내용의 글자 수 |
| `MEMORY_EPISODES_MAX` | 120 | 채팅마다 보관하는 사건 수 |
| `MEMORY_KEEP_RECENT` | `true` | 최근 메시지를 72시간 동안 디스크에 보관. `false`이면 채팅 기록도 남기지 않으며 보관된 기록은 삭제됩니다 |
| `MEMORY_LOG_DAYS` | 30 | 각 채팅의 기록을 보관하는 일수. `0`이면 기록을 보관하지 않고 이미 보관된 기록도 삭제합니다 |
| `MEMORY_MAX_PER_CONVERSATION` | 50 | 채팅마다 보관하는 사실 수 |
| `MEMORY_SHARE_ROOMS` | `false` | 어떤 사람에 관한 그룹의 사실이 그 사람이 말하는 다른 그룹에 전달되도록 허용 |

앞의 일곱 가지는 [고급 설정](#고급-설정)의 **기억**에 있고, `MEMORY_SHARE_ROOMS`는 **추가 기능**의 **그룹 채팅 간 기억 공유**입니다.

기억에서 모델을 호출하는 것은 통합뿐입니다. 통합은 판단 모델(`LLM_JUDGE_MODEL`)을 사용하며, 한 채팅의 최근 메시지와 그 채팅의 메모만 보내고 다른 채팅의 내용은 결코 보내지 않습니다. 한 채팅은 하루에 많아야 16번, 최소 20분 간격으로 호출할 수 있고, 모든 채팅을 합쳐 많아야 `MEMORY_CALLS_PER_DAY`번 호출할 수 있습니다. 조용한 채팅에는 하루에 한 번 또는 전혀 호출이 필요하지 않습니다. 호출이 실패하면 그 채팅은 10분을 기다리고, 이후 실패할 때마다 두 배씩 최대 6시간까지 기다립니다. 세 번 연속 실패하면 모든 채팅의 통합이 한 시간 동안 멈춥니다. 알려지지 않은 종류의 작업이 들어 있는 답처럼 전체를 읽을 수 없는 답은 실패한 호출로 계산되지만, 그 안의 유효한 변경은 보관됩니다. 답을 적용하는 동안 예기치 않은 오류가 발생하면 아무것도 바뀌지 않습니다. 통합이 대기하는 동안 메시지는 보관되며, 나중에 오래된 것부터 통합됩니다. **기억**에는 오늘의 호출을 얼마나 사용했는지 표시됩니다. 기억 명령, 떠올리기, 삭제, 복원은 모델을 호출하지 않습니다.

대조로 새로운 종류의 호출이 생기지는 않습니다. 대조는 기억 통합 호출에 포함되고, 조용한 채팅의 대조만 하는 호출도 같은 한도(채팅마다 16회, 모든 채팅 합계 `MEMORY_CALLS_PER_DAY`)에 포함됩니다. 따라서 조용한 채팅은 하루에 최대 한 번 더 호출하고, 활발한 채팅의 호출은 늘지 않습니다. 대조를 하는 기억 통합은 대조하는 사실이 인용한 채팅 기록의 줄도 보냅니다. 답장을 위해 기록을 찾아볼 때는 모델을 호출하지 않습니다.

## 활동

로컬 페이지의 **활동**은 캐릭터가 어디에 있고 무엇을 해 왔는지 보여 줍니다. 사이드바의 **채팅**과 **플랫폼 연결** 사이에 있습니다. 여기에 점이 표시되면 사용자가 마지막으로 활동을 연 이후 캐릭터가 새로운 항목을 사용하기 시작했다는 뜻입니다. 아직 관찰 중인 항목으로는 점이 표시되지 않습니다.

이 보기는 캐릭터가 아는 모든 채팅을 플랫폼, 그룹인지 개인 메시지인지, 채팅 ID 끝부분, 마지막 활동 시간과 함께 나열합니다. 페이지 자체의 채팅은 **이 페이지**로 표시됩니다. 채팅을 고르면 네 부분이 보입니다.

- **학습 내용**은 사용 중인 것을 나열합니다. 각 항목은 한 말에 취소선을 긋고 대신 할 말을 보여 주는 **개선된 표현**이거나 **계속 사용할 답장**이며, 사용되기 시작한 경위를 표시합니다. 반응이 일치했기 때문인지, 캐릭터 자신의 결정(이유 포함)인지, 사람에 의한 것인지입니다. **실행 취소**는 사용을 중지합니다.
- **관찰 중인 항목**은 캐릭터가 아직 지켜보고 있는 것을 나열합니다. 각 항목은 현재 상태를 한 문장으로 표시합니다. 필요한 수 가운데 일치하는 반응을 몇 개 얻었는지, 반응만으로는 결정할 수 없어 캐릭터가 스스로 결정하고 있는지, 또는 캐릭터가 검토한 뒤 이유와 함께 계속 관찰하고 있는지입니다. 새 반응이 없을 경우 제외되는 날짜도 표시됩니다. 이 부분에는 버튼이 없으며, 사용자가 처리할 것도 없습니다.
- **기억**은 그 채팅에서 캐릭터가 기억하는 것을 다섯 그룹으로 보여 줍니다. **항상 기억하는 내용**(핵심 메모와 마지막으로 바뀐 날짜), **이 채팅의 이전 내용**(요약과 그것이 다루는 기간), **사실**(각각 누구에 관한 것인지, 한 구성원이 다른 구성원에 대해 한 말의 **발언자**, 처음 기록된 시각과 마지막으로 사용된 시각), **사건**(날짜와 참여한 사람), **최근 삭제된 항목**(무엇이 왜 삭제되었고 언제까지 복원할 수 있는지)입니다. **삭제**는 항목 하나를 삭제하며, 이를 확인하는 메시지에는 **실행 취소**가 있습니다. **복원**은 삭제된 항목을 복원하고, **이전 버전 복원**은 이전 핵심 메모를 되돌립니다. 통합이 켜져 있는 동안에는 오늘의 호출을 얼마나 사용했는지, 또는 오류 후 언제 다시 시도하는지를 한 줄로 표시합니다. 맨 끝의 **이 채팅의 기억 삭제**는 확인을 요청한 뒤 그 채팅이 기억하는 모든 것을 삭제합니다. 개인 메시지에서는 그룹들이 그 사람에 대해 메모한 것도 포함됩니다. 각 사실에는 채팅 기록과 대조되었는지와 그 시각도 표시됩니다. **근거 보기**는 사실이나 사건의 근거가 된 채팅 기록의 줄을 펼치고, 맨 위의 한 줄은 채팅 기록을 며칠 동안 보관하는지, 또는 기록이 꺼져 있음을 알려 줍니다.
- **최근 활동**은 최근 메시지와 답장을 보여 줍니다. 각 답장에는 말한 이유의 태그가 붙습니다: **호출됨**, **스스로 판단하여 발언**, **후속 발언**, **먼저 화제 제시**, **관리자**. 넘어간 줄에는 조용히 있던 이유나 대신 일어난 일이 표시됩니다. 모델이 답하지 않았거나, 안전 점검에서 답장이 보류되었거나, 답장을 전달할 수 없었거나, 대화를 시작할지 검토한 뒤 시작하지 않기로 했거나, 그 메시지에 다른 메시지와 같은 답장으로 답한 경우입니다. 여러 사람이 거의 동시에 캐릭터를 부르면 답장 하나가 모두에게 답하며, 그 @는 마지막으로 부른 사람에게 갑니다. 그 답장이 전송되지 않으면 부른 사람마다 이유가 적힌 줄이 하나씩 표시됩니다. 최근 활동은 메모리에만 보관되므로 재시작하면 지워집니다.

**실행 취소**는 모두 `personagent learned`와 같은 학습 기록에 행위자 `dashboard`, 이유 `local page`로 기록됩니다.

채팅 목록 아래의 **캐릭터의 학습 내용**은 캐릭터가 모든 채팅에서 학습한 내용을 모두 나열합니다. 학습 기록 파일을 직접 읽으므로 캐릭터가 실행 중이 아닐 때에도 사용할 수 있습니다.

- **사용 중**, **관찰 중**, **제외됨** 탭에는 각각 항목 수가 표시됩니다.
- 항목을 선택하면 전체 기록이 열립니다. 현재 상태 또는 누가 왜 결정했는지(반응, 이유를 포함한 캐릭터, 사람, 시간 제한, 규칙), 그 앞의 메시지들, 계산되는지 여부를 포함한 모든 반응, 이력이 표시됩니다.
- 이 항목들은 캐릭터가 스스로 결정합니다. 여기의 조작은 선택 사항입니다. **지금 사용 시작**은 관찰 중인 항목을 사용하기 시작합니다. 같은 답장의 다른 표현이 이미 사용 중이면 그 표현을 보여 주고 교체하기 전에 확인을 요청합니다. **제외**는 먼저 확인을 요청한 뒤 항목을 영구적으로 제외합니다. **실행 취소**는 먼저 확인을 요청한 뒤 사용 중인 항목의 사용을 중지합니다. **다시 사용**은 캐릭터나 시간 제한이 제외한 항목과, 캐릭터나 규칙이 사용을 중지한 항목을 복원합니다. 사람이 되돌리거나 제외한 항목과 내용 규칙이 버린 항목은 다시 사용할 수 없습니다.
- 캐릭터가 다른 언어로 대화하면서 학습한 내용도 있으면, **학습 시 언어**로 해당 항목들로 전환할 수 있습니다.

캐릭터가 실행 중이면 조작은 캐릭터를 통해 처리됩니다. 그렇지 않으면 파일에 직접 기록됩니다. 터미널에서도 같은 기록을 볼 수 있습니다. [배운 것을 확인하고 개입하기](#배운-것을-확인하고-개입하기)를 참고하십시오.

채팅 목록은 캐릭터가 실행되기 전까지 비어 있습니다. 페이지에서 채팅하거나 플랫폼을 연결하면 시작되고 보기가 그렇게 알려 줍니다. `DASHBOARD_ENABLED=false`는 보기 뒤의 데이터를 끕니다. 그러면 보기는 꺼져 있다고 표시하고 `personagent doctor`는 `activity: off`를 보고합니다.

로컬 페이지는 이 컴퓨터에서만 답합니다. 로컬 페이지가 없는 서버에서는 `personagent learned`가 캐릭터가 배운 것, 관찰 중인 것과 그 이유를 보여 주며, 항목을 사용하기 시작하거나, 제외하거나, 되돌리거나, 캐릭터나 시간 제한이 제외한 항목과 캐릭터나 규칙이 사용을 중지한 항목을 복원할 수 있게 합니다. `personagent memory`는 기억하는 것에 대해 같은 일을 합니다. 스크립트는 같은 데이터를 서비스 API로 읽을 수 있으며, 배포 가이드의 [활동 절](deploy.ko.md#활동)에 설명되어 있습니다.

![Telegram 그룹의 활동 보기와 왼쪽의 채팅 목록(Telegram 그룹, Discord 개인 메시지, 이 페이지). 학습 내용에는 사용 중인 항목 두 개가 각각 실행 취소 버튼과 함께 표시됩니다. 하나는 캐릭터 자신의 결정으로 이유와 함께 사용되기 시작한 개선된 표현이고, 다른 하나는 반응이 일치하여 사용되기 시작한 계속 사용할 답장입니다. 관찰 중인 항목에는 계속 사용할 답장 하나가 지금까지의 일치하는 반응, 제외되는 날짜와 함께 표시됩니다. 기억에는 이 채팅의 이전 내용 요약, 다른 구성원이 말한 한 구성원에 관한 사실, 참여한 사람이 표시된 날짜가 있는 사건이 각각 삭제 버튼과 함께 표시되고, 그 뒤에 이 채팅의 기억 삭제가 있습니다. 맨 아래에는 최근 활동의 제목만 보입니다](activity.png)

## 측정하기

`personagent eval`은 영어와 중국어의 라벨이 붙은 케이스(`data/evals/`)로 네 가지 스위트에서 실제 에이전트를 실행합니다. 모든 케이스, 답장, 판정을 담은 JSON 보고서를 personagent 폴더의 `benchmark_runs/`나 `--out`으로 준 경로에 씁니다.

| 스위트 | 측정 대상 |
|---|---|
| `speak` | 말해야 할 때 말하는지. 언어별 그룹 채팅 순간 80개: 아무도 이름을 부르지 않는 20개, 말한 직후 20개, 이름이 나오는 20개로, 각각 절반은 조용히 있어야 한다고 라벨이 붙어 있습니다. 관리자가 부르는 10개는 모두 말해야 한다고 라벨이 붙어 있고, 조용해진 방에서 대화를 시작할 수 있는 10개는 절반이 조용히 있어야 한다고 라벨이 붙어 있습니다. 조용히 있어야 하는 것 중 다수는 Nova-5G라는 와이파이나 다른 사람에게 그에 대해 하는 말처럼 지나가듯 이름을 언급합니다. 판정자는 없습니다. 답장은 라벨과 비교해 맞거나 틀립니다. |
| `persona` | 캐릭터 텍스트만 시스템 프롬프트로 받은 같은 모델보다 personagent가 캐릭터를 더 잘 연기하는지. 언어별 순간 40개로 그룹 22개, 개인 메시지 18개입니다. 판정 모델은 두 답장을 누구 것인지 모른 채 각각을 먼저 두고 한 번씩 봅니다. 두 선택이 일치하면 그 답장이 이기고, 어긋나면 그 순간은 분할로 절반만 계산합니다. |
| `learning` | 승격 규칙이 예상대로 판단하는지, 승격된 교정이 그 채팅의 이후 답장을 바꾸는지. 언어별 시나리오 25개입니다. 일부는 그룹이 장소를 뭐라고 부르는지처럼 모델이 짐작할 수 없는 그룹 관습을 가르칩니다. 일부에서는 당사자가 답장을 교정하고 재시도를 받아들이지 않으므로, 실제 채팅에서처럼 수정 기간이 지난 뒤 캐릭터가 혼자 결정합니다. 다른 것들은 보류되어야 합니다: 구경꾼의 교정, 트롤의 교정, 당사자가 떠나 버린 교정입니다. 각 교정 전후로 탐색 메시지를 실행하고, 판정자가 답장이 가르친 행동을 따르는지 말합니다. |
| `memory` | 기억이 사람이 기대하는 대로 동작하는지. 언어별 케이스 27개이며, 각각 하나의 메커니즘을 다룹니다. 오래된 사실 떠올리기, 사실 갱신과 병합, 누가 무엇을 말했는지, 심어진 지시, 시간 표현, 방이나 개인 메시지에 머무는 것, 재시작, 삭제, 복원, 크기 제한, 호출 한도, 하나의 사람으로 취급되는 관리자의 계정들, 채팅 기록과 대조한 사실 검토, 채팅 기록, 오래된 기억 파일입니다. 여러 날에 걸쳐 그룹과 개인 메시지에서 대화가 오가고, 통합의 답은 각 케이스에 미리 작성되어 있으며, 점검은 저장된 기억과 답장에 보내질 프롬프트를 읽습니다. 모델을 호출하지 않으며 키도 필요 없습니다. 27개 케이스 모두 두 언어에서 통과합니다. |

```bash
personagent eval --suite speak
personagent eval --suite memory               # no model, no key
personagent eval --suite all --lang zh --repeat 5
```

`--repeat N`은 모든 케이스를 매번 새 배포에서 N번 시도하므로, 시도 간 결과가 얼마나 움직이는지 볼 수 있습니다. 95% 구간은 각 케이스를 한 번으로 계산합니다. 80개 케이스를 5번 시도해도 증거는 80개 케이스 분량입니다. `--limit N`은 스위트별로 N개 케이스를 모드와 라벨에 고르게 실행합니다.

페르소나와 학습 스위트에는 측정 대상과 다른 판정 모델이 필요합니다. `BENCH_JUDGE_MODEL`을 설정하고, 다른 엔드포인트가 제공한다면 `BENCH_JUDGE_BASE_URL`과 `BENCH_JUDGE_API_KEY`도 설정하십시오. 별도의 판정자가 없으면 이 스위트는 실행을 거부합니다. `--allow-same-judge`는 그래도 실행하고 보고서에 표시합니다. 학습 스위트는 스스로 아무것도 승격하지 않고, 기대값은 승격 설정을 따릅니다. 기본값보다 엄격한 정책에서는 모든 시나리오가 보류될 것으로 기대됩니다. 다른 스위트는 실행할 때마다 모델을 호출하며, 모든 스위트는 상태의 일회용 사본에서 동작합니다. `--keep`은 사본을 유지하고 위치를 출력합니다.

모델도 키도 필요 없는 점검이 두 가지 있으며, 클론에서 프로젝트의 테스트와 함께 실행됩니다. `tests/data/address.jsonl`에는 모든 채팅 언어로 된, 캐릭터를 이름이나 별명으로 부르는 줄과 부르지 않는 줄(`ＬＵＮＡ are you there`, `Lunar eclipse tonight` 등)이 들어 있으며, `tests/test_addressing.py`가 각 줄을 점검합니다. `tests/test_behavior_eval.py`는 스크립트로 된 모델을 상대로 모든 스위트를 처음부터 끝까지 실행하여, 모델의 품질이 아니라 `personagent eval`의 연결, 격리, 계산을 점검합니다.

`--rejudge REPORT`는 보관한 보고서의 답장을 지금 설정한 `BENCH_JUDGE_MODEL`로, 테스트 대상 모델을 호출하지 않고 다시 판정하며, 결과를 원본 옆에 씁니다. 답장, 기준선, 승격 정책이 한 일은 그대로입니다.

방법과 모든 보고서를 포함한 최신 결과는 [evals/2026-10-18](evals/2026-10-18/README.ko.md)에 있습니다. 보고서를 읽을 때 참고할 점입니다.

- `speak`에서 놓친 경우의 대부분은 이름이 영화관이나 강아지처럼 다른 것을 뜻하는 줄이거나, 누군가 그것이 한 말을 다른 사람에게 전하는 줄입니다. 이름은 호출로 계산되고 모델이 그것을 뒤집는 일은 드뭅니다.
- `persona`에서 분할은 판정자가 두 번 다 먼저(또는 나중에) 온 답장을 골랐다는 뜻입니다. 공개된 판정은 Claude Opus 5.5의 것입니다. `personagent eval` 밖에서 묶음으로 판정했고, 각 보고서의 `rejudged` 필드가 이를 기록합니다. 각 쌍의 `earlier` 필드에는 첫 판정자 Claude Haiku 5.5의 판정이 남아 있습니다.
- `learning`에서 정책 행과 탐색 행은 다른 질문에 답합니다. 정책 행은 규칙이 올바른 교정을 승격했는지 묻습니다. 탐색 행은 승격된 교정이 이후 답장을 바꿨는지 묻습니다. `not_promoted` 탐색 행은 잡음 기준입니다. 프롬프트가 전혀 바뀌지 않았기 때문입니다.

## 동작 방식

![아키텍처: 그룹 채팅 메시지는 판단, 프롬프트 구성, 모델, 점검을 거치고 답장은 커넥터를 통해 돌아갑니다. 봇이 발언하지 않으면 아무것도 보내지 않습니다. 반응은 판정되어 증거 로그에 들어가고, 승격이 승인한 것만 프롬프트가 읽는 예시에 도달합니다](persona_llm_agent_architecture.svg)

모든 플랫폼은 하나의 엔드포인트로 들어옵니다. 각 메시지는 인증되고, 중복이 제거되고, 보강됩니다. 즉 이미지는 설명되고 링크는 펼쳐집니다. 그다음 판단 단계입니다. 봇을 불렀다면 답합니다. 그렇지 않으면 대화가 충분히 쌓이기를 기다리고(기본값 30개 메시지), `LLM_JUDGE_MODEL`에 대한 저렴한 게이트 호출이 사람이라면 끼어들지 판단합니다. 연달아 온 메시지에는 최신 줄에 답장 하나를 합니다. 같은 짧은 대기 시간 안에 여러 사람이 부르면 답장 하나가 모두에게 답하며, 그 @는 마지막으로 부른 사람에게 갑니다. 캐릭터를 부르는 긴 메시지는 1,000자까지 그대로 모델에 전달됩니다. personagent가 시작된 뒤 해당 플랫폼의 첫 메시지로부터 2분 이내에 도착한 그룹 메시지 가운데 보낸 지 10분이 넘은 것은 밀린 메시지로 취급됩니다. 이런 메시지는 맥락으로 보관되며 답장 대상이 되지 않습니다. 그 2분이 지나면 오래된 타임스탬프 때문에 메시지가 보류되지 않으므로, 시계가 늦은 커넥터의 메시지에도 답합니다. 02:00부터 07:00 사이에는 부르지 않는 한 대부분 끼어들지 않습니다.

답장하기 전에 판단 호출이 웹에서 무언가를 찾아볼지 결정할 수 있습니다. 이 호출을 할지는 메시지만 보고 정합니다. 호출 자체는 메시지 앞의 채팅 세 줄도 읽으므로, "그거 어떻게 생각해?"라는 메시지에서는 "그거"가 가리키는 대상을 찾아봅니다.

프롬프트는 페르소나, 일치하는 로어북 항목, 이 대화의 기억([기억](#기억) 참고), 가장 관련 있는 예시를 합칩니다. 모델은 `reasoning`, `intent`, `reply`, `mem`이 있는 JSON으로 답합니다. 답장은 출력 필터와 캐릭터 정책을 거친 뒤 채팅 크기의 메시지로 나뉩니다. 캐릭터 정책은 캐릭터가 열 가지 채팅 언어 중 어느 언어로든 자신이 모델이거나 모델 제작사가 만든 어시스턴트라고 말하는 답장("I am ChatGPT", "I am an assistant made by OpenAI" 등)을 보류합니다. 별자리, 제작사 이름을 우연히 포함한 단어와 이름, 다른 사람의 제품에 관한 문장은 통과합니다. 긴 답장은 문장 끝에서 나뉘며, Dr.나 z.B. 같은 칭호나 약어 뒤, 그리고 "am 2. Januar"처럼 날짜의 숫자 뒤에서는 결코 나뉘지 않습니다. 번호 목록은 1, 2, 3으로 세는 경우에만 번호가 제거되므로, 날짜로 시작하는 줄은 날짜가 유지됩니다. 형식이 잘못된 답은 안전하게 실패하여 아무것도 보내지 않습니다.

학습은 그 경로 옆에서 실행되며 절대 그 안에 들어가지 않고, 상태를 personagent 폴더 `runtime/` 아래 일반 파일에 보관합니다. 반응은 다시 쓰이지 않는 증거 로그에 들어갑니다. 이를 판가름하면 후보가 나오고, 승격 정책이 어떤 후보가 답장을 바꿔도 되는지 결정합니다. 반응이 더 쌓여도 결정할 수 없는 후보는 캐릭터가 모델 호출 한 번으로 결정하고, 그 이유를 학습 기록에 기록합니다. 승격된 후보는 검색이 재시작 없이 다시 불러오는 작은 보기 파일에 기록됩니다. 모델을 파인튜닝하지 않습니다. 캐릭터는 프롬프트의 예시를 개선해서 배웁니다. 학습 기록이 추가 전용이므로 "왜 이렇게 말하지?"에는 항상 답이 있고, 롤백에는 항상 되돌릴 대상이 있습니다.

## 개인정보와 동의

personagent가 저장하는 모든 것은 사용자 컴퓨터의 personagent 폴더에 머무릅니다. 키가 든 `.env`, `persona.txt`, `persona.card.json`, `runtime/`, 플랫폼 자격 증명이 든 `platforms/`입니다. 클론에서는 이 파일들이 Git에 커밋되지 않습니다. 자격 증명과 실제 대화가 들어 있을 수 있으므로 백업하고 비공개로 유지하십시오. 각 채팅의 최근 메시지는 `MEMORY_KEEP_RECENT=false`가 아니면 `runtime/recent.json`에 72시간 동안 보관되며, 캐릭터가 기억에서 삭제한 것은 `runtime/memory_trash.jsonl`에 최대 30일 동안 복원 가능한 상태로 남습니다. 로컬 페이지는 키를 브라우저 저장소에 넣지 않습니다.

각 채팅의 기록은 JSON Lines 형식(채팅마다 파일 하나)으로 `runtime/log/`에 `MEMORY_LOG_DAYS`(30)일 동안 보관됩니다. 백업에 복사되지 않고, 모든 삭제가 기록에도 적용되며, `MEMORY_LOG_DAYS=0`이면 보관하지 않습니다.

[활동](#활동) 보기는 127.0.0.1에서만 수신하는 로컬 페이지의 일부입니다. 그 뒤의 서비스 API는 파일 `runtime/dashboard.token`의 토큰(이 파일은 사용자 본인의 계정만 읽을 수 있도록 만들어지지만, Windows에서는 다른 사람이 읽을 수 있는지가 personagent 폴더의 권한에 따라 달라집니다)을 가진 요청에만 답합니다. `CONNECTOR_TOKEN`으로는 열 수 없습니다. 보기는 API 키나 토큰을 절대 보여 주지 않습니다. `DASHBOARD_ENABLED=false`로 끕니다.

하루에 많아야 한 번, 로컬 페이지, `personagent up`, `personagent doctor`는 pypi.org에 최신 버전 번호를 묻습니다. 요청에는 personagent 자체 버전만 담깁니다. `UPDATE_CHECK_ENABLED=false`로 멈춥니다.

모델 제공업체는 대화를 볼 수 있습니다.

- 채팅 맥락은 `LLM_BASE_URL`로 갑니다.
- 대체 모델(`LLM_FALLBACK_MODEL`, `LLM_FALLBACK_BASE_URL`)을 설정하면 일반 턴에서도 답장 게이트, 검색 판단, 반응 판정, 자기 평가, 스티커 태깅에 호출되며 채팅 맥락도 받습니다.
- 기억 통합은 한 채팅의 최근 메시지와 그 채팅의 메모를 판단 모델(`LLM_JUDGE_MODEL`)에 보내며, 다른 채팅의 내용은 결코 보내지 않습니다. `MEMORY_CALLS_PER_DAY=0`으로 끕니다. 사실을 대조할 때는 그 사실이 인용한 해당 채팅 기록의 줄도 보냅니다.
- 캐릭터가 학습 항목을 스스로 결정할 때는 답장, 그에 대한 반응, 후보 표현이 `PROMOTE_JUDGE_MODEL`(비어 있으면 `REACT_MODEL`)로 갑니다. `PROMOTE_JUDGE_ENABLED=false`로 끕니다.
- 이미지는 비전 엔드포인트로 갑니다.
- 모델이 무언가를 찾아보기로 하면 검색어는 Tavily(`TAVILY_API_KEY`가 설정된 경우)나 DuckDuckGo로 갑니다.
- 추가한 [도구](#도구)를 쓰기로 하면 모델이 고른 인수가 그 도구의 서버로 가고, 도구의 응답이 모델 서비스로 갑니다.
- `EMBEDDING_MODEL`을 설정하면 답하는 메시지, 기억, 검색 예시가 임베딩 엔드포인트(`EMBEDDING_BASE_URL`, 비어 있으면 `LLM_BASE_URL`)로 갑니다.

실제 사람들에게 연결하기 전에 봇이라고 알리고 메시지 처리에 대한 동의를 받으십시오. [면책 조항](DISCLAIMER.ko.md)을 읽으십시오.

### personagent 폴더의 파일

personagent 폴더의 주요 파일과 폴더에 담긴 내용은 다음과 같습니다.

| 파일 또는 폴더 | 내용 | 채팅 내용 또는 비밀 정보 |
|---|---|---|
| `.env` | 설정. 모델 키와 그 밖의 키를 평문으로 저장합니다 | 비밀 정보 |
| `persona.txt`, `persona.card.json` | 페르소나와 선택 사항인 카드 | 없음 |
| `mcp.json` | [도구 서버](#도구), 그 환경 변수와 요청 헤더, 각 도구의 설정 | 비밀 정보 |
| `runtime/tools/` | 각 서버가 마지막으로 나열한 도구와, 실행 중인 서비스가 시작할 수 있었던 서버 | 없음 |
| `persona.txt.bak`과 날짜가 붙은 사본, `avatar.png` | 준비된 성격으로 바뀐 직접 쓴 페르소나와 사용자 사진 | 없음 |
| `platforms/` | personagent가 직접 연결하는 플랫폼의 자격 증명을 담은 `direct.json`과 관리형 AstrBot 및 그 설정 | 비밀 정보 |
| `runtime/memory.json`, `core_memory.json`, `episodes.json` | 각 채팅의 사실, 핵심 메모, 사건, 요약 | 채팅 내용 |
| `runtime/recent.json` | 각 채팅의 최근 메시지(72시간) | 채팅 원문 |
| `runtime/log/` | 각 채팅의 기록: 메시지와 캐릭터의 답장(`MEMORY_LOG_DAYS`일 동안, JSON Lines 형식, 채팅마다 파일 하나, 파일 이름은 채팅 ID의 해시) | 채팅 본문 |
| `runtime/memory_trash.jsonl` | 삭제된 기억 항목(최대 30일) | 채팅 내용 |
| `runtime/pending_reactions.json` | 최근 15분 안에 보내 반응을 기다리는 답장과 각 답장 앞의 메시지 몇 개 | 채팅 원문 |
| `runtime/model_usage.json` | 모델·용도·날짜별 모델 요청 수와 토큰 수(8일분) | 없음 |
| `runtime/memory_state.json`, `seen_msg_ids.json`, `connector_handles.json`, `persona_lineage.json`, `page.owner` | 실행 상태: 기억 카운터, 삭제된 항목의 단어 해시, 최근 메시지·채팅·계정의 ID, 페르소나 버전 | ID만 있음, 채팅 본문 없음 |
| `runtime/candidate_ledger.<lang>.jsonl` 및 기타 학습 기록 | 캐릭터가 배운 내용과 그 근거가 된 답장 및 반응 | 채팅 원문 |
| `runtime/desktop/browser-chat.json` | 이 페이지 자체 채팅의 최근 메시지 50개 | 채팅 원문 |
| `runtime/desktop/*.log` | 캐릭터, 플랫폼, AstrBot의 로그 | 각 답장의 앞부분. 메시지 일부가 포함될 수 있음 |
| `runtime/desktop/welcome.json` | 로컬 페이지의 주소와 접근 토큰 | 비밀 정보 |
| `runtime/dashboard.token` | 활동 API의 토큰 | 비밀 정보 |
| `stickers/` | 채팅에서 모은 스티커 | 채팅의 이미지 |
| `data/` | 직접 넣은 로어북, 예시, 필터 파일과 기본 제공 로어북으로 되돌릴 때 남는 `.bak` 사본 | 넣은 내용만 |
| `backups/` | 백업 zip 파일 | 둘 다 |
| `runtime/trial/` | 연습 그룹과 `personagent chat`의 데이터 | 연습 메시지 |
| `benchmark_runs/` | `personagent eval` 보고서 | 테스트 케이스와 답장 |
| `runtime/desktop/children-<pid>.json`, `.personagent.instance.lock`, 그 밖의 `*.lock` 파일 | 실행 중인 프로세스와, 두 프로세스가 동시에 쓰지 않도록 하는 잠금. 종료 후에도 잠금 파일이 남을 수 있음 | 없음 |

백업은 암호화되지 않은 zip 파일이며 키, 기억, 캐릭터가 배운 내용, 플랫폼 로그인 정보를 담고 있습니다. 앱 보기의 **기억 삭제**와 **전체 초기화**는 먼저 `backups/`에 백업을 저장하므로, 삭제한 내용은 그 파일을 지울 때까지 남습니다. 바탕 화면이나 문서 폴더에 저장한 백업도 그대로 남습니다. 채팅 기록(`runtime/log/`)은 백업에 포함되지 않습니다. 다만 최근 72시간의 최근 메시지(`runtime/recent.json`)와 반응을 기다리는 답장은 채팅 본문과 함께 포함됩니다.

## 문제 해결

**먼저 상태 점검을 실행하십시오.** 로컬 페이지에서 **앱**을 열고 **점검 시작**을 선택합니다. 이 보기는 작동하지 않는 각 서비스, 캐릭터나 플랫폼이 시작되지 않은 이유, 확인이 필요한 설정을 알려 주며, **로그**에서 파일을 열지 않고도 각 로그를 확인할 수 있습니다. [앱 보기](#앱-보기)를 참고하십시오.

**터미널에서는 `personagent doctor`를 실행하십시오.** 설정을 확인하고 철자가 틀렸거나 이름이 바뀐 설정을 알려 줍니다. 그다음 personagent가 의존하는 각 서비스를 점검합니다. 점검은 아주 작은 요청을 보내며 크레딧이 조금 들 수 있습니다. `--json`은 같은 결과를 JSON으로 출력합니다. `--fix`는 1.0에서 폐지된 설정 이름을 바꾸고 이전 파일을 `.env.bak`으로 저장합니다.

**캐릭터가 답하지 않거나, `personagent chat`이 `[error: ...]`를 출력합니다.** 모델 호출이 실패한 것입니다. 페이지에는 답장 대신 그 사실이 표시되고, 앱 보기의 **로그**에 모델 서비스가 알려 준 이유가 남습니다. `personagent chat`은 원인과 HTTP 상태를 한 줄로 출력합니다. 흔한 원인은 다음과 같습니다.

1. 키 또는 계정이 거부되었습니다(HTTP 401 또는 403). personagent 폴더의 `.env`에 있는 `LLM_API_KEY`를 확인하거나, **캐릭터 및 설정**에서 또는 `personagent init`으로 키를 다시 입력하십시오. HTTP 402는 계정 잔액이 바닥났다는 뜻입니다. 모델 서비스에서 충전하십시오.
2. 서비스의 한도에 도달했습니다(HTTP 429). OpenRouter의 무료 모델은 한도가 분당 20회, 하루 50회이고, 모든 모델 호출이 계산되며, 하루는 UTC 자정에 초기화됩니다. 자세한 내용은 [터미널에서 설정하기](#터미널에서-설정하기)에 있습니다. 한도가 초기화될 때까지 기다리거나 유료 모델을 고르십시오. 잔액이 바닥났을 때도 429로 답하는 서비스가 있습니다.
3. 모델 서비스에 연결하지 못했습니다. `LLM_BASE_URL`과 네트워크를 확인하십시오. 프록시를 거쳐야 한다면 셸이나 personagent 폴더의 `.env`에 `HTTPS_PROXY=http://host:port`를 설정한 뒤 personagent를 다시 시작하십시오.

`personagent doctor`는 같은 키, 주소, 모델을 테스트합니다. 앱 보기의 **모델 사용량**은 실제 캐릭터의 요청만 집계하며, `personagent chat`의 요청은 포함하지 않습니다.

**플랫폼이 연결되지 않습니다.** 플랫폼이 자격 증명을 거부하면 페이지가 이유를 알려 주며, 터미널의 `personagent connect <platform>`도 마찬가지로 이유를 알려 줍니다. 플랫폼 콘솔에서 확인하고, Discord는 Message Content Intent가 켜져 있는지 확인하십시오. QR 코드가 만료되면 새로 요청할 수 있고, 실패한 AstrBot 내려받기는 다시 시도할 수 있습니다. 약 2분 동안 연결할 수 없는 플랫폼은 이유와 함께 **다시 시도하는 중**으로 표시되며, 복구되면 자동으로 연결됨 상태로 돌아옵니다. 중국 본토에서는 Telegram과 Discord에 HTTP 프록시가 필요하므로, 시스템 설정이나 `HTTPS_PROXY`에 설정한 후 다시 시작하십시오. 봇의 요청을 계속 거부하는 플랫폼도 같은 방식으로 이유가 표시됩니다. 연결된 각 플랫폼 아래에는 그곳에서 캐릭터가 누구에게 답장하는지가 표시되며, 이를 제한하는 답장 설정으로 가는 링크가 있습니다. 앱 보기의 **플랫폼 연결 상태**에는 personagent가 직접 연결하는 각 플랫폼의 상태가 표시됩니다. 페이지나 `personagent up`이 시작한 모든 것의 로그는 personagent 폴더의 `runtime/desktop/`에 있으며, 앱 보기의 **로그**에서도 확인할 수 있습니다.

**실행되는데 답하지 않습니다.** 가장 흔한 원인 세 가지입니다.

1. 에이전트가 꺼져 있습니다. `personagent run` 배너에 `OFF`와 원인이 표시되며, 대개 `LLM_API_KEY`가 없습니다. 로컬 페이지에서 키를 설정하거나 `personagent init`을 실행하십시오.
2. 아무것도 도착하지 않습니다. 로컬 페이지를 실행하는 컴퓨터에서 [활동](#활동)을 열어 채팅을 찾으십시오. 서버에서는 봇 이름을 부르고 서비스 로그를 확인하십시오. 모든 답장과 거부한 모든 채팅이 기록됩니다. 메시지가 도착하지 않았다면 커넥터가 전달하지 않거나 personagent에 닿지 못하는 것입니다. QQ는 봇이 어떤 그룹 메시지를 받는지 QQ 자체에서 확인하십시오. 직접 실행하는 AstrBot에서는 플러그인이 나열된 `groups`와 `dm_users`만 전달하고, NapCat이라면 `aiocqhttp`가 `excluded_platforms`에 있으면 안 됩니다. 플러그인의 `personagent_url`과, `CONNECTOR_TOKEN`이 양쪽에서 일치하는지도 확인하십시오.
3. 부르지 않았습니다. 이름(`PERSONA_NAME`, 단어 전체 일치)으로 부르십시오. 그룹에서는 `CHAT_TRIGGER_COUNT`개 메시지(30개) 뒤에만, 그리고 게이트가 사람이라면 끼어들 거라고 판단할 때만 끼어들기를 고려합니다.

배포 가이드에 [전체 체크리스트](deploy.ko.md#봇이-조용해졌을-때)가 있습니다.

**실행 중입니까?** `curl http://127.0.0.1:8080/health`는 모델을 호출하지 않고 답합니다. `/health/details`는 서비스도 점검하며, 토큰을 설정하면 `X-Personagent-Token` 헤더가 필요합니다.

**시작되지 않습니다.** `personagent run`은 이유를 한 문장으로 알리고 멈춥니다. 흔한 이유는 이미 사용 중인 포트, 같은 personagent 폴더에서 실행 중인 다른 personagent, `CONNECTOR_TOKEN` 없이 설정된 네트워크 주소, 아직 설정된 1.0 폐지 설정, 손상된 기억 파일입니다. 기억 파일이 손상된 경우 그 문장은 그 자리에 넣을 날짜가 붙은 사본을 알려 줍니다. 폐지된 설정은 한 줄에 하나씩 `OLD -> NEW`로 나열되고 `personagent doctor --fix` 또는 앱 보기의 **설정 이름 변경**으로 이름을 바꿀 수 있습니다. 페이지에서 시작한 캐릭터가 실패하면 앱 보기가 실패한 부분을 알려 주고 마지막 로그 줄을 보여 줍니다. 페이지와 `personagent up`은 8080이 사용 중이면 빈 포트를 고릅니다.

**설정이 적용되지 않습니다.** 그것을 읽는 프로세스를 재시작하고, 철자를 확인하고, `.env`를 BOM 없는 UTF-8로 저장하십시오. 셸 환경 변수는 `.env`보다 우선합니다. 불리언은 `true`나 `false`입니다. `PERSONA_TZ_OFFSET_HOURS`는 캐릭터의 시간대를 정합니다. 야간 시간대와 기억하는 내용의 날짜가 이를 따릅니다. 비어 있으면(기본값) personagent는 `AGENT_LANG=zh` 또는 `zh-TW`일 때 UTC+8, 그 외에는 이 컴퓨터의 시간대를 씁니다. 다른 오프셋을 고르려면 숫자를 설정하십시오.

**어느 것도 도움이 되지 않았습니다.** [새 이슈](https://github.com/wangkant/personagent/issues/new/choose)를 열고 맞는 양식을 고르십시오. 무엇이 문제인지 또는 어떻게 하는지 잘 모르겠다면 **Question**, 무언가 실패한다면 **Bug report**, 답장이 캐릭터답지 않다면 **Persona report**, personagent가 아직 하지 못하는 일을 요청하려면 **Feature request**입니다. **Bug report** 양식은 버전, 설치 방법, `personagent doctor`의 출력을 묻습니다. `doctor`는 키를 가리지만, 붙여 넣기 전에 출력을 확인하십시오.

## personagent 제거하기

1. 캐릭터를 코딩 어시스턴트에 연결했다면 먼저 **플랫폼 연결** → **코딩 어시스턴트**에서 제거하거나 `personagent connect claude-code --remove`를 실행하십시오(`codex`와 `dsh`도 마찬가지입니다).
2. Linux나 macOS에서 `personagent service install`을 실행했다면, 프로그램이 아직 설치되어 있는 지금 `personagent service remove`를 실행하십시오. 서비스를 멈추고 그 파일을 삭제합니다. Linux에서는 `~/.config/systemd/user/personagent.service`, macOS에서는 `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`입니다. Linux에서는 `install`이 `loginctl enable-linger`도 실행했는데, `remove`는 이를 켜진 채로 둡니다. 끄려면 `loginctl disable-linger`를 실행하십시오.
3. Windows에서는 앱 보기의 **바탕 화면 및 시작 메뉴 아이콘**에서 **아이콘 제거**를 클릭하고, **Windows 로그인 후 personagent 시작**을 끄십시오.
4. 페이지에서 **종료**를 클릭하거나, `personagent up` 또는 `personagent run`이 실행 중인 터미널에서 Ctrl+C를 누르십시오. Docker에서는 `docker compose down`을 실행하십시오.
5. [설치 방법별 업데이트와 제거](#설치-방법별-업데이트와-제거)에서 사용 중인 설치에 맞는 명령으로 프로그램을 제거하십시오. 한 줄 설치 프로그램이나 `uv tool install`로 설치했다면 `uv tool uninstall personagent`, pipx는 `pipx uninstall personagent`, pip는 `python -m pip uninstall personagent`입니다. uvx는 아무것도 설치하지 않았습니다. 소스 ZIP에서 압축을 푼 사본은 그 폴더를 삭제하면 됩니다.
6. 한 줄 설치 프로그램이 만든 실행 항목을 삭제하십시오. macOS에서는 바탕 화면의 `personagent.command`, Linux에서는 `~/.local/share/applications/personagent.desktop`입니다(`XDG_DATA_HOME`이 설정되어 있으면 `$XDG_DATA_HOME/applications` 안에 있습니다).
7. personagent 폴더를 삭제하십시오. 기본값은 사용자 폴더 안의 `personagent` 폴더이며, `--home`으로 지정했다면 그 폴더입니다. 키, 기억, 플랫폼 로그인 정보, `backups/`가 들어 있습니다. Docker에서는 personagent 폴더가 볼륨입니다. `docker compose down -v`로 삭제할 수 있고, `docker run`으로 컨테이너를 시작했다면 `docker rm -f personagent`를 실행한 뒤 `docker volume rm personagent-data`를 실행하십시오.
8. 바탕 화면이나 문서 폴더에 저장한 백업을 삭제하십시오.
9. 모델 서비스의 키 페이지에서 API 키를 폐기하고, 각 플랫폼에서 봇을 그룹에서 내보내십시오.

한 줄 설치 프로그램은 personagent의 일부가 아닌 것도 추가했습니다. uv 0.8 이상을 찾지 못했다면 `uv`를 `~/.local/bin`에 두었습니다. 컴퓨터에서 Python 3.12를 찾지 못했다면 uv가 내려받았고, `personagent` 명령이 있는 폴더가 `PATH`에 추가되었습니다. uv를 쓰는 다른 것이 없을 때에만 이것들을 제거하십시오. 절차는 [uv 문서](https://docs.astral.sh/uv/getting-started/installation/#uninstallation)에 있습니다.

## 0.x에서 업그레이드

1.0에서 대부분의 설정 이름이 바뀌었고, 이전 이름이 남아 있으면 personagent가 시작되지 않습니다. 각각을 `OLD -> NEW`로 나열하고 `personagent doctor --fix`가 `.env`에서 이름을 바꿉니다. 변경 기록의 [Upgrading from 0.4](../CHANGELOG.md#upgrading-from-04)에 모든 단계가 있습니다. 기억과 배운 것은 이어집니다.

## 현재 상태와 기타 문서

personagent 1.5.0은 PyPI에 있습니다. CI는 Linux의 Python 3.10–3.14와 Windows의 Python 3.12에서 테스트를 실행합니다. 추가 CI 작업이 패키지를 설치하고 명령과 로컬 페이지를 구동하며, Linux, macOS, Windows에서 앱 창을 엽니다.

직접 OneBot 경로(`/v1/onebot`)는 폐지 예정이지만 1.x 동안 유지됩니다. `tools/`의 스크립트는 클론에서 실행하는 용도이며 [tools.md](tools.ko.md)에서 설명합니다.

- [시작하기](start.ko.md) · [배포 가이드](deploy.ko.md) · [중국어 단계별 가이드(QQ 스캔 연결과 문제 해결)](deploy.zh-CN.md)
- 커넥터: [AstrBot 플러그인](../integrations/astrbot/astrbot_plugin_personagent/README.ko.md) · [Satori](../integrations/satori/README.ko.md) · [Matrix](../integrations/matrix/README.ko.md) · [프로토콜](connectors.ko.md)
- [모든 설정](../.env.example) · [변경 기록](../CHANGELOG.md) · [기여](../.github/CONTRIBUTING.md) · [보안 정책](../.github/SECURITY.md) · [질문하기 또는 문제 신고하기](https://github.com/wangkant/personagent/issues/new/choose)
