# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | Español | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Este complemento conecta [AstrBot](https://github.com/AstrBotDevs/AstrBot) con [personagent](https://github.com/wangkant/personagent): reenvía al personaje los chats que usted indica y devuelve las respuestas.

Solo lo necesita si ya ejecuta AstrBot. Las plataformas que se añaden en **Apps**, en la página de personagent, se configuran sin él o lo instalan automáticamente.

## Instalación

AstrBot debe haberse iniciado al menos una vez, y personagent debe estar instalado.

**En el mismo equipo.** Ejecute:

```bash
personagent connect astrbot                                  # pregunta por la carpeta, los grupos y las personas
personagent connect astrbot <carpeta de datos de AstrBot>    # no pregunta nada; las listas empiezan vacías
```

`<carpeta de datos de AstrBot>` es la carpeta `data` de AstrBot. El comando copia el complemento, escribe el mismo token en ambos lados y conserva sus listas cuando lo ejecuta de nuevo. Ejecútelo después de cada actualización de personagent. Opciones útiles, cada una junto con la carpeta de datos:

| Opción | Efecto |
|---|---|
| `--qq`, `--no-qq` | Reenvía QQ mediante NapCat, o deja de hacerlo |
| `--platform <nombre> --token <token>` | Activa además Telegram, Discord, Slack, KOOK, Lark o QQ en AstrBot |
| `--url https://...` | La dirección de un personagent que se ejecuta en otro lugar |

