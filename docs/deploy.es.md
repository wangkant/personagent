# Despliegue de personagent

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | Español | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

Esta página explica cómo ejecutar personagent sin ventana: en un servidor, en un NAS o en Docker. También enumera todos los ajustes. La [guía](guide.es.md) trata de la instalación y el uso diario.

## Formas de inicio

| Comando | Qué se ejecuta |
|---|---|
| `personagent` | La página, en la ventana de la aplicación o en un navegador, con el personaje y las plataformas conectadas, hasta que se cierre |
| `personagent start --no-browser` | Lo mismo sin abrir nada; muestra el enlace de la página |
| `personagent up` | El personaje y las plataformas conectadas, sin la página. Con `--page`, o si se ha definido `PAGE_HOST`, `PAGE_PORT` o `PAGE_PASSWORD`, incluye también la página |
| `personagent run` | Solo el personaje. Los [conectores](connectors.es.md) que usted ejecuta funcionan con este comando y con `up` |
| `personagent doctor` | Una comprobación de los ajustes, de la página, del modelo y de los demás servicios |

- **Carpeta de personagent.** Todo se guarda en una sola carpeta, `~/personagent` de forma predeterminada y `/data` en Docker: los ajustes (`.env`), el personaje, `platforms/` (inicios de sesión) y `runtime/` (memoria y registros). Con `--home DIR` o `AGENT_HOME` se elige otra; asigne una propia a cada personaje. La carpeta debe permitir la escritura, y solo un personagent puede utilizarla a la vez.
- **Registros.** `runtime/desktop/`, dentro de esa carpeta, contiene `agent.log`, `direct.log` (plataformas que personagent conecta por sí mismo), `astrbot.log` (las demás) y `service.log`.
- **Ajustes.** La página y los comandos de terminal escriben en `.env`; un cambio hecho a mano se aplica después de reiniciar personagent. El entorno tiene prioridad para los ajustes `PAGE_` y para `personagent run`. Un personaje iniciado desde la página, con `personagent up` o en Docker toma de `.env` todos los ajustes que ese archivo contiene, incluidos los que están en blanco. El resto del contenido se describe en [Archivos de la carpeta de personagent](#archivos-de-la-carpeta-de-personagent).

## En un servidor, un NAS o en Docker

### Un servidor desde cero

1. [Instale personagent](guide.es.md#instalación-y-primer-inicio). Los instaladores de una línea funcionan por SSH. Después abra un terminal nuevo o vuelva a iniciar sesión.
2. Establezca la contraseña de la página. Se escribe dos veces, no se muestra y se guarda como hash:

   ```
   personagent page password
   ```

   `personagent page password --random` genera una y la muestra una sola vez.
3. Permita que otros dispositivos accedan a la página. Añada a `.env`, en la carpeta de personagent:

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Ejecute `personagent up`. Muestra la dirección para otros dispositivos, en el puerto 8090 salvo que se haya definido `PAGE_PORT`.
5. Abra esa dirección en otro dispositivo, inicie sesión, elija un personaje, conecte el modelo y después las plataformas. Los códigos QR aparecen en la página.
6. Deténgalo con Ctrl+C y ejecute `personagent service install`. Se inicia de inmediato y después de cada reinicio del equipo; consulte [Mantenerlo en ejecución](#mantenerlo-en-ejecución).

Una plataforma también se puede conectar en el terminal, por ejemplo con `personagent connect telegram`; en el caso de QQ y WeChat, el código QR se muestra allí. `personagent connect` sin un nombre enumera las plataformas. Si personagent ya está en ejecución, reinícielo después; si es un servicio, con `personagent service restart`. Sin navegador, `personagent init --terminal` pregunta por el modelo y el personaje. Para un script:

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

`personagent init --help` y `personagent connect --help` enumeran los valores.

### La página desde otro dispositivo

| Ajuste | Significado |
|---|---|
| `PAGE_HOST` | Dónde escucha la página. En blanco: solo este equipo. `0.0.0.0` o `::`: todas las redes. Una dirección de este equipo: esa red y este equipo |
| `PAGE_PORT` | En blanco: un puerto libre si es solo para este equipo, 8090 para otros dispositivos |
| `PAGE_PASSWORD` | Al menos 12 caracteres, 5 de ellos distintos. `personagent page password` guarda solo un hash |
| `PAGE_ALLOWED_HOSTS` | Nombres de host a los que responde la página, como `nas.local`, separados por comas. Las direcciones numéricas y el nombre de este equipo funcionan siempre |

- En el propio equipo, **Ajustes > Acceso > Otros dispositivos** hace lo mismo sin el archivo: pide una contraseña, permite de inmediato el acceso desde otros dispositivos, muestra la dirección y enumera los dispositivos con la sesión iniciada.
- Sin una contraseña suficientemente segura, la página no se inicia para otros dispositivos y `personagent doctor` lo indica.
- La sesión dura 7 días, o hasta que se seleccione **Cerrar sesión**, se cambie la contraseña o se reinicie personagent. Tras cinco contraseñas incorrectas en 15 minutos, la dirección desde la que se introdujeron queda bloqueada durante 15 minutos.
- En el propio equipo, el enlace con su token abre la página sin contraseña.
- Las acciones que afectan al equipo en el que se ejecuta personagent, como abrir carpetas, cambiar el icono de escritorio o el inicio con el equipo, salir y actualizar, no están disponibles desde otro dispositivo. Sí se pueden crear y restaurar copias de seguridad y usar **Eliminar todo**; los archivos permanecen en ese equipo. Al restaurar una copia se mantienen el acceso y la contraseña establecidos allí, no los de la copia.

### Acceder a la página de forma segura

La página utiliza HTTP sin cifrar, por lo que en una red que usted no controla otras personas pueden leer la contraseña durante la transmisión. Utilice una de estas opciones:

- **Túnel SSH.** Deje `PAGE_HOST` en blanco, defina `PAGE_PORT=8090` y ejecute `personagent up`. En su propio equipo:

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  Después abra el enlace que mostró `personagent up`; `personagent start --no-browser` lo muestra de nuevo. No se necesita contraseña.
- **Tailscale, ZeroTier u otra VPN.** Defina `PAGE_HOST=0.0.0.0` y la contraseña. Añada el nombre del servidor en esa red a `PAGE_ALLOWED_HOSTS`.
- **Proxy inverso con HTTPS.** Defina `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090` y la contraseña, e incluya el nombre público en `PAGE_ALLOWED_HOSTS`. Caddy:

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx debe transmitir el host y el esquema:

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Con el proxy en el mismo equipo, las contraseñas incorrectas se cuentan por visitante. Con personagent en Docker o el proxy en otro equipo, todos los visitantes cuentan como una sola dirección y quedan bloqueados a la vez.

### Mantenerlo en ejecución

```
personagent service install     # también lo inicia; --dry-run solo muestra los pasos
personagent service status
personagent service restart
personagent service remove
```

En Linux y macOS, el servicio ejecuta `personagent up` para la carpeta de personagent en uso. Complete antes la configuración inicial o establezca la contraseña de la página, y cierre personagent. Para abrir la página mientras se ejecuta el servicio, defina `PAGE_PORT=8090` en `.env`; `personagent` la abre entonces.

| Sistema | Qué se instala |
|---|---|
| Linux | Una unidad de usuario de systemd, `~/.config/systemd/user/personagent.service`. Se reinicia después de un fallo. Para funcionar sin una sesión iniciada necesita «lingering», una opción de systemd; si `install` no tiene permiso para activarla, muestra el comando `sudo` |
| macOS | Un LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. Funciona mientras la sesión está iniciada |
| Windows | personagent se inicia cuando usted inicia sesión. Si está activado **Ejecutar en segundo plano** en **Ajustes > General**, solo aparece su icono en el área de notificación; de lo contrario, se abre la ventana. `restart` no está disponible |

En Linux y macOS, el servicio conserva el `PATH` del terminal en el que se instaló. Una copia iniciada con `uvx` es temporal y no puede ser un servicio.

### Docker

Con [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) del repositorio:

```
docker compose up -d
docker compose logs personagent      # muestra la contraseña generada para la página
```

Sin Compose:

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Abra `http://<servidor>:8090/` e inicie sesión con la contraseña del registro. La imagen está disponible para amd64 y arm64, se ejecuta como el usuario 1000 y guarda la carpeta de personagent en `/data`; si monta una carpeta del equipo, ese usuario debe poder escribir en ella.

- **Contraseña.** El primer inicio genera una y la muestra una sola vez. Para elegir la suya, defina `PAGE_PASSWORD` en el entorno o ejecute `docker compose exec personagent personagent page password`; sin Compose, `docker exec -it personagent personagent page password`.
- **Zona horaria.** Un contenedor funciona en UTC. Establezca la zona horaria del personaje en **Ajustes > Respuestas**; de ella dependen su reloj y sus horas de silencio.
- **Los demás ajustes** están en `/data/.env`. Por ejemplo, `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` cambia uno, y `docker compose restart` lo aplica.
- **Redes.** Con Docker Desktop, la página ve todos los dispositivos con una misma dirección, por lo que las contraseñas incorrectas se cuentan para todos en conjunto. En una red que no sea de confianza, publique el puerto como `127.0.0.1:8090:8090` y utilice un túnel SSH o un proxy en el mismo equipo.
- **Las plataformas mediante AstrBot** también funcionan. AstrBot se descarga en el volumen y ocupa varios cientos de megabytes.
- **Un conector propio** comparte la red del contenedor: `network_mode: "service:personagent"` en Compose, o `--network container:personagent`. Envía a `http://127.0.0.1:8080` con el `CONNECTOR_TOKEN` de `/data/.env`.

## Actualizaciones

personagent consulta en pypi.org, como máximo una vez al día, si hay una versión más reciente; `UPDATE_CHECK_ENABLED=false` desactiva esta consulta. Cuando la hay, la página y el terminal muestran el comando para su instalación:

| Instalado con | Comando |
|---|---|
| El instalador de una línea o `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| Un clon | `git pull` y después `python -m pip install -e .` |
| Docker con Compose | `docker compose pull && docker compose up -d` |
| Docker sin Compose | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent` y después `docker run` como antes; el volumen se conserva |

Guarde antes una copia de seguridad en **Ajustes > Datos**; en Docker, `docker compose cp personagent:/data/backups .` la saca del contenedor. Detenga personagent antes de actualizarlo e inícielo después; si es un servicio en Linux o macOS, ejecute `personagent service restart` después de la actualización.

## Plataformas de chat

La página enumera todas las plataformas en **Apps > Todas las apps**, con los pasos de cada una. personagent conecta por sí mismo QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK y Stoat. Las demás funcionan mediante AstrBot, un programa de terceros que personagent descarga y ejecuta. La mayoría no requiere ni una dirección pública ni otro programa; las excepciones se describen [más abajo](#plataformas-que-requieren-una-dirección-pública-u-otro-software).

### A quién responde

Una plataforma conectada en la página o con `personagent connect` pide aprobación: una persona nueva recibe un código breve; un grupo nuevo, el aviso de que aún no está aprobado, y la solicitud queda a la espera de que usted decida. Resuélvala en la parte superior de **Chats** o en el terminal:

```
personagent access                       # solicitudes pendientes con su código y chats ya resueltos
personagent access approve CODE          # o bien: decline CODE
personagent access admin CODE            # esta es mi cuenta
personagent access undo ID               # anula una aprobación o un rechazo
personagent access policy telegram open  # responde sin aprobación; approve vuelve a pedirla
```

Una solicitud caduca a los 3 días. La **Lista de permitidos**, en **Ajustes > Acceso**, contiene los grupos y las personas que no necesitan aprobación; donde la aprobación está desactivada, solo reciben respuesta los que figuran en ella para esa plataforma. Sus propias cuentas figuran bajo su nombre, en **Contactos**. Para que el personaje deje de responder en un grupo, seleccione **Silenciar este grupo** en el menú **Más opciones** de ese grupo, en **Chats**; para que deje de hacerlo en todas partes, **Pausar** en el menú **Más opciones**, arriba a la derecha.

### Qué cuenta usa el bot

| Conexión | Con qué inicia sesión | Qué tener en cuenta |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat y la mayoría de las plataformas mediante AstrBot | Un bot de la plataforma, a través de la interfaz prevista para bots | Las condiciones para desarrolladores y los límites de la plataforma |
| Matrix, Twitch, IRC | Una cuenta corriente que usted crea para el bot | Las reglas del servidor y del canal. Libera.Chat, por ejemplo, exige el permiso de los operadores de un canal para un bot de IA |
| OneBot v11 (NapCat, LLBot, Lagrange); WhatsApp, Signal y otras mediante puentes mautrix | Una cuenta personal manejada por un cliente no oficial | La plataforma puede restringir o bloquear la cuenta. Utilice una cuenta secundaria, nunca la principal |

Informe a las personas de un chat de que hablan con una IA. La guía describe [qué datos salen del equipo](guide.es.md#privacidad-y-consentimiento).

### Plataformas que requieren una dirección pública u otro software

Las tres primeras reciben los mensajes en un puerto de callback, que se puede cambiar al conectar y debe ser accesible desde internet, normalmente a través de un proxy inverso con HTTPS.

| Plataforma | Qué necesita | Puerto o dirección predeterminados |
|---|---|---|
| Aplicación de WeCom | Corp ID, Secret, token de callback, EncodingAESKey. Solo mensajes privados | 6195 |
| Cuenta oficial de WeChat | AppID, AppSecret, Token, EncodingAESKey. Solo mensajes privados | 6194 |
| QQ (webhook) | AppID, AppSecret. Para la mayoría de los bots conviene el código QR de QQ, que no requiere una dirección pública | 6196 |
| OneBot v11 | Un programa como NapCat con una cuenta de QQ secundaria; consulte [más abajo](#qq-mediante-napcat-onebot) | `ws://127.0.0.1:6199/ws` |
| Satori | Un servidor Satori, como Koishi | `http://localhost:5140/satori/v1` |

En Docker, publique también el puerto de callback, por ejemplo con `-p 6195:6195`.

### Mediante un AstrBot propio

Si ya ejecuta AstrBot, personagent puede responder a través de él. En el mismo equipo:

```
personagent connect astrbot                       # pregunta por la carpeta, los grupos y las personas
personagent connect astrbot <carpeta de datos>    # no pregunta nada
```

El comando instala el complemento y escribe el mismo `CONNECTOR_TOKEN` en ambos lados. Reinicie AstrBot, inicie personagent e indique en `groups` y `dm_users` del complemento los chats que se deben reenviar; mientras ambos estén vacíos, no se reenvía nada. Ejecute de nuevo el comando después de cada actualización de personagent.

Para un AstrBot en otro equipo o en un contenedor, instale en AstrBot `astrbot_plugin_personagent.zip`, de la [última versión](https://github.com/wangkant/personagent/releases/latest). Defina `personagent_url` con una dirección HTTPS de personagent y `connector_token` con el valor de `CONNECTOR_TOKEN`; HTTP sin cifrar solo funciona dentro de un mismo equipo. Consulte [Exponer los endpoints](#exponer-los-endpoints). En un contenedor del mismo equipo también sirve la red del host, como describe el README del complemento.

El [README del complemento](../integrations/astrbot/astrbot_plugin_personagent/README.es.md) enumera todas las opciones. Koishi y otros servidores Satori pueden utilizar también el [conector de Satori](../integrations/satori/README.es.md). Las salas de Matrix cifradas y los puentes mautrix requieren el [conector de Matrix](../integrations/matrix/README.es.md).

### QQ mediante NapCat (OneBot)

El bot oficial de QQ, que se conecta con un código QR, no requiere nada de esta sección. NapCat, en cambio, inicia sesión en una cuenta de QQ personal secundaria; el riesgo se describe [más arriba](#qué-cuenta-usa-el-bot).

El proyecto NapCat terminó en noviembre de 2026 y ya no se puede descargar, de modo que estos pasos son para quien ya tenga una copia. [LLBot](https://luckylillia.com/guide/install_astrbot) y Lagrange utilizan el mismo protocolo, OneBot v11; personagent no se ha probado con ellos.

1. Inicie sesión en NapCat con la cuenta secundaria. Añada usted mismo esa cuenta a los grupos.
2. En **Apps**, conecte **OneBot v11** y mantenga el puerto 6199.
3. En la interfaz web de NapCat, añada un cliente WebSocket con la URL `ws://127.0.0.1:6199/ws` y actívelo.
4. Introduzca el número de la cuenta como `QQ_BOT_ID` en `.env` y reinicie personagent.

Con su propio AstrBot, ejecute `personagent connect astrbot <carpeta de datos> --qq` en lugar del paso 2. Ambas vías definen `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, con lo que los números de QQ se guardan sin prefijo. Mantenga ese ajuste: la memoria se archiva según estos ID, y sin él todos los chats empiezan de cero.

`QQ_ONEBOT_URL`, la dirección del servidor HTTP de NapCat, es opcional. Con ella, personagent responde también a las menciones de la última hora que no recibió mientras estaba sin conexión.

El envío directo de NapCat a `/v1/onebot` está obsoleto y sigue disponible durante las versiones 1.x. Requiere `QQ_BOT_ID` y `QQ_ONEBOT_URL`, y `QQ_ONEBOT_SECRET` cuando NapCat se ejecuta en otro equipo. No lo utilice junto con AstrBot para la misma cuenta, o cada mensaje llegará dos veces.

## Más de una plataforma

Todas las plataformas comparten un único personaje. Cada chat conserva su propia memoria; lo que usted le cuenta en privado se comparte entre las cuentas que figuran como suyas. No conecte el mismo chat por dos vías, o cada mensaje recibirá dos respuestas.

El personaje puede escribir primero en las plataformas que permiten hacerlo a un bot. `PROACTIVE_PLATFORMS=qq_official`, por ejemplo, lo limita al bot oficial de QQ. QQ permite solo unos pocos de estos mensajes, y los usuarios pueden desactivarlos.

## Exponer los endpoints

Con `personagent up`, los endpoints del personaje solo son accesibles desde este equipo. Solo hay que exponerlos para un conector que se ejecute en otro equipo:

1. Compruebe que `CONNECTOR_TOKEN` esté definido en `.env`. La página y `personagent up` crean uno; para `personagent run`, introduzca un valor aleatorio largo.
2. Coloque un proxy inverso con HTTPS en el mismo equipo y redirija a `127.0.0.1:8080`; `personagent up` puede seguir en ejecución. Solo si el proxy está en otro equipo, defina `SERVER_HOST=0.0.0.0` e inicie personagent con `personagent run`, ya que `up` no tiene en cuenta `SERVER_HOST`. Los conectores envían únicamente a su propio equipo, o por HTTPS con el token.
3. Transmita el cuerpo sin modificarlo, porque está firmado, y asegúrese de que los relojes de ambos equipos no difieran en más de cinco minutos.

Defina el token antes de añadir cualquier proxy, aunque todo esté en un solo equipo: un proxy puede hacer que una solicitud del exterior parezca local.

| Endpoint | Función |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | Mensajes entrantes, y mensajes que el personaje envía por iniciativa propia; consulte el [protocolo de conectores](connectors.es.md) |
| `GET /health` | Indica si el servicio está en ejecución; abierto a cualquiera y sin coste |
| `GET /health/details` | Consulta además el modelo y los demás servicios, como máximo una vez por minuto, con unas pocas solicitudes pequeñas. Envíe el token como `X-Personagent-Token`. Responde con el estado 503 cuando el modelo no contesta |

<a id="ajustes-de-afinación"></a>

## Ajustes

Todos los ajustes, con su valor predeterminado. Los nombres terminados en `_S` se expresan en segundos. La configuración inicial rellena lo necesario; el resto puede quedar como está. [`.env.example`](../.env.example) explica con más detalle los más habituales.

| Ajuste | Predeterminado | Significado |
|---|---|---|
| **Modelo** | | |
| `LLM_API_KEY` | | Clave del servicio de modelos |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Dirección de cualquier servicio compatible con OpenAI, también local. La configuración inicial escribe la del servicio que usted elija |
| `LLM_MODEL` | `deepseek-flash` | Nombre del modelo en ese servicio |
| `LLM_DM_MODEL` | `LLM_MODEL` | Otro modelo para los chats privados |
| `LLM_JUDGE_MODEL` | modelo de respaldo; si no lo hay, `LLM_MODEL` | Modelo económico para decisiones rápidas y para ordenar la memoria |
| `LLM_FALLBACK_MODEL` | | Modelo de respaldo para cuando el principal está ocupado o falla |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | los del modelo principal | Servicio y clave del modelo de respaldo |
| `LLM_FALLBACK_THINKING` | `false` | Envía el campo `thinking` de DeepSeek al servicio de respaldo sin comprobarlo antes |
| `LLM_FALLBACK_DURATION_S` | `180` | Cuánto tiempo sustituye el modelo de respaldo al principal y cuánto se omite un modelo que ha fallado |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | Tras este número de solicitudes en este tiempo, las respuestas que nadie ha pedido utilizan el modelo de respaldo |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | Cuánto tiempo se omite un modelo después de un estado 429 |
| `LLM_TIMEOUT_S` | `120` | Límite de tiempo de una solicitud; un turno puede durar 1,5 veces ese tiempo |
| `LLM_MAX_RETRIES` | `2` | Reintentos después de un error temporal |
| **Personaje** | | |
| `PERSONA_NAME` | | El nombre; el personaje responde a él |
| `PERSONA_FILE` | `persona.txt` | El perfil del personaje, en la carpeta de personagent |
| `PERSONA_CARD_FILE` | `persona.card.json` | El estilo de respuesta, en la carpeta de personagent |
| `PERSONA_AVATAR` | | Imagen en la página: la clave de un personaje predefinido, como `deepseek`, u `own` para una imagen propia en la carpeta de personagent (`avatar.png`, `.jpg` o `.webp`) |
| `PERSONA_VERSION` | | Una etiqueta nueva aparta lo aprendido de las correcciones; la etiqueta anterior lo recupera |
| `PERSONA_TZ_OFFSET_HOURS` | la de este equipo; `8` en chino | Horas de adelanto respecto a UTC, de `-12` a `14` |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR` o `ru` |
| **Acceso** | | Los ID se escriben `platform:id`, separados por comas |
| `ADMIN_IDS` | | Sus propias cuentas |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | Cómo le llama el personaje y qué relación tiene usted con él |
| `ACCESS_APPROVAL_PLATFORMS` | | Plataformas en las que los chats nuevos esperan aprobación |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | Grupos y personas a los que responde; en una plataforma con entradas, solo responde a las indicadas |
| `ACCESS_PAUSED_GROUPS` | | Grupos silenciados |
| `AGENT_ENABLED` | `true` | Con `false` no responde a nada |
| **Conversación** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | En los grupos, solo responde cuando se dirigen a él |
| `CHAT_TRIGGER_COUNT` | `30` | Mensajes de un grupo antes de que considere intervenir |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | Cuánto tiempo sigue la conversación después de una respuesta |
| `CHAT_CONTEXT_MESSAGES` | `120` | Mensajes recientes conservados por chat; una respuesta lee 60 como máximo |
| `PROACTIVE_ENABLED` | `false`; `me` en una carpeta nueva | Escribe primero: `false` (nunca), `me` (solo a usted, en privado) o `true` (también en los chats aprobados) |
| `PROACTIVE_PLATFORMS` | todas | Plataformas en las que puede escribir primero |
| `PROACTIVE_INTERVAL_S` | `1500` | Cada cuánto lo considera |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | Silencio previo necesario, en un grupo y en privado |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | Tiempo mínimo entre dos mensajes de este tipo, en un grupo y en privado |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | Probabilidad en cada comprobación, en un grupo y en privado |
| **Memoria** | | |
| `MEMORY_SHARE_ROOMS` | `false` | Utiliza en otros grupos lo que se sabe de una persona en un grupo |
| `MEMORY_CALLS_PER_DAY` | `40` | Solicitudes al modelo por día para ordenar la memoria; `0` lo desactiva |
| `MEMORY_KEEP_RECENT` | `true` | Conserva los mensajes recientes durante 72 horas, aunque personagent se reinicie |
| `MEMORY_LOG_DAYS` | `30` | Días que se conserva el historial de chat; con `0` no se conserva y se elimina el existente |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | Hechos y acontecimientos conservados por chat |
| `MEMORY_PROMPT_CHARS` | `2400` | Caracteres de la memoria que se utilizan en una respuesta |
| `MEMORY_TIDY_EVERY` | `8` | Notas nuevas tras las que se ordena la memoria; `0` desactiva ese proceso |
| `MEMORY_FILE` | `memory.json` | Archivo de los hechos, en `AGENT_RUNTIME_DIR` |
| **Búsqueda e imágenes** | | |
| `TAVILY_API_KEY` | | Busca con Tavily; en blanco se utilizan DuckDuckGo y otros buscadores |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | Modelo que describe las imágenes; en blanco no se leen |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | Tamaño máximo de una imagen |
| `EMBEDDING_MODEL` | | Encuentra recuerdos por su significado además de por sus palabras |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | los del modelo principal | Servicio y clave del modelo de embeddings |
| **Aprendizaje de las correcciones** | | |
| `REACT_LEARN_ENABLED` | `true` | Lee las reacciones a sus respuestas |
| `REACT_LEARN_ADMIN_ONLY` | `false` | Aprende solo de usted |
| `REACT_ELICIT_ENABLED` | `true` | Tras un rechazo que quedó sin respuesta, pregunta una vez qué estaba mal |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | Espera antes de preguntar y entre dos preguntas |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | Cuánto tiempo espera una respuesta a una reacción y cuántas respuestas esperan a la vez |
| `REACT_FIX_WINDOW_S` | `600` | Cuánto tiempo después de una corrección la respuesta siguiente cuenta como la mejorada |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | Modelo que lee las reacciones |
| `PROMOTE_AUTO_ENABLED` | `true` | Con `false` no se aplica nada recién aprendido |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | Reacciones coincidentes necesarias, cuántas de ellas deben ser claras y de cuántas personas distintas. Los valores predeterminados son también los mínimos |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | Suma solo las reacciones de un mismo chat |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | Días hasta que una reacción deja de contar y hasta que se descarta un caso abierto; `0` es nunca |
| `PROMOTE_JUDGE_ENABLED` | `true` | El personaje decide los casos que las reacciones dejan abiertos |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | Modelo para esas decisiones |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | Cada cuánto decide y cuántos casos a la vez |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | Respuestas y correcciones aprendidas en uso; `0` es sin límite |
| **Página y servicio** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | Consulte [La página desde otro dispositivo](#la-página-desde-otro-dispositivo) |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | Dónde escuchan los endpoints del personaje; `SERVER_HOST` solo se aplica a `personagent run` |
| `SERVER_MAX_BODY_BYTES` | `8000000` | Tamaño máximo de una solicitud |
| `SERVER_LOG_FILE` | | Escribe además el registro en este archivo; puede contener conversaciones |
| `UPDATE_CHECK_ENABLED` | `true` | Busca actualizaciones una vez al día |
| `PERSONAGENT_MIRROR` | `auto` | Servidores espejo de China continental para descargar AstrBot: `auto`, `cn` u `off` |
| `AGENT_HOME` | `~/personagent` | La carpeta de personagent; en un clon, el propio clon |
| `AGENT_RUNTIME_DIR` | `runtime` | Carpeta de la memoria y los registros, dentro de la carpeta de personagent |
| `DASHBOARD_ENABLED` | `true` | Con `false`, la página no puede cambiar la memoria mientras se ejecuta el personaje |
| **Conectores** | | |
| `CONNECTOR_TOKEN` | generado | Secreto compartido con los conectores |
| `CONNECTOR_QQ_PLATFORMS` | | Plataformas de conector cuyos ID son números de QQ, como `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | Envía a través del conector lo que el personaje dice por iniciativa propia |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | Los mensajes más antiguos se rechazan |
| `CONNECTOR_MAX_INFLIGHT` | `64` | Mensajes atendidos a la vez |
| **QQ mediante NapCat** | | |
| `QQ_BOT_ID` | | Número de QQ de la cuenta del bot |
| `QQ_ONEBOT_URL` | | Dirección del servidor HTTP de NapCat |
| `QQ_ONEBOT_IMAGE_DIR` | | Carpeta de imágenes de NapCat, cuando transmite rutas de archivo |
| `QQ_ONEBOT_SECRET` | | Secreto del endpoint obsoleto `/v1/onebot` |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | Solicitudes a `/v1/onebot` atendidas a la vez |
| **Mantenimiento** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | Tamaño a partir del cual los registros de aprendizaje muestran un aviso |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | Modelo evaluador para [`tools/behavior_eval.py`](connectors.es.md#scripts-de-tools) |

## Archivos de la carpeta de personagent

| Archivo o carpeta | Contenido | Datos privados |
|---|---|---|
| `.env` | Ajustes y claves en texto sin cifrar | Claves |
| `persona.txt`, `persona.card.json` | El perfil del personaje y el estilo de respuesta | |
| `data/` | Sus propias notas de trasfondo, filtros de palabras y diálogos de ejemplo | |
| `platforms/` | Inicios de sesión de las plataformas y el AstrBot que ejecuta personagent | Inicios de sesión |
| `runtime/` | Memoria, mensajes recientes, lo aprendido de las correcciones y aprobaciones; el historial de chat en `log/` y los registros en `desktop/` | Conversaciones |
| `stickers/` | Imágenes reunidas de los chats | Imágenes |
| `backups/` | Copias de seguridad, sin cifrar | Claves, inicios de sesión y conversaciones |

Estos archivos se pueden escribir a mano y se aplican después de reiniciar personagent:

- **`persona.card.json`** contiene los apodos con los que se puede llamar al personaje y dos reglas para sus respuestas: `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`.
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json` y `data/examples.<lang>.jsonl`** son las notas de trasfondo, los filtros de palabras y los diálogos de ejemplo. `<lang>` es `zh` para el chino y `en` para todos los demás idiomas. De los tres, personagent solo incluye los filtros; un archivo propio los sustituye. El `pattern` de un filtro es una expresión regular de Python; la acción `replace` sustituye la coincidencia y `reject` descarta la respuesta completa. Un ejemplo de cada uno, en este orden:

  ```json
  {"entries": [{"keywords": ["gimnasio", "la cueva"], "content": "El grupo llama la cueva al gimnasio de la calle Quinta.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: la forma más absurda de preparar fideos instantáneos"], "reply": "ver crímenes culinarios a medianoche es una decisión"}
  ```
- **Un bloque `[style]` en `persona.txt`** cambia el comportamiento del personaje en los chats privados:

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  En cada opción, el primer valor es el predeterminado: `length`, la longitud (`short`, `medium`, `long`); `vent`, cuando alguien se desahoga (`hold`, `ask`, `solve`); `recs`, cuando alguien pide una recomendación (`ask_back`, `offer`); `good_news`, ante una buena noticia (`cheer`, `deadpan`); `particles`, las muletillas (`capped`, `free`, `none`); y `fatigue`, cuando se ha cansado (`stock`, `own`).

<a id="costes"></a>

## Costes y copia de seguridad

- **Solicitudes al modelo.** Un mensaje supone normalmente una o dos solicitudes; las decisiones rápidas, el aprendizaje y la memoria también utilizan el modelo. **Uso**, en **Ajustes > Modelo**, y `personagent doctor` muestran las solicitudes de hoy y de los últimos 7 días. La calidad de la conversación depende sobre todo del modelo.
- **Comprobaciones.** `personagent doctor` y `/health/details` envían unas pocas solicitudes pequeñas. Con un modelo gratuito cuentan para el límite diario, que en OpenRouter es de 50.
- **Reducir el gasto.** Defina un `LLM_JUDGE_MODEL` económico, active `CHAT_ONLY_WHEN_CALLED` o reduzca `MEMORY_CALLS_PER_DAY`.
- **Copia de seguridad.** Detenga personagent y copie su carpeta, o guarde una copia de seguridad en **Ajustes > Datos**. La que se crea en la página contiene claves, inicios de sesión y los últimos mensajes de cada chat, pero no el historial de chat completo (`runtime/log/`) ni los registros.

## Si el bot deja de responder

Ejecute primero `personagent doctor`, que indica la mayoría de las causas y su solución. Después compruebe, en este orden:

| Síntoma | Causa y solución |
|---|---|
| No llega ningún mensaje | La plataforma no está conectada: consulte **Apps**, `direct.log` o `astrbot.log`. WeChat nunca entrega mensajes de grupos. Un bot de QQ solo recibe los mensajes de grupo que lo mencionan, salvo que el propietario del grupo los permita todos |
| Un chat nuevo recibe un código o un mensaje de que aún no está aprobado | Espera aprobación, en la parte superior de **Chats** o en `personagent access` |
| `personagent run` o el registro muestra `OFF:` | Falta la clave (`LLM_API_KEY`) o las respuestas están desactivadas (`AGENT_ENABLED`) |
| Ningún chat recibe respuesta y la página muestra **En pausa** | Seleccione **Iniciar** |
| El registro indica que el modelo rechazó la clave o que se agotó el saldo | Corrija la clave o el saldo en el servicio de modelos. `LLM_FALLBACK_MODEL` cubre los fallos breves |
| Responde en privado, pero no en un grupo | La línea que aparece en el grupo, en **Chats**, indica el motivo. Lo habitual es que nadie se dirigiera a él, que el grupo no figure en `ACCESS_GROUPS` o que esté silenciado (`ACCESS_PAUSED_GROUPS`) |
| Rara vez interviene por la noche | De las 02:00 a las 07:00 según su reloj, por lo general solo habla cuando se dirigen a él. Compruebe `PERSONA_TZ_OFFSET_HOURS` |
| Los mensajes enviados durante un reinicio no reciben respuesta | Los mensajes de grupo con más de 10 minutos se leen, pero no se responden |
| Responde el modelo propio de AstrBot | El complemento no pudo conectar con personagent; el registro de AstrBot indica el motivo. `403`: los tokens no coinciden o los relojes difieren en más de cinco minutos. `refusing unsafe personagent_url`: utilice la dirección del mismo equipo o HTTPS. `timed out`: aumente `timeout_s` por encima del triple de `LLM_TIMEOUT_S`, porque un mensaje puede tener que esperar antes al anterior |
| No se detectan las menciones a través de NapCat | `QQ_BOT_ID` falta o es incorrecto |
| Ha desaparecido lo que aprendió | Se eligió otro personaje o cambió `PERSONA_VERSION`, o falta `CONNECTOR_QQ_PLATFORMS` en el caso de NapCat |
| personagent no se inicia | Muestra el motivo: un puerto ocupado, un archivo de memoria dañado y la copia que se debe restaurar, un segundo personagent con la misma carpeta o nombres de ajustes anteriores a la versión 1.0, que `personagent doctor --fix` cambia |

Si nada de esto se aplica, [abra una incidencia](https://github.com/wangkant/personagent/issues/new/choose) con la salida de `personagent doctor`. Elimine antes las claves y los ID de las cuentas.
