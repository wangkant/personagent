# personagent bereitstellen

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | Deutsch | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

Diese Anleitung beschreibt, wie Sie personagent ohne Fenster betreiben: auf einem Server, auf einem NAS oder in Docker. Außerdem führt sie alle Einstellungen auf. Die Installation und den täglichen Gebrauch behandelt das [Benutzerhandbuch](guide.de.md).

## Startbefehle

| Befehl | Was läuft |
|---|---|
| `personagent` | Die Seite im eigenen Fenster oder im Browser, mit der Figur und den verbundenen Plattformen, bis Sie sie schließen |
| `personagent start --no-browser` | Dasselbe, ohne dass sich etwas öffnet; der Befehl gibt den Link der Seite aus |
| `personagent up` | Die Figur und die verbundenen Plattformen ohne die Seite. Mit `--page` oder wenn `PAGE_HOST`, `PAGE_PORT` oder `PAGE_PASSWORD` gesetzt ist, wird auch die Seite bereitgestellt |
| `personagent run` | Nur die Figur. [Konnektoren](connectors.de.md), die Sie selbst betreiben, funktionieren hiermit und mit `up` |
| `personagent doctor` | Eine Prüfung der Einstellungen, der Seite, des Modells und der übrigen Dienste |

- **personagent-Ordner.** Alles liegt in einem Ordner, standardmäßig `~/personagent` und in Docker `/data`: die Einstellungen (`.env`), die Figur, `platforms/` (Anmeldungen) und `runtime/` (Gedächtnis und Protokolle). `--home DIR` oder `AGENT_HOME` wählt einen anderen; geben Sie jeder Figur ihren eigenen. Der Ordner muss beschreibbar sein und kann immer nur von einem laufenden personagent verwendet werden.
- **Protokolle.** `runtime/desktop/` im personagent-Ordner enthält `agent.log`, `direct.log` (Plattformen, die personagent selbst verbindet), `astrbot.log` (die übrigen) und `service.log`.
- **Einstellungen.** Die Seite und die Terminalbefehle schreiben in `.env`; eine Änderung von Hand gilt nach einem Neustart. Bei den `PAGE_`-Einstellungen und bei `personagent run` hat die Umgebung Vorrang. Für eine Figur, die über die Seite, mit `personagent up` oder in Docker gestartet wird, gilt dagegen immer der Eintrag in `.env`, auch wenn er leer ist. Was der personagent-Ordner sonst enthält, steht unter [Dateien im personagent-Ordner](#dateien-im-personagent-ordner).

## Auf einem Server, einem NAS oder in Docker

<a id="ein-server-von-grund-auf"></a>

### Einen Server von Grund auf einrichten

1. [Installieren Sie personagent](guide.de.md#installation-und-erster-start). Die einzeiligen Installationsprogramme funktionieren auch über SSH. Öffnen Sie danach ein neues Terminal, oder melden Sie sich erneut an.
2. Legen Sie das Passwort der Seite fest. Es wird zweimal eingegeben, nicht angezeigt und als Hash gespeichert:

   ```
   personagent page password
   ```

   `personagent page password --random` erzeugt ein Passwort und gibt es einmal aus.
3. Machen Sie die Seite für andere Geräte erreichbar. Ergänzen Sie dazu in der Datei `.env` im personagent-Ordner:

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Führen Sie `personagent up` aus. Der Befehl gibt die Adresse für andere Geräte aus, mit Port 8090, sofern `PAGE_PORT` nicht gesetzt ist.
5. Öffnen Sie diese Adresse auf einem anderen Gerät, melden Sie sich an, wählen Sie eine Figur und verbinden Sie das Modell und danach die Plattformen. QR-Codes erscheinen auf der Seite.
6. Beenden Sie den Befehl mit Strg+C und führen Sie `personagent service install` aus. personagent startet dann sofort und nach jedem Neustart des Servers; siehe [Dauerbetrieb](#dauerbetrieb).

Eine Plattform können Sie auch im Terminal verbinden, zum Beispiel mit `personagent connect telegram`; bei QQ und WeChat erscheint der QR-Code dann dort. `personagent connect` ohne Namen führt die Plattformen auf. Läuft personagent bereits, starten Sie es danach neu, bei einem Dienst mit `personagent service restart`. Steht kein Browser zur Verfügung, richten Sie Modell und Figur mit `personagent init --terminal` ein. In einem Skript:

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

`personagent init --help` und `personagent connect --help` führen die möglichen Werte auf.

### Die Seite von einem anderen Gerät aus

| Einstellung | Bedeutung |
|---|---|
| `PAGE_HOST` | Von wo aus die Seite erreichbar ist. Leer: nur von diesem Computer. `0.0.0.0` oder `::`: aus jedem Netzwerk. Eine bestimmte Adresse dieses Computers: aus deren Netzwerk und von diesem Computer |
| `PAGE_PORT` | Leer: ein freier Port, wenn die Seite nur auf diesem Computer erreichbar ist, sonst 8090 |
| `PAGE_PASSWORD` | Mindestens 12 Zeichen, davon 5 verschiedene. `personagent page password` speichert nur einen Hash |
| `PAGE_ALLOWED_HOSTS` | Hostnamen, auf die die Seite antwortet, etwa `nas.local`, durch Kommas getrennt. Numerische Adressen und der eigene Name dieses Computers funktionieren immer |

- Auf dem Computer selbst geht es auch ohne die Datei: Unter **Einstellungen > Zugriff > Andere Geräte** legen Sie ein Passwort fest. Die Seite ist sofort für andere Geräte erreichbar, und Sie sehen die Adresse und die angemeldeten Geräte.
- Ohne ausreichend sicheres Passwort wird die Seite nicht für andere Geräte freigegeben; `personagent doctor` meldet dies.
- Eine Anmeldung gilt 7 Tage, sofern sie nicht vorher durch **Abmelden**, ein neues Passwort oder einen Neustart endet. Nach fünf falschen Passwörtern innerhalb von 15 Minuten wird eine Adresse 15 Minuten lang abgewiesen.
- Auf dem Computer selbst öffnet der Link mit dem darin enthaltenen Token die Seite ohne Passwort.
- Aktionen, die den Computer betreffen, auf dem personagent läuft, sind von anderen Geräten aus nicht verfügbar, etwa Ordner öffnen, ein Desktopsymbol anlegen, den Start mit Windows einstellen, personagent beenden oder aktualisieren. Sichern, Wiederherstellen und **Alles löschen** sind möglich; die Dateien bleiben auf dem Computer mit personagent. Zugriff und Passwort bleiben bei einer Wiederherstellung so, wie sie dort eingestellt sind; die Angaben aus der Sicherung werden nicht übernommen.

### Die Seite sicher erreichen

Die Seite verwendet unverschlüsseltes HTTP. In einem Netzwerk, das Sie nicht kontrollieren, kann das Passwort daher bei der Übertragung mitgelesen werden. Wählen Sie dort eine der folgenden Möglichkeiten:

- **SSH-Tunnel.** Lassen Sie `PAGE_HOST` leer, setzen Sie `PAGE_PORT=8090` und führen Sie `personagent up` aus. Geben Sie dann auf Ihrem eigenen Computer ein:

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  Öffnen Sie danach den Link, den `personagent up` ausgegeben hat; `personagent start --no-browser` gibt ihn erneut aus. Ein Passwort ist nicht erforderlich.
- **Tailscale, ZeroTier oder ein anderes VPN.** Setzen Sie `PAGE_HOST=0.0.0.0` und das Passwort. Tragen Sie den Namen des Servers in diesem Netzwerk in `PAGE_ALLOWED_HOSTS` ein.
- **Reverse-Proxy mit HTTPS.** Setzen Sie `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090` und das Passwort, und tragen Sie den öffentlichen Namen in `PAGE_ALLOWED_HOSTS` ein. Mit Caddy:

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  Mit nginx müssen Host und Schema weitergegeben werden:

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Läuft der Proxy auf demselben Computer, werden falsche Passwörter für jeden Besucher einzeln gezählt. Läuft personagent in Docker oder der Proxy auf einem anderen Computer, zählen alle Besucher als eine Adresse und werden gemeinsam abgewiesen.

<a id="in-betrieb-halten-personagent-service"></a>

### Dauerbetrieb

```
personagent service install     # startet den Dienst auch; --dry-run zeigt nur die Schritte
personagent service status
personagent service restart
personagent service remove
```

Unter Linux und macOS führt der Dienst `personagent up` für den aktuellen personagent-Ordner aus. Schließen Sie zuvor die Einrichtung ab oder legen Sie das Passwort der Seite fest, und beenden Sie personagent. Um die Seite zu öffnen, während der Dienst läuft, setzen Sie `PAGE_PORT=8090` in `.env`; `personagent` öffnet sie dann.

| System | Was installiert wird |
|---|---|
| Linux | Eine systemd-Unit für Ihren Benutzer, `~/.config/systemd/user/personagent.service`. Nach einem Fehler startet sie neu. Damit sie auch läuft, ohne dass Sie angemeldet sind, ist Lingering erforderlich; darf `install` es nicht einschalten, gibt der Befehl den erforderlichen `sudo`-Befehl aus |
| macOS | Ein LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. Er läuft, solange Sie angemeldet sind |
| Windows | Eine Verknüpfung, die personagent bei Ihrer Anmeldung startet. Ist **Im Hintergrund ausführen** unter **Einstellungen > Allgemein** eingeschaltet, erscheint dabei nur das Symbol im Infobereich, sonst öffnet sich das Fenster. `restart` ist nicht verfügbar |

Unter Linux und macOS behält der Dienst den `PATH` des Terminals bei, in dem er installiert wurde. Mit `uvx` gestartet, ist personagent nur vorübergehend vorhanden und kann nicht als Dienst eingerichtet werden.

### Docker

Mit der Datei [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) aus dem Repository:

```
docker compose up -d
docker compose logs personagent      # zeigt das erzeugte Passwort der Seite
```

Ohne Compose:

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Öffnen Sie `http://<server>:8090/` und melden Sie sich mit dem Passwort aus dem Protokoll an. Das Image steht für amd64 und arm64 bereit. Es läuft als Benutzer 1000; der personagent-Ordner ist `/data`. Ein Bind-Mount muss für diesen Benutzer beschreibbar sein.

- **Passwort.** Beim ersten Start wird eines erzeugt und einmal ausgegeben. Um ein eigenes festzulegen, setzen Sie `PAGE_PASSWORD` in der Umgebung oder führen Sie `docker compose exec personagent personagent page password` aus, ohne Compose `docker exec -it personagent personagent page password`.
- **Zeitzone.** Ein Container verwendet UTC. Stellen Sie die Zeitzone der Figur unter **Einstellungen > Antworten** ein; ihre Uhr und ihre Ruhezeiten richten sich danach.
- **Weitere Einstellungen** stehen in `/data/.env`. Mit `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` ändern Sie beispielsweise eine davon; wirksam wird die Änderung mit `docker compose restart`.
- **Netzwerke.** Unter Docker Desktop erscheinen der Seite alle Geräte unter derselben Adresse; falsche Passwörter zählen daher für alle gemeinsam. Veröffentlichen Sie den Port in einem Netzwerk, dem Sie nicht vertrauen, als `127.0.0.1:8090:8090`, und verwenden Sie einen SSH-Tunnel oder einen Proxy auf demselben Computer.
- **Plattformen über AstrBot** funktionieren ebenfalls. AstrBot wird in das Volume heruntergeladen und belegt mehrere Hundert Megabyte.
- **Ein eigener Konnektor** verwendet das Netzwerk des Containers mit: `network_mode: "service:personagent"` in Compose oder `--network container:personagent`. Er sendet an `http://127.0.0.1:8080` mit dem `CONNECTOR_TOKEN` aus `/data/.env`.

## Updates

personagent fragt höchstens einmal am Tag bei pypi.org, ob es eine neuere Version gibt; `UPDATE_CHECK_ENABLED=false` schaltet dies aus. Gibt es eine, zeigen die Seite und das Terminal den Befehl für Ihre Installation:

| Installiert mit | Befehl |
|---|---|
| Einzeiliges Installationsprogramm oder `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| Klon | `git pull`, danach `python -m pip install -e .` |
| Docker mit Compose | `docker compose pull && docker compose up -d` |
| Docker ohne Compose | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent`, danach `docker run` wie zuvor; das Volume bleibt erhalten |

Speichern Sie zuerst unter **Einstellungen > Daten** eine Sicherung; bei Docker kopieren Sie sie mit `docker compose cp personagent:/data/backups .` aus dem Container. Beenden Sie personagent vor dem Update und starten Sie es danach; bei einem Dienst unter Linux oder macOS führen Sie nach dem Update `personagent service restart` aus.

<a id="plattformen-verbinden"></a>

## Plattformen

Die Seite führt unter **Chat-Apps > Alle Apps** alle Plattformen mit den jeweiligen Schritten auf. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK und Stoat verbindet personagent selbst. Die übrigen laufen über AstrBot, ein Programm eines Drittanbieters, das personagent herunterlädt und ausführt. Die meisten benötigen weder eine öffentliche Adresse noch ein weiteres Programm; die Ausnahmen stehen [unten](#plattformen-mit-öffentlicher-adresse-oder-weiterer-software).

### Wer eine Antwort erhält

Auf einer Plattform, die über die Seite oder mit `personagent connect` verbunden wurde, müssen Sie neue Chats genehmigen: Eine neue Person erhält einen kurzen Code, eine neue Gruppe die Mitteilung, dass sie noch nicht genehmigt ist. Über die Anfrage entscheiden Sie oben in der Ansicht **Chats** oder im Terminal:

```
personagent access                       # offene Anfragen mit ihren Codes und bisherige Entscheidungen
personagent access approve CODE          # oder: decline CODE
personagent access admin CODE            # das ist mein Konto
personagent access undo ID               # eine Genehmigung oder Ablehnung zurücknehmen
personagent access policy telegram open  # ohne Genehmigung antworten; approve schreibt sie wieder vor
```

Eine Anfrage verfällt nach 3 Tagen. Die **Zulassungsliste** unter **Einstellungen > Zugriff** enthält Gruppen und Personen, die keine Genehmigung benötigen; ist die Genehmigung für eine Plattform ausgeschaltet, antwortet die Figur dort nur den aufgeführten. Ihre eigenen Konten stehen unter **Personen** bei Ihrem Namen. Soll die Figur in einer Gruppe nicht mehr antworten, wählen Sie unter **Chats** im Menü **Mehr** der Gruppe **Stummschalten**; mit **Pausieren** oben rechts im Menü **Mehr** antwortet sie nirgends mehr.

### Welches Konto der Bot verwendet

| Verbindung | Anmeldung als | Zu beachten |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat und die meisten Plattformen über AstrBot | Bot der Plattform, über die Schnittstelle für Bots | Die Entwicklerbedingungen und Limits der Plattform |
| Matrix, Twitch, IRC | Gewöhnliches Konto, das Sie für den Bot erstellen | Die Regeln des Servers und des Kanals. Auf Libera.Chat etwa benötigt ein KI-Bot die Erlaubnis der Operatoren des Kanals |
| OneBot v11 (NapCat, LLBot, Lagrange); WhatsApp, Signal und andere über mautrix-Brücken | Persönliches Konto, das ein inoffizieller Client steuert | Die Plattform kann das Konto einschränken oder sperren. Verwenden Sie ein Zweitkonto, niemals Ihr Hauptkonto |

Weisen Sie alle Beteiligten eines Chats darauf hin, dass sie mit einer KI schreiben. Welche Daten Ihren Computer verlassen, steht im Benutzerhandbuch unter [Datenschutz und Einwilligung](guide.de.md#datenschutz-und-einwilligung).

### Plattformen mit öffentlicher Adresse oder weiterer Software

Die ersten drei Plattformen empfangen Nachrichten über einen Callback-Port. Er lässt sich beim Verbinden ändern und muss aus dem Internet erreichbar sein, in der Regel über einen Reverse-Proxy mit HTTPS.

| Plattform | Voraussetzung | Standardport oder -adresse |
|---|---|---|
| WeCom-App | Corp ID, Secret, Callback-Token, EncodingAESKey. Nur private Chats | 6195 |
| WeChat Official Account | AppID, AppSecret, Token, EncodingAESKey. Nur private Chats | 6194 |
| QQ (Webhook) | AppID, AppSecret. Für die meisten Bots ist der QR-Code unter QQ die bessere Wahl; er benötigt keine öffentliche Adresse | 6196 |
| OneBot v11 | Ein Programm wie NapCat mit einem QQ-Zweitkonto; siehe [unten](#qq-über-napcat-onebot) | `ws://127.0.0.1:6199/ws` |
| Satori | Ein Satori-Server wie Koishi | `http://localhost:5140/satori/v1` |

In Docker veröffentlichen Sie auch den Callback-Port, zum Beispiel mit `-p 6195:6195`.

<a id="über-ein-astrbot-das-sie-bereits-betreiben"></a>

### Über eine eigene AstrBot-Installation

Wenn Sie AstrBot bereits betreiben, kann personagent darüber antworten. Führen Sie auf demselben Computer aus:

```
personagent connect astrbot                 # fragt nach dem Ordner, den Gruppen und den Personen
personagent connect astrbot <data folder>   # fragt nichts
```

Der Befehl installiert das Plugin und trägt auf beiden Seiten dasselbe `CONNECTOR_TOKEN` ein. Starten Sie AstrBot neu, starten Sie personagent und tragen Sie die Chats, die weitergeleitet werden sollen, in `groups` und `dm_users` des Plugins ein; solange beide leer sind, wird nichts weitergeleitet. Führen Sie den Befehl nach jedem Update von personagent erneut aus.

Läuft AstrBot auf einem anderen Computer oder in einem Container, installieren Sie in AstrBot die Datei `astrbot_plugin_personagent.zip` der [neuesten Version](https://github.com/wangkant/personagent/releases/latest). Setzen Sie dort `personagent_url` auf eine HTTPS-Adresse von personagent und `connector_token` auf den Wert von `CONNECTOR_TOKEN`; unverschlüsseltes HTTP funktioniert nur innerhalb eines Computers. Siehe [Die Endpunkte freigeben](#die-endpunkte-freigeben). Für einen Container auf demselben Computer eignet sich auch das Host-Netzwerk, wie es das README des Plugins beschreibt.

Das [README des Plugins](../integrations/astrbot/astrbot_plugin_personagent/README.de.md) führt alle Optionen auf. Koishi und andere Satori-Server können auch den [Satori-Konnektor](../integrations/satori/README.de.md) verwenden. Verschlüsselte Matrix-Räume und mautrix-Brücken benötigen den [Matrix-Konnektor](../integrations/matrix/README.de.md).

### QQ über NapCat (OneBot)

Für den offiziellen QQ-Bot, den Sie per QR-Code verbinden, benötigen Sie diesen Abschnitt nicht. NapCat meldet sich stattdessen mit einem persönlichen QQ-Zweitkonto an; das Risiko ist [oben](#welches-konto-der-bot-verwendet) beschrieben.

NapCat wurde im November 2026 eingestellt und kann nicht mehr heruntergeladen werden; die Schritte gelten daher für eine bereits vorhandene Kopie. [LLBot](https://luckylillia.com/guide/install_astrbot) und Lagrange verwenden dasselbe Protokoll, OneBot v11; personagent wurde damit nicht getestet.

1. Melden Sie sich in NapCat mit dem Zweitkonto an. Fügen Sie dieses Konto selbst zu den Gruppen hinzu.
2. Verbinden Sie unter **Chat-Apps** die Plattform **OneBot v11** und behalten Sie Port 6199 bei.
3. Fügen Sie in der Weboberfläche von NapCat einen WebSocket-Client mit der URL `ws://127.0.0.1:6199/ws` hinzu und aktivieren Sie ihn.
4. Tragen Sie die Nummer des Kontos als `QQ_BOT_ID` in `.env` ein und starten Sie personagent neu.

Mit einem eigenen AstrBot führen Sie statt Schritt 2 `personagent connect astrbot <data folder> --qq` aus. Beide Wege setzen `CONNECTOR_QQ_PLATFORMS=aiocqhttp`; damit werden QQ-Nummern ohne Präfix gespeichert. Behalten Sie diese Einstellung bei: Das Gedächtnis ist nach diesen IDs geordnet; ohne die Einstellung beginnt jeder Chat von vorn.

`QQ_ONEBOT_URL`, die Adresse des HTTP-Servers von NapCat, ist optional. Ist sie angegeben, beantwortet personagent auch Erwähnungen der letzten Stunde, die eingegangen sind, während es offline war.

Das direkte Senden von NapCat an `/v1/onebot` ist veraltet, bleibt in den Versionen 1.x aber möglich. Erforderlich sind `QQ_BOT_ID` und `QQ_ONEBOT_URL` sowie `QQ_ONEBOT_SECRET`, wenn NapCat auf einem anderen Computer läuft. Verwenden Sie diesen Weg nicht zusammen mit AstrBot für dasselbe Konto, sonst trifft jede Nachricht doppelt ein.

<a id="mehr-als-eine-plattform"></a>

## Mehrere Plattformen

Auf allen Plattformen schreibt dieselbe Figur. Jeder Chat hat sein eigenes Gedächtnis; was Sie der Figur privat mitteilen, ist in den privaten Chats aller Konten bekannt, die als Ihre eingetragen sind. Binden Sie denselben Chat nicht über zwei Verbindungen ein, sonst wird jede Nachricht doppelt beantwortet.

Die Figur kann von sich aus schreiben, wo die Plattform dies einem Bot erlaubt. Mit `PROACTIVE_PLATFORMS=qq_official` beschränken Sie dies beispielsweise auf den offiziellen QQ-Bot. QQ lässt nur wenige solcher Nachrichten zu, und Benutzer können sie abschalten.

## Die Endpunkte freigeben

Bei `personagent up` sind die Endpunkte der Figur nur auf diesem Computer erreichbar. Freigeben müssen Sie sie nur für einen Konnektor auf einem anderen Computer:

1. Stellen Sie sicher, dass `CONNECTOR_TOKEN` in `.env` gesetzt ist. Die Seite und `personagent up` erzeugen einen Wert; für `personagent run` tragen Sie einen langen zufälligen Wert ein.
2. Richten Sie auf demselben Computer einen HTTPS-Reverse-Proxy ein und leiten Sie an `127.0.0.1:8080` weiter; `personagent up` kann weiterlaufen. Nur für einen Proxy auf einem anderen Computer setzen Sie `SERVER_HOST=0.0.0.0` und starten mit `personagent run`, da `up` `SERVER_HOST` ignoriert. Die Konnektoren senden nur an ihren eigenen Computer oder an HTTPS mit dem Token.
3. Geben Sie den Body unverändert weiter, da er signiert ist, und achten Sie darauf, dass die Uhren beider Computer höchstens fünf Minuten voneinander abweichen.

Setzen Sie das Token, bevor Sie einen Proxy hinzufügen, auch auf einem einzelnen Computer: Ein Proxy kann eine Anfrage von außen wie eine lokale erscheinen lassen.

| Endpunkt | Zweck |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | Eingehende Nachrichten und ausgehende Nachrichten, die die Figur von sich aus sendet; siehe das [Konnektor-Protokoll](connectors.de.md) |
| `GET /health` | Ob der Dienst läuft; für alle zugänglich und ohne Modellanfrage |
| `GET /health/details` | Prüft zusätzlich das Modell und die übrigen Dienste, höchstens einmal in der Minute, mit einigen kleinen Anfragen. Senden Sie das Token als `X-Personagent-Token`. Status 503, wenn das Modell nicht antwortet |

<a id="einstellungen-zur-feinabstimmung"></a>

## Einstellungen

Die Tabelle nennt alle Einstellungen mit ihrem Standardwert. Endet ein Name auf `_S`, ist der Wert in Sekunden angegeben. Bei der ersten Einrichtung wird das Nötige ausgefüllt; alles andere können Sie unverändert lassen. [`.env.example`](../.env.example) erläutert die gängigen Einstellungen ausführlicher.

| Einstellung | Standard | Bedeutung |
|---|---|---|
| **Modell** | | |
| `LLM_API_KEY` | | Schlüssel des Modelldienstes |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Adresse eines beliebigen OpenAI-kompatiblen Dienstes, auch eines lokalen. Die Einrichtung trägt den Dienst Ihrer Wahl ein |
| `LLM_MODEL` | `deepseek-flash` | Name des Modells bei diesem Dienst |
| `LLM_DM_MODEL` | `LLM_MODEL` | Anderes Modell für private Chats |
| `LLM_JUDGE_MODEL` | Ersatzmodell, sonst `LLM_MODEL` | Günstiges Modell für schnelle Entscheidungen und zum Ordnen des Gedächtnisses |
| `LLM_FALLBACK_MODEL` | | Ersatzmodell, wenn das Hauptmodell ausgelastet ist oder ausfällt |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | wie beim Hauptmodell | Dienst und Schlüssel des Ersatzmodells |
| `LLM_FALLBACK_THINKING` | `false` | Sendet das Feld `thinking` von DeepSeek ohne vorherigen Test an den Dienst des Ersatzmodells |
| `LLM_FALLBACK_DURATION_S` | `180` | Wie lange das Ersatzmodell einspringt und wie lange ein ausgefallenes Modell übersprungen wird |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | Nach so vielen Anfragen in dieser Zeit verwenden Antworten ohne Ansprache das Ersatzmodell |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | Wie lange ein Modell nach Status 429 übersprungen wird |
| `LLM_TIMEOUT_S` | `120` | Zeitlimit einer Anfrage; ein Durchgang darf das 1,5-Fache dauern |
| `LLM_MAX_RETRIES` | `2` | Wiederholungen nach einem vorübergehenden Fehler |
| **Figur** | | |
| `PERSONA_NAME` | | Der Name, auf den die Figur hört |
| `PERSONA_FILE` | `persona.txt` | Beschreibung der Figur, im personagent-Ordner |
| `PERSONA_CARD_FILE` | `persona.card.json` | Antwortstil, im personagent-Ordner |
| `PERSONA_AVATAR` | | Bild auf der Seite: der Schlüssel einer fertigen Figur, etwa `deepseek`, oder `own` für Ihr eigenes Bild im personagent-Ordner (`avatar.png`, `.jpg` oder `.webp`) |
| `PERSONA_VERSION` | | Mit einer neuen Bezeichnung wird das aus Korrekturen Gelernte nicht mehr verwendet; mit der alten gilt es wieder |
| `PERSONA_TZ_OFFSET_HOURS` | wie dieser Computer; `8` bei Chinesisch | Stunden vor UTC, von `-12` bis `14` |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR` oder `ru` |
| **Zugriff** | | IDs haben die Form `platform:id` und werden durch Kommas getrennt |
| `ADMIN_IDS` | | Ihre eigenen Konten |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | Wie die Figur Sie nennt und Ihre Beziehung zu ihr |
| `ACCESS_APPROVAL_PLATFORMS` | | Plattformen, auf denen neue Chats auf Genehmigung warten |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | Gruppen und Personen, denen die Figur antwortet; gibt es für eine Plattform einen Eintrag, antwortet sie dort nur den eingetragenen |
| `ACCESS_PAUSED_GROUPS` | | Stummgeschaltete Gruppen |
| `AGENT_ENABLED` | `true` | Mit `false` wird nichts beantwortet |
| **Gespräch** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | Antwortet in Gruppen nur, wenn die Figur angesprochen wird |
| `CHAT_TRIGGER_COUNT` | `30` | Nachrichten in einer Gruppe, bevor die Figur überlegt, sich zu beteiligen |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | Wie lange sie nach einer Antwort dem Gespräch folgt |
| `CHAT_CONTEXT_MESSAGES` | `120` | Letzte Nachrichten, die je Chat vorgehalten werden; eine Antwort liest höchstens 60 |
| `PROACTIVE_ENABLED` | `false`; `me` in einem neuen personagent-Ordner | Schreibt von sich aus: `false` (nie), `me` (nur Ihnen, privat) oder `true` (auch in genehmigten Chats) |
| `PROACTIVE_PLATFORMS` | alle | Plattformen, auf denen sie von sich aus schreiben darf |
| `PROACTIVE_INTERVAL_S` | `1500` | Wie oft sie dies erwägt |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | Wie lange zuvor niemand geschrieben haben darf, in einer Gruppe und privat |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | Mindestabstand zwischen zwei solchen Nachrichten, in einer Gruppe und privat |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | Wahrscheinlichkeit bei jeder Prüfung, in einer Gruppe und privat |
| **Gedächtnis** | | |
| `MEMORY_SHARE_ROOMS` | `false` | Verwendet das Wissen einer Gruppe über eine Person auch in anderen Gruppen |
| `MEMORY_CALLS_PER_DAY` | `40` | Modellanfragen am Tag zum Ordnen des Gedächtnisses; `0` schaltet das Ordnen aus |
| `MEMORY_KEEP_RECENT` | `true` | Behält die letzten Nachrichten 72 Stunden lang über Neustarts hinweg |
| `MEMORY_LOG_DAYS` | `30` | Wie viele Tage das Chatprotokoll aufbewahrt wird; bei `0` wird keines geführt und das vorhandene gelöscht |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | Höchstzahl der Fakten und der Ereignisse je Chat |
| `MEMORY_PROMPT_CHARS` | `2400` | Wie viele Zeichen aus dem Gedächtnis in eine Antwort einfließen |
| `MEMORY_TIDY_EVERY` | `8` | Nach wie vielen neuen Notizen das Gedächtnis geordnet wird; `0` schaltet das Ordnen aus |
| `MEMORY_FILE` | `memory.json` | Datei für Fakten, in `AGENT_RUNTIME_DIR` |
| **Websuche und Bilder** | | |
| `TAVILY_API_KEY` | | Schlüssel für die Suche mit Tavily; ohne Schlüssel werden DuckDuckGo und andere Suchmaschinen verwendet |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | Modell, das Bilder beschreibt; ohne Angabe werden Bilder nicht gelesen |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | Maximale Größe eines Bildes |
| `EMBEDDING_MODEL` | | Modell, mit dem Erinnerungen auch nach ihrer Bedeutung und nicht nur nach Wörtern gefunden werden |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | wie beim Hauptmodell | Dienst und Schlüssel des Embedding-Modells |
| **Lernen aus Korrekturen** | | |
| `REACT_LEARN_ENABLED` | `true` | Liest Reaktionen auf ihre Antworten |
| `REACT_LEARN_ADMIN_ONLY` | `false` | Lernt nur von Ihnen |
| `REACT_ELICIT_ENABLED` | `true` | Fragt nach einer Zurückweisung, auf die keine Antwort folgte, einmal, was falsch war |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | Wartezeit vor der Frage und zwischen zwei Fragen |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | Wie lange eine Antwort auf eine Reaktion wartet und wie viele Antworten gleichzeitig warten |
| `REACT_FIX_WINDOW_S` | `600` | Wie lange nach einer Korrektur die nächste Antwort als die verbesserte gilt |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | Modell, das Reaktionen liest |
| `PROMOTE_AUTO_ENABLED` | `true` | Mit `false` wird nichts neu Gelerntes verwendet |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | Wie viele übereinstimmende Reaktionen erforderlich sind, wie viele davon eindeutig sein müssen und von wie vielen Personen sie stammen müssen. Niedrigere Werte als die Standardwerte sind nicht möglich |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | Zählt nur Reaktionen aus demselben Chat zusammen |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | Tage, bis eine Reaktion nicht mehr zählt und bis ein offener Fall entfällt; `0` bedeutet nie |
| `PROMOTE_JUDGE_ENABLED` | `true` | Die Figur entscheidet Fälle, die die Reaktionen offen lassen |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | Modell für diese Entscheidungen |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | Wie oft sie entscheidet und wie viele Fälle auf einmal |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | Höchstzahl der gelernten Antworten und der Korrekturen, die verwendet werden; `0` bedeutet unbegrenzt |
| **Seite und Dienst** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | Siehe [Die Seite von einem anderen Gerät aus](#die-seite-von-einem-anderen-gerät-aus) |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | Adresse und Port der Endpunkte der Figur; `SERVER_HOST` gilt nur für `personagent run` |
| `SERVER_MAX_BODY_BYTES` | `8000000` | Maximale Größe einer Anfrage |
| `SERVER_LOG_FILE` | | Schreibt das Protokoll zusätzlich in diese Datei; sie kann Gespräche enthalten |
| `UPDATE_CHECK_ENABLED` | `true` | Sucht einmal am Tag nach Updates |
| `PERSONAGENT_MIRROR` | `auto` | Spiegelserver in Festlandchina für den Download von AstrBot: `auto`, `cn` oder `off` |
| `AGENT_HOME` | `~/personagent` | Der personagent-Ordner; in einem Klon der Klon selbst |
| `AGENT_RUNTIME_DIR` | `runtime` | Ordner für Gedächtnis und Protokolle, im personagent-Ordner |
| `DASHBOARD_ENABLED` | `true` | Mit `false` kann die Seite das Gedächtnis nicht ändern, während die Figur läuft |
| **Konnektoren** | | |
| `CONNECTOR_TOKEN` | wird erzeugt | Gemeinsames Geheimnis von personagent und den Konnektoren |
| `CONNECTOR_QQ_PLATFORMS` | | Konnektor-Plattformen, deren IDs QQ-Nummern sind, etwa `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | Sendet über den Konnektor, was die Figur von sich aus sagt |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | Ältere Nachrichten werden abgelehnt |
| `CONNECTOR_MAX_INFLIGHT` | `64` | Höchstzahl gleichzeitig bearbeiteter Nachrichten |
| **QQ über NapCat** | | |
| `QQ_BOT_ID` | | Die QQ-Nummer des Bot-Kontos |
| `QQ_ONEBOT_URL` | | Adresse des HTTP-Servers von NapCat |
| `QQ_ONEBOT_IMAGE_DIR` | | Bilderordner von NapCat, wenn es Dateipfade übergibt |
| `QQ_ONEBOT_SECRET` | | Geheimnis des veralteten `/v1/onebot` |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | Höchstzahl gleichzeitig bearbeiteter Anfragen an `/v1/onebot` |
| **Wartung** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | Dateigröße, ab der vor zu großen Lerndateien gewarnt wird |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | Bewertungsmodell für [`tools/behavior_eval.py`](connectors.de.md#skripte-in-tools) |

## Dateien im personagent-Ordner

| Datei oder Ordner | Inhalt | Vertraulich |
|---|---|---|
| `.env` | Einstellungen und Schlüssel im Klartext | Schlüssel |
| `persona.txt`, `persona.card.json` | Beschreibung der Figur und Antwortstil | |
| `data/` | Eigene Hintergrundnotizen, Wortfilter und Beispieldialoge | |
| `platforms/` | Anmeldungen der Plattformen und das AstrBot, das personagent ausführt | Anmeldungen |
| `runtime/` | Gedächtnis, letzte Nachrichten, aus Korrekturen Gelerntes, Genehmigungen; das Chatprotokoll in `log/`, Protokolle in `desktop/` | Gespräche |
| `stickers/` | Aus Chats gesammelte Bilder | Bilder |
| `backups/` | Sicherungen, nicht verschlüsselt | Schlüssel, Anmeldungen, Gespräche |

Die folgenden Dateien können Sie selbst anlegen; sie gelten nach einem Neustart:

- **`persona.card.json`** enthält Spitznamen, auf die die Figur hört, und zwei Regeln für ihre Antworten: `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`.
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json` und `data/examples.<lang>.jsonl`** sind die Hintergrundnotizen, die Wortfilter und die Beispieldialoge. `<lang>` ist `zh` für Chinesisch und `en` für jede andere Sprache. Mitgeliefert werden nur Filter, und eine eigene Datei ersetzt sie. Das `pattern` eines Filters ist ein regulärer Ausdruck von Python; die Aktion `replace` ersetzt den Treffer, `reject` verwirft die ganze Antwort. Je ein Beispiel, in dieser Reihenfolge:

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **Ein `[style]`-Block in `persona.txt`** ändert das Verhalten der Figur in privaten Chats:

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  Der erste Wert ist jeweils der Standard: `length`, die Länge (`short`, `medium`, `long`), `vent`, wenn jemand Dampf ablässt (`hold`, `ask`, `solve`), `recs`, wenn jemand um eine Empfehlung bittet (`ask_back`, `offer`), `good_news`, bei guten Nachrichten (`cheer`, `deadpan`), `particles`, Füllwörter (`capped`, `free`, `none`), und `fatigue`, wenn sie genug hat (`stock`, `own`).

<a id="kosten"></a>

## Kosten und Sicherung

- **Modellanfragen.** Eine Nachricht benötigt in der Regel ein bis zwei Anfragen; auch schnelle Entscheidungen, Lernen und Gedächtnis verwenden das Modell. **Einstellungen > Modell** und `personagent doctor` zeigen die Anfragen von heute und der letzten 7 Tage. Wie gut sich die Figur unterhält, hängt vor allem vom Modell ab.
- **Prüfungen.** `personagent doctor` und `/health/details` senden einige kleine Anfragen. Bei einem kostenlosen Modell zählen sie zu dessen Tageslimit; bei OpenRouter beträgt es 50.
- **Kosten senken.** Setzen Sie ein günstiges `LLM_JUDGE_MODEL`, schalten Sie `CHAT_ONLY_WHEN_CALLED` ein oder verringern Sie `MEMORY_CALLS_PER_DAY`.
- **Sicherung.** Beenden Sie personagent und kopieren Sie den personagent-Ordner, oder speichern Sie unter **Einstellungen > Daten** eine Sicherung. Eine auf der Seite erstellte Sicherung enthält Schlüssel, Anmeldungen und die letzten Nachrichten jedes Chats, jedoch weder das vollständige Chatprotokoll (`runtime/log/`) noch die Protokolldateien.

## Wenn der Bot verstummt

Führen Sie zuerst `personagent doctor` aus; der Befehl nennt die meisten Ursachen und deren Abhilfe. Gehen Sie danach die folgende Tabelle von oben nach unten durch:

| Symptom | Ursache und Abhilfe |
|---|---|
| Es kommt nichts an | Die Plattform ist nicht verbunden: Siehe **Chat-Apps**, `direct.log` oder `astrbot.log`. WeChat stellt Gruppen nie zu. Ein QQ-Bot erhält nur die Gruppennachrichten, die ihn erwähnen, sofern der Inhaber der Gruppe nicht alle erlaubt |
| Ein neuer Chat erhält einen Code oder die Mitteilung, dass er noch nicht genehmigt ist | Der Chat wartet auf Genehmigung, oben in der Ansicht **Chats** oder in `personagent access` |
| `personagent run` oder das Protokoll zeigt `OFF:` | Der Schlüssel fehlt (`LLM_API_KEY`), oder Antworten sind ausgeschaltet (`AGENT_ENABLED`) |
| Kein Chat erhält eine Antwort, und die Seite zeigt **Pausiert** | Wählen Sie **Starten** |
| Laut Protokoll hat das Modell den Schlüssel abgelehnt, oder das Guthaben ist aufgebraucht | Tragen Sie einen gültigen Schlüssel ein, oder laden Sie das Guthaben beim Modelldienst auf. `LLM_FALLBACK_MODEL` überbrückt kurze Ausfälle |
| Die Figur antwortet privat, aber nicht in einer Gruppe | Die Zeile in der Gruppe unter **Chats** nennt den Grund. Meist wurde sie nicht angesprochen, die Gruppe steht nicht in `ACCESS_GROUPS`, oder sie ist stummgeschaltet (`ACCESS_PAUSED_GROUPS`) |
| Sie beteiligt sich nachts kaum | Von 02:00 bis 07:00 Uhr ihrer Ortszeit schreibt sie meist nur, wenn sie angesprochen wird. Prüfen Sie `PERSONA_TZ_OFFSET_HOURS` |
| Nachrichten, die während eines Neustarts eintrafen, bleiben unbeantwortet | Gruppennachrichten, die älter als 10 Minuten sind, werden gelesen, aber nicht beantwortet |
| Das eigene Modell von AstrBot antwortet | Das Plugin hat personagent nicht erreicht; das Protokoll von AstrBot nennt den Grund. `403`: Die Token unterscheiden sich, oder die Uhren weichen um mehr als fünf Minuten voneinander ab. `refusing unsafe personagent_url`: Verwenden Sie die Adresse desselben Computers oder HTTPS. `timed out`: Erhöhen Sie `timeout_s` auf mehr als das Dreifache von `LLM_TIMEOUT_S`, da eine Nachricht zuerst auf die vorherige warten kann |
| Erwähnungen über NapCat werden nicht bemerkt | `QQ_BOT_ID` fehlt oder ist falsch |
| Das Gelernte ist verschwunden | Es wurde eine andere Persona gewählt, `PERSONA_VERSION` wurde geändert, oder bei NapCat fehlt `CONNECTOR_QQ_PLATFORMS` |
| personagent startet nicht | Beim Start wird der Grund ausgegeben: ein belegter Port, eine beschädigte Gedächtnisdatei (mit der Kopie, aus der Sie sie wiederherstellen), ein zweites personagent im selben personagent-Ordner oder Einstellungsnamen aus der Zeit vor 1.0, die `personagent doctor --fix` umbenennt |

Trifft nichts davon zu, [erstellen Sie ein Issue](https://github.com/wangkant/personagent/issues/new/choose) mit der Ausgabe von `personagent doctor`. Entfernen Sie zuvor Schlüssel und Konto-IDs.
