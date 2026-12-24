# Protocolo de conectores

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | [日本語](connectors.ja.md) | [한국어](connectors.ko.md) | Español | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

Un conector une con personagent una plataforma de chat, o un programa que abarca varias. Convierte cada mensaje en un evento de formato común, lo envía a `POST /v1/events` y transmite al chat las respuestas que recibe. Los mensajes que el personaje envía por iniciativa propia, como el que inicia una conversación, se recogen de `POST /v1/outbox`.

| Conector | Plataformas | Código |
|---|---|---|
| Integrado | QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat | `persona_agent/direct/` |
| [Complemento de AstrBot](../integrations/astrbot/astrbot_plugin_personagent/README.es.md) | Las plataformas de AstrBot | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.es.md) | Las plataformas de un servidor Satori, como Koishi | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.es.md) | Salas de Matrix cifradas, y WhatsApp, Signal y otras mediante puentes mautrix | `integrations/matrix/` |

## Escribir un conector

1. Reciba un mensaje. Omita los mensajes del propio bot y los eventos que no son mensajes.
2. Construya el [evento](#eventos-post-v1events) y envíelo.
3. Envíe las `replies` en orden, cada una como un mensaje independiente. Cuando `owned` es verdadero, no permita que responda otro bot.
4. Si la plataforma permite que un bot escriba primero, ejecute también el bucle de la [bandeja de salida](#bandeja-de-salida-post-v1outbox).

El módulo auxiliar de Python [`integrations/sdk`](../integrations/sdk/README.es.md) firma las solicitudes, mantiene en orden los mensajes de un chat, espera mientras personagent se reinicia y ejecuta el bucle de la bandeja de salida; su README contiene un conector completo.

Una plataforma integrada en personagent es un módulo de `persona_agent/direct/` que implementa `Platform` de `base.py`. Se registra en `persona_agent/direct/__init__.py` y se describe, con sus campos y sus pasos para la página, en `persona_agent/connections.py`. `zulip.py` es un ejemplo compacto.

Para probar un conector, utilice el `personagent up` que ya esté en ejecución, o `personagent run` para iniciar solo el personaje, y compruebe `curl http://127.0.0.1:8080/health`. El puerto es `SERVER_PORT`, en `.env`; `up` escribe allí otro cuando el 8080 está ocupado.

## Direcciones y firma

Envíe a una dirección de bucle local, o por HTTPS con un token; rechace cualquier otro destino. [Exponer los endpoints](deploy.es.md#exponer-los-endpoints) trata de la parte del servidor.

La página y `personagent up` crean `CONNECTOR_TOKEN` en `.env`. Mientras está en blanco, solo se aceptan programas del mismo equipo, sin cabeceras. Con un token, cada solicitud incluye:

| Cabecera | Valor |
|---|---|
| `X-Personagent-Token` | El token |
| `X-Personagent-Timestamp` | Segundos Unix, con una diferencia máxima de cinco minutos respecto al reloj de personagent |
| `X-Personagent-Nonce` | Un valor aleatorio nuevo, de 128 caracteres como máximo |
| `X-Personagent-Signature` | `sha256=` y el HMAC-SHA256 en hexadecimal de `timestamp + "." + nonce + "." + body`, con el token como clave |

La firma cubre los bytes del cuerpo exactamente como se envían. El token es también la clave, por lo que no debe aparecer en los registros.

personagent guarda los ID como `platform:id`, por ejemplo `telegram:-1001234`. Envíe los ID sin prefijo; personagent lo añade. Elija un único nombre de plataforma, en minúsculas y sin `:`, y manténgalo, porque la memoria se archiva con él. Solo las plataformas indicadas en `CONNECTOR_QQ_PLATFORMS` conservan los ID sin prefijo, que son números de QQ.

## Eventos: `POST /v1/events`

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

| Campo | Significado |
|---|---|
| `platform`, `conversation_type`, `sender_id`, `message_id`, `sent_at` | Obligatorios. `conversation_type` es `group` o `dm`; `sent_at` se indica en segundos Unix |
| `conversation_id` | Obligatorio para un grupo |
| `conversation_name`, `sender_name`, `bot_id` | Los nombres tal como los ven las personas, y el ID del propio bot |
| `conversation_link` | La dirección `https://` que abre el grupo, de 512 caracteres como máximo. La página la muestra con el chat y la conserva cuando los mensajes posteriores la omiten |
| `parent_id` | El grupo del que esta conversación es un hilo, como en Discord. El hilo conserva su propio contexto y su propia memoria, y se responde, espera aprobación, se rechaza o se silencia igual que el grupo, salvo que figure él mismo en una lista. Envíe el nombre del grupo como `conversation_name` |
| `thread_name` | El nombre del hilo, de 127 caracteres como máximo. La página lo muestra después del nombre del grupo |
| `addressed` | Verdadero cuando el mensaje menciona al bot o le responde. Una mención dentro de un mensaje reenviado no cuenta |
| `segments` | El contenido, en orden; consulte la tabla siguiente |
| `connector_id`, `reply_handle` | Cadenas de texto necesarias para la bandeja de salida. La primera es un ID fijo, distinto para cada conector, de 128 caracteres como máximo; la segunda es lo que usted necesita para llegar más tarde al chat, de 512 como máximo. Cualquier otro valor se omite sin producir un error |
| `capabilities` | `outbox`: consulta la bandeja de salida. `quote_text`: envía el texto citado. `text_only`: el chat no puede mostrar imágenes |
| `prefiltered` | Verdadero de forma predeterminada: se responde a todas las personas cuyos mensajes reenvía, salvo que `ACCESS_GROUPS` o `ACCESS_DM_USERS` tengan entradas para la plataforma. Falso: solo se responde a esas entradas. Para que los chats nuevos pidan aprobación, añada el nombre de la plataforma a `ACCESS_APPROVAL_PLATFORMS` en `.env` |
| `proactive` | Consulte [Escribir primero sin la bandeja de salida](#escribir-primero-sin-la-bandeja-de-salida) |

| Segmento | Campos |
|---|---|
| `text` | `text` |
| `mention` | `user_id`, `name`. Se refiere al bot cuando `user_id` es igual a `bot_id` |
| `image` | `url` o `b64`; `sticker: true` para un sticker enviado como imagen |
| `emoji` | `name`, `id` de un emoji personalizado o un sticker de la plataforma |
| `media` | `kind`: `voice`, `video`, `file`, `photo` o `sticker`; `name` de un archivo, `transcript` de un mensaje de voz, `emoji` de un sticker. Para contenido que el personaje no puede ver |
| `forward` | `name` del autor original. Los segmentos que le siguen son reenviados y no son palabras del remitente |
| `reply` | `message_id`, `text`, `sender_id`, `sender_name` del mensaje citado |

Describa el contenido multimedia con un segmento `media`, nunca con palabras como «(mensaje de voz)», que se leerían como escritas por el remitente.

La respuesta:

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`: personagent se ha hecho cargo del mensaje, aunque haya decidido guardar silencio y `replies` esté vacío. Falso significa que el chat no figura en sus listas o que no puede responder; en ese caso puede hacerlo otro bot.
- `mention_user_id`: mencione a esta persona. El valor es `platform:id`; quite el prefijo antes de utilizarlo.
- `reason: "excuse"` marca un mensaje breve enviado porque falló el modelo. Envíelo como cualquier otro.
- `handled`: se entregó algo. Solo para estadísticas.

Reglas:

- **Límite de tiempo.** La solicitud permanece abierta durante todo el turno. Permita al menos el triple de `LLM_TIMEOUT_S`, 360 segundos de forma predeterminada, porque un mensaje puede tener que esperar antes al anterior.
- **Los mensajes enviados seguidos** forman un solo turno. Solo la solicitud del último mensaje lleva las respuestas; las demás devuelven `owned: true` sin ninguna.
- **Los mensajes repetidos** no se responden de nuevo; devuelven `owned: true` sin respuestas. Si se agota el tiempo de espera, no vuelva a enviar el mensaje; si falla la conexión, como durante un reinicio, envíe de nuevo el mismo evento con el mismo `message_id`.
- **Los comandos de memoria** recibidos durante un turno en curso se responden más tarde a través de la bandeja de salida o en la respuesta a una solicitud en espera.
- **Mensajes antiguos.** Un mensaje de grupo con más de 10 minutos que llega justo después de un inicio se lee, pero no se responde.

## Bandeja de salida: `POST /v1/outbox`

personagent retiene la solicitud hasta que hay un mensaje en espera o transcurre `wait_s` (30 como máximo). La solicitud siguiente lleva los resultados de la anterior.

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

`items` tiene la misma forma que `replies`. `reason` es `proactive`, `follow_up` o `excuse`. Se puede llegar a un chat una vez que ha enviado un mensaje con un `reply_handle`.

| `status` | Significado |
|---|---|
| `sent` | Se envió todo |
| `partial` | Se enviaron los primeros `sent_items` elementos |
| `failed` | No se envió nada |
| `expired` | No se inició dentro de `expires_in_s` |
| `refused` | El conector ya no atiende este chat |
| `unsupported` | La plataforma no lo permite aquí; personagent deja de intentarlo hasta que cambia el `reply_handle` |

- Cada entrega se facilita una sola vez. No envíe nunca dos veces el mismo `delivery_id`.
- Envíe en orden las entregas de un mismo chat y vuelva a consultar de inmediato. Solo los mensajes confirmados cuentan como dichos.
- Un conector que no ha consultado durante 90 segundos se considera ausente, y no se pone nada en cola para él.
- Después de un `404` con `outbox_disabled`, espere unos diez minutos antes de la consulta siguiente.

## Escribir primero sin la bandeja de salida

Un planificador propio puede iniciar un chat privado: envíe un evento `dm` con `"proactive": true` y un `message_id` nuevo. El texto es una indicación para el personaje, como «esta mañana tenía el examen», de 500 caracteres como máximo, y no se guarda como palabras de la persona. El personaje puede guardar silencio. La indicación cuenta para `PROACTIVE_DM_COOLDOWN_S`. En los grupos, el campo no tiene efecto.

## Errores

Un error responde `{"error": "...", "code": "..."}`. El `code` es estable; la frase puede cambiar.

| Estado | `code` | Causa |
|---|---|---|
| 400 | `invalid_schema` | Falta un campo o es incorrecto, o el cuerpo corresponde al otro endpoint; `error` lo indica |
| 400 | `client_disconnected` | Quien llama cerró la conexión durante el envío |
| 403 | `unauthenticated` | No se ha definido `CONNECTOR_TOKEN` y quien llama está en otro equipo |
| 403 | `non_local_request` | No se ha definido `CONNECTOR_TOKEN` y la solicitud llegó a través de un navegador, un proxy u otro nombre de host |
| 403 | `invalid_envelope` | Token o firma incorrectos, falta una cabecera, los relojes difieren en más de cinco minutos o el nonce ya se había utilizado |
| 403 | `forbidden` | `/health/details`: el token falta o es incorrecto |
| 403 | `stale_event` | `sent_at` difiere en más de `CONNECTOR_MAX_EVENT_AGE_S` o está en milisegundos |
| 404 | `outbox_disabled` | La bandeja de salida o el personaje están desactivados |
| 408 | `body_timeout` | El cuerpo tardó más de 30 segundos |
| 413 | `body_too_large` | Más de `SERVER_MAX_BODY_BYTES`, por lo general a causa de una imagen |
| 429 | `capacity_exceeded` | Demasiadas solicitudes a la vez; espere el tiempo indicado en `Retry-After` |

## Otros endpoints

- `GET /health` responde `{"status": "ok", "agent_enabled": true}`. Falso significa que no hay clave del modelo o que las respuestas están desactivadas. `GET /health/details` se describe en [Exponer los endpoints](deploy.es.md#exponer-los-endpoints).
- `/api/dashboard/` atiende a la página y a `personagent memory` en el mismo equipo. Requiere el token de `runtime/dashboard.token` y no es una interfaz pública; su forma puede cambiar con cualquier versión. Para scripts, utilice `personagent memory list --json`.

## Scripts de `tools/`

Para quienes trabajan con un clon. El encabezado de cada archivo explica su uso.

| Script | Función | Solicitudes al modelo |
|---|---|---|
| `behavior_eval.py` | Mide cuándo habla el personaje, hasta qué punto es fiel a su perfil, cómo aprende y qué recuerda, con los casos de `tools/evals/`. Los conjuntos `persona` y `learning` requieren un segundo modelo como evaluador (`BENCH_JUDGE_MODEL`) | Muchas; ninguna con `--suite memory` |
| `import_stickers_folder.py` | Añade una carpeta de imágenes a la biblioteca de stickers | Una por imagen; ninguna con `--no-tag` o `--dry-run` |
| `bootstrap_from_history.py` | Reúne stickers y longitudes de mensajes de grupos de QQ a través de NapCat | Ninguna |
| `sticker_holdout_eval.py` | Comprueba la elección de stickers con sus propias etiquetas | Varias por imagen |
| `package_smoke.py`, `welcome_smoke.py`, `window_smoke.py`, `docker_smoke.py` | Prueban de principio a fin un paquete instalado, la página, la ventana de la aplicación y la imagen de Docker | Ninguna |
| `locale_gaps.py`, `release_notes.py`, `make_app_icon.py`, `make_figures.py` | Traducciones que faltan, las notas de una versión, el icono de la aplicación y las poses de los personajes | Ninguna |
