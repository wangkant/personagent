# Erste Schritte mit personagent

[English](start.md) · [简体中文](start.zh-CN.md) · [繁體中文](start.zh-TW.md) · [日本語](start.ja.md) · [한국어](start.ko.md) · [Español](start.es.md) · [Français](start.fr.md) · Deutsch · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [Vollständige Anleitung](guide.de.md)

## Öffnen

Vorab muss nichts installiert werden: Das Installationsprogramm bringt ein eigenes Python mit. Fügen Sie eine Zeile in ein Terminal ein.

Drücken Sie unter Windows die Windows-Taste, geben Sie `PowerShell` ein, drücken Sie die Eingabetaste und fügen Sie Folgendes ein:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

Öffnen Sie unter macOS das Terminal (unter Programme > Dienstprogramme), unter Linux ein beliebiges Terminal. Fügen Sie Folgendes ein:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Der erste Durchlauf dauert einige Minuten. Er installiert personagent und öffnet es; unter Windows legt er ein personagent-Symbol auf dem Desktop und im Startmenü an, unter macOS die Datei `personagent.command` auf dem Desktop und unter Linux einen Eintrag im Anwendungsmenü. Installiert wird mit [uv](https://docs.astral.sh/uv/); ist auf dem Computer kein uv 0.8 oder neuer vorhanden, legt das Installationsprogramm `uv` in `.local/bin` in Ihrem Benutzerordner ab. Außerdem nimmt es den Ordner, in dem der Befehl `personagent` liegt, in `PATH` auf. Sind PyPI oder GitHub nur langsam erreichbar, verwendet das Installationsprogramm selbstständig Spiegelserver in Festlandchina. Ist `raw.githubusercontent.com` selbst nicht erreichbar, stehen dieselben beiden Dateien unter `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` und `.../install.sh` bereit. Führen Sie dieselbe Zeile erneut aus, um zu aktualisieren, und `uv tool uninstall personagent`, um das Programm zu entfernen; Ihr personagent-Ordner bleibt erhalten.

Das Installationsprogramm liest seine Einstellungen aus Umgebungsvariablen: `PERSONAGENT_MIRROR` (`cn` nutzt die Spiegelserver von Anfang an, `off` nie), `PERSONAGENT_VERSION=1.5.0` (installiert diese Version statt der neuesten; so kehren Sie auch zu einer älteren zurück; personagent bleibt dann bei dieser Version, bis Sie die Zeile ohne die Variable erneut ausführen), `PERSONAGENT_NO_START=1` (öffnet personagent am Ende nicht) und `PERSONAGENT_NO_MODIFY_PATH=1` (lässt `PATH` unverändert). Die Shell, die das Skript ausführt, muss sie sehen: Setzen Sie die Variable unter Windows vorher, und stellen Sie sie unter macOS und Linux vor `sh`, nicht vor `curl`.

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

Ist bereits Python 3.10 oder neuer installiert, können Sie stattdessen von PyPI installieren:

```sh
python -m pip install personagent
personagent
```

Unter macOS und Linux lautet der Befehl `python3`. Antwortet pip mit `externally-managed-environment`, verwenden Sie stattdessen die Installationszeile oben, `uv tool install personagent` oder `pipx install personagent`.

Mit [uv](https://docs.astral.sh/uv/) startet `uvx personagent` das Programm ohne gesonderten Installationsschritt. Diese Seite gibt Befehle als `personagent ...` an. Wenn Sie personagent nicht installiert haben, stellen Sie `uvx` voran.

Unter Windows öffnet sich die Seite in einem eigenen Fenster. Unter macOS und Linux öffnet sie sich in Ihrem Browser; sobald das Extra `app` installiert ist, erhält sie auch dort ein eigenes Fenster. Der Befehl dafür hängt davon ab, wie Sie personagent installiert haben:

- mit der Installationszeile oder `uv tool install`: `uv tool install --python 3.12 "personagent[app]"`. Die Installationszeile installiert personagent ohne das Extra; führen Sie diesen Befehl daher erneut aus, nachdem Sie damit aktualisiert haben.
- mit pipx: `pipx inject personagent pywebview`, unter Linux `pipx inject personagent "pywebview[qt]"`.
- mit uvx: Starten Sie es jedes Mal mit `uvx --from "personagent[app]" personagent`.
- mit pip: `python3 -m pip install "personagent[app]"`.

Ein Programmierassistent kann die Einrichtung für Sie übernehmen: Bitten Sie ihn, [setup-for-agents.md](setup-for-agents.md) zu lesen und personagent einzurichten.

Unter Windows können Sie auch das Quellcode-ZIP (**Source code (zip)** beim [neuesten Release](https://github.com/wangkant/personagent/releases/latest)) herunterladen, entpacken und `start.bat` doppelklicken. Das Skript legt im Ordner eine eigene Python-Umgebung an, wobei es zuerst Python herunterlädt, falls auf dem Computer keines vorhanden ist, und öffnet dieselbe Seite. Beim ersten Start legt es außerdem ein personagent-Symbol auf Ihrem Desktop und im Startmenü an. Der entpackte Ordner ist zugleich der personagent-Ordner, in dem Ihre Einstellungen, die Figur und ihr Gedächtnis liegen; entpacken Sie ihn deshalb an einen Ort, an dem er bleiben kann.

Um personagent aus einem Klon zu starten, richten Sie eine eigene virtuelle Umgebung ein: `python -m venv .venv`, dann `.venv/bin/python -m pip install -e .` und `.venv/bin/python -m persona_agent`. Unter Windows lautet der Interpreter `.venv\Scripts\python.exe`; alternativ doppelklicken Sie `start.bat`.

## Anmelden und chatten

Beim ersten Mal fragt die Seite nacheinander drei Dinge ab: die Sprache, in der sie angezeigt wird, die Figur und das Modell. **Alle Einstellungen** öffnet stattdessen die vollständigen Einstellungen. Als Figur ist „Einfühlsamer Zuhörer“ voreingestellt, im letzten Schritt sind es die kostenlosen Modelle von OpenRouter. Klicken Sie dort auf **Mit OpenRouter anmelden**: Ihr Browser öffnet die Seite von OpenRouter, auf der Sie sich anmelden oder ein Konto erstellen und den Zugriff freigeben. personagent erhält von OpenRouter einen Schlüssel, prüft ihn mit einer kleinen Anfrage, speichert ihn und öffnet den Chat. Der Schlüssel bleibt auf diesem Computer. Bis Sie ihn unter [openrouter.ai/keys](https://openrouter.ai/keys) entfernen, kann er das Guthaben Ihres OpenRouter-Kontos verbrauchen; die kostenlosen Modelle benötigen kein Guthaben, und ihr Limit beträgt 50 Anfragen pro Tag. Erscheint kein Browserfenster, bietet die Seite einen Link zur Seite von OpenRouter an; **Abbrechen** beendet das Warten, und ein Versuch, der nicht innerhalb von zehn Minuten freigegeben wird, läuft ab. Im Terminal bietet `personagent init --terminal` dieselbe Anmeldung an: Es gibt eine Adresse aus, die Sie auf einem beliebigen Gerät öffnen, und fragt nach dem Code, den die Seite von OpenRouter anzeigt.

Sie können stattdessen auch einen Schlüssel einfügen: Wählen Sie einen Modelldienst, fügen Sie dessen API-Schlüssel ein und klicken Sie auf **Prüfen & Chat starten**. **API-Schlüssel anfordern** öffnet die Schlüsselseite des gewählten Dienstes. Die eine kleine Anfrage, mit der ein Schlüssel geprüft wird, kostet nur bei einem kostenpflichtigen Dienst etwas. Sobald ein Schlüssel funktioniert, bietet der Modellname unter **Modellname und Adresse** die Modelle an, die der Dienst auflistet, wobei die kostenlosen Modelle von OpenRouter gekennzeichnet sind; jeder andere Name kann weiterhin eingegeben werden. **Modellname und Adresse** enthält den Modellnamen und die API-Adresse. Der Name, die Persönlichkeit und die Sprache, in der die Figur spricht, stehen im Schritt **Figur** und später im Bereich **Figur** von **Figur & Einstellungen**. Das Menü oben rechts auf der Seite ändert nur die Sprache, in der die Seite selbst angezeigt wird.

Läuft auf dem Computer bereits Ollama oder LM Studio mit einem geladenen Modell, oder ist der Schlüssel eines Modelldienstes bereits in einer Umgebungsvariablen gesetzt (etwa `DEEPSEEK_API_KEY` oder `OPENAI_API_KEY`), weist die Seite oberhalb des Modelldienstes darauf hin; ein Klick auf **Ollama verwenden** oder **Diesen Schlüssel verwenden** prüft ihn und startet den Chat. Ein lokales Modell braucht keinen Schlüssel, und keine Daten verlassen den Computer.

Der Schlüssel bleibt auf Ihrem Computer; klicken Sie auf **Anzeigen**, um ihn zu überprüfen. Chatnachrichten werden an den gewählten Modelldienst gesendet und zu dessen üblichen Preisen abgerechnet.

Ihre Figur antwortet auf der Seite; dort erscheinen auch die Sticker und Bilder, die sie sendet. Nachrichten, die sie später sendet, etwa eine Nachricht, die sie von sich aus beginnt, erscheinen innerhalb weniger Sekunden im Chat. Ihre Einstellungen werden gespeichert, sodass der nächste Start direkt in den Chat führt.

Nach der Einrichtung enthält der Bereich **Figur** von **Figur & Einstellungen** ein Feld **Persona** mit dem Text, auf dem die Figur beruht. Formulieren Sie dort um, wer sie ist und wie sie spricht, und klicken Sie auf **Persona speichern**. Die Änderung gilt sofort, und was die Figur gelernt hat, bleibt erhalten. Um von einer Idee auszugehen, beschreiben Sie die Figur oberhalb des Feldes in einem Satz und klicken Sie auf **Entwurf schreiben**. Um eine Figur zu übernehmen, die jemand als Tavern-Charakterkarte (PNG, JSON oder CHARX) geteilt hat, verwenden Sie **Charakterkarte importieren** unterhalb des Feldes; [das Benutzerhandbuch](guide.de.md#charakterkarten-und-entwürfe) erklärt, was aus jedem Teil wird.

Der Bereich **Weitere Funktionen** schaltet die Websuche, die Bilderkennung und eigene Gesprächsanstöße ein. Die Suche verwendet standardmäßig DuckDuckGo; mit einem Tavily-Schlüssel arbeitet sie zuverlässiger. Der Bereich **Erweiterte Einstellungen** enthält die Einstellungen, die bisher nur in `.env` verfügbar waren. Solange Sie keine Plattform verbunden haben, zeigt die Ansicht **Chat** eine kurze Leiste **Erste Schritte**.

Zwei weitere Ansichten kommen ohne verbundene Plattform aus. **Übung** spielt eine vorgefertigte Demo ab und stellt einen Übungsgruppenchat bereit, in dem Sie nachvollziehen können, warum die Figur antwortet oder schweigt. **App** prüft alle Dienste, auf die die Figur angewiesen ist, zeigt die Protokolle an und bündelt Updates, Sicherungen und das Desktopsymbol.

**Aktivität** zeigt die Chats, in denen die Figur aktiv ist, was sie zuletzt gesagt hat, was sie sich merkt und was sie gelernt hat. Die Figur entscheidet selbst, was sie lernt, und hält ihr Gedächtnis selbst aktuell; nichts davon wartet auf Sie. Sie können dennoch alles rückgängig machen, was sie gelernt hat, und alles vergessen lassen oder wiederherstellen, was sie sich merkt.

## Auf andere Plattformen bringen

1. Klicken Sie auf **Plattformen verbinden** und wählen Sie eine Plattform. Sobald sie verbunden ist, antwortet Ihre Figur in den Gruppenchats und Direktnachrichten dieser Plattform.
   - **Per Scan verbinden**: QQ und persönliches WeChat. Klicken Sie auf **QR-Code abrufen** und bestätigen Sie auf Ihrem Smartphone.
     - QQ: Scannen Sie mit der mobilen QQ-App. QQ erstellt einen Bot oder lässt Sie einen vorhandenen auswählen, und personagent ruft dessen Schlüssel ab. Wenn Sie den Bot selbst auf der [Bot-Seite von QQ](https://q.qq.com/qqbot/openclaw/login.html) erstellt haben, klicken Sie auf **Stattdessen Werte einfügen** und geben Sie seine AppID und sein AppSecret ein.
     - WeChat: Scannen Sie mit WeChat. Der Bot chattet nur in Einzelgesprächen, da WeChat Gruppennachrichten nicht an diese Bots weiterleitet.
   - **Einige Werte einfügen**: Telegram (ein Token von @BotFather), Discord (ein Bot-Token, mit aktiviertem Message Content Intent), KOOK, Feishu, DingTalk, Slack, WeCom-KI-Bot, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK und Stoat. Die Seite gibt an, welche Werte Sie aus der Konsole der Plattform kopieren müssen. Für alles Weitere gelten Standardwerte. Bei Twitch bestätigen Sie zusätzlich eine Anmeldung über einen Link.
   - **Erweitert**: WeCom-Apps, offizielle WeChat-Konten und QQ-Webhooks benötigen eine öffentliche Adresse, die an ihren Callback-Port weiterleitet. OneBot v11 (NapCat) und Satori erfordern zusätzliche Software, die auf diesem Computer läuft.
2. personagent verbindet QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK und Stoat selbst. Die übrigen Plattformen laufen über AstrBot, eine Brücke eines Drittanbieters. Wenn Sie eine davon zum ersten Mal verbinden, lädt personagent AstrBot mit einer separaten Python-3.12-Laufzeit herunter; lassen Sie die Seite daher geöffnet, bis der Vorgang abgeschlossen ist. AstrBot läuft anschließend im Hintergrund, ohne ein Dashboard, bei dem man sich anmelden müsste.
3. personagent prüft die Zugangsdaten bei der Plattform, bevor es sie speichert. Lehnt die Plattform sie ab, teilt Ihnen die Seite dies mit, und es wird nichts gespeichert.
4. Verbundene Plattformen werden oben unter **Plattformen verbinden** aufgeführt; dort können Sie sie neu einrichten oder trennen.
5. Für jede andere Software, die eine OpenAI-kompatible Adresse annimmt, etwa Open WebUI, SillyTavern oder ein Skript, schalten Sie **Andere Software** unten unter **Plattformen verbinden** ein und übertragen Adresse, Schlüssel und Modell in diese Anwendung. Die [vollständige Anleitung](guide.de.md#andere-software) beschreibt das.
6. Ohne die Seite, etwa auf einem Server ohne Bildschirm, verbindet `personagent connect <platform>` im Terminal QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK oder Stoat, mit denselben Schritten und Prüfungen. `personagent connect` allein listet diese Plattformen auf. Die [vollständige Anleitung](guide.de.md#eine-plattform-im-terminal-verbinden) beschreibt den Befehl.

Um einen QQ-Bot zu finden, öffnen Sie die mobile QQ-App und wechseln Sie zu Kontakte → Bots. Chatten Sie privat mit ihm oder fügen Sie ihn einer Gruppe hinzu, deren Inhaber Sie sind. Dieser Weg nutzt die offizielle Bot-Plattform von QQ; Sie benötigen daher weder ein persönliches QQ-Konto noch zusätzliche Software. QQ legt fest, wo der Bot eingesetzt werden darf. Bis der Bot zertifiziert ist, kann er nur Gruppen beitreten, deren Inhaber sein Administrator ist, und es ist keine Sandbox einzurichten. In einer Gruppe sieht er nur Nachrichten, die ihn per @ erwähnen, es sei denn, der Gruppeninhaber aktiviert im Profil des Bots in dieser Gruppe den Empfang aller Nachrichten. Die [Bot-Anleitung von QQ](https://bot.q.qq.com/wiki/bot_new_product-intro/) behandelt die Zertifizierung und die übrigen Kontoeinstellungen.

Wenn ein QR-Code abläuft, fordern Sie einen neuen an. Schlägt ein Download fehl, wiederholen Sie ihn, ohne die Modelleinrichtung erneut durchzuführen. Das Verbinden einer Plattform gibt der Figur nur die Gruppen und Direktnachrichten dieser Plattform frei; andere Adapter behalten ihre bestehenden Zulassungslisten. LINE wird nicht angeboten, da AstrBot LINE-Callbacks nur über sein Dashboard empfängt, das personagent nicht ausführt.

## Beim nächsten Mal

Öffnen Sie personagent erneut. Ihre Einstellungen bleiben erhalten, und verbundene Plattformen setzen ihren Betrieb selbstständig fort. Läuft personagent bereits, holt erneutes Öffnen sein Fenster wieder in den Vordergrund. Lassen Sie es geöffnet, solange Sie es verwenden: Die von ihm gestarteten Prozesse werden mit ihm beendet, unabhängig davon, ob Sie auf **Beenden** klicken oder das Fenster schließen, und was ein Absturz hinterlassen hat, wird beim nächsten Start beendet. Unter Windows legt `personagent shortcut` ein Symbol auf Ihrem Desktop und im Startmenü an, das personagent ohne Terminal öffnet. Ebenfalls unter Windows können Sie mit **Im Hintergrund ausführen** in der Ansicht **App** festlegen, dass personagent nach dem Schließen des Fensters hinter einem Symbol im Infobereich weiterläuft; die Figur antwortet dann weiterhin.

Ihre Einstellungen (`.env`), die Figur (`persona.txt`), ihr Gedächtnis und die Plattform-Anmeldungen liegen in einem einzigen personagent-Ordner. Unabhängig von der Installationsart (Installationsprogramm, pip, pipx, uv oder uvx) ist das der Ordner `personagent` in Ihrem Benutzerordner: `~/personagent`, unter Windows `C:\Users\<Name>\personagent`. Eine Kopie, die aus dem Quellcode-ZIP oder aus einem Klon läuft, verwendet stattdessen ihren eigenen Ordner, und das Docker-Image das Volume `personagent-data`. Mit `--home DIR` oder `AGENT_HOME` geben Sie einen anderen Ordner an, und wenn personagent in einem Ordner gestartet wird, der bereits sowohl `.env` als auch `persona.txt` enthält, verwendet es diesen Ordner statt `~/personagent`. **Ihre Daten** in der Ansicht **App** öffnet den Ordner. Die genaue Reihenfolge steht in der [vollständigen Anleitung](guide.de.md#installation-und-der-personagent-ordner).

Wenn auf PyPI eine neuere Version verfügbar ist, zeigt die Ansicht **Chat** einen Hinweis mit einem Link zu den Versionshinweisen und dem Update-Befehl für die Installationsart dieser Kopie. Eine aus dem Quellcode-ZIP entpackte Kopie erhält stattdessen einen Link, über den der neue Quellcode von der Release-Seite heruntergeladen werden kann. Bei den meisten Installationen installiert **Aktualisieren und neu öffnen** in der Ansicht **App** das Update. personagent fragt pypi.org höchstens einmal täglich ab, und die Anfrage enthält nur die eigene Versionsnummer. Setzen Sie `UPDATE_CHECK_ENABLED=false` in `.env`, um die Prüfung zu deaktivieren.

Um eine aus dem Quellcode-ZIP entpackte Kopie zu aktualisieren, beenden Sie personagent, kopieren Sie den Inhalt des Ordners aus dem neuen ZIP über den alten Ordner und starten Sie es wieder mit `start.bat`. `.env`, `persona.txt`, `runtime/`, `platforms/` und `backups/` sind nicht im ZIP enthalten; Ihre Einstellungen, die Figur, das Gedächtnis und die Plattform-Anmeldungen bleiben also erhalten. Dateien, die Sie in `data/` geändert haben, werden durch die mitgelieferten ersetzt; kopieren Sie sie deshalb vorher an einen anderen Ort.

## Im Terminal

Alles, was die Seite kann, steht auch im Terminal zur Verfügung:

- `personagent init --terminal` stellt die Einrichtungsfragen der Seite im Terminal.
- `personagent chat` ist ein Übungsgruppenchat mit der Figur, `personagent chat --dm` ein Einzelgespräch. Was sie dort lernt, bleibt von der Figur im echten Betrieb getrennt.
- `personagent demo` spielt eine vorgefertigte Demo ab und braucht keinen Schlüssel.
- `personagent doctor` prüft die Konfiguration und jeden Dienst, von dem personagent abhängt. Führen Sie es zuerst aus, wenn etwas nicht funktioniert.

`personagent start --terminal` zeigt statt der Seite ein Menü im Terminal, und `personagent up`, `run` und `connect` dienen dem Betrieb ohne die Seite, etwa auf einem Server. Alle übernehmen Ihre bestehende `.env`, Ihre bearbeitete Persona und die gelernten Erinnerungen. Die [vollständige Anleitung](guide.de.md#terminal-befehle) führt alle Befehle auf und behandelt die übrigen Plattformen.

## Fragen und Probleme

Wenn etwas nicht funktioniert, öffnen Sie auf der Seite **App** und klicken Sie auf **Prüfung starten**, oder führen Sie im Terminal `personagent doctor` aus. Der Abschnitt [Fehlerbehebung](guide.de.md#fehlerbehebung) der Anleitung nennt die häufigsten Ursachen. Um eine Frage zu stellen oder etwas zu melden, öffnen Sie [ein neues Issue](https://github.com/wangkant/personagent/issues/new/choose) und wählen Sie eines der vier Formulare: **Question** (Frage), **Bug report** (etwas funktioniert nicht), **Persona report** (die Figur hat etwas gesagt, das sie nicht hätte sagen sollen) oder **Feature request** (Funktionswunsch).
