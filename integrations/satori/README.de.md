# Satori-Konnektor

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Dieser Konnektor verbindet [personagent](https://github.com/wangkant/personagent) mit einem [Satori](https://satori.chat)-Server. Satori ist ein plattformübergreifendes Chat-Protokoll. Ein Server wie [Koishi](https://koishi.chat) (mit seinem Plugin `server-satori`) oder LuckyLilliaBot meldet sich bei den Plattformen an, und ein Client wie dieser Konnektor empfängt die Nachrichten aller Anmeldungen über eine einzige WebSocket-Verbindung. Ein Konnektor genügt daher, um die Figur auf jede Plattform zu bringen, für die der Server einen Adapter hat.

Satori und Koishi sind Software von Dritten. personagent benötigt sie weder für QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK und Stoat, die es selbst verbindet, noch für die Plattformen, die Sie auf der Seite über AstrBot einrichten. Verwenden Sie diesen Konnektor, wenn Sie bereits Koishi betreiben oder eine Plattform benötigen, die nur Koishi erreicht. Auf der Seite können Sie einen solchen Server unter **Chat-Apps > Satori** ebenfalls verbinden, doch teilen sich dann alle Kanäle eines Servers einen Chat; dieser Konnektor hält sie getrennt und lässt Sie wählen, welche Chats weitergeleitet werden.

Der Konnektor leitet jede zugelassene Nachricht als einheitliches Ereignis an `POST /v1/events` von personagent weiter ([docs/connectors.de.md](../../docs/connectors.de.md)) und sendet die Antworten über Satori zurück. Er fragt außerdem die Outbox von personagent ab, sodass geplante Gesprächseröffnungen, Nachfragen und Entschuldigungen den Chat erreichen.

[satori-python](https://github.com/RF-Tar-Railt/satori-python) übernimmt die Satori-Seite: die WebSocket-Verbindung, die Liste der Anmeldungen und die HTTP-API. Dieser Konnektor übersetzt zwischen Satori und dem Ereignisformat von personagent; zum Signieren und zum Abfragen der Outbox verwendet er [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py).

## Einrichtung mit Koishi

1. **Koishi.** Installieren Sie Koishi mit dem Desktop-Launcher oder mit `npm init koishi@latest`. Fügen Sie in seiner Konsole einen Adapter für Ihre Plattform hinzu, etwa `adapter-telegram` oder `adapter-discord`, konfigurieren Sie ihn und stellen Sie sicher, dass der Bot online ist. Aktivieren Sie die Plugins `server` und `server-satori`. Koishi stellt Satori dann unter `http://127.0.0.1:5140/satori` bereit. Legen Sie für `server-satori` ein `token` fest, wenn der Port nicht nur von diesem Computer aus erreichbar ist.

   Koishi führt seine übrigen Plugins weiterhin aus. Beantwortet eines davon ebenfalls Nachrichten, etwa ein Chat-Modell oder ein Antwort-Plugin, antwortet es zusätzlich zur Figur; der Konnektor kann dies nicht verhindern. Deaktivieren Sie dieses Plugin, oder nehmen Sie die weitergeleiteten Chats davon aus.

2. **personagent.** Führen Sie personagent mit `personagent up` aus; siehe die [Bereitstellungsanleitung](../../docs/deploy.de.md). Laufen Konnektor und personagent auf verschiedenen Hosts, setzen Sie `CONNECTOR_TOKEN` in der `.env` von personagent und machen Sie personagent über HTTPS erreichbar. Setzen Sie das Token, bevor Sie einen Proxy oder Tunnel hinzufügen, auch auf einem einzelnen Host.

3. **Der Konnektor.** Der Konnektor ist ein Skript in diesem Repository. Er benötigt daher eine Kopie des Repositorys (einen Klon oder das ZIP von GitHub) und eine eigene Python-Umgebung, da `satori-python` nicht zu den Abhängigkeiten von personagent gehört. In einem Klon, der bereits das `.venv` von personagent enthält, installieren Sie in diese Umgebung:

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Haben Sie personagent mit pip von PyPI installiert oder starten Sie es mit uvx, erstellen Sie ein eigenes venv neben der Kopie:

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Unter Windows ist der Interpreter `.venv\Scripts\python.exe` oder `connector-venv\Scripts\python.exe`. Kopieren Sie anschließend die Einstellungsdatei:

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   Setzen Sie in `integrations/satori/.env` die URL und das Token des Satori-Servers, die Basis-URL und das `CONNECTOR_TOKEN` von personagent sowie die Chats, die weitergeleitet werden sollen (siehe [Zulassungslisten](#zulassungslisten)). Starten Sie dann den Konnektor mit demselben Interpreter:

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` liest eine andere Einstellungsdatei. Jede Einstellung kann auch als Umgebungsvariable angegeben werden; diese hat Vorrang vor der Datei.

4. **Funktion prüfen.** Für jeden Bot des Servers enthält das Protokoll eine Zeile wie `Satori login telegram:7000 is ONLINE`. Erwähnen Sie den Bot in einer weitergeleiteten Gruppe. Das Protokoll von personagent zeigt den Durchgang, und die Antwort erscheint im Chat. Geschieht nichts, setzen Sie `SATORI_LOG_LEVEL=DEBUG`.

## Einstellungen

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | Der Satori-Server. Ein abschließendes `/v1` ist optional. Der Standard von LuckyLilliaBot ist `http://127.0.0.1:5600`. |
| `SATORI_TOKEN` | | Das Token des Servers (in Koishi das `token` von `server-satori`). |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | Die Basis-URL von personagent. `/v1/events` und `/v1/outbox` werden angehängt. |
| `CONNECTOR_TOKEN` | | Das `CONNECTOR_TOKEN` von personagent. |
| `SATORI_GROUPS` | | Weiterzuleitende Gruppen als Kanal- oder Server-IDs, optional `platform:id`. Ohne Eintrag wird keine weitergeleitet, mit `*` alle. |
| `SATORI_DM_USERS` | | Personen, deren private Chats weitergeleitet werden, als Benutzer-IDs, optional `platform:id`. Ohne Eintrag wird keiner weitergeleitet, mit `*` alle. |
| `SATORI_PLATFORMS` | alle | Beschränkt den Konnektor auf diese Satori-Plattformen. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | Benennt Plattformen für personagent um: `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | Fragt die Outbox von personagent ab. |
| `SATORI_CONNECTOR_ID` | aus `SATORI_URL` | Die ID dieses Konnektors bei personagent. Behalten Sie sie bei. |
| `SATORI_TIMEOUT_S` | `420` | Wie lange ein Durchgang dauern darf. Halten Sie den Wert über 3 × `LLM_TIMEOUT_S` von personagent. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | Lädt öffentliche Bild-URLs im Konnektor herunter, statt die URL an personagent zu übergeben. |
| `SATORI_LOG_LEVEL` | `INFO` | |

Die URL von personagent muss eine Loopback-Adresse sein oder HTTPS mit gesetztem `CONNECTOR_TOKEN` verwenden. Andernfalls startet der Konnektor nicht. Wird `SATORI_TOKEN` über unverschlüsseltes `http` an einen anderen Host gesendet, vermerkt der Konnektor eine Warnung im Protokoll.

## Zulassungslisten

Der Konnektor leitet nur weiter, was Sie zulassen. Sind die Listen leer, leitet er nichts weiter.

- Eine Gruppe ist ein Satori-Kanal. Sie wird weitergeleitet, wenn ihre Kanal-ID oder ihre Server-ID in `SATORI_GROUPS` steht. In Discord oder KOOK lässt eine Server-ID daher jeden Kanal dieses Servers zu, und jeder Kanal bleibt ein eigener Chat.
- Ein privater Chat wird weitergeleitet, wenn die Benutzer-ID des Absenders in `SATORI_DM_USERS` steht.
- Ein Eintrag kann seine Plattform nennen, etwa `telegram:-1001234` oder `discord:4242`, und gilt dann nur auf dieser Plattform. Ein Eintrag ohne Plattform gilt auf jeder.
- `*` leitet jede Gruppe (oder jeden privaten Chat) weiter und kennzeichnet das Ereignis mit `prefiltered: false`. Dann entscheiden `ACCESS_GROUPS` und `ACCESS_DM_USERS` von personagent, und eine Plattform ohne Einträge dort wird abgelehnt.

Das Koishi-Plugin `inspect` gibt die Plattform-, Kanal-, Server- und Benutzer-IDs einer Nachricht aus.

## Plattformnamen und QQ

personagent speichert IDs als `<platform>:<id>`; die Plattform ist die der Satori-Anmeldung (`telegram`, `discord`, `onebot` und so weiter). Sie steht in der Protokollzeile aus Schritt 4. Zwei Sonderfälle:

- **QQ über OneBot** (`adapter-onebot` von Koishi, dahinter NapCat oder LuckyLilliaBot) verwendet QQ-Nummern als IDs. Damit erhalten bleibt, was personagent in einer bestehenden QQ-Installation gelernt hat, tragen Sie die Plattform in `CONNECTOR_QQ_PLATFORMS` von personagent ein (`CONNECTOR_QQ_PLATFORMS=onebot`). Ihre IDs werden dann ohne Präfix gespeichert, wie QQ-Nummern von NapCat, und die QQ-Einträge von `ACCESS_GROUPS` und `ACCESS_DM_USERS` gelten für sie. Tun Sie dies nur bei einer Plattform, deren IDs tatsächlich QQ-Nummern sind. Der eigene Satori-Server von LuckyLilliaBot nennt die Plattform `ntqq`; auch ihre IDs sind QQ-Nummern.
- **Die offizielle QQ-Bot-API** (`adapter-qq` von Koishi) nennt ihre Plattform `qq`, ihre IDs sind jedoch OpenIDs und keine QQ-Nummern. Der Konnektor benennt die Plattform in `qqbot` um; `SATORI_PLATFORM_NAMES` hat Vorrang vor dieser Umbenennung. Über Koishi antwortet die Figur dort nur in Gruppen: `server-satori` sendet die Antwort auf einen privaten Chat an den Endpunkt für Gruppen, und QQ lehnt sie ab. personagent kann offizielle QQ-Bots auch selbst verbinden, ohne Koishi.

## Was funktioniert

| Funktion | Status |
|---|---|
| Gruppenchats und private Chats | Ja. Ein privater Chat ist ein `DIRECT`-Kanal oder eine Nachricht ohne Server. Ein Thema in Telegram gehört zum Chat seiner Gruppe, und Antworten erreichen es als Antwort auf die Nachricht. |
| Erkennung der Ansprache (`addressed`) | Ein `<at>` des Bots (über die ID oder über den Namen des Bots, wenn der Server keine ID liefert) und eine Antwort auf eine Nachricht des Bots. `@all` zählt als Text, nicht als Erwähnung. |
| Zitierte Nachrichten | Text, Absender und ID des Zitats, aus einem `<quote>`-Element oder aus `message.quote`. Ein Zitat, das nur eine ID enthält, wird beim Server nachgeschlagen. |
| Weitergeleitete Nachrichten | Als Worte einer anderen Person gekennzeichnet, mit dem Namen, den der Server angibt. Ein Chatverlauf, den der Server nicht abgerufen hat, wird nur als solcher gemeldet. |
| Eingehende Bilder | `data:`- und `internal:`-Bilder sowie Bilder auf dem Satori-Server werden eingebettet. Öffentliche URLs werden weitergegeben, damit personagent sie abruft. Ein Bild aus einem privaten Netzwerk oder eines, das sich nicht herunterladen lässt, wird ohne seine URL als `media`-Segment der Art `photo` gesendet. Höchstens 4 Downloads und 4 MB eingebettete Bilder je Nachricht. |
| Sticker und Emojis | Ein Sticker, dessen Bild der Server mitsendet, kommt als Bild an, das als Sticker gekennzeichnet ist. `<emoji>` und `<face>` von QQ kommen als Emoji an, und die Figur weiß, dass sie sie nicht sehen kann. |
| Sprachnachrichten, Videos, Dateien | Als `media`-Segmente gesendet (`voice`, `video` und `file` mit dem Dateinamen); personagent entscheidet, wie die Figur davon erfährt. |
| Antworten | Text sowie Bilder als `data:`-URIs, jeweils als eigene Nachricht mit kurzem Abstand. In Gruppen wird eine Erwähnung, die personagent verlangt, zu einem `<at>`. Ein Text mit mehr als 1950 Zeichen wird aufgeteilt, da Discord höchstens 2000 annimmt. |
| Plattformen mit passiver Antwort | Antworten enthalten den `referrer` des Ereignisses. Der Koishi-Adapter für die offizielle QQ-Bot-API liest ihn nicht; für diesen Adapter nennt der Konnektor die beantwortete Nachricht in einem `<passive>`-Element. Andere Nachrichten lässt QQ kaum zu. |
| Outbox | Geplante Gesprächseröffnungen, Nachfragen und Entschuldigungen gehen über die Anmeldung, die den Chat empfangen hat, in den Kanal. Der Konnektor signiert jedes Antwort-Handle mit einem Schlüssel, der aus `SATORI_TOKEN` und `CONNECTOR_TOKEN` abgeleitet ist, und sendet nur an Handles, die er signiert hat. Nachdem Sie eines der Token geändert haben, ist ein Chat erst wieder erreichbar, wenn dort eine neue Nachricht eingegangen ist. Ein personagent mit `CONNECTOR_OUTBOX_ENABLED=false` antwortet mit 404, und der Konnektor versucht es alle 10 Minuten erneut. |
| Tippanzeige | Nein. Satori hat keine Schnittstelle dafür. |
| Nicht weitergeleitet | Nachrichten anderer Bots, Bearbeitungen und Löschungen sowie Nachrichten aus der Zeit, in der die Verbindung zum Server unterbrochen war; Koishi sendet sie nicht erneut. Der Konnektor versucht fortlaufend, die Verbindung wiederherzustellen. |
| `owned` | Wird beachtet: Außer den Antworten von personagent sendet der Konnektor nichts. Andere Koishi-Plugins kann er nicht anhalten (siehe Schritt 1). |

Die Regeln der Plattformen gelten weiterhin. Die offizielle QQ-Bot-API etwa beschränkt streng, welche Nachrichten ein Bot unaufgefordert senden darf; Zustellungen aus der Outbox können dort daher als `failed` zurückkommen.

## Tests

`tests/test_satori_connector.py` läuft ohne satori-python und ohne Netzwerk. Es bildet die Elementobjekte, das Konto und personagent nach.
