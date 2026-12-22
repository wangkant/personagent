<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">Агент, который ведёт себя как человек, на всех платформах, которыми вы пользуетесь.<br>У него собственный характер, он помнит, учится у тех, с кем общается, и сам решает, когда высказаться.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Лицензия: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <strong>Русский</strong></p>

*Это перевод английского README. Эталоном остаётся английская версия, она может быть новее.*

personagent работает на вашем компьютере и хранит там всё, что сохраняет. Он работает везде, где он вам нужен: в групповых и личных чатах в QQ, WeChat, Telegram, Discord и ещё восемнадцати платформах, в окне на вашем компьютере и в помощниках для программирования, таких как Claude Code и Codex. Его характер вы выбираете или пишете сами, и он работает на любой модели, совместимой с OpenAI.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.jpg" alt="Чат на локальной странице с примером разговора: персонаж отвечает короткими отдельными сообщениями и помнит, чего собеседник не ест. На боковой панели вверху персонаж, под ним «Активность», «Подключение платформ» и «Практика», а внизу «Приложение», «Персонаж и настройки» и «Выйти»" width="960">
</p>

<p align="center"><em>Чат на локальной странице с примером разговора.</em></p>

## Почему personagent

<table>
<tr>
<td width="220" valign="top"><strong>У него собственный характер.</strong></td>
<td valign="top">
Семь готовых характеров. Три из них — персонажи, которых сообщество уже изображает: девушка-кит DeepSeek, девушка-дракон GPT и леди Claude; их портреты моргают, думают и говорят.<br>
Персону можно изменить в любое время. Всё, что усвоил персонаж, сохраняется.<br>
Добавьте карточку персонажа Tavern одним файлом или опишите персонажа одной фразой и получите черновик персоны. Собственного персонажа можно сохранить как карточку, чтобы поделиться им.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он говорит как человек.</strong></td>
<td valign="top">
Он пишет так, как люди пишут в чате: короткими простыми фразами на языке разговора, без списков, заголовков и дежурных фраз помощника, и прямо говорит, если чего-то не знает.<br>
На большинстве платформ ответ приходит несколькими короткими сообщениями с паузой на набор между ними, а Telegram, Discord и Matrix при этом показывают индикатор набора текста.<br>
Он собирает стикеры, которые присылают люди, и использует их к месту, а ночью почти не вступает в разговор, пока к нему не обратятся.<br>
Если включить эту возможность, он сам начинает разговор после долгого молчания и возвращается к планам, о которых упоминали люди.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он помнит.</strong></td>
<td valign="top">
У каждого чата своя память: недавние сообщения, которые сохраняются после перезапуска, сводка предыдущего разговора, события с датами и факты о людях, и он сам поддерживает её в актуальном состоянии.<br>
Сводка, события и факты перечислены в разделе «Активность», где любой элемент можно удалить или вернуть.<br>
Пароли, одноразовые коды, номера банковских карт и номера китайских удостоверений личности, которые он распознаёт, никогда не сохраняются как заметки; в истории чата само сообщение по-прежнему хранится 30 дней, если вы не измените этот срок.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он учится на исправлениях, которые выдерживают проверку.</strong></td>
<td valign="top">
То, чему учит исправление, например как группа называет спортзал, переходит во все последующие ответы в этом чате.<br>
Тролль или посторонний участник не может его переучить.<br>
Если по реакциям нельзя решить, принять ли изменение, персонаж решает сам и записывает причину; никому не нужно ничего одобрять.<br>
Каждое изменение записывается, и любое из них можно отменить.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он знает, когда промолчать.</strong></td>
<td valign="top">
В группе он отвечает, когда к нему обращаются. В остальных случаях модель решает, вступил бы в разговор человек.<br>
На шквал сообщений он отвечает один раз.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он подключается ко всем вашим платформам.</strong></td>
<td valign="top">
Двадцать две платформы для общения подключаются с одной страницы — сканированием кода телефоном или вводом нескольких значений. Большинство поддерживает и групповые, и личные чаты.<br>
Подключённая платформа отвечает только в одобренных вами чатах: незнакомец получает короткий код, а вы одобряете его на странице, где кнопка <strong>Это я</strong> также делает вас администратором.<br>
Тот же агент отвечает в окне на вашем компьютере, а также в Claude Code, Codex и DeepSeek Harness.<br>
Любая программа, принимающая адрес, совместимый с OpenAI, например Open WebUI или SillyTavern, может общаться с тем же персонажем.<br>
Любую другую платформу можно добавить через мост AstrBot, Koishi или Matrix либо через собственный коннектор.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он работает с тем, что у вас уже есть.</strong></td>
<td valign="top">
Любая модель, совместимая с OpenAI: бесплатные модели OpenRouter, платный сервис или модель, запущенная на вашем компьютере через Ollama.<br>
Одна строка устанавливает его вместе с собственным Python даже на компьютер, где ничего не установлено. Страница доступна на английском, китайском или ещё восьми языках, а начать общение позволяет вход через OpenRouter в браузере или один вставленный ключ модели; если Ollama или LM Studio уже запущены, достаточно одного щелчка.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он ищет нужные сведения.</strong></td>
<td valign="top">
Если в сообщении спрашивают о том, что следует проверить, он ищет это в интернете, прежде чем ответить. Ключ не нужен; с ключом Tavily поиск надёжнее.<br>
Если поиск или инструмент ничего не вернул, ему об этом сообщается, и он может сказать, что проверить не удалось, а не отвечать так, будто знает.<br>
Вставьте блок из README MCP-сервера, и персонаж сможет что-то узнавать или выполнять действия с помощью инструментов этого сервера — по одному на ответ, отвечая своим голосом.<br>
У каждого инструмента есть переключатель и выбор того, кто может инициировать его использование: только вы или любой, кому отвечает персонаж. Использование инструмента, который его сервер помечает как разрушительный, можете инициировать только вы.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Он работает там, где он вам нужен.</strong></td>
<td valign="top">
На вашем компьютере в окне либо на сервере, NAS или в Docker, где его работу поддерживает <code>personagent service install</code>.<br>
Если задан пароль страницы, та же страница открывается с телефона или другого компьютера после входа.
</td>
</tr>
</table>