**En otro equipo.** Descargue `astrbot_plugin_personagent.zip` de la [última versión](https://github.com/wangkant/personagent/releases/latest) y súbalo con **Install from File** (instalar desde archivo) en la página de complementos de AstrBot. Después defina `personagent_url` y `connector_token`. Actualícelo del mismo modo; antes de AstrBot 4.29, desinstale primero la versión anterior y conserve su archivo de configuración.

A continuación, reinicie AstrBot, inicie personagent (`personagent up` o `personagent run`) y escriba el nombre del personaje en un grupo de la lista.

## Ajustes

| Clave | Predeterminado | Significado |
| --- | --- | --- |
| `groups` | `[]` | Grupos que se reenvían. Mientras esté vacío, no se reenvía ninguno |
| `dm_users` | `[]` | Personas cuyos mensajes privados se reenvían. Mientras esté vacío, no se reenvía ninguno |
| `personagent_url` | `http://127.0.0.1:8080` | Dirección de personagent. De bucle local, o HTTPS con un token |
| `connector_token` | `""` | El `CONNECTOR_TOKEN` de personagent |
| `timeout_s` | `420` | Segundos de espera de una respuesta. Manténgalo por encima del triple de `LLM_TIMEOUT_S` de personagent |
| `excluded_platforms` | `["aiocqhttp"]` | Adaptadores que nunca se reenvían. `aiocqhttp` es QQ mediante NapCat |
| `block_default` | `true` | Mantiene en silencio el modelo propio de AstrBot en los chats del personaje |
| `forward_quoted_text` | `true` | Envía el texto y el autor de un mensaje citado |
| `quote_max_chars` | `200` | Longitud máxima del texto citado |
| `max_inline_image_bytes` | `4000000` | Tamaño máximo de una imagen enviada con el mensaje; una mayor se envía como copia reducida |
| `outbox_enabled` | `true` | Entrega los mensajes que el personaje envía por iniciativa propia |
| `outbox_wait_s` | `25` | Segundos que puede esperar una solicitud de esos mensajes, 30 como máximo |
| `connector_id` | `""` | Nombre de este AstrBot. En blanco: se genera una vez y se conserva. Dos AstrBot necesitan dos nombres |

En un chat, `/sid` muestra sus ID. En `groups` y `dm_users`, un ID simple se aplica a todos los adaptadores, `telegram:ID` a un solo adaptador, y `telegram:*` reenvía todos los chats de ese tipo en él. Un único `*` lo reenvía todo; en ese caso deciden `ACCESS_GROUPS` y `ACCESS_DM_USERS` del propio personagent.

### Dónde puede ejecutarse personagent

- **El mismo equipo:** conserve la dirección predeterminada.
- **Otro equipo:** HTTPS y el mismo token en ambos lados. Se rechaza HTTP sin cifrar hacia otro host.
- **AstrBot en Docker:** dentro del contenedor, `127.0.0.1` es el propio contenedor. Asígnele la red del host (`network_mode: host`; en Docker Desktop, versión 4.34 o posterior con la red del host activada) o utilice una dirección HTTPS.

## QQ mediante NapCat

Los bots oficiales de QQ no requieren ni AstrBot ni NapCat. El proyecto NapCat terminó en noviembre de 2026 y ya no se puede descargar. Para una cuenta de QQ que utilice una copia que usted ya tenga:

1. Ejecute `personagent connect astrbot <carpeta de datos de AstrBot> --qq`. El comando quita `aiocqhttp` de `excluded_platforms` y define `CONNECTOR_QQ_PLATFORMS=aiocqhttp` en personagent; mantenga ambos cambios; de lo contrario, no se encontrará la memoria de los chats de QQ.
2. Defina `QQ_BOT_ID` en el `.env` de personagent con el número de la cuenta.
3. Indique los grupos en `groups`. Si `ACCESS_GROUPS` de personagent contiene grupos de QQ, añádalos también allí. Los mensajes privados solo se responden a las cuentas de `ADMIN_IDS` o `ACCESS_DM_USERS`.
4. En grupos con mucha actividad, aumente `platform_settings.rate_limit` en AstrBot o desactívelo: de forma predeterminada retrasa los mensajes a partir de 30 por minuto.

[Despliegue de personagent](https://github.com/wangkant/personagent/blob/main/docs/deploy.es.md#qq-mediante-napcat-onebot) describe los pasos en NapCat y el riesgo para la cuenta.

## Plataformas

El personaje recibe texto, menciones, citas, imágenes, stickers y mensajes de voz en la medida en que la plataforma los entrega, y responde con el formato propio de la plataforma. Límites de las plataformas y de los adaptadores de AstrBot:

| Adaptador | Límites |
| --- | --- |
| `aiocqhttp` | Markdown se muestra tal como se escribe |
| `qq_official`, `qq_official_webhook` | Los grupos solo entregan los mensajes que mencionan al bot. Nombres solo cuando QQ los envía, y sin menciones; respuestas solo en los 60 minutos siguientes, y ningún mensaje por iniciativa propia |
| `telegram` | Con el modo de privacidad de BotFather activado, los grupos solo entregan comandos, menciones y respuestas. Los stickers animados no se pueden ver. Una persona mencionada se reconoce una vez que ha escrito |
| `discord` | Requiere Message Content Intent |
| `slack` | Los mensajes por iniciativa propia van al canal, no a un hilo |
| `kook` | AstrBot 4.25.5 descarta los mensajes que solo contienen una imagen, un archivo, un mensaje de voz o un vídeo; la versión 4.30.5 los transmite |
| `lark` | Sin el permiso para leer todos los mensajes de los grupos, solo llegan los que mencionan al bot. Los nombres, las citas, los mensajes reenviados y las imágenes requieren un permiso cada uno; la página de personagent los enumera |
| `dingtalk` | Los grupos solo entregan los mensajes que mencionan al bot. Sin menciones ni citas en las respuestas |
| `line` | Sin texto citado, y sin menciones en las respuestas. Las imágenes salientes requieren un `callback_api_base` HTTPS público. Los mensajes por iniciativa propia cuentan para la cuota de envíos push |
| `mattermost` | No se reenvían los mensajes de otros bots ni de webhooks |
| `misskey` | Solo chats y salas; las notas públicas no se reenvían. Una cuenta nueva solo recibe mensajes de seguidores mutuos hasta que se cambian sus ajustes de privacidad |
| `satori` | Todos los canales de un servidor comparten una sola conversación |
| `webchat` | Solo chats individuales |
| `wecom` | Solo chats individuales, sin citas. El modo de atención al cliente no permite enviar mensajes por iniciativa propia |
| `wecom_ai_bot` | Los grupos solo entregan los mensajes que mencionan al bot. Sin menciones y sin mensajes por iniciativa propia. Con una conexión persistente, las imágenes requieren un `msg_push_webhook_url`. Defina `wecom_ai_bot_name` en AstrBot |
| `weixin_official_account` | Solo chats individuales. En modo pasivo, una respuesta por mensaje en 5 segundos y sin imágenes. Sin mensajes por iniciativa propia |
| `weixin_oc` | Solo chats individuales |

## Solución de problemas

Las líneas del complemento en el registro de AstrBot empiezan por `personagent:`.

| Mensaje del registro | Qué hacer |
| --- | --- |
| `refusing unsafe personagent_url`, `outbox off` | Utilice una dirección de bucle local, o HTTPS con `connector_token` |
| `agent refused the request (403): invalid request envelope` | Haga que ambos tokens coincidan, ponga en hora ambos relojes y evite que un proxy modifique el cuerpo |
| `agent refused the request (403): stale or invalid sent_at` | El mensaje es más antiguo que `CONNECTOR_MAX_EVENT_AGE_S` de personagent, por lo general tras una interrupción prolongada |
| `agent refused the request (403): authentication required`, `only local requests accepted` | Defina el mismo token en ambos lados |
| `agent at capacity (429)` | Aumente `CONNECTOR_MAX_INFLIGHT` en personagent |
| `agent rejected the body as too large (413)` | Aumente `SERVER_MAX_BODY_BYTES` en personagent |
| `timed out waiting for the agent` | Aumente `timeout_s` o elija un modelo más rápido |
| `agent request failed` | personagent no se está ejecutando o la dirección es incorrecta. Debe ser la dirección base, sin `/v1/events` |
| `outbox: agent has no outbox` | `CONNECTOR_OUTBOX_ENABLED` está desactivado en personagent |
| `outbox: no running platform` | El adaptador se desactivó o cambió de nombre en AstrBot |

Si responde el modelo propio de AstrBot, no se pudo acceder a personagent o el chat no figura en sus listas. Si no responde nadie, el personaje decidió guardar silencio o el chat espera aprobación (`personagent access`). Ejecute `personagent doctor` y consulte después el registro de personagent.

El protocolo se describe en [docs/connectors.es.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.es.md).
