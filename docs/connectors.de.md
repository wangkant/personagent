# Konnektor-Protokoll

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | Deutsch | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

Ein Konnektor verbindet eine Plattform mit personagent, oder ein Programm, das mehrere Plattformen abdeckt. Er wandelt jede Nachricht in ein einheitliches Ereignis um, sendet es an `POST /v1/events` und gibt die Antworten der Figur, die in der HTTP-Antwort stehen, an den Chat weiter. Nachrichten, die die Figur von sich aus sendet, etwa eine Gesprächseröffnung, holt er über `POST /v1/outbox` ab.

| Konnektor | Plattformen | Code |
|---|---|---|
| Eingebaut | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [AstrBot-Plugin](../integrations/astrbot/astrbot_plugin_personagent/README.de.md) | Die Plattformen von AstrBot | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.de.md) | Die Plattformen eines Satori-Servers wie Koishi | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.de.md) | Verschlüsselte Matrix-Räume sowie WhatsApp, Signal und andere über mautrix-Brücken | `integrations/matrix/` |

## Einen Konnektor schreiben

1. Empfangen Sie eine Nachricht. Überspringen Sie die eigenen Nachrichten des Bots und Ereignisse, die keine Nachrichten sind.
2. Erstellen Sie das [Ereignis](#ereignisse-post-v1events) und senden Sie es.
3. Senden Sie die `replies` der Reihe nach, jede als eigene Nachricht. Ist `owned` wahr, lassen Sie keinen anderen Bot antworten.
4. Darf ein Bot auf der Plattform von sich aus schreiben, fragen Sie außerdem fortlaufend die [Outbox](#outbox-post-v1outbox) ab.

Das Python-Hilfsmodul [`integrations/sdk`](../integrations/sdk/README.de.md) signiert Anfragen, hält die Nachrichten eines Chats in der richtigen Reihenfolge, überbrückt einen Neustart von personagent und fragt die Outbox ab; sein README enthält einen vollständigen Konnektor.

Eine in personagent eingebaute Plattform ist ein Modul in `persona_agent/direct/`, das `Platform` aus `base.py` implementiert. Sie wird in `persona_agent/direct/__init__.py` registriert und mit ihren Feldern und Schritten für die Seite in `persona_agent/connections.py` beschrieben. `zulip.py` ist ein kompaktes Beispiel.

Um einen Konnektor auszuprobieren, starten Sie `personagent up` oder, nur für die Figur, `personagent run` und prüfen Sie die Verbindung mit `curl http://127.0.0.1:8080/health`. Den Port gibt `SERVER_PORT` in `.env` an; ist 8080 belegt, trägt `up` dort einen anderen ein.

## Adressen und Signatur

Senden Sie nur an eine Loopback-Adresse oder mit einem Token an eine HTTPS-Adresse; jede andere Adresse muss Ihr Konnektor ablehnen. Wie Sie die Serverseite einrichten, steht unter [Die Endpunkte freigeben](deploy.de.md#die-endpunkte-freigeben).

Die Seite und `personagent up` legen `CONNECTOR_TOKEN` in `.env` an. Solange es leer ist, werden nur Programme auf demselben Computer zugelassen; Header sind dann nicht erforderlich. Mit Token enthält jede Anfrage:

| Header | Wert |
|---|---|
| `X-Personagent-Token` | Das Token |
| `X-Personagent-Timestamp` | Unix-Zeit in Sekunden; sie darf höchstens fünf Minuten von der Uhr von personagent abweichen |
| `X-Personagent-Nonce` | Ein neuer Zufallswert, höchstens 128 Zeichen |
| `X-Personagent-Signature` | `sha256=` und der hexadezimale HMAC-SHA256 von `timestamp + "." + nonce + "." + body`, mit dem Token als Schlüssel |

Signiert werden die Bytes des Bodys genau so, wie sie gesendet werden. Das Token ist zugleich der Schlüssel; schreiben Sie es nicht in Protokolle.

personagent speichert IDs als `platform:id`, etwa `telegram:-1001234`. Senden Sie die IDs unverändert; das Präfix ergänzt personagent. Wählen Sie einen Plattformnamen in Kleinbuchstaben ohne `:` und behalten Sie ihn bei, da das Gedächtnis darunter abgelegt wird. Nur Plattformen in `CONNECTOR_QQ_PLATFORMS` behalten IDs ohne Präfix; das sind QQ-Nummern.

## Ereignisse: `POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "Climbing",
  "sender_id": "42",
  "sender_name": "Alex",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "Nova, how was your day?"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| Feld | Bedeutung |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | Erforderlich. `conversation_type` ist `group` oder `dm`; `sent_at` ist die Unix-Zeit in Sekunden |
| `conversation_id` | Bei einer Gruppe erforderlich |
| `conversation_name`, `sender_name`, `bot_id` | Die Namen, die Benutzer sehen, und die eigene ID des Bots |
| `conversation_link` | Die `https://`-Adresse, die die Gruppe öffnet, höchstens 512 Zeichen. Die Seite zeigt sie beim Chat an und behält sie bei, wenn spätere Nachrichten sie weglassen |
| `parent_id` | Die Gruppe, zu der dieses Gespräch als Thread gehört, wie bei Discord. Der Thread behält seinen eigenen Kontext und sein eigenes Gedächtnis. Für Antworten, Genehmigung, Ablehnung und Stummschaltung gilt, was für die Gruppe gilt, sofern der Thread nicht selbst eingetragen ist. Senden Sie als `conversation_name` den Namen der Gruppe |
| `thread_name` | Der Name des Threads, höchstens 127 Zeichen. Die Seite zeigt ihn hinter dem Namen der Gruppe an |
| `addressed` | Wahr, wenn die Nachricht den Bot erwähnt oder auf ihn antwortet. Eine Erwähnung in einer weitergeleiteten Nachricht zählt nicht |
| `segments` | Der Inhalt in der ursprünglichen Reihenfolge; siehe unten |
| `connector_id`, `reply_handle` | Zeichenketten, für die Outbox erforderlich. `connector_id` ist eine feste ID, die für jeden Konnektor verschieden ist, höchstens 128 Zeichen. `reply_handle` enthält, was Sie benötigen, um den Chat später zu erreichen, höchstens 512 Zeichen. Andere Werte werden ohne Fehlermeldung ignoriert |
| `capabilities` | `outbox`: fragt die Outbox ab. `quote_text`: sendet den zitierten Text. `text_only`: Der Chat kann keine Bilder anzeigen |
| `prefiltered` | Standardmäßig wahr: Die Figur antwortet allen Chats, die Sie weiterleiten, es sei denn, `ACCESS_GROUPS` oder `ACCESS_DM_USERS` enthält Einträge für die Plattform. Falsch: Sie antwortet nur diesen Einträgen. Damit neue Chats eine Genehmigung anfordern, tragen Sie den Namen der Plattform in `ACCESS_APPROVAL_PLATFORMS` in `.env` ein |
| `proactive` | Siehe [Von sich aus schreiben ohne die Outbox](#von-sich-aus-schreiben-ohne-die-outbox) |

| Segment | Felder |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. Gemeint ist der Bot, wenn `user_id` gleich `bot_id` ist |
| `image` | `url` oder `b64`; `sticker: true` für einen Sticker, der als Bild gesendet wurde |
| `emoji` | `name`, `id` eines benutzerdefinierten Emojis oder eines Stickers der Plattform |
| `media` | `kind`: `voice`, `video`, `file`, `photo` oder `sticker`; `name` einer Datei, `transcript` einer Sprachnachricht, `emoji` eines Stickers. Für Inhalte, die die Figur nicht sehen kann |
| `forward` | `name` des ursprünglichen Verfassers. Die Segmente danach sind weitergeleitet und stammen nicht vom Absender |
| `reply` | `message_id`, `text`, `sender_id`, `sender_name` der zitierten Nachricht |

Beschreiben Sie Medien mit einem `media`-Segment, nie mit Worten wie „(Sprachnachricht)“, die wie vom Absender geschrieben wirken würden.

Die Antwort:

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`: personagent hat die Nachricht übernommen, auch wenn die Figur schweigt und `replies` leer ist. Falsch bedeutet, dass der Chat nicht auf den Listen von personagent steht oder personagent nicht antworten kann; dann darf ein anderer Bot antworten.
- `mention_user_id`: Erwähnen Sie diese Person. Der Wert hat die Form `platform:id`; entfernen Sie das Präfix, bevor Sie ihn verwenden.
- `reason: "excuse"` kennzeichnet eine kurze Entschuldigung, die gesendet wird, weil das Modell ausgefallen ist. Senden Sie sie wie jede andere Nachricht.
- `handled`: Es wurde etwas zugestellt. Nur für Statistiken.

Regeln:

- **Zeitlimit.** Die Anfrage bleibt während des gesamten Durchgangs offen. Planen Sie mindestens das Dreifache von `LLM_TIMEOUT_S` ein, standardmäßig 360 Sekunden, da eine Nachricht zuerst auf die vorherige warten kann.
- **Kurz aufeinanderfolgende Nachrichten** werden zu einem Durchgang zusammengefasst. Nur die Anfrage der letzten Nachricht enthält die Antworten; die übrigen geben `owned: true` ohne Antworten zurück.
- **Wiederholte Nachrichten** werden nicht erneut beantwortet; sie geben `owned: true` ohne Antworten zurück. Senden Sie die Nachricht nach einer Zeitüberschreitung nicht erneut; schlägt die Verbindung fehl, etwa während eines Neustarts, senden Sie dasselbe Ereignis mit derselben `message_id` noch einmal.
- **Gedächtnisbefehle**, die während eines laufenden Durchgangs eintreffen, werden später beantwortet: über die Outbox oder in der Antwort auf eine wartende Anfrage.
- **Alte Nachrichten.** Eine Gruppennachricht, die älter als 10 Minuten ist und kurz nach einem Start eintrifft, wird gelesen, aber nicht beantwortet.

## Outbox: `POST /v1/outbox`

personagent hält die Anfrage offen, bis eine Nachricht vorliegt oder `wait_s` Sekunden (höchstens 30) verstrichen sind. Mit der nächsten Anfrage melden Sie die Ergebnisse der vorherigen.

```json
{"kind": "outbox.pull", "connector_id": "my-bot-1", "wait_s": 25, "max_deliveries": 10,
 "acks": [{"delivery_id": "d_5c1f", "status": "sent", "sent_items": 1}]}
```

```json
{"deliveries": [{
  "delivery_id": "d_9a07",
  "conversation_key": "telegram:-1001234",
  "reply_handle": "-1001234",
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "reason": "proactive",
  "expires_in_s": 300,
  "items": [{"type": "text", "text": "anyone still up?"}]
}], "next_wait_s": 25}
```

`items` hat die Form von `replies`. `reason` ist `proactive`, `follow_up` oder `excuse`. Ein Chat ist erreichbar, sobald er eine Nachricht mit einem `reply_handle` gesendet hat.

| `status` | Bedeutung |
|---|---|
| `sent` | Alles wurde gesendet |
| `partial` | Die ersten `sent_items` Elemente wurden gesendet |
| `failed` | Es wurde nichts gesendet |
| `expired` | Das Senden hat nicht innerhalb von `expires_in_s` begonnen |
| `refused` | Der Konnektor bedient diesen Chat nicht mehr |
| `unsupported` | Die Plattform erlaubt es hier nicht; personagent versucht es erst wieder, wenn sich der `reply_handle` ändert |

- Jede Zustellung wird nur einmal übergeben. Senden Sie dieselbe `delivery_id` niemals zweimal.
- Senden Sie die Zustellungen eines Chats der Reihe nach und fragen Sie danach sofort erneut ab. Nur bestätigte Nachrichten gelten als gesendet.
- Ein Konnektor, der 90 Sekunden lang nicht abgefragt hat, gilt als getrennt; für ihn wird nichts mehr eingereiht.
- Warten Sie nach `404` mit `outbox_disabled` etwa zehn Minuten bis zur nächsten Abfrage.

## Von sich aus schreiben ohne die Outbox

Mit einem eigenen Zeitplaner können Sie die Figur einen privaten Chat beginnen lassen: Senden Sie ein `dm`-Ereignis mit `"proactive": true` und einer neuen `message_id`. Der Text ist ein Stichwort für die Figur, etwa „die Prüfung war heute Morgen“, höchstens 500 Zeichen, und wird nicht als Aussage der Person gespeichert. Die Figur kann schweigen. Das Stichwort zählt zu `PROACTIVE_DM_COOLDOWN_S`. In Gruppen hat die Angabe keine Wirkung.

## Fehler

Fehler werden mit `{"error": "...", "code": "..."}` beantwortet. Der `code` ist stabil; der Text in `error` kann sich ändern.

| Status | `code` | Ursache |
|---|---|---|
| 400 | `invalid_schema` | Ein Feld fehlt oder ist falsch, oder der Body gehört zum anderen Endpunkt; Näheres steht in `error` |
| 400 | `client_disconnected` | Der Client hat die Verbindung während des Sendens geschlossen |
| 403 | `unauthenticated` | Es ist kein `CONNECTOR_TOKEN` gesetzt, und die Anfrage kommt von einem anderen Computer |
| 403 | `non_local_request` | Es ist kein `CONNECTOR_TOKEN` gesetzt, und die Anfrage kam über einen Browser, einen Proxy oder einen anderen Hostnamen |
| 403 | `invalid_envelope` | Token oder Signatur ist falsch, ein Header fehlt, die Uhren weichen um mehr als fünf Minuten voneinander ab, oder eine Nonce wurde bereits verwendet |
| 403 | `forbidden` | `/health/details`: Das Token fehlt oder ist falsch |
| 403 | `stale_event` | `sent_at` weicht um mehr als `CONNECTOR_MAX_EVENT_AGE_S` ab oder ist in Millisekunden angegeben |
| 404 | `outbox_disabled` | Die Outbox oder die Figur ist ausgeschaltet |
| 408 | `body_timeout` | Der Body benötigte mehr als 30 Sekunden |
| 413 | `body_too_large` | Mehr als `SERVER_MAX_BODY_BYTES`, meist wegen eines Bildes |
| 429 | `capacity_exceeded` | Zu viele Anfragen gleichzeitig; warten Sie die Zeit aus `Retry-After` ab |

## Weitere Endpunkte

- `GET /health` antwortet mit `{"status": "ok", "agent_enabled": true}`. Bei `false` ist kein Modellschlüssel gesetzt, oder Antworten sind ausgeschaltet. `GET /health/details` ist unter [Die Endpunkte freigeben](deploy.de.md#die-endpunkte-freigeben) beschrieben.
- `/api/dashboard/` bedient die Seite und `personagent memory` auf demselben Computer. Erforderlich ist das Token in `runtime/dashboard.token`. Dies ist keine öffentliche Schnittstelle; ihre Form kann sich mit jeder Version ändern. Für Skripte verwenden Sie `personagent memory list --json`.

## Skripte in `tools/`

Diese Skripte sind für die Arbeit in einem Klon gedacht. Wie Sie ein Skript verwenden, steht am Anfang der jeweiligen Datei.

| Skript | Zweck | Modellanfragen |
|---|---|---|
| `behavior_eval.py` | Misst anhand der Fälle in `tools/evals/`, wann die Figur schreibt, wie gut sie in ihrer Rolle bleibt und wie gut Lernen und Gedächtnis funktionieren. Die Testreihen `persona` und `learning` benötigen ein zweites Modell zur Bewertung (`BENCH_JUDGE_MODEL`) | Viele; mit `--suite memory` keine |
| `import_stickers_folder.py` | Fügt einen Ordner mit Bildern der Sticker-Sammlung hinzu | Eine je Bild; mit `--no-tag` oder `--dry-run` keine |
| `bootstrap_from_history.py` | Sammelt über NapCat Sticker und Nachrichtenlängen aus QQ-Gruppen | Keine |
| `sticker_holdout_eval.py` | Prüft die Auswahl der Sticker anhand eigener Zuordnungen | Mehrere je Bild |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | Testen ein installiertes Paket, die Seite, das eigene Fenster und das Image von Anfang bis Ende | Keine |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | Fehlende Übersetzungen, die Hinweise zu einer Version, das Symbol von personagent, die Posen der Figuren | Keine |