Он также запоминает и забывает сведения по просьбе в чате (Nova — имя персонажа по умолчанию в английской версии, в русской — Нова): `Nova, remember Sam is vegetarian`, `Nova, forget vegetarian` ([команды памяти](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#команды-памяти)). Что он сохраняет и как долго, описано в разделе руководства [память](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#память).

## С чего начать

Заранее ничего устанавливать не нужно. Вставьте одну строку в терминал.

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS и Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Установщик поставляется с собственным Python, устанавливает personagent и открывает его; в Windows он также создаёт значок на рабочем столе. Если PyPI или GitHub отвечают медленно, он сам переключается на зеркала в материковом Китае. Повторный запуск обновляет personagent.

Если Python 3.10 или новее уже установлен, то же самое делают `python -m pip install personagent` и затем `personagent`, а с [uv](https://docs.astral.sh/uv/) команда `uvx personagent` запускает его без отдельной установки. В macOS и Linux команда обычно называется `python3`; если pip отказывает с ошибкой `externally-managed-environment`, используйте вместо него `uvx personagent`, `uv tool install personagent` или `pipx install personagent`. В Windows можно также скачать ZIP с исходным кодом и дважды щёлкнуть `start.bat`; если на компьютере нет Python, он скачает и его.

В Windows он открывается в отдельном окне, а в macOS и Linux — в браузере. При первом запуске страница в три шага спрашивает о своём языке, персонаже и модели. На последнем шаге нажмите **Войти через OpenRouter** и подтвердите доступ в браузере либо вставьте API-ключ модели и нажмите **Проверить и начать общение**. По умолчанию выбраны бесплатные модели OpenRouter, но и им нужна учётная запись или ключ, которые предоставляются бесплатно. `personagent demo` воспроизводит три заранее заданные сцены без всякого ключа. [Руководство по началу работы](https://github.com/wangkant/personagent/blob/main/docs/start.ru.md) описывает страницу экран за экраном.

Настроить и опробовать его можно и в терминале, без страницы. `personagent init --terminal` задаёт вопросы настройки прямо там. `personagent chat` — это учебный чат с персонажем: по умолчанию имитация группового чата, а с `--dm` разговор один на один; усвоенное в нём хранится отдельно от ваших настоящих чатов. `personagent doctor` проверяет настройку, когда что-то не работает. Если вы его не устанавливали, добавляйте `uvx` перед каждой командой. В руководстве перечислены [все команды](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#команды-терминала).

personagent бесплатен. Вы платите выбранному сервису моделей по его собственным тарифам. Одно сообщение может повлечь несколько запросов к модели: помимо ответа персонаж иногда решает, вступать ли в разговор в группе, оценивает, как был воспринят ответ, или упорядочивает свою память. Бесплатные модели OpenRouter дают 50 запросов в день, а некоторые бесплатные поставщики сохраняют получаемые данные; Ollama запускает модель на вашем компьютере без всякого ключа.

## Подключите свои платформы

Откройте раздел **Подключение платформ** на локальной странице:

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="Раздел «Подключение платформ» на локальной странице: платформы, которые подключаются по QR-коду или вводом нескольких значений, свёрнутые дополнительные платформы и помощники для программирования, к которым можно подключиться" width="960">
</p>

| На странице | Платформы | Что нужно |
|---|---|---|
| Подключение по QR-коду | QQ, личный WeChat | Ваш телефон. Боты WeChat получают только личные чаты |
| Ввод нескольких значений | Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat, KOOK, Feishu/Lark, DingTalk, Slack, ИИ-бот WeCom, Mattermost, Misskey | Значения из консоли платформы; на странице указано, какие именно |
| Дополнительно | Приложение WeCom, официальный аккаунт WeChat, вебхук QQ, OneBot v11 (NapCat), Satori | Публичный адрес или другое ПО на этом компьютере |

Подключённые платформы запускаются заново при каждом запуске personagent. Платформы с подключением по QR-коду, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK и Stoat personagent подключает сам; остальные работают через [AstrBot](https://github.com/AstrBotDevs/AstrBot), который он скачивает и запускает в фоновом режиме. На сервере без дисплея команда `personagent connect <платформа>` подключает любую из этих десяти платформ из терминала с теми же шагами и проверками, что и страница, а `personagent up` запускает всё без браузера. Настройка каждой платформы описана в [руководстве пользователя](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#добавьте-его-в-чат), а QQ с нуля — в [китайском руководстве по развёртыванию](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md).

Для всего остального на той же странице есть **Другие программы**: включите эту функцию, скопируйте адрес, ключ и название модели в любое приложение, принимающее адрес, совместимый с OpenAI, и это приложение будет общаться с вашим персонажем, с той же памятью, что и везде. Подробности — в [руководстве пользователя](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#другие-программы), а `personagent connect api` делает то же самое из терминала.

У вас уже работает AstrBot, Koishi или Matrix? personagent может работать за ним в роли агента: см. [мосты, которые вы запускаете сами](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#мосты-которые-вы-запускаете-сами), [коннектор Satori](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.ru.md) и [коннектор Matrix](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.ru.md).

## На сервере

```sh
personagent page password --random   # prints a password for the page
# then set PAGE_HOST=0.0.0.0 in ~/personagent/.env
personagent up                        # the service, the platforms and the page on port 8090
personagent service install           # keep it running after a reboot (Linux, macOS)
```

Откройте `http://<адрес сервера>:8090/` с любого устройства и войдите с паролем страницы. Без пароля страница отказывается принимать подключения извне самого компьютера. Обычный HTTP раскрывает пароль сети, через которую он проходит, поэтому за пределами домашней сети используйте SSH-туннель, Tailscale или обратный прокси с HTTPS. В Docker команда `docker compose up -d` в клоне репозитория скачивает опубликованный образ и запускает его (`docker compose up -d --build` собирает образ из клона), а `docker compose logs` показывает пароль, созданный при первом запуске; образы публикуются в `ghcr.io/wangkant/personagent` с каждым выпуском. Каждый шаг описан в [руководстве по развёртыванию](https://github.com/wangkant/personagent/blob/main/docs/deploy.ru.md#на-сервере-nas-или-в-docker).

## Помощники для программирования

**Поручите настройку помощнику.** Передайте строку ниже помощнику для программирования, который может выполнять команды на вашем компьютере. Ключ модели вы вставляете на локальной странице самостоятельно, поэтому он никогда не проходит через помощника.

```text
Прочитай https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md и настрой для меня personagent.
```

**Общайтесь с персонажем во время работы.** Claude Code, Codex и DeepSeek Harness (`dsh`) могут обращаться к персонажу — с тем же чатом и той же памятью, что и на локальной странице:

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` отменяет подключение; обе операции можно выполнить и на странице, в блоке **Помощники для программирования** раздела **Подключение платформ**. В [руководстве](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#помощники-для-программирования) описаны разрешения и `--react`, с которым персонаж может сказать реплику в конце хода.

## Обновление и удаление

Когда на PyPI появляется новая версия, страница показывает уведомление с командой обновления для вашего способа установки, а в терминале её выводят `personagent up`, `personagent chat` и `personagent doctor` (для ZIP с исходным кодом вместо команды выводится ссылка на страницу выпуска). Для pip это `python -m pip install -U personagent`; при запуске через uvx ничего не устанавливается, и `uvx personagent@latest` запускает новую версию. Как выполнить обновление при любом другом способе установки, описано в разделе [Обновление и удаление по способам установки](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#обновление-и-удаление-по-способам-установки) руководства. В большинстве установок кнопка **Обновить и перезапустить** в разделе **Приложение** на странице выполняет эту команду за вас. Настройки, персонаж, всё усвоенное и подключённые платформы сохраняются.

Всё это хранится в папке personagent, отдельно от программы. Это `~/personagent` (в Windows — `C:\Users\<name>\personagent`), кроме трёх случаев: при запуске из ZIP с исходным кодом или из клона это их собственная папка; при запуске в папке, где уже есть `.env` и `persona.txt`, — эта папка; а параметр `--home` или переменная `AGENT_HOME` задают любую другую. В Docker это том `personagent-data`. Блок **Ваши данные** в разделе **Приложение** на странице показывает путь к этой папке и открывает её. Чтобы удалить personagent, следуйте разделу [Удаление personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#удаление-personagent) руководства.

## Конфиденциальность

Всё, что хранит personagent, остаётся на вашем компьютере, в одной папке personagent. Выбранный вами поставщик модели видит разговоры, на которые отвечает, а раз в день personagent спрашивает у pypi.org, не вышла ли новая версия (`UPDATE_CHECK_ENABLED=false` это отключает). Прежде чем подключать его к реальным людям, предупредите их, что это бот, и получите их согласие; в [руководстве](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#конфиденциальность-и-согласие) перечислено, что куда передаётся.

## Документация

- [Руководство пользователя](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md): настройка, коннекторы, обучение, раздел «Активность», устранение неполадок.
- [Руководство по развёртыванию](https://github.com/wangkant/personagent/blob/main/docs/deploy.ru.md): эксплуатация в рабочей среде, расходы и что проверить, если бот перестал отвечать.
- [Протокол коннекторов](https://github.com/wangkant/personagent/blob/main/docs/connectors.ru.md): для написания собственного коннектора.
- [Инструменты](https://github.com/wangkant/personagent/blob/main/docs/tools.ru.md): скрипты в `tools/` для запуска из клона репозитория.
- [Список изменений](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (на английском) · [Участие в разработке](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (на английском) · [Политика безопасности](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md) (на английском) · [Отказ от ответственности](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.ru.md)

## Помощь и обратная связь

Сообщения об ошибках, вопросы и идеи приветствуются, в том числе небольшие. Для каждого случая есть своя форма: [создайте новый issue](https://github.com/wangkant/personagent/issues/new/choose) и выберите подходящую. Формы на английском языке.

- Что-то не работает: **Bug report**. Укажите версию (`personagent --version`), способ установки и вывод `personagent doctor`. Если вы его не устанавливали, добавьте `uvx` перед обеими командами.
- Персонаж сказал не то: **Persona report**. Приведите несколько сообщений перед ответом, сам ответ и то, что ему следовало сказать.
- Идея или то, чего он пока не умеет: **Feature request**, по одной на issue.
- Вопрос: **Question**, или задайте его в [обсуждениях на GitHub](https://github.com/wangkant/personagent/discussions).
- Проблема безопасности: сообщите о ней приватно через [форму уведомления о безопасности](https://github.com/wangkant/personagent/security/advisories/new), а не в публичном issue.

Не включайте в issue API-ключи и токены и замените имена и идентификаторы во всём, что вставляете. Если ответить не удалось, чат на локальной странице и `personagent chat` по возможности называют причину. Перед тем как отправить Bug report, нажмите **Начать проверку** в разделе **Приложение** на странице (в терминале — `personagent doctor`) и загляните в раздел [Устранение неполадок](https://github.com/wangkant/personagent/blob/main/docs/guide.ru.md#устранение-неполадок) руководства: причина часто находится там. Затем кнопка **Скопировать результат** копирует то, что показала проверка, и это можно вставить в отчёт. Для бота, который не отвечает, есть контрольный список [Когда бот замолкает](https://github.com/wangkant/personagent/blob/main/docs/deploy.ru.md#когда-бот-замолкает). В разделе **Приложение** также есть ссылки на руководство, формы и обсуждения на GitHub. Те же пути перечислены в [SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md) (на английском).

## Лицензия

personagent распространяется по лицензии [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang: использование, изменение и распространение бесплатны, в том числе в коммерческих целях. Коннекторы в `integrations/` распространяются по лицензии MIT. Версии до 1.4.0 включительно выпущены по лицензии MIT, а версии с 1.4.1 по 1.5.0 выпущены по лицензии PolyForm Noncommercial License 1.0.0. Три портрета персонажей распространяются по лицензии CC BY-NC-SA 4.0, которая не допускает коммерческого использования; авторство указано в [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md).

## Благодарности

- Другие чат-платформы доступны через [AstrBot](https://github.com/AstrBotDevs/AstrBot), [NapCat](https://github.com/NapNeko/NapCatQQ), [Koishi](https://koishi.chat) с [satori-python](https://github.com/RF-Tar-Railt/satori-python) и [matrix-nio](https://github.com/matrix-nio/matrix-nio) с [мостами mautrix](https://docs.mau.fi/bridges/); подключение WeChat следует [заметкам о протоколе openclaw-weixin](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md) от Tencent.
- Обучение на реакциях опирается на [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415), [самообучение Alexa](https://arxiv.org/abs/1911.02557) и [BlenderBot 3x](https://arxiv.org/abs/2306.04707); лорбук следует World Info из [SillyTavern](https://github.com/SillyTavern/SillyTavern).
