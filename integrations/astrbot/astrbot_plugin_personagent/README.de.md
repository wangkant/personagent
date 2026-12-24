# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | Deutsch | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Dieses Plugin verbindet [AstrBot](https://github.com/AstrBotDevs/AstrBot) mit [personagent](https://github.com/wangkant/personagent): Es leitet die Chats, die Sie angeben, an die Figur weiter und sendet deren Antworten zurück.

Sie benötigen es nur, wenn Sie AstrBot bereits betreiben. Plattformen, die Sie auf der Seite von personagent unter **Chat-Apps** hinzufügen, kommen ohne das Plugin aus oder installieren es selbst.

## Installation

AstrBot muss mindestens einmal gestartet worden sein, und personagent muss installiert sein.

**Auf demselben Computer.** Führen Sie Folgendes aus:

```bash
personagent connect astrbot                 # fragt nach dem Ordner, den Gruppen und den Personen
personagent connect astrbot <data folder>   # fragt nichts; die Listen sind zunächst leer
```

`<data folder>` ist der Ordner `data` von AstrBot. Der Befehl kopiert das Plugin und trägt auf beiden Seiten dasselbe Token ein. Führen Sie ihn nach jeder Aktualisierung von personagent erneut aus; Ihre Listen bleiben dabei erhalten. Nützliche Optionen, jeweils zusammen mit dem Datenordner:

| Option | Wirkung |
|---|---|
| `--qq`, `--no-qq` | Leitet QQ über NapCat weiter oder beendet dies |
| `--platform <name> --token <token>` | Schaltet in AstrBot zusätzlich Telegram, Discord, Slack, KOOK, Lark oder QQ ein |
| `--url https://...` | Die Adresse eines personagent auf einem anderen Computer |

