# Matrix-Konnektor

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Dieser Konnektor bringt [personagent](https://github.com/wangkant/personagent) in Matrix-Räume und über [mautrix-Brücken](https://docs.mau.fi/bridges/) in WhatsApp, Signal, Messenger, Instagram, Google Messages und andere Netzwerke. Die Brücken sind Software von Dritten, die Sie selbst auf einem Homeserver unter Ihrer Kontrolle betreiben. personagent benötigt sie nicht für die Plattformen, die es über seine Seite verbindet.

personagent verbindet Matrix auch selbst, ohne diesen Konnektor: In der Ansicht **Chat-Apps** oder mit `personagent connect matrix` geben Sie die Adresse des Homeservers, das Passwort oder Zugriffstoken des Bot-Kontos und Ihre eigene Matrix-ID an. Diese eingebaute Verbindung liest nur Räume ohne Ende-zu-Ende-Verschlüsselung und tritt nur Räumen bei, in die Sie den Bot von dieser Matrix-ID aus einladen. Verwenden Sie stattdessen diesen Konnektor, wenn der Bot verschlüsselte Räume lesen soll, wenn er in Portalen von Brücken oder in Räumen antworten soll, in die ihn andere Personen einladen, oder wenn Zulassungslisten für Räume und Personen gelten sollen.

Der Konnektor ist ein kleines eigenständiges Programm auf Basis von [matrix-nio](https://github.com/matrix-nio/matrix-nio), das Ende-zu-Ende-Verschlüsselung ohne libolm unterstützt. Er meldet sich als gewöhnlicher Matrix-Benutzer bei einem Homeserver an, leitet jede zugelassene Nachricht eines Raums als plattformneutrales Ereignis an `POST /v1/events` von personagent weiter ([docs/connectors.de.md](../../docs/connectors.de.md)) und sendet dessen Antworten in den Raum zurück. Er fragt außerdem die Outbox von personagent ab, sodass geplante Gesprächseröffnungen, Nachfragen und Entschuldigungen auch Matrix erreichen.

## Funktionsweise

Eingehend, für jede Nachricht in einem zugelassenen Raum:

- Das Ereignis verwendet die Plattform `matrix` und unveränderte Matrix-IDs; personagent speichert daher `matrix:@alex:example.org` und `matrix:!room:example.org`.
- Ein Raum gilt als privater Chat, wenn `m.direct` des Bots ihn aufführt oder wenn er außer dem Bot und den Benutzern in `MATRIX_IGNORE_USERS` genau ein Mitglied hat. Ein privater Chat wird nach der Person geführt, eine Gruppe nach dem Raum. Ein Raum, dessen ID in `MATRIX_GROUPS` steht, ist immer eine Gruppe.
- `addressed` ist wahr, wenn die Nachricht den Bot erwähnt, auf eine seiner Nachrichten antwortet oder in einem Thread zu einer seiner Nachrichten steht. Eine Erwähnung ist `m.mentions` oder, bei Clients, die dafür zu alt sind, eine Pill oder die Benutzer-ID des Bots im Text.
- Eine Antwort enthält Absender und Text der zitierten Nachricht. Der Konnektor entnimmt sie einem Zwischenspeicher der letzten Ereignisse oder ruft das übergeordnete Ereignis ab. Er entfernt den Antwort-Fallback, den ältere Clients voranstellen (`> <@alex:example.org> ...`), sodass personagent die Worte einer anderen Person nie für die des Absenders hält.
- Bilder und Sticker bis 4 MB werden heruntergeladen, in verschlüsselten Räumen entschlüsselt und als Bytes an personagent gesendet. Sprachnachrichten, Videos, Dateien und Bilder, die sich nicht herunterladen lassen, werden als `media`-Segmente gesendet; eine Datei behält ihren Namen. Von einem größeren Bild in einem Raum ohne Verschlüsselung wird die Vorschau des Homeservers gesendet.
- Die Nachrichten eines Raums erreichen personagent in der Reihenfolge, in der sie gesendet wurden. Eine nach einem Bild gesendete Nachricht wartet, bis das Bild heruntergeladen ist. personagent kann dennoch mehrere Durchgänge gleichzeitig bearbeiten.
- Der Zeitstempel ist der `origin_server_ts` des Homeservers.
- Der Konnektor überspringt die eigenen Nachrichten des Bots, `m.notice`-Nachrichten (die Art, die Bots senden), Bearbeitungen, Reaktionen, Nachrichten von `MATRIX_IGNORE_USERS`, den Rückstand, den die erste Synchronisierung beim Start liefert, und alles, was älter als `MATRIX_MAX_EVENT_AGE_S` ist, etwa einen Verlauf, den eine Brücke in einen neuen Raum nachträgt.

Ausgehend:

- Textantworten sind `m.text`. Verlangt personagent in einer Gruppe eine Erwähnung, beginnt die Antwort mit einer Pill und führt diese Person in `m.mentions` auf. Jede andere Antwort enthält ein leeres `m.mentions`, sodass kein Client einen Namen im Text als Benachrichtigung auslegt.
- Bilder werden hochgeladen und in verschlüsselten Räumen verschlüsselt.
- Während personagent eine private oder an den Bot gerichtete Nachricht bearbeitet, zeigt Matrix an, dass der Bot schreibt.
- Eine Nachricht in einem Thread wird in diesem Thread beantwortet.
- Sobald personagent den Chat übernimmt, markiert der Bot die Nachricht als gelesen (`MATRIX_READ_RECEIPTS_ENABLED`). Über eine Brücke erscheint dies als Lesebestätigung im anderen Netzwerk.
- Zustellungen aus der Outbox gehen in den Raum, aus dem der Chat zuletzt kam. Das `reply_handle` des Ereignisses ist die Raum-ID.

## Installation

Sie benötigen ein laufendes personagent und ein Matrix-Konto für den Bot. Erstellen Sie dafür ein eigenes Konto, statt das Konto einer Person mitzuverwenden.

Der Konnektor ist ein Skript in diesem Repository. Er benötigt daher eine Kopie des Repositorys (einen Klon oder das ZIP von GitHub) und eine eigene Python-Umgebung, da `matrix-nio` nicht zu den Abhängigkeiten von personagent gehört. In einem Klon, der bereits das `.venv` von personagent enthält, installieren Sie in diese Umgebung:

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Haben Sie personagent mit pip von PyPI installiert oder starten Sie es mit uvx, erstellen Sie ein eigenes venv neben der Kopie:

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Unter Windows ist der Interpreter `.venv\Scripts\python.exe` oder `connector-venv\Scripts\python.exe`. Kopieren Sie anschließend die Einstellungsdatei:

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

Bearbeiten Sie `integrations/matrix/.env`:

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

Starten Sie dann den Konnektor neben personagent, mit demselben Interpreter:

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# oder: .venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

Laden Sie den Bot in einen Raum aus `MATRIX_GROUPS` ein; er tritt dann bei. In Element steht die Raum-ID in den Raumeinstellungen unter „Erweitert“.

### Anmeldung

Am einfachsten beginnen Sie mit der Anmeldung per Passwort. Der Konnektor speichert die erhaltene Sitzung (Benutzer-ID, Geräte-ID und Zugriffstoken) in `MATRIX_STORE_DIR/session.json` und verwendet sie beim nächsten Start wieder; ein Neustart erzeugt daher kein neues Gerät. Löschen Sie diese Datei, um sich erneut anzumelden.

Um stattdessen ein vorhandenes Zugriffstoken zu verwenden, setzen Sie `MATRIX_ACCESS_TOKEN`. Der Konnektor fragt den Homeserver, zu welchem Konto das Token gehört. Verwenden Sie nicht das Token einer Sitzung, die Sie selbst nutzen: Melden Sie sich dort ab, wird auch der Bot abgemeldet.

Meldet der Homeserver den Bot ab (`M_UNKNOWN_TOKEN`), beendet sich der Konnektor mit einer entsprechenden Fehlermeldung. Haben Sie ein Passwort angegeben, meldet sich der Bot beim nächsten Start wieder an. Bei `MATRIX_ACCESS_TOKEN` setzen Sie zuerst ein neues Token. Jede andere fehlgeschlagene Synchronisierung wird nach einer Wartezeit wiederholt, die sich bis auf eine Minute verdoppelt.

### Wo personagent laufen kann

Es gilt die Regel des Konnektor-Protokolls: `PERSONAGENT_URL` muss eine Loopback-Adresse sein oder HTTPS verwenden; bei HTTPS muss `CONNECTOR_TOKEN` mit dem `CONNECTOR_TOKEN` von personagent übereinstimmen. Andernfalls startet der Konnektor nicht. Setzen Sie das Token auf beiden Seiten, bevor Sie einen Proxy oder Tunnel vor personagent schalten, auch auf einem einzelnen Host.

## Einstellungen

[.env.example](.env.example) führt alle Einstellungen auf. Listen werden durch Kommas getrennt und erlauben Platzhalter; `@*:example.org` umfasst daher einen ganzen Server. Bei einer leeren Liste erhält niemand eine Antwort. Ein einzelnes `*` umfasst alle und kennzeichnet das Ereignis mit `prefiltered: false`. Dann entscheiden allein `ACCESS_GROUPS` und `ACCESS_DM_USERS` von personagent, und eine Plattform ohne Einträge dort wird abgelehnt.

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `MATRIX_GROUPS` | | Raum-IDs der Gruppenräume, in denen geantwortet wird. `*` steht für jeden Raum, dem der Bot beigetreten ist. |
| `MATRIX_DM_USERS` | | Personen, die privat mit dem Bot chatten dürfen. `*` bedeutet alle. |
| `MATRIX_INVITE_FROM` | | Benutzer, deren Einladungen der Bot annimmt. Einladungen in Räume aus `MATRIX_GROUPS` und Einladungen zu privaten Chats von `MATRIX_DM_USERS` werden immer angenommen. Andere Einladungen bleiben offen. |
| `MATRIX_IGNORE_USERS` | | Benutzer, die nie eine Antwort erhalten und nicht als Mitglieder zählen, wenn der Konnektor einen privaten Chat von einer Gruppe unterscheidet. |
| `MATRIX_E2EE_ENABLED` | `false` | Ende-zu-Ende-Verschlüsselung. Siehe unten. |
| `MATRIX_TIMEOUT_S` | `420` | Wie lange ein Durchgang dauern darf. Halten Sie den Wert über 3 × `LLM_TIMEOUT_S` von personagent. |
| `MATRIX_OUTBOX_ENABLED` | `true` | Fragt die Outbox von personagent ab. |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | Markiert Nachrichten als gelesen, sobald personagent den Chat übernimmt. |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | Ältere Nachrichten werden übersprungen. |

## Brücken: WhatsApp, Signal, Messenger, Instagram und weitere

Eine mautrix-Brücke meldet sich in einem anderen Netzwerk mit einem Konto dieses Netzwerks an und spiegelt dessen Chats in Matrix-Räume, sogenannte Portale. Die Personen aus dem anderen Netzwerk erscheinen in Matrix als Geisterbenutzer, etwa `@whatsapp_4912345:example.org`. Ist das Matrix-Konto des Bots an der Brücke angemeldet, ist die Figur in diesem Netzwerk präsent. Ein WhatsApp-Kontakt schreibt an die Nummer der Figur, die Brücke stellt die Nachricht in einen Portalraum, dieser Konnektor leitet sie weiter, und die Antwort nimmt denselben Weg zurück.

| Netzwerk | Brücke |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger, Direktnachrichten in Instagram | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages (RCS und SMS über ein Android-Smartphone) | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice, LinkedIn, Direktnachrichten in Twitter/X und Bluesky, Google Chat, iMessage | Die übrigen [mautrix-Brücken](https://github.com/mautrix) |
| Telegram, Discord, Slack, Zulip, IRC | Es gibt Brücken, doch diese Netzwerke sind auch ohne sie erreichbar. personagent verbindet Telegram, Discord, Zulip und IRC selbst und Slack über das AstrBot, das es ausführt. |

So richten Sie eine Brücke ein:

1. Betreiben Sie einen Homeserver unter Ihrer Kontrolle (Synapse oder einen anderen Server, der Anwendungsdienste unterstützt) und installieren Sie die Brücke nach [ihrer Dokumentation](https://docs.mau.fi/bridges/). Geben Sie dem Konto des Bots in den `permissions` der Brücke die Berechtigungsstufe `user`.
2. Melden Sie sich als Bot in Element an, öffnen Sie einen Chat mit dem Bot der Brücke (zum Beispiel `@whatsappbot:example.org`) und senden Sie `login`. Verknüpfen Sie das Konto des Netzwerks, das die Figur verwenden soll. Bei WhatsApp, Signal und Google Messages scannen Sie den QR-Code mit dem Smartphone der Figur. Bei Messenger und Instagram geben Sie die Anmeldedaten von Meta an. Siehe [Using bridges](https://docs.mau.fi/bridges/general/using-bridges.html).
3. Lassen Sie den Konnektor den Portalen beitreten und schließen Sie die eigenen Nachrichten der Brücke aus:

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   Der zweite Eintrag in `MATRIX_IGNORE_USERS` ist der Geisterbenutzer der Brücke für die eigene Nummer der Figur. Ohne [Double Puppeting](https://docs.mau.fi/bridges/general/double-puppeting.html) erreicht eine auf dem Smartphone der Figur geschriebene Nachricht Matrix von diesem Geisterbenutzer, und der Bot würde sich selbst antworten. `MATRIX_GROUPS=*` leitet jedes Gruppenportal weiter, in dem sich der Bot befindet, und personagent antwortet dann nur in den Räumen, die sein `ACCESS_GROUPS` als `matrix:!room:server` aufführt. Tragen Sie hier Raum-IDs ein, um die Räume stattdessen im Konnektor auszuwählen.

### Puppeting

- Die Brücke ist ein inoffizieller Client des Netzwerks, der mit einem normalen Benutzerkonto angemeldet ist (als verknüpftes Gerät oder Websitzung). Sie verwendet keine Bot-API, und nichts im Netzwerk kennzeichnet das Konto als Bot.
- Die Figur benötigt ein eigenes Konto, meist mit eigener Telefonnummer, und das Smartphone muss erreichbar bleiben. WhatsApp meldet verknüpfte Geräte ab, wenn das Smartphone etwa zwei Wochen offline war, und Google Messages funktioniert nur, solange das Android-Smartphone online ist.
- In Gruppenchats sieht das Konto der Figur wie jedes andere Mitglied aus. Weisen Sie die Beteiligten darauf hin, dass sie mit einem Bot schreiben.
- Reaktionen, Bearbeitungen, Löschungen, Umfragen und Anrufe werden nicht an personagent weitergeleitet.

### Bedingungen der einzelnen Netzwerke

Lesen Sie die Bedingungen jedes Netzwerks, bevor Sie es verbinden.

- [WhatsApp](https://www.whatsapp.com/legal/terms-of-service) zählt das automatische Senden von Nachrichten zur unzulässigen Kommunikation, untersagt eine nicht private Nutzung ohne Genehmigung und kann Konten bei beiden Verstößen sperren. Für Automatisierung ist die WhatsApp Business Platform vorgesehen, die eine Brücke nicht verwendet.
- [Signal](https://signal.org/legal/) führt das automatische Senden von Nachrichten ebenfalls als unzulässig auf.
- [Facebook](https://www.facebook.com/terms.php) und [Instagram](https://help.instagram.com/581066165581870) verbieten automatisierten Zugriff ohne Erlaubnis von Meta, und Meta kann ein Konto sperren, das sich über einen unbekannten Client anmeldet.
- Für Google Messages gelten die [Bedingungen von Google](https://policies.google.com/terms) und die Ihres Mobilfunkanbieters für SMS und RCS; dieser kann für automatisierte Nachrichten Gebühren verlangen oder sie einschränken.

Verwenden Sie ein eigenes Konto, dessen Verlust Sie verkraften können, und setzen Sie es nur in Chats ein, in denen die Beteiligten wissen, dass sie mit einem Bot schreiben. Siehe auch [Welches Konto der Bot verwendet](../../docs/deploy.de.md#welches-konto-der-bot-verwendet).

## Ende-zu-Ende-Verschlüsselung

Mit `MATRIX_E2EE_ENABLED=false` (Standard) liest der Bot nur unverschlüsselte Räume. In einem verschlüsselten Raum vermerkt er im Protokoll, dass er die Nachricht nicht entschlüsseln kann, und sendet dort nie eine Antwort im Klartext.

Mit `MATRIX_E2EE_ENABLED=true`:

- `MATRIX_STORE_DIR` (standardmäßig `runtime/` neben dem Skript, von git ignoriert) enthält die Schlüssel des Geräts und das Synchronisierungstoken. Bewahren Sie diesen Ordner auf. Geht er verloren, gilt der Bot als neues Gerät, das zuvor verschlüsselte Nachrichten nicht lesen kann.
- Das Gerät muss über Neustarts hinweg dasselbe bleiben. Bei einer Anmeldung mit Passwort sorgt die gespeicherte Sitzung dafür. Bei einem Zugriffstoken setzen Sie `MATRIX_DEVICE_ID` auf das Gerät des Tokens.
- Der Bot teilt seine Schlüssel mit jedem Gerät im Raum, ob verifiziert oder nicht. Er kann sich nicht interaktiv verifizieren; andere sehen sein Gerät daher als nicht verifiziert. Schlüsselsicherung und Cross-Signing unterstützt er nicht.
- Eine Nachricht, deren Schlüssel nicht eingetroffen ist, wird im Protokoll vermerkt und übersprungen, nicht wiederholt.
- Eine mautrix-Brücke kann ihre Portale verschlüsseln ([End-to-Bridge-Verschlüsselung](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)). Die Brücke hält diese Schlüssel auf Ihrem Server; der Schutz endet daher dort, und das andere Netzwerk überträgt die Nachricht mit seiner eigenen Verschlüsselung. Verschlüsselt Ihre Brücke Portale, schalten Sie `MATRIX_E2EE_ENABLED` ein.

## Tests

`tests/test_matrix_connector.py` bildet den Matrix-Client und personagent nach und läuft daher ohne matrix-nio und ohne Netzwerk:

```bash
python -m pytest tests/test_matrix_connector.py
```
