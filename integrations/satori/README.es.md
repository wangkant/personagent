# Conector de Satori

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | Español | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

Este conector une [personagent](https://github.com/wangkant/personagent) con un servidor [Satori](https://satori.chat). Satori es un protocolo de chat multiplataforma. Un servidor como [Koishi](https://koishi.chat) (con su complemento `server-satori`) o LuckyLilliaBot inicia sesión en las plataformas de chat, y un cliente como este recibe todos los mensajes de todas las sesiones a través de un único WebSocket. De este modo, un solo proceso de conector lleva el personaje a todas las plataformas para las que el servidor dispone de un adaptador.

Satori y Koishi son software de terceros. personagent no los necesita para QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK o Stoat, que conecta por sí mismo, ni para las plataformas que su página configura mediante AstrBot. Utilice este conector si ya ejecuta Koishi o si desea utilizar una plataforma a la que solo se llega con Koishi. **Apps > Satori**, en la página, también conecta un servidor de este tipo, pero en ese caso todos los canales de un servidor comparten una sola conversación; este conector los mantiene separados y le permite elegir qué chats se reenvían.

El conector reenvía cada mensaje permitido al `POST /v1/events` de personagent como un evento independiente de la plataforma ([docs/connectors.es.md](../../docs/connectors.es.md)) y devuelve las respuestas a través de Satori. También recoge la bandeja de salida de personagent, de modo que los mensajes que este envía por iniciativa propia, las preguntas de seguimiento y las disculpas llegan al chat.

[satori-python](https://github.com/RF-Tar-Railt/satori-python) se encarga de la parte de Satori: el WebSocket, la lista de sesiones y la API HTTP. Este conector traduce entre Satori y el formato de eventos de personagent, y utiliza [`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py) para la firma y el bucle de la bandeja de salida.

## Configuración con Koishi

1. **Koishi.** Instale Koishi con el lanzador de escritorio o con `npm init koishi@latest`. En su consola, añada y configure un adaptador para su plataforma, como `adapter-telegram` o `adapter-discord`, y compruebe que el bot está en línea. Active los complementos `server` y `server-satori`. Koishi ofrece entonces Satori en `http://127.0.0.1:5140/satori`. Asigne un `token` a `server-satori` si se puede acceder a ese puerto desde otros equipos.

   Koishi sigue ejecutando sus demás complementos. Si alguno de ellos también responde a los mensajes, como un modelo de chat o un complemento de respuestas, responderá además del personaje, y el conector no puede silenciarlo. Desactive ese complemento o exclúyalo de las conversaciones que reenvía.

2. **personagent.** Ejecute personagent con `personagent up`; consulte la [guía de despliegue](../../docs/deploy.es.md). Si el conector y personagent están en hosts distintos, defina `CONNECTOR_TOKEN` en el `.env` de personagent y coloque personagent detrás de HTTPS. Defina el token antes de añadir cualquier proxy o túnel, incluso en un único host.

3. **El conector.** El conector es un script de este repositorio, por lo que requiere una copia del repositorio (un clon o el ZIP de GitHub) y un entorno de Python propio, ya que `satori-python` no es una dependencia de personagent. En un clon que ya tenga el `.venv` de personagent, instálelo en ese entorno:

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Si instaló personagent desde PyPI con pip, o lo ejecuta con uvx, cree un entorno virtual independiente junto a la copia:

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   En Windows, el intérprete es `.venv\Scripts\python.exe` o `connector-venv\Scripts\python.exe`. A continuación, copie el archivo de ajustes:

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   En `integrations/satori/.env`, defina la URL y el token del servidor Satori, la URL base y el `CONNECTOR_TOKEN` de personagent, y las conversaciones que se reenvían (consulte [Listas de permitidos](#listas-de-permitidos)). Después inicie el conector con el mismo intérprete:

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` lee otro archivo de ajustes. Cualquier ajuste se puede indicar también como variable de entorno, que tiene prioridad sobre el archivo.

4. **Comprobación.** Para cada bot del servidor, el registro muestra una línea como `Satori login telegram:7000 is ONLINE`. Mencione al bot en un grupo reenviado. El registro de personagent muestra el turno, y la respuesta aparece en el chat. Si no ocurre nada, defina `SATORI_LOG_LEVEL=DEBUG`.

## Ajustes

| Ajuste | Predeterminado | Significado |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | El servidor Satori. El `/v1` final es opcional. La dirección predeterminada de LuckyLilliaBot es `http://127.0.0.1:5600`. |
| `SATORI_TOKEN` | | El token del servidor (en Koishi, el `token` de `server-satori`). |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | La URL base de personagent. Se añaden `/v1/events` y `/v1/outbox`. |
| `CONNECTOR_TOKEN` | | El `CONNECTOR_TOKEN` de personagent. |
| `SATORI_GROUPS` | | Grupos que se reenvían, indicados por su ID de canal o de servidor (guild), opcionalmente `platform:id`. En blanco no se reenvía ninguno; con `*`, todos. |
| `SATORI_DM_USERS` | | Personas cuyos mensajes privados se reenvían, indicadas por su ID de usuario, opcionalmente `platform:id`. En blanco no se reenvía ninguno; con `*`, todos. |
| `SATORI_PLATFORMS` | todas | Limita el conector a estas plataformas de Satori. |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | Cambia el nombre de las plataformas tal como las ve personagent: `satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | Recoge la bandeja de salida de personagent. |
| `SATORI_CONNECTOR_ID` | a partir de `SATORI_URL` | El ID de este conector en personagent. Manténgalo estable. |
| `SATORI_TIMEOUT_S` | `420` | Duración máxima de un turno. Manténgala por encima de 3 × `LLM_TIMEOUT_S` de personagent. |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | Descarga en el conector las URL de imágenes públicas en lugar de transmitir la URL a personagent. |
| `SATORI_LOG_LEVEL` | `INFO` | |

La URL de personagent debe ser una dirección de bucle local, o HTTPS con `CONNECTOR_TOKEN` definido. En caso contrario, el conector no se inicia. Si `SATORI_TOKEN` se va a enviar por `http` sin cifrar a otro host, el conector registra una advertencia.

## Listas de permitidos

De forma predeterminada, el conector no permite ningún chat: con las listas vacías no reenvía nada.

- Un grupo es un canal de Satori. Se reenvía cuando su ID de canal o su ID de servidor (guild) figura en `SATORI_GROUPS`. Por ello, en Discord o KOOK, un ID de servidor admite todos los canales de ese servidor, y cada canal sigue siendo una conversación independiente.
- Un mensaje privado se reenvía cuando el ID de usuario del remitente figura en `SATORI_DM_USERS`.
- Una entrada puede indicar su plataforma, como `telegram:-1001234` o `discord:4242`, y en ese caso solo coincide en esa plataforma. Una entrada sin plataforma coincide en todas.
- `*` reenvía todos los grupos (o todos los mensajes privados) y marca el evento con `prefiltered: false`. En ese caso deciden `ACCESS_GROUPS` y `ACCESS_DM_USERS` del propio personagent, y se rechaza una plataforma que no tenga entradas en ellos.

El complemento `inspect` de Koishi muestra los ID de plataforma, canal, servidor y usuario de un mensaje.

## Nombres de plataforma y QQ

personagent guarda los ID como `<platform>:<id>`, donde la plataforma es la de la sesión de Satori (`telegram`, `discord`, `onebot`, etc.). La línea de registro del paso 4 la muestra. Hay dos casos especiales:

- **QQ mediante OneBot** (el `adapter-onebot` de Koishi, con NapCat o LuckyLilliaBot detrás) utiliza números de QQ como ID. Para conservar lo que personagent aprendió en un despliegue de QQ existente, añada la plataforma a `CONNECTOR_QQ_PLATFORMS` de personagent (`CONNECTOR_QQ_PLATFORMS=onebot`). Sus ID se guardan entonces sin prefijo, como los números de QQ de NapCat, y se les aplican las entradas de QQ de `ACCESS_GROUPS` y `ACCESS_DM_USERS`. Hágalo solo con una plataforma cuyos ID sean realmente números de QQ. El servidor Satori propio de LuckyLilliaBot llama a la plataforma `ntqq`, y sus ID también son números de QQ.
- **La API oficial de bots de QQ** (el `adapter-qq` de Koishi) llama a su plataforma `qq`, pero sus ID son openids, no números de QQ. El conector cambia el nombre de la plataforma a `qqbot`. `SATORI_PLATFORM_NAMES` tiene prioridad sobre ese cambio. A través de Koishi solo responde en grupos: `server-satori` envía la respuesta de un chat privado al endpoint de los grupos, y QQ la rechaza. personagent también puede conectar bots oficiales de QQ por sí mismo, sin Koishi.

## Funciones compatibles

| Función | Estado |
|---|---|
| Chats de grupo y mensajes privados | Sí. Un mensaje privado es un canal `DIRECT` o un mensaje sin servidor. Un tema de Telegram pertenece a la conversación de su grupo, y las respuestas llegan a él como respuesta al mensaje. |
| Detección de menciones (`addressed`) | Un `<at>` dirigido al bot (por ID, o por el nombre del bot si el servidor no proporciona el ID) y una respuesta a uno de los mensajes del bot. `@all` cuenta como texto, no como mención. |
| Mensajes citados | El texto citado, el remitente y el ID, tomados de un elemento `<quote>` o de `message.quote`. Una cita que solo contiene un ID se consulta en el servidor. |
| Mensajes reenviados | Se marcan como palabras de otra persona, con el nombre que indica el servidor. Si el servidor no ha recuperado un historial de chat reenviado, solo se indica que lo hay. |
| Imágenes recibidas | Las imágenes `data:` e `internal:` y las del servidor Satori se incrustan. Las URL públicas se transmiten para que personagent las descargue. Una imagen de una red privada, o que no se puede descargar, se envía como segmento `media` de tipo `photo`, sin su URL. Como máximo, 4 descargas y 4 MB de imágenes incrustadas por mensaje. |
| Stickers y emojis | Un sticker cuya imagen envía el servidor llega como imagen marcada como sticker. `<emoji>` y el `<face>` de QQ llegan como emojis, y el personaje sabe que no puede verlos. |
| Voz, vídeo y archivos | Se envían como segmentos `media` (`voice`, `video` y `file` con su nombre); personagent decide cómo se le comunica al personaje. |
| Respuestas | Texto, e imágenes como URI `data:`, cada uno enviado como un mensaje independiente con una breve pausa. En los grupos, una mención que solicita personagent se convierte en `<at>`. Un texto de más de 1950 caracteres se divide, porque Discord no admite más de 2000. |
| Plataformas de respuesta pasiva | Las respuestas llevan el `referrer` del evento. El adaptador de Koishi para la API oficial de bots de QQ no lo lee, por lo que, para ese adaptador, el conector indica el mensaje al que responde en un elemento `<passive>`. QQ apenas permite otra cosa. |
| Bandeja de salida | Los mensajes por iniciativa propia, los seguimientos y las disculpas se envían al canal a través de la sesión que recibió la conversación. El conector firma cada `reply_handle` con una clave derivada de `SATORI_TOKEN` y `CONNECTOR_TOKEN`, y solo envía a los que ha firmado. Después de cambiar cualquiera de los dos tokens, se puede llegar de nuevo a una conversación una vez que ha enviado un mensaje. Un personagent con `CONNECTOR_OUTBOX_ENABLED=false` responde 404, y el conector lo reintenta cada 10 minutos. |
| Indicador de escritura | No. Satori no dispone de una API para ello. |
| No se reenvía | Los mensajes de otros bots, las ediciones y eliminaciones, y los mensajes enviados mientras la conexión con el servidor estaba interrumpida, que Koishi no vuelve a enviar. El conector sigue intentando reconectarse. |
| `owned` | Se respeta: el conector no envía nada más. No puede detener otros complementos de Koishi (consulte el paso 1). |

Las reglas de cada plataforma siguen vigentes. La API oficial de bots de QQ, por ejemplo, limita estrictamente los mensajes que un bot puede enviar sin que se le soliciten, por lo que allí las entregas de la bandeja de salida pueden devolver `failed`.

## Pruebas

`tests/test_satori_connector.py` se ejecuta sin satori-python y sin red. Simula los objetos de los elementos, la cuenta y personagent.