**Auf einem anderen Computer.** Laden Sie `astrbot_plugin_personagent.zip` von der [neuesten Version](https://github.com/wangkant/personagent/releases/latest) herunter und laden Sie die Datei auf der Plugin-Seite von AstrBot unter **Install from File** hoch. Setzen Sie anschließend `personagent_url` und `connector_token`. Auf demselben Weg aktualisieren Sie das Plugin. Bei AstrBot vor Version 4.29 deinstallieren Sie zuerst das alte Plugin, behalten aber dessen Konfigurationsdatei.

Starten Sie danach AstrBot neu, starten Sie personagent (`personagent up` oder `personagent run`) und schreiben Sie den Namen der Figur in eine der angegebenen Gruppen.

## Einstellungen

| Schlüssel | Standard | Bedeutung |
| --- | --- | --- |
| `groups` | `[]` | Weiterzuleitende Gruppen. Solange die Liste leer ist, wird keine Gruppe weitergeleitet |
| `dm_users` | `[]` | Personen, deren private Nachrichten weitergeleitet werden. Solange die Liste leer ist, werden keine weitergeleitet |
| `personagent_url` | `http://127.0.0.1:8080` | Adresse von personagent. Loopback oder HTTPS mit Token |
| `connector_token` | `""` | Das `CONNECTOR_TOKEN` von personagent |
| `timeout_s` | `420` | Wie viele Sekunden auf eine Antwort gewartet wird. Der Wert muss über dem Dreifachen von `LLM_TIMEOUT_S` in personagent liegen |
| `excluded_platforms` | `["aiocqhttp"]` | Adapter, die nie weitergeleitet werden. `aiocqhttp` ist QQ über NapCat |
| `block_default` | `true` | Verhindert, dass das eigene Modell von AstrBot in den Chats der Figur antwortet |
| `forward_quoted_text` | `true` | Sendet Text und Verfasser einer zitierten Nachricht mit |
| `quote_max_chars` | `200` | Höchstlänge des zitierten Textes |
| `max_inline_image_bytes` | `4000000` | Maximale Größe eines mitgesendeten Bildes; von einem größeren wird eine kleinere Kopie gesendet |
| `outbox_enabled` | `true` | Stellt Nachrichten zu, die die Figur von sich aus sendet |
| `outbox_wait_s` | `25` | Wie viele Sekunden eine Abfrage solcher Nachrichten warten darf, höchstens 30 |
| `connector_id` | `""` | Name dieser AstrBot-Installation. Leer: Der Name wird einmal erzeugt und beibehalten. Zwei Installationen benötigen zwei Namen |

`/sid` zeigt in einem Chat dessen IDs an. In `groups` und `dm_users` gilt eine ID ohne Zusatz für jeden Adapter und `telegram:ID` nur für den genannten; `telegram:*` leitet dort alle Chats dieser Art weiter. Ein einzelnes `*` leitet alles weiter; dann entscheiden `ACCESS_GROUPS` und `ACCESS_DM_USERS` von personagent.

### Wo personagent laufen kann

- **Derselbe Computer:** Behalten Sie die Standardadresse bei.
- **Ein anderer Computer:** HTTPS und auf beiden Seiten dasselbe Token. Unverschlüsseltes HTTP zu einem anderen Host wird abgelehnt.
- **AstrBot in Docker:** Innerhalb des Containers ist `127.0.0.1` der Container selbst. Lassen Sie ihn das Netzwerk des Hosts verwenden (`network_mode: host`; Docker Desktop ab 4.34 mit eingeschaltetem Host-Netzwerk), oder geben Sie eine HTTPS-Adresse an.

## QQ über NapCat

Offizielle QQ-Bots benötigen weder AstrBot noch NapCat. NapCat wurde im November 2026 eingestellt und lässt sich nicht mehr herunterladen. Für ein QQ-Konto, das über eine bereits vorhandene Kopie läuft:

1. Führen Sie `personagent connect astrbot <data folder> --qq` aus. Der Befehl entfernt `aiocqhttp` aus `excluded_platforms` und setzt in personagent `CONNECTOR_QQ_PLATFORMS=aiocqhttp`. Behalten Sie beides bei, sonst findet die Figur ihre Erinnerungen an die QQ-Chats nicht mehr.
2. Setzen Sie `QQ_BOT_ID` in der `.env` von personagent auf die Nummer des Kontos.
3. Tragen Sie die Gruppen in `groups` ein. Führt `ACCESS_GROUPS` von personagent QQ-Gruppen auf, tragen Sie sie auch dort ein. Private Nachrichten werden nur beantwortet, wenn das Konto in `ADMIN_IDS` oder `ACCESS_DM_USERS` steht.
4. Erhöhen Sie für Gruppen mit vielen Nachrichten `platform_settings.rate_limit` in AstrBot, oder schalten Sie die Begrenzung aus: Standardmäßig werden Nachrichten verzögert, wenn mehr als 30 in einer Minute eintreffen.

Die Schritte in NapCat und das Risiko für das Konto beschreibt [personagent bereitstellen](https://github.com/wangkant/personagent/blob/main/docs/deploy.de.md#qq-über-napcat-onebot).

## Plattformen

Die Figur empfängt Text, Erwähnungen, Zitate, Bilder, Sticker und Sprachnachrichten, soweit die Plattform sie liefert, und antwortet in der Form der jeweiligen Plattform. Grenzen der Plattformen und der Adapter von AstrBot:

| Adapter | Grenzen |
| --- | --- |
| `aiocqhttp` | Markdown erscheint so, wie es geschrieben wurde |
| `qq_official`, `qq_official_webhook` | Gruppen liefern nur Nachrichten, die den Bot erwähnen. Namen nur, wo QQ sie sendet, und keine Erwähnungen; Antworten nur innerhalb von 60 Minuten und keine unaufgeforderten Nachrichten |
| `telegram` | Mit eingeschaltetem Datenschutzmodus von BotFather liefern Gruppen nur Befehle, Erwähnungen und Antworten. Animierte Sticker lassen sich nicht ansehen. Eine erwähnte Person wird erkannt, sobald sie einmal geschrieben hat |
| `discord` | Benötigt den Message Content Intent |
| `slack` | Nachrichten, die die Figur von sich aus sendet, gehen in den Kanal, nicht in einen Thread |
| `kook` | AstrBot 4.25.5 verwirft Nachrichten, die nur ein Bild, eine Datei, eine Sprachnachricht oder ein Video enthalten; 4.30.5 gibt sie weiter |
| `lark` | Ohne die Berechtigung, alle Gruppennachrichten zu lesen, kommen nur Nachrichten an, die den Bot erwähnen. Namen, Zitate, weitergeleitete Nachrichten und Bilder benötigen jeweils eine Berechtigung; die Seite von personagent führt sie auf |
| `dingtalk` | Gruppen liefern nur Nachrichten, die den Bot erwähnen. Keine Erwähnungen oder Zitate in Antworten |
| `line` | Kein zitierter Text und keine Erwähnungen in Antworten. Ausgehende Bilder benötigen eine öffentliche HTTPS-Adresse in `callback_api_base`. Nachrichten, die die Figur von sich aus sendet, zählen zum Push-Kontingent |
| `mattermost` | Nachrichten anderer Bots und Webhooks werden nicht weitergeleitet |
| `misskey` | Nur Chats und Räume; öffentliche Notes werden nicht weitergeleitet. Ein neues Konto empfängt Nachrichten nur von Konten, mit denen es sich gegenseitig folgt, bis Sie seine Einstellungen zur Privatsphäre ändern |
| `satori` | Alle Kanäle eines Servers teilen sich einen Chat |
| `webchat` | Nur private Chats |
| `wecom` | Nur private Chats, keine Zitate. Im Kundendienstmodus sind keine unaufgeforderten Nachrichten möglich |
| `wecom_ai_bot` | Gruppen liefern nur Nachrichten, die den Bot erwähnen. Keine Erwähnungen in Antworten und keine unaufgeforderten Nachrichten. Über eine dauerhafte Verbindung benötigen Bilder eine `msg_push_webhook_url`. Setzen Sie `wecom_ai_bot_name` in AstrBot |
| `weixin_official_account` | Nur private Chats. Im passiven Modus eine Antwort je Nachricht innerhalb von 5 Sekunden und keine Bilder. Keine unaufgeforderten Nachrichten |
| `weixin_oc` | Nur private Chats |

## Fehlerbehebung

Die Zeilen des Plugins im Protokoll von AstrBot beginnen mit `personagent:`.

| Meldung im Protokoll | Was zu tun ist |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | Verwenden Sie Loopback oder HTTPS mit `connector_token` |
| `agent refused the request (403): invalid request envelope` | Gleichen Sie beide Token an, stellen Sie beide Uhren und lassen Sie keinen Proxy den Inhalt der Anfrage ändern |
| `agent refused the request (403): stale or invalid sent_at` | Die Nachricht ist älter als `CONNECTOR_MAX_EVENT_AGE_S` in personagent, meist nach einer langen Unterbrechung |
| `agent refused the request (403): authentication required`, `only local requests accepted` | Setzen Sie auf beiden Seiten dasselbe Token |
| `agent at capacity (429)` | Erhöhen Sie `CONNECTOR_MAX_INFLIGHT` in personagent |
| `agent rejected the body as too large (413)` | Erhöhen Sie `SERVER_MAX_BODY_BYTES` in personagent |
| `timed out waiting for the agent` | Erhöhen Sie `timeout_s` oder wählen Sie ein schnelleres Modell |
| `agent request failed` | personagent läuft nicht, oder die Adresse ist falsch. Anzugeben ist die Basisadresse ohne `/v1/events` |
| `outbox: agent has no outbox` | `CONNECTOR_OUTBOX_ENABLED` ist in personagent ausgeschaltet |
| `outbox: no running platform` | Der Adapter wurde in AstrBot ausgeschaltet oder umbenannt |

Antwortet das eigene Modell von AstrBot, wurde personagent nicht erreicht, oder der Chat steht nicht auf dessen Listen. Antwortet niemand, hat die Figur entschieden, nicht zu antworten, oder der Chat wartet auf Genehmigung (`personagent access`). Führen Sie `personagent doctor` aus und lesen Sie dann das Protokoll von personagent.

Das Konnektor-Protokoll beschreibt [docs/connectors.de.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.de.md).
