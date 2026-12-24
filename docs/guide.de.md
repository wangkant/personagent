# Benutzerhandbuch

[English](guide.md) | [简体中文](guide.zh-CN.md) | [繁體中文](guide.zh-TW.md) | [日本語](guide.ja.md) | [한국어](guide.ko.md) | [Español](guide.es.md) | [Français](guide.fr.md) | Deutsch | [Português (Brasil)](guide.pt-BR.md) | [Русский](guide.ru.md)

- [Installation und erster Start](#installation-und-erster-start)
- [Die Figur](#die-figur)
- [Mit der Figur chatten](#mit-der-figur-chatten)
- [Gedächtnis](#gedächtnis)
- [Chat-Apps](#chat-apps)
- [Wann die Figur schreibt](#wann-die-figur-schreibt)
- [Bilder, Websuche und Sticker](#bilder-websuche-und-sticker)
- [Kosten und Modelle](#kosten-und-modelle)
- [Datenschutz und Einwilligung](#datenschutz-und-einwilligung)
- [Sicherung und Umzug](#sicherung-und-umzug)
- [Aktualisieren und entfernen](#aktualisieren-und-entfernen)
- [Fehlerbehebung](#fehlerbehebung)
- [Terminalbefehle](#terminalbefehle)

Für den Betrieb auf einem Server, einem NAS oder in Docker lesen Sie zusätzlich die [Bereitstellungsanleitung](deploy.de.md).

<a id="installation-und-der-personagent-ordner"></a>

## Installation und erster Start

Sie müssen vorab nichts installieren. Öffnen Sie ein Terminal, fügen Sie die passende Zeile ein und drücken Sie die Eingabetaste. So öffnen Sie das Terminal: Unter Windows drücken Sie die Windows-Taste, geben `PowerShell` ein und drücken die Eingabetaste; unter macOS finden Sie „Terminal“ im Ordner „Programme > Dienstprogramme“.

Windows:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS und Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

Die Installation dauert einige Minuten; danach öffnet sich personagent. Später öffnen Sie es wie folgt:

| System | Öffnet sich in | Erneut öffnen über |
|---|---|---|
| Windows | einem eigenen Fenster | das Symbol auf dem Desktop oder im Startmenü |
| macOS | dem Browser | `personagent.command` auf dem Schreibtisch |
| Linux | dem Browser | personagent im Anwendungsmenü |

Ist `raw.githubusercontent.com` nicht erreichbar, ersetzen Sie `https://raw.githubusercontent.com/wangkant/personagent/main/` durch `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`. In Festlandchina verwendet das Installationsprogramm automatisch Spiegelserver.

Weitere Installationswege:

| Vorhanden | Befehl |
|---|---|
| Python 3.10 oder neuer | `python -m pip install personagent`, danach `personagent`. Unter macOS und Linux heißt der Befehl `python3`. |
| pipx | `pipx install personagent`, danach `personagent` |
| [uv](https://docs.astral.sh/uv/) | `uvx personagent` startet es, ohne es zu installieren |
| Windows, ohne Terminal | Laden Sie **Source code (zip)** der [neuesten Version](https://github.com/wangkant/personagent/releases/latest) herunter, entpacken Sie die Datei in einen Ordner, in dem sie dauerhaft bleiben kann, und doppelklicken Sie auf `start.bat` |

Für ein eigenes Fenster unter macOS und Linux installieren Sie das Extra `app`, zum Beispiel mit `uv tool install --python 3.12 "personagent[app]"`.

Beim ersten Start fragt die Seite drei Angaben ab:

1. **Sprache.** Die Sprache der Seite und zunächst auch die der Figur.
2. **Figur.** Wählen Sie eine fertige Figur, beschreiben Sie eine eigene in ein oder zwei Sätzen oder importieren Sie eine Charakterkarte. Alle Angaben zur Figur können Sie später ändern.
3. **Modell.** Das Sprachmodell, das die Antworten schreibt. Für die kostenlosen Modelle von OpenRouter melden Sie sich im Browser bei OpenRouter an. Für einen anderen Dienst erstellen Sie dort ein Konto und einen API-Schlüssel (eine Art Passwort für Programme) und fügen ihn ein; **Schlüssel abrufen** öffnet die passende Seite. Viele Dienste verlangen eine kleine Vorauszahlung. Ollama oder LM Studio wird angeboten, wenn es auf dem Computer läuft.

Die Figur startet zusammen mit personagent und antwortet auf allen verbundenen Plattformen, solange personagent geöffnet ist.

- Unter Windows kann personagent nach dem Schließen des Fensters weiterlaufen und mit Windows starten: Schalten Sie dazu **Im Hintergrund ausführen** und **Autostart** unter **Einstellungen > Allgemein** ein.
- Unter macOS und Linux läuft es im Terminalfenster; lassen Sie dieses geöffnet. Den Browser-Tab können Sie schließen. Wie personagent ohne Terminalfenster läuft, steht unter [Dauerbetrieb](deploy.de.md#dauerbetrieb).

Zum Beenden wählen Sie oben rechts im Menü **Mehr** den Eintrag **Beenden**.

Die Oberfläche von personagent ist eine Seite, die im eigenen Fenster oder im Browser erscheint. Sie hat fünf Ansichten:

| Ansicht | Zweck |
|---|---|
| **Chats** | Ihr Chat mit der Figur sowie alle Gruppen und privaten Chats der verbundenen Plattformen |
| **Personen** | Was sich die Figur zu jeder Person gemerkt hat |
| **Figur** | Profil, Verhalten, Gedächtnis, Hintergrundnotizen und Charakterkarten |
| **Chat-Apps** | Plattformen verbinden |
| **Einstellungen** | Modell, Antworten, Zugriff, Allgemein, Daten |

![Die Ansicht „Chats“: links die Liste der Chats mit einer Anfrage ganz oben, daneben eine geöffnete Gruppe, in der eine Zeile angibt, warum die Figur nicht geantwortet hat, und rechts eine Zusammenfassung und die Erinnerungen der Figur](pictures/page-chats.de.webp)

## Die Figur

Unter **Figur > Profil** legen Sie fest, was die Figur ausmacht:

- **Name.** Auf diesen Namen hört die Figur auch in Gruppen. Geben Sie ihr einen neuen, bleibt alles erhalten, was sie gelernt hat.
- **Bild.** Es erscheint auf der Seite und in Charakterkarten, nicht in den Chat-Apps. Ein eigenes Bild kann eine PNG-, JPEG- oder WebP-Datei mit höchstens 2 MB sein.
- **Sprache.** Sie ist unabhängig von der Sprache der Seite. In einem Chat schreibt die Figur in der Sprache dieses Chats.
- **Persona.** Der Text, der die Figur beschreibt: wer sie ist, was sie mag, wie sie schreibt. Möglich sind bis zu 16.000 Zeichen. Für jede Antwort wird der gesamte Text an das Modell gesendet; eine kurze Persona kostet daher weniger. Konkrete Gewohnheiten und einige Beispielsätze im Tonfall der Figur bewirken mehr als eine Liste von Eigenschaften.

Aus ein oder zwei Sätzen lässt sich auch ein Entwurf der Persona erstellen; dies benötigt eine Anfrage an das Modell. Übernommen wird der Entwurf erst, wenn Sie ihn speichern. Änderungen gelten ab der nächsten Nachricht.

![Das Profil einer Figur: Name, Bild, Sprache und Persona](pictures/page-character.de.webp)

Wenn Sie die Figur wechseln, wird die Persona ersetzt. Die Erinnerungen an Personen und Chats bleiben erhalten. Was die bisherige Figur über sich selbst gesagt und aus Korrekturen gelernt hat, wird nicht mehr verwendet, gilt aber wieder, sobald Sie zu ihr zurückwechseln. Wurde eine fertige Figur mit einem Update verbessert, wird Ihnen die neue Version angeboten; eine von Ihnen bearbeitete Persona bleibt unverändert.

### Hintergrundnotizen

Hintergrundnotizen legen Sie unter **Figur > Mehr** an. Sie enthalten Wissen, das die Figur nur heranzieht, wenn das Thema zur Sprache kommt, etwa über Orte, Personen oder die Geschichte ihrer Welt. Jede Notiz besteht aus Schlüsselwörtern und einem Text. Kommt in den letzten Nachrichten ein Schlüsselwort vor, erhält die Figur den zugehörigen Text, jedoch höchstens fünf Notizen gleichzeitig. Eine Notiz mit der Einstellung **Immer aktiv** wird bei jeder Antwort verwendet und benötigt kein Schlüsselwort. World-Info-Dateien von SillyTavern können Sie importieren.

### Charakterkarten

Unter **Figur > Mehr** importieren Sie auch Charakterkarten von SillyTavern und ähnlichen Programmen in den Formaten PNG, JSON und CHARX. Eine Vorschau zeigt den Namen, die Persona, die Hintergrundnotizen, die Beispieldialoge und das Bild; Sie wählen aus, was übernommen wird. Viele Karten verlangen Erzähltext oder Handlungen zwischen Sternchen. Entfernen Sie solche Anweisungen in der Vorschau, wenn die Figur wie ein Mensch in einem Chat schreiben soll.

Ihre eigene Figur können Sie als PNG- oder JSON-Karte exportieren und weitergeben. Die Karte enthält weder Schlüssel noch Erinnerungen noch die Namen der Personen, mit denen die Figur chattet.

## Mit der Figur chatten

Öffnen Sie in der Ansicht **Chats** den Chat mit dem Namen der Figur und schreiben Sie ihr, oder schreiben Sie ihr auf einer verbundenen Plattform. Die Antwort besteht aus einer oder mehreren kurzen Nachrichten. Senden Sie mehrere Nachrichten hintereinander, erhalten Sie darauf eine gemeinsame Antwort. Ist die [**Bilderkennung**](#bilder-websuche-und-sticker) eingeschaltet, können Sie auf der Seite auch Bilder anhängen.

Die Chats der verbundenen Plattformen können Sie auf der Seite mitlesen, soweit das [Chatprotokoll](#was-wo-bekannt-ist) zurückreicht. Um an einem Chat teilzunehmen, schreiben Sie auf der jeweiligen Plattform. Hat die Figur nicht geantwortet, nennt eine Zeile den Grund, zum Beispiel „Keine Antwort: nicht angesprochen“; ein Klick auf die Zeile zeigt die vollständige Erklärung.

Das Menü **Mehr** eines geöffneten Chats enthält:

| Aktion | Ergebnis |
|---|---|
| **Neuer Chat** | Beginnt Ihren eigenen Chat neu. Das Gedächtnis bleibt erhalten, und der bisherige Chat bleibt darüber sichtbar, solange das Chatprotokoll aufbewahrt wird. |
| **Stummschalten** | Die Figur antwortet in dieser Gruppe nicht und merkt sich dort nichts |
| **Diesen Chat vergessen** | Entfernt das Protokoll des Chats und die Erinnerungen daraus; siehe [Etwas vergessen lassen](#etwas-vergessen-lassen) |

Schreiben Sie der Figur in Ihren eigenen Worten, was sie wissen soll. Damit sie sich etwas zuverlässig merkt oder es zuverlässig vergisst, verwenden Sie die [Gedächtnisbefehle](#gedächtnisbefehle).

Fragt jemand ernsthaft, ob sie eine KI ist, bejaht sie dies. Spricht jemand von Suizid oder Selbstverletzung, nimmt sie dies ernst und nennt Hilfsangebote.

### Korrekturen

Korrigieren Sie die Figur, wie Sie einen Menschen korrigieren würden: Zitieren Sie ihre Nachricht oder nennen Sie ihren Namen.

```text
Alex:  Nova, das Deployment ist schon wieder fehlgeschlagen
Nova:  schau erst in die logs, dann rollback
Alex:  Nova, ich wollte nur Dampf ablassen
Nova:  verstehe. blöder abschluss für den tag
Alex:  haha ja, echt
```

Alex hat gesagt, was falsch war, und die zweite Antwort angenommen; damit liegen die beiden erforderlichen Reaktionen vor. Von da an weiß die Figur in diesem Chat, wie sie Alex antworten soll. Wann eine Korrektur wirksam wird:

| Was geschehen ist | Ergebnis |
|---|---|
| Die Person, der die Figur geantwortet hat, hat gesagt, was falsch war, oder den zweiten Versuch angenommen, und eine weitere Reaktion im selben Chat bestätigt dies | Die Korrektur wird von da an in diesem Chat verwendet |
| Die Reaktionen widersprechen sich oder sind nicht eindeutig | Die Figur entscheidet selbst und hält ihren Grund fest |
| Es wurde nur gelacht, oder nur Unbeteiligte haben sich geäußert | Die Figur lernt nichts Neues |
| Innerhalb von 30 Tagen gab es keine neue Reaktion | Die Korrektur entfällt |

**Figur > Gedächtnis** führt auf, was die Figur gelernt hat. Mit **Nicht mehr verwenden** schließen Sie einen Eintrag endgültig aus. Unter **Einstellungen > Daten > Gedächtnisoptionen** legen Sie mit **Aus Korrekturen lernen** fest, ob die Figur von allen, nur von Ihnen oder gar nicht lernt.

## Gedächtnis

Die Figur merkt sich mehr als die letzten Nachrichten: was ihr jemand erzählt hat und was dieser Person wichtig ist, seit wann sie einander kennen und wie sie miteinander umgehen, was in den einzelnen Chats geschehen ist und was sie über ihr eigenes Leben gesagt hat. Von Zeit zu Zeit ordnet sie ihre Notizen; dies benötigt einige Modellanfragen am Tag.

| Ort | Inhalt |
|---|---|
| **Personen** | Für Sie und alle anderen: was sich die Figur gemerkt hat und wie beide miteinander umgehen |
| **Chats**, neben einem geöffneten Chat | Eine Zusammenfassung und die Erinnerungen aus diesem Chat |
| **Figur > Gedächtnis** | Was sie über sich selbst gesagt und was sie aus [Korrekturen](#korrekturen) gelernt hat |

![Die Ansicht „Personen“: eine Person und was sich die Figur zu ihr gemerkt hat](pictures/page-people.de.webp)

Zeigen Sie auf einen Eintrag, um ihn zu korrigieren oder zu entfernen; auf einem Touchscreen öffnen Sie sein Menü. Entfernte Einträge stehen an derselben Stelle unter **Kürzlich entfernt** und lassen sich dort wiederherstellen.

<a id="gedächtnis-befehle"></a>

### Gedächtnisbefehle

Diese Befehle funktionieren in jedem Chat und benötigen keine Modellanfrage. Sie beginnen mit dem Namen oder einer Erwähnung der Figur:

| Nachricht | Ergebnis |
|---|---|
| `Nova, merk dir, dass Sam Vegetarier ist` | Legt eine Notiz an |
| `Nova, vergiss das mit dem Vegetarier` | Löscht jede Notiz, zu der diese Worte passen, samt den zugrunde liegenden Zeilen im Chatprotokoll. Eine Notiz, die das Gegenteil besagt, bleibt erhalten. Passt keine Notiz eindeutig, fragt die Figur, welche gemeint ist. |
| `Nova, was hast du dir gemerkt?` | Führt die Notizen auf, die Sie sehen dürfen |
| `Nova, was hast du gelernt?` | Nennt, was in diesem Chat korrigiert wurde oder gut ankam |

Lesen und vergessen lassen kann eine Notiz die Person, um die es darin geht, die Person, die sie angelegt hat, und Sie als [Administrator](#wer-mit-der-figur-chatten-darf). Notizen, die keine bestimmte Person betreffen, kann die ganze Gruppe lesen.

Die Befehle funktionieren in allen zehn Sprachen; das Benutzerhandbuch in der jeweiligen Sprache führt sie auf.

<a id="was-wo-bleibt"></a>

### Was wo bekannt ist

| Mitgeteilt | Bekannt |
|---|---|
| Privat | In diesem privaten Chat. Was Sie als Administrator sagen, ist auch in Ihren privaten Chats auf anderen Plattformen bekannt. |
| In einer Gruppe, über eine Person | In dieser Gruppe und in den privaten Chats mit dieser Person |
| In einer Gruppe, über die Gruppe | In dieser Gruppe |

Schalten Sie unter **Einstellungen > Daten > Gedächtnisoptionen** die Option **Zwischen Gruppen teilen** ein, wird das Wissen einer Gruppe über eine Person auch in anderen Gruppen verwendet.

Passwörter, Einmalcodes, Bankkartennummern und erkennbare Ausweis- und Kontonummern werden nicht als Notizen gespeichert. Die Nachrichten selbst stehen im Chatprotokoll. Wie lange es zurückreicht, legen Sie unter **Einstellungen > Daten** mit **Chats aufbewahren** fest: anfangs 30 Tage; mit **Nicht aufbewahren** wird kein Protokoll geführt.

### Etwas vergessen lassen

| Vorgehen | Was entfernt wird | Wiederherstellung |
|---|---|---|
| Einen Eintrag unter **Personen**, neben einem geöffneten Chat oder unter **Figur > Gedächtnis** entfernen | Der Eintrag | 24 Stunden lang, an derselben Stelle unter **Kürzlich entfernt** |
| `Nova, vergiss …` schreiben, siehe [Gedächtnisbefehle](#gedächtnisbefehle) | Die passenden Notizen und die zugrunde liegenden Zeilen im Chatprotokoll | Nein |
| **Diesen Chat vergessen** im Menü **Mehr** des Chats | Das Protokoll des Chats und alle Erinnerungen daraus. Die Genehmigung und das aus Korrekturen Gelernte bleiben erhalten. | Nein |
| **Diese Person vergessen** unter **Personen**; für Sie selbst nicht verfügbar | Alle Erinnerungen an die Person, der private Chat mit ihr und ihre Nachrichten in Gruppen. Was andere über sie geschrieben haben, ihre Genehmigung und das aus Korrekturen Gelernte bleiben erhalten. | Nein |
| **Gedächtnis löschen** unter **Einstellungen > Daten** | Das gesamte Gedächtnis und alle Chatprotokolle; siehe [Sicherung und Umzug](#sicherung-und-umzug) | Nur das Gedächtnis, aus der zuvor gespeicherten Sicherung |

Die Nachrichten auf den Plattformen selbst bleiben unberührt. Was die Figur von sich aus entfernt hat, lässt sich 30 Tage lang wiederherstellen.

<a id="in-einen-chat-bringen"></a><a id="brücken-die-sie-selbst-betreiben"></a>

## Chat-Apps

Öffnen Sie **Chat-Apps**, wählen Sie eine Plattform und folgen Sie den Schritten auf der Seite; **Alle Apps** zeigt die ganze Liste. personagent prüft Ihre Eingaben bei der Plattform und meldet sofort, ob die Verbindung funktioniert. Verwenden Sie ein eigens für den Bot angelegtes Konto, nicht Ihr persönliches. Nur den QR-Code für QQ und WeChat scannen Sie mit Ihrem eigenen.

| Plattform | Voraussetzung | Hinweise |
|---|---|---|
| QQ | QQ auf dem Smartphone, um den Code zu scannen | Erstellt einen offiziellen Bot, den Sie in QQ auf dem Smartphone unter „Kontakte > Bots“ finden. Solange QQ ihn nicht zertifiziert hat, kann er nur Gruppen beitreten, deren Inhaber oder Administrator Sie sind. In einer Gruppe erhält er nur Nachrichten, die ihn erwähnen, bis der Inhaber der Gruppe ihn in der Mitgliederliste auswählt und ihm den Empfang aller Nachrichten erlaubt. |
| WeChat | WeChat, um den Code zu scannen | Verbindet einen eigenen Bot mit Ihrem WeChat; Ihre eigenen Chats bleiben unberührt. Nur private Chats. |
| Telegram | Ein Bot-Token von [@BotFather](https://t.me/BotFather) | Damit der Bot in Gruppen alles mitliest, senden Sie `/setprivacy` an BotFather, wählen Sie **Disable** und fügen Sie den Bot erneut zur Gruppe hinzu |
| Discord | Ein Bot-Token aus dem [Developer Portal](https://discord.com/developers/applications) | Aktivieren Sie dort **Message Content Intent** |
| Slack | Zwei Token | Der Link auf der Seite erstellt die App mit den richtigen Berechtigungen |
| KOOK, DingTalk, Feishu / Lark, WeCom-KI-Bot, Mattermost, Misskey | Ein oder zwei Werte von der Plattform | Für Lark, den internationalen Dienst, ändern Sie auf der Seite auch die Serveradresse |
| Matrix | Ein Konto für den Bot und Ihre eigene Matrix-ID | Nur Räume ohne Ende-zu-Ende-Verschlüsselung. Einen solchen Raum erstellen Sie mit Element auf einem Computer. |
| Twitch | Ein Twitch-Konto für die Figur und eine kostenlose Twitch-Anwendung | Nur Kanäle, keine Flüsternachrichten |
| IRC, Zulip, VK, Stoat | Ein bis vier Werte von der Plattform | |
| WeCom-App, WeChat Official Account, QQ (Webhook) | Eine öffentliche Adresse | Siehe die [Bereitstellungsanleitung](deploy.de.md#plattformen-mit-öffentlicher-adresse-oder-weiterer-software) |
| OneBot v11, Satori | Das jeweilige andere Programm; es muss laufen | Siehe ebenfalls die Bereitstellungsanleitung |

In Twitch und IRC sendet die Figur nur Text. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK und Stoat verbindet personagent selbst. Für die übrigen Plattformen lädt es beim ersten Mal [AstrBot](https://github.com/AstrBotDevs/AstrBot) herunter und führt es im Hintergrund aus. Betreiben Sie bereits ein eigenes AstrBot, können Sie stattdessen dieses verwenden; siehe [Über eine eigene AstrBot-Installation](deploy.de.md#über-eine-eigene-astrbot-installation).

Beispiel Telegram:

1. Öffnen Sie in Telegram [@BotFather](https://t.me/BotFather), senden Sie `/newbot` und wählen Sie einen Namen und einen Benutzernamen. Sie erhalten ein Token.
2. Fügen Sie das Token unter **Chat-Apps > Telegram** ein und wählen Sie **Verbinden**.
3. Öffnen Sie in Telegram Ihren neuen Bot und senden Sie ihm eine Nachricht. Er antwortet mit einem Code.
4. Wählen Sie oben in der Ansicht **Chats** die Option **Das ist mein Konto** und geben Sie den Code ein. Ab Ihrer nächsten Nachricht antwortet die Figur.

### Wer mit der Figur chatten darf

Zunächst antwortet die Figur niemandem, den Sie nicht genehmigt haben. Wer ihr privat schreibt, erhält einen Code, und die Anfrage erscheint oben in der Ansicht **Chats**. In einer Gruppe entsteht die Anfrage, wenn jemand die Figur anspricht; statt eines Codes erhält die Gruppe die Mitteilung, dass sie noch nicht genehmigt ist. Kanäle, die Sie für Twitch und IRC eintragen, gelten als genehmigt. Eine Anfrage verfällt nach drei Tagen; die nächste Nachricht löst eine neue aus.

| Auswahl | Ergebnis |
|---|---|
| **Genehmigen** | Die Figur antwortet in diesem Chat ab der nächsten Nachricht |
| **Ablehnen** | Die Figur antwortet nicht, und aus diesem Chat kommt keine neue Anfrage, bis Sie die Ablehnung unter **Einstellungen > Zugriff** zurücknehmen |
| **Das ist mein Konto** | Für Ihr eigenes Konto. Geben Sie den Code aus diesem Chat ein. Sie werden damit Administrator auf dieser Plattform: Die Figur weiß, dass Sie es sind, und Sie können jede Notiz vergessen lassen. |

Schalten Sie unter **Chat-Apps** bei einer Plattform **Genehmigung für neue Chats** aus, antwortet die Figur allen, die den Bot erreichen, und jede ihrer Nachrichten kann eine Modellanfrage kosten. Mit der **Zulassungsliste** unter **Einstellungen > Zugriff** beschränken Sie dies auf die Gruppen und Personen, die Sie dort eintragen. Wie die Figur Sie nennt, in welcher Beziehung Sie zueinander stehen und welche Konten Ihnen gehören, steht unter **Personen** bei Ihrem Namen.

## Wann die Figur schreibt

In einem privaten Chat beantwortet sie jede Nachricht. In einer Gruppe antwortet sie, wenn sie erwähnt, zitiert oder mit ihrem Namen angesprochen wird; sonst liest sie mit und überlegt von Zeit zu Zeit, ob sie sich beteiligt. **Figur > Verhalten** bietet zwei Einstellungen:

| Einstellung | Auswahl |
|---|---|
| **In Gruppen** | Wie häufig sie überlegt, sich zu beteiligen: **Oft**, **Manchmal** oder **Selten**. Bei **Beteiligt sich nie** antwortet sie nur, wenn sie angesprochen wird. Voreingestellt ist **Manchmal**, also etwa alle 30 Nachrichten. |
| **Schreibt von sich aus** | Ob sie selbst ein Gespräch beginnt, etwa um nach einem Vorhaben von Ihnen zu fragen oder weil Sie eine Weile nicht miteinander geschrieben haben: **Nie**, **Ihnen** oder **Allen**, das heißt in jedem genehmigten Chat. Voreingestellt ist **Ihnen**. |

Zwischen 02:00 und 07:00 Uhr beteiligt sie sich deutlich seltener. Von sich aus schreibt sie jeder Person höchstens einmal am Tag und in einer Gruppe höchstens alle drei Stunden, nie zwischen 23:00 und 08:00 Uhr und erst wieder, wenn jemand geantwortet hat. **Ihnen** setzt einen privaten Chat voraus, in dem Sie Administrator sind; der Chat auf der Seite zählt dazu. Diese Zeiten richten sich nach der Zeitzone der Figur. Lebt sie an einem anderen Ort als Ihr Computer, stellen Sie die Zeitzone unter **Einstellungen > Antworten** ein.

So stoppen Sie die Figur:

| Wo | Vorgehen |
|---|---|
| Überall | **Pausieren** oben rechts im Menü **Mehr**. Die Pause dauert an, bis Sie **Starten** wählen, auch wenn personagent zwischendurch geschlossen wird. |
| In einer Gruppe | **Stummschalten** im Menü **Mehr** der Gruppe |
| In allen Gruppen, solange niemand sie anspricht | **Beteiligt sich nie** unter **Figur > Verhalten** |

## Bilder, Websuche und Sticker

| Funktion | Voreinstellung | Ändern unter |
|---|---|---|
| Websuche | Eingeschaltet, über DuckDuckGo und andere Suchmaschinen, ohne Schlüssel | **Einstellungen > Modell > Weitere Optionen**. Ein kostenloser Schlüssel von [Tavily](https://tavily.com) macht die Suche zuverlässiger. |
| Bilderkennung | Ausgeschaltet | **Bilderkennung**, ebenfalls unter **Weitere Optionen**. Erforderlich ist ein Modell, das Bilder verarbeiten kann. |
| Emojis und Länge der Nachrichten | Keine Emojis; Nachrichten in üblicher Chatlänge | **Einstellungen > Antworten** |
| Sticker | Die Figur sammelt Sticker, die andere senden, erschließt deren Bedeutung und verwendet sie, wo sie passen | Unerwünschte Sticker löschen Sie im Ordner `stickers`. Er liegt im personagent-Ordner, den Sie unter **Einstellungen > Allgemein** öffnen. |

Ist die Bilderkennung ausgeschaltet, weiß die Figur zwar, dass ein Bild gesendet wurde, sagt aber, dass sie es nicht sehen kann. Bei Sprachnachrichten weiß sie nur, dass eine gesendet wurde, es sei denn, die Plattform liefert den Text mit.

## Kosten und Modelle

personagent ist kostenlos. Das Modell rechnen Sie direkt mit dem jeweiligen Dienst ab.

| Dienst | Kosten |
|---|---|
| OpenRouter, kostenlose Modelle | Kostenlos, mit einem Konto. 50 Anfragen am Tag und 20 in der Minute; 1.000 am Tag, sobald Sie Guthaben für 10 US-Dollar gekauft haben. Einige der Anbieter dahinter speichern, was sie erhalten. |
| Zhipu GLM, `glm-4.7-flash` | Kostenlos, mit einem Konto |
| Ollama, LM Studio | Kostenlos. Das Modell läuft auf Ihrem Computer, und nichts verlässt ihn. Mit einem kleinen Modell unterhält sich die Figur merklich schlechter. |
| OpenRouter (kostenpflichtige Modelle), DeepSeek, SiliconFlow, Alibaba Qwen, Moonshot Kimi, Volcengine Doubao, OpenAI, Google Gemini | Preise des Dienstes |
| Jeder andere OpenAI-kompatible Dienst | Preise des Dienstes. Wählen Sie ihn unter **Einstellungen > Modell** und geben Sie dort seine Adresse ein. |

Wie gut sich die Figur unterhält, hängt mehr vom Modell ab als von allem anderen. Wirkt sie hölzern oder fällt sie aus der Rolle, probieren Sie zuerst ein größeres Modell aus.

Eine Nachricht benötigt in der Regel ein bis zwei Anfragen. Weitere fallen an, wenn die Figur überlegt, sich zu beteiligen, eine Reaktion auf ihre Antwort beurteilt, etwas nachschlägt oder ihr Gedächtnis ordnet. Wie viele es sind, sehen Sie unter **Einstellungen > Modell** im Abschnitt **Nutzung**.

So senken Sie die Kosten:

- Wählen Sie unter **Einstellungen > Modell > Weitere Optionen** als **Schnelles Modell** ein kleines, günstiges. Die Antworten kommen weiterhin vom Hauptmodell.
- Stellen Sie ein, dass sich die Figur in Gruppen seltener beteiligt.
- Halten Sie die Persona kurz.
- Beschränken Sie die Gruppen, in denen sie antwortet.

Unter **Weitere Optionen** können Sie außerdem ein **Ersatzmodell** festlegen; es springt ein, wenn das Hauptmodell nicht antwortet.

## Datenschutz und Einwilligung

personagent hat keinen eigenen Server. Alles, was es speichert, liegt in einem Ordner auf Ihrem Computer, dem personagent-Ordner: `personagent` in Ihrem Benutzerordner oder, wenn Sie das Quellcode-ZIP verwenden, der entpackte Ordner. Unter **Einstellungen > Allgemein** können Sie ihn öffnen.

| Im personagent-Ordner | Inhalt |
|---|---|
| `.env` | Einstellungen und Ihre Schlüssel |
| `persona.txt`, `data/` | Die Figur und ihre Hintergrundnotizen |
| `runtime/` | Gedächtnis, Chatprotokoll, Protokolldateien |
| `platforms/` | Anmeldungen der verbundenen Plattformen |
| `stickers/`, `backups/` | Gesammelte Sticker, Sicherungen |

Geben Sie diesen Ordner nicht weiter: Er enthält Schlüssel und echte Gespräche.

Was Ihren Computer verlässt:

| Empfänger | Daten |
|---|---|
| Die Plattformen | Die Nachrichten der Figur |
| Ihr Modelldienst | Die Nachrichten des Chats, die Persona und die für die Antwort nötigen Notizen |
| Ihr Ersatzmodell und Ihr Bildmodell, falls festgelegt | Dasselbe sowie Bilder |
| Suchmaschinen oder Tavily | Die Suchbegriffe, wenn die Figur etwas nachschlägt |
| Websites, auf die eine Nachricht verweist | Der Abruf der Seite, um ihren Titel zu lesen |
| pypi.org | Einmal am Tag die Anfrage, ob es eine neue Version gibt. Mit **Täglich nach Updates suchen** unter **Einstellungen > Allgemein** schalten Sie dies aus. |

Weisen Sie alle, mit denen die Figur schreibt, darauf hin, dass sie ein Bot ist und dass die Nachrichten an einen Modelldienst gehen. Holen Sie die Einwilligung der Mitglieder ein, bevor Sie die Figur zu einer Gruppe hinzufügen. Die Regeln der Plattformen und die möglichen Folgen für ein Konto beschreibt die [Bereitstellungsanleitung](deploy.de.md#welches-konto-der-bot-verwendet).

## Sicherung und Umzug

Unter **Einstellungen > Daten** speichern Sie eine Sicherung: eine Datei mit den Einstellungen und Schlüsseln, der Figur, ihrem Gedächtnis, den Stickern und den Anmeldungen der Plattformen, jedoch ohne Chatprotokoll und Protokolldateien. Die letzten Nachrichten jedes Chats gehören zum Gedächtnis und sind enthalten. Als Speicherort wählen Sie den Desktop, den Ordner „Dokumente“ oder `backups` im personagent-Ordner. Wer die Datei hat, kann Ihre Konten verwenden; bewahren Sie sie daher sicher auf.

So ziehen Sie auf einen anderen Computer um:

1. Speichern Sie auf dem alten Computer eine Sicherung und beenden Sie personagent dort; ein Bot kann nicht von zwei Computern aus gleichzeitig verbunden sein.
2. Kopieren Sie die Sicherung mit unverändertem Namen auf den Desktop oder in den Ordner „Dokumente“ des neuen Computers.
3. Installieren Sie dort personagent und wählen Sie im ersten Schritt der Einrichtung **Aus Sicherung wiederherstellen**.

Ist die Einrichtung dort bereits abgeschlossen, stellen Sie die Sicherung unter **Einstellungen > Daten** wieder her; sie ersetzt die vorhandenen Daten.

Unter **Einstellungen > Daten** können Sie die vorhandenen Daten auch löschen. Zuvor wird jeweils eine Sicherung gespeichert:

| Auswahl | Löscht | Behält |
|---|---|---|
| **Gedächtnis löschen** | Alles, was sich die Figur gemerkt und was sie gelernt hat, sowie alle Chatprotokolle | Einstellungen, Figur, Plattformen, Genehmigungen, Sticker |
| **Alles löschen** | All dies sowie Einstellungen, Schlüssel, Figur, Anmeldungen der Plattformen und Genehmigungen | Sticker, Hintergrundnotizen, Sicherungen |

<a id="personagent-entfernen"></a><a id="aktualisieren-und-entfernen-je-nach-installationsweg"></a>

## Aktualisieren und entfernen

Ist eine neue Version verfügbar, wird sie oben rechts im Menü **Mehr** angezeigt. **Aktualisieren** unter **Einstellungen > Allgemein** installiert sie: personagent wird für etwa eine Minute beendet und öffnet sich dann wieder. Bei uvx, dem Quellcode-ZIP, Docker und dem Betrieb als Dienst gibt es diese Schaltfläche nicht. Von Hand gehen Sie wie folgt vor:

| Installiert mit | Aktualisieren | Programm entfernen |
|---|---|---|
| Einzeiliges Installationsprogramm | dieselbe Zeile erneut oder `uv tool upgrade personagent` | `uv tool uninstall personagent` |
| pip | `python -m pip install -U personagent` | `python -m pip uninstall personagent` |
| pipx | `pipx upgrade personagent` | `pipx uninstall personagent` |
| uvx | `uvx personagent@latest` | es ist nichts installiert |
| Quellcode-ZIP | Entpacken Sie das neue ZIP und kopieren Sie den Inhalt über den alten Ordner; Ihre eigenen Dateien bleiben erhalten | löschen Sie den Ordner, der zugleich der personagent-Ordner ist |
| Docker | `docker compose pull && docker compose up -d` | `docker compose down` |

Beenden Sie personagent vor dem Update. Ihre Einstellungen, die Figur und ihr Gedächtnis bleiben erhalten.

So entfernen Sie alles:

1. Startet personagent automatisch, führen Sie `personagent service remove` aus.
2. Entfernen Sie das Symbol: Unter Windows führen Sie `personagent shortcut --remove` aus, unter macOS löschen Sie `personagent.command` vom Schreibtisch, unter Linux `~/.local/share/applications/personagent.desktop`.
3. Beenden Sie personagent und entfernen Sie das Programm mit dem Befehl aus der Tabelle.
4. Löschen Sie den personagent-Ordner und Sicherungen, die Sie an anderer Stelle gespeichert haben.
5. Löschen Sie den Schlüssel beim Modelldienst und den Bot auf jeder Plattform.

Möglicherweise hat das Installationsprogramm auch `uv` in `~/.local/bin` abgelegt. Wenn Sie es nicht anderweitig verwenden, [entfernen Sie es wie in der Anleitung zu uv beschrieben](https://docs.astral.sh/uv/getting-started/installation/#uninstallation).

## Fehlerbehebung

Beginnen Sie mit **Prüfung starten** unter **Einstellungen > Allgemein**. Die Prüfung zeigt, was nicht funktioniert, und meist auch, was zu tun ist. In einem Terminal leistet `personagent doctor` dasselbe.

| Beobachtung | Abhilfe |
|---|---|
| **Nicht beantwortet** unter Ihrer Nachricht | Der Grund steht dahinter. Schlüssel abgelehnt: Geben Sie ihn unter **Einstellungen > Modell** erneut ein. Kein Guthaben: Laden Sie es beim Dienst auf. Limit erreicht: Warten Sie; das Tageslimit von OpenRouter wird um Mitternacht UTC zurückgesetzt. |
| Die Figur ist langsam oder antwortet seltsam | Probieren Sie ein anderes Modell aus |
| Sie antwortet auf der Seite, aber nicht auf einer Plattform | Prüfen Sie, ob die Plattform unter **Chat-Apps** verbunden ist und ob der Chat oben in der Ansicht **Chats** auf Genehmigung wartet |
| Sie antwortet in einer Gruppe nicht | Sprechen Sie sie mit ihrem Namen an. Den Grund nennt die Zeile in der Gruppe unter **Chats**. Prüfen Sie bei QQ, Telegram und Discord die Einstellung aus der Tabelle unter [Chat-Apps](#chat-apps). |
| Bei einer Plattform steht **Keine Verbindung, neuer Versuch** | Die Plattform ist nicht erreichbar; personagent versucht es weiter. In Festlandchina benötigen Telegram und Discord einen Proxy: Richten Sie ihn im System oder als `HTTPS_PROXY=http://host:port` in `.env` ein und starten Sie personagent neu. |
| Ein QR-Code ist abgelaufen | personagent ersetzt ihn von selbst |
| Die Figur hat etwas Falsches über Sie gespeichert | Korrigieren Sie es unter **Personen** |
| Sie antwortet nach dem Schließen des Fensters nicht mehr | Schalten Sie unter Windows **Im Hintergrund ausführen** unter **Einstellungen > Allgemein** ein. Lassen Sie unter macOS und Linux das Terminalfenster geöffnet. |
| personagent startet nicht | Führen Sie `personagent` in einem Terminal aus; dort wird der Grund angezeigt. Die Protokolle liegen in `runtime/desktop` im personagent-Ordner. `personagent doctor --fix` benennt Einstellungen aus Versionen vor 1.0 um. |

Die Protokolle finden Sie auch unter **Einstellungen > Allgemein**. Für einen Server lesen Sie weiter unter [Wenn der Bot verstummt](deploy.de.md#wenn-der-bot-verstummt).

Hilft dies nicht, [erstellen Sie ein Issue](https://github.com/wangkant/personagent/issues/new/choose) mit dem Ergebnis der Prüfung. Schlüssel sind darin nicht enthalten; sehen Sie es dennoch durch, bevor Sie es einfügen, und veröffentlichen Sie keine echten Gespräche.

<a id="terminal-befehle"></a>

## Terminalbefehle

Im Alltag genügt die Seite. Die Befehle sind für die Arbeit im Terminal und für Skripte gedacht; `personagent <command> --help` führt die Optionen auf. Mit uvx schreiben Sie `uvx personagent` statt `personagent`. `--home DIR` nach einem Befehl verwendet einen anderen personagent-Ordner, zum Beispiel für eine zweite Figur.

| Befehl | Zweck |
|---|---|
| `personagent` | Öffnet die Seite |
| `personagent init --terminal` | Fragt im Terminal nach dem Modell und der Figur |
| `personagent chat` | Chat im Terminal; mit `--dm` privat, sonst als kleine Gruppe. Er bleibt von Ihren echten Chats getrennt. |
| `personagent character import FILE`, `export FILE`, `draft "..."` | Charakterkarten; eine Persona aus einer Beschreibung |
| `personagent connect <platform>` | Verbindet eine Plattform; ohne Namen führt der Befehl alle auf |
| `personagent access` | Zeigt Anfragen neuer Chats, genehmigt sie, lehnt sie ab und nimmt eine Entscheidung zurück |
| `personagent memory` | Zeigt und entfernt Erinnerungen und stellt sie wieder her |
| `personagent learned` | Zeigt, was die Figur aus Korrekturen gelernt hat, und schließt Einträge davon aus |
| `personagent doctor` | Prüft die Einrichtung |
| `personagent shortcut` | Legt das Symbol erneut an (Windows) |
| `personagent up`, `run`, `page password`, `service` | Für Server; siehe die [Bereitstellungsanleitung](deploy.de.md) |

<a id="messen"></a><a id="andere-software"></a><a id="programmierassistenten"></a>

Ein Klon des Repositorys enthält außerdem [Skripte](connectors.de.md#skripte-in-tools), mit denen Sie das Verhalten der Figur messen und Sticker importieren.

Bis Version 1.6 ließ sich personagent auch mit Programmierassistenten verbinden und als API für andere Software verwenden. Beides wurde entfernt. Ist in einem Assistenten noch ein Eintrag vorhanden, entfernen Sie ihn mit `personagent connect claude-code --remove`; bei Codex und dsh geben Sie stattdessen `codex` oder `dsh` an.
