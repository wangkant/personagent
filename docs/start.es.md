# Primeros pasos con personagent

[English](start.md) · [简体中文](start.zh-CN.md) · [繁體中文](start.zh-TW.md) · [日本語](start.ja.md) · [한국어](start.ko.md) · Español · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [Guía completa](guide.es.md)

## Abrir personagent

No hace falta instalar nada antes: el instalador trae su propio Python. Pegue una línea en un terminal.

En Windows, pulse la tecla Windows, escriba `PowerShell`, pulse Intro y pegue:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

En macOS, abra Terminal (en Aplicaciones > Utilidades); en Linux, cualquier terminal. Pegue:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

La primera ejecución tarda unos minutos. Instala personagent, lo abre y, en Windows, coloca un icono de personagent en el escritorio y en el menú Inicio; en macOS deja `personagent.command` en el escritorio y, en Linux, una entrada en el menú de aplicaciones. La instalación se hace con [uv](https://docs.astral.sh/uv/); si el equipo no tiene uv 0.8 o posterior, el instalador coloca `uv` en `.local/bin` de su carpeta de usuario. También añade a `PATH` la carpeta que contiene el comando `personagent`. Si PyPI o GitHub responden con lentitud, el instalador usa por sí mismo servidores espejo de China continental. Si no se puede acceder al propio `raw.githubusercontent.com`, los mismos dos archivos están disponibles en `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` y `.../install.sh`. Vuelva a ejecutar la misma línea para actualizar, y `uv tool uninstall personagent` para eliminar el programa; su carpeta de personagent se conserva.

El instalador lee sus ajustes de variables de entorno: `PERSONAGENT_MIRROR` (`cn` usa los servidores espejo desde el principio; `off`, nunca), `PERSONAGENT_VERSION=1.5.0` (instala esa versión en lugar de la más reciente, lo que también sirve para volver a una anterior; personagent se queda entonces en esa versión hasta que vuelva a ejecutar la línea sin la variable), `PERSONAGENT_NO_START=1` (no abre personagent al terminar) y `PERSONAGENT_NO_MODIFY_PATH=1` (deja `PATH` como está). El shell que ejecuta el script tiene que verlas: en Windows, defina antes la variable; en macOS y Linux, póngala delante de `sh`, no delante de `curl`.

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

Si ya tiene instalado Python 3.10 o posterior, puede instalarlo desde PyPI:

```sh
python -m pip install personagent
personagent
```

En macOS y Linux, el comando es `python3`. Si pip responde `externally-managed-environment`, utilice en su lugar la línea del instalador de arriba, `uv tool install personagent` o `pipx install personagent`.

Con [uv](https://docs.astral.sh/uv/), `uvx personagent` lo ejecuta sin un paso de instalación independiente. Esta página escribe los comandos como `personagent ...`. Si no lo ha instalado, anteponga `uvx`.

En Windows, la página se abre en una ventana propia. En macOS y Linux se abre en su navegador, y también en una ventana propia una vez instalado el extra `app`. El comando para ello depende de cómo haya instalado personagent:

- con la línea del instalador o con `uv tool install`: `uv tool install --python 3.12 "personagent[app]"`. La línea del instalador instala personagent sin el extra, así que vuelva a ejecutar este comando después de actualizar con ella.
- con pipx: `pipx inject personagent pywebview`; en Linux, `pipx inject personagent "pywebview[qt]"`.
- con uvx: inícielo cada vez con `uvx --from "personagent[app]" personagent`.
- con pip: `python3 -m pip install "personagent[app]"`.

Un asistente de programación puede realizar la configuración por usted: pídale que lea [setup-for-agents.md](setup-for-agents.md) y configure personagent.

En Windows también puede descargar el archivo ZIP del código fuente (**Source code (zip)** en la [última versión publicada](https://github.com/wangkant/personagent/releases/latest)), descomprimirlo y hacer doble clic en `start.bat`. Este crea su propio entorno de Python en la carpeta, descargando antes Python si el equipo no lo tiene, y abre la misma página. La primera vez, también coloca un icono de personagent en su escritorio y en el menú Inicio. La carpeta descomprimida es además la carpeta de personagent, donde se guardan sus ajustes, el personaje y su memoria, así que descomprímala en un lugar donde pueda quedarse.

Para ejecutarlo desde un clon, asígnele un entorno virtual propio: `python -m venv .venv`, a continuación `.venv/bin/python -m pip install -e .` y `.venv/bin/python -m persona_agent`. En Windows, el intérprete es `.venv\Scripts\python.exe`; también puede hacer doble clic en `start.bat`.

## Iniciar sesión y chatear

La primera vez, la página pide tres cosas, una tras otra: el idioma en que se muestra, el personaje y el modelo. **Todos los ajustes** abre en su lugar los ajustes completos. De forma predeterminada está seleccionado el personaje del oyente cercano y, en el último paso, los modelos gratuitos de OpenRouter. En ese paso, seleccione **Iniciar sesión con OpenRouter**: el navegador abre la página de OpenRouter, donde inicia sesión o crea una cuenta y aprueba el acceso. personagent recibe una clave de OpenRouter, la verifica con una pequeña solicitud, la guarda y abre el chat. La clave se guarda en este equipo. Hasta que la elimine en [openrouter.ai/keys](https://openrouter.ai/keys), puede gastar el saldo de su cuenta de OpenRouter; los modelos gratuitos no necesitan saldo y su límite es de 50 solicitudes al día. Si no aparece ninguna ventana del navegador, la página ofrece un enlace a la página de OpenRouter; **Cancelar** deja de esperar, y un intento que no se aprueba en diez minutos caduca. En un terminal, `personagent init --terminal` ofrece el mismo inicio de sesión: muestra una dirección que puede abrir en cualquier dispositivo y pide el código que muestra la página de OpenRouter.

También puede pegar una clave: elija un servicio de modelos, pegue su clave de API y seleccione **Verificar e iniciar el chat**. **Obtener una clave de API** abre la página de claves del servicio seleccionado. La pequeña solicitud que se envía para verificar una clave solo tiene coste en un servicio de pago. Cuando una clave funciona, el nombre del modelo en **Nombre del modelo y dirección** ofrece los modelos que enumera el servicio, con los modelos gratuitos de OpenRouter marcados; se puede seguir escribiendo cualquier otro nombre. **Nombre del modelo y dirección** contiene el nombre del modelo y la dirección de la API. El nombre, la personalidad y el idioma en que habla el personaje están en el paso **Personaje** y, más adelante, en la sección **Personaje** de **Personaje y ajustes**. El menú de la esquina superior derecha de la página solo cambia el idioma en que se muestra la propia página.

Si Ollama o LM Studio ya se están ejecutando en el equipo con un modelo cargado, o si la clave de un servicio de modelos ya está definida en una variable de entorno (como `DEEPSEEK_API_KEY` u `OPENAI_API_KEY`), la página lo indica encima del servicio de modelos, y un clic en **Usar Ollama** o **Usar esta clave** la verifica e inicia el chat. Un modelo local no necesita clave y nada sale del equipo.

La clave permanece en su equipo; seleccione **Mostrar** para comprobarla. Los mensajes del chat se envían al servicio de modelos que usted elija, con las tarifas habituales de dicho servicio.

El personaje responde en la página, con stickers e imágenes cuando los envía. Los mensajes que envía más tarde, como uno que inicia por su cuenta, aparecen en el chat en pocos segundos. Los ajustes se guardan, por lo que el siguiente inicio abre directamente el chat.

Una vez configurado, la sección **Personaje** de **Personaje y ajustes** contiene un cuadro **Perfil** con el texto en el que se basa el personaje. Modifique quién es y cómo habla, y seleccione **Guardar el perfil**. El cambio se aplica de inmediato y se conserva lo que el personaje ha aprendido. Para partir de una idea, describa el personaje en una frase encima del cuadro y seleccione **Escribir un borrador**. Para incorporar un personaje que alguien haya compartido como tarjeta de personaje de Tavern (PNG, JSON o CHARX), use **Importar una tarjeta de personaje** debajo del cuadro; [la guía](guide.es.md#tarjetas-de-personaje-y-borradores) explica en qué se convierte cada parte.

La sección **Más funciones** activa la búsqueda web, la comprensión de imágenes y el inicio de conversaciones por iniciativa propia. La búsqueda utiliza DuckDuckGo de forma predeterminada; una clave de Tavily la hace más fiable. La sección **Ajustes avanzados** reúne los ajustes que antes solo estaban disponibles en `.env`. Hasta que conecte una plataforma, la vista **Chat** muestra una breve barra de primeros pasos.

Hay otras dos vistas que no requieren conectar ninguna plataforma. **Práctica** reproduce una demostración guionizada y ofrece un chat de grupo de práctica, donde puede ver por qué el personaje responde o guarda silencio. **Aplicación** comprueba todos los servicios de los que depende el personaje, muestra los registros y reúne las actualizaciones, las copias de seguridad y el icono de escritorio.

**Actividad** muestra los chats en los que participa el personaje, lo que ha dicho recientemente, lo que recuerda y lo que ha aprendido. El personaje decide por sí mismo qué aprende y mantiene su memoria actualizada; nada de ello queda pendiente de usted. Aun así, puede deshacer cualquier cosa que haya aprendido, y olvidar o restaurar cualquier cosa que recuerde.

## Llevar el personaje a otras plataformas

1. Seleccione **Conectar plataformas** y elija una plataforma. Una vez conectada, el personaje responde en los grupos y los chats privados de esa plataforma.
   - **Escanear para conectar**: QQ y WeChat personal. Seleccione **Obtener un código QR** y confirme en su teléfono.
     - QQ: escanee con QQ para móvil. QQ crea un bot o le permite elegir uno que ya tenga, y personagent obtiene sus claves. Si creó el bot usted mismo en la [página de bots de QQ](https://q.qq.com/qqbot/openclaw/login.html), seleccione **Pegar los valores en su lugar** e introduzca su AppID y su AppSecret.
     - WeChat: escanee con WeChat. El bot solo admite chats individuales, porque WeChat no transmite los mensajes de grupo a estos bots.
   - **Pegar algunos valores**: Telegram (un token de @BotFather), Discord (un token de bot, con Message Content Intent activado), KOOK, Feishu, DingTalk, Slack, bot de IA de WeCom, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK y Stoat. La página indica qué valores debe copiar de la consola de la plataforma. Todo lo demás utiliza valores predeterminados. Twitch, además, le solicita que apruebe un inicio de sesión mediante un enlace.
   - **Avanzado**: las aplicaciones de WeCom, las cuentas oficiales de WeChat y los webhooks de QQ requieren una dirección pública que reenvíe a su puerto de callback. OneBot v11 (NapCat) y Satori requieren otro software en ejecución en este equipo.
2. personagent conecta por sí mismo QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK y Stoat. Las demás plataformas utilizan AstrBot, un puente de terceros. La primera vez que conecte una de ellas, personagent descargará AstrBot con un entorno de Python 3.12 independiente, por lo que debe mantener la página abierta hasta que finalice. A continuación, AstrBot se ejecuta en segundo plano, sin ningún panel en el que iniciar sesión.
3. personagent comprueba las credenciales con la plataforma antes de guardarlas. Si la plataforma las rechaza, la página se lo indica y no se guarda nada.
4. Las plataformas conectadas aparecen en la parte superior de **Conectar plataformas**, donde puede volver a configurarlas o desconectarlas.
5. Para cualquier otro software que admita una dirección compatible con OpenAI, como Open WebUI, SillyTavern o un script, active **Otro software** en la parte inferior de **Conectar plataformas** y copie la dirección, la clave y el modelo indicados en esa aplicación. La [guía completa](guide.es.md#otro-software) lo describe.
6. Sin la página, por ejemplo en un servidor sin pantalla, `personagent connect <plataforma>` conecta QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK o Stoat desde el terminal, con los mismos pasos y comprobaciones. `personagent connect` por sí solo las enumera. La [guía completa](guide.es.md#conectar-una-plataforma-en-el-terminal) describe el comando.

Para encontrar un bot de QQ, abra QQ para móvil y vaya a Contactos → Bots. Puede chatear con él en privado o añadirlo a un grupo del que sea propietario. Esta vía utiliza la plataforma oficial de bots de QQ, por lo que no necesita una cuenta personal de QQ ni software adicional. QQ determina dónde puede participar el bot. Hasta que el bot esté certificado, solo puede unirse a grupos de los que su administrador sea propietario, y no es necesario configurar ningún entorno de pruebas. En un grupo, solo ve los mensajes que lo mencionan con @, salvo que el propietario del grupo active la recepción de todos los mensajes en el perfil del bot en ese grupo. La [guía de bots de QQ](https://bot.q.qq.com/wiki/bot_new_product-intro/) describe la certificación y el resto de la configuración de la cuenta.

Si un código QR caduca, solicite otro. Si falla una descarga, vuelva a intentarla sin repetir la configuración del modelo. Conectar una plataforma abre al personaje únicamente los grupos y los chats privados de esa plataforma; los demás adaptadores mantienen sus listas de permitidos. LINE no está disponible, porque AstrBot solo recibe las llamadas de LINE a través de su panel, que personagent no ejecuta.

## La próxima vez

Vuelva a abrir personagent. Los ajustes se conservan y las plataformas conectadas se reanudan automáticamente. Si ya está en ejecución, al abrirlo de nuevo se vuelve a mostrar su ventana. Manténgalo abierto mientras lo utilice: los procesos que inició se detienen con él, tanto si selecciona **Salir** como si cierra la ventana, y los procesos que deje un fallo se detienen en el siguiente inicio. En Windows, `personagent shortcut` coloca en su escritorio y en el menú Inicio un icono que lo abre sin terminal. También en Windows, **Ejecución en segundo plano**, en la vista **Aplicación**, permite que personagent siga en ejecución al cerrar la ventana, con un icono en el área de notificación, de modo que el personaje continúa respondiendo.

Sus ajustes (`.env`), el personaje (`persona.txt`), su memoria y los inicios de sesión de las plataformas se guardan en una sola carpeta de personagent. Sea cual sea la forma de instalación (instalador, pip, pipx, uv o uvx), es la carpeta `personagent` de su carpeta de usuario: `~/personagent`, en Windows `C:\Users\<nombre>\personagent`. Una copia que se ejecuta desde el archivo ZIP del código fuente o desde un clon usa en su lugar su propia carpeta, y la imagen de Docker, el volumen `personagent-data`. `--home DIR` o `AGENT_HOME` indican otra carpeta, y si personagent se inicia en una carpeta que ya contiene tanto `.env` como `persona.txt`, usa esa carpeta en lugar de `~/personagent`. **Sus datos**, en la vista **Aplicación**, abre la carpeta. La [guía completa](guide.es.md#instalación-y-carpeta-de-personagent) indica el orden exacto.

Cuando hay una versión más reciente en PyPI, la vista **Chat** muestra un aviso con un enlace a las notas de la versión y el comando de actualización correspondiente a la forma en que se instaló esta copia. Una copia descomprimida del archivo ZIP del código fuente recibe, en su lugar, un enlace para descargar el nuevo código desde la página de versiones. En la mayoría de las instalaciones, **Actualizar y volver a abrir**, en la vista **Aplicación**, instala la actualización. personagent consulta pypi.org como máximo una vez al día, y la solicitud solo incluye su número de versión. Defina `UPDATE_CHECK_ENABLED=false` en `.env` para desactivar la comprobación.

Para actualizar una copia descomprimida del archivo ZIP del código fuente, salga de personagent, copie el contenido de la carpeta que hay dentro del nuevo ZIP sobre la carpeta anterior y vuelva a iniciarlo con `start.bat`. `.env`, `persona.txt`, `runtime/`, `platforms/` y `backups/` no están en el ZIP, por lo que sus ajustes, el personaje, la memoria y los inicios de sesión de las plataformas se conservan. Los archivos que haya modificado en `data/` se sustituyen por los que trae el ZIP, así que cópielos antes en otro lugar.

## En un terminal

Todo lo que hace la página está disponible también en un terminal:

- `personagent init --terminal` hace en el terminal las preguntas de configuración de la página.
- `personagent chat` es un chat de grupo de práctica con el personaje, y `personagent chat --dm`, un chat individual. Lo que aprende ahí se guarda aparte del personaje en uso real.
- `personagent demo` reproduce una demostración guionizada y no requiere clave.
- `personagent doctor` comprueba la configuración y todos los servicios de los que depende. Ejecútelo primero cuando algo no funcione.

`personagent start --terminal` muestra un menú en el terminal en lugar de la página, y `personagent up`, `run` y `connect` sirven para usarlo sin la página, por ejemplo en un servidor. Todos conservan su `.env`, su perfil editado y los recuerdos aprendidos. La [guía completa](guide.es.md#comandos-de-terminal) enumera todos los comandos y describe las demás plataformas.

## Preguntas y problemas

Cuando algo no funcione, abra **Aplicación** en la página y seleccione **Iniciar la comprobación**, o ejecute `personagent doctor` en un terminal. La sección [Solución de problemas](guide.es.md#solución-de-problemas) de la guía recoge las causas habituales. Para preguntar o informar de algo, abra [una nueva incidencia](https://github.com/wangkant/personagent/issues/new/choose) y elija uno de los cuatro formularios: **Question** (pregunta), **Bug report** (algo no funciona), **Persona report** (el personaje dijo algo que no debía) o **Feature request** (propuesta de función).
