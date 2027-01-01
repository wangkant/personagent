# Guía

[English](guide.md) | [简体中文](guide.zh-CN.md) | [繁體中文](guide.zh-TW.md) | [日本語](guide.ja.md) | [한국어](guide.ko.md) | Español | [Français](guide.fr.md) | [Deutsch](guide.de.md) | [Português (Brasil)](guide.pt-BR.md) | [Русский](guide.ru.md)

- [Instalación y primer inicio](#instalación-y-primer-inicio)
- [El personaje](#el-personaje)
- [Chatear con el personaje](#chatear-con-el-personaje)
- [Memoria](#memoria)
- [Plataformas de chat](#plataformas-de-chat)
- [Cuándo habla](#cuándo-habla)
- [Imágenes, búsqueda y stickers](#imágenes-búsqueda-y-stickers)
- [Costes y modelos](#costes-y-modelos)
- [Privacidad y consentimiento](#privacidad-y-consentimiento)
- [Copia de seguridad y traslado](#copia-de-seguridad-y-traslado)
- [Actualizar y desinstalar](#actualizar-y-desinstalar)
- [Solución de problemas](#solución-de-problemas)
- [Comandos de terminal](#comandos-de-terminal)

Para ejecutar personagent en un servidor, en un NAS o en Docker, consulte también la [guía de despliegue](deploy.es.md).

<a id="instalación-y-carpeta-de-personagent"></a>

## Instalación y primer inicio

No hace falta instalar nada antes. Abra un terminal, pegue una línea y pulse Intro. Para abrir el terminal en Windows, pulse la tecla Windows, escriba `PowerShell` y pulse Intro; en macOS, abra Terminal, en Aplicaciones > Utilidades.

Windows:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS y Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

La instalación tarda unos minutos. Al terminar, se abre personagent. Más adelante puede volver a abrirlo así:

| Sistema | Se abre en | Para volver a abrirlo |
|---|---|---|
| Windows | una ventana propia | el icono del escritorio o del menú Inicio |
| macOS | el navegador | `personagent.command`, en el escritorio |
| Linux | el navegador | personagent, en el menú de aplicaciones |

Si no se puede acceder a `raw.githubusercontent.com`, sustituya `https://raw.githubusercontent.com/wangkant/personagent/main/` por `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`. En China continental, el instalador utiliza servidores espejo automáticamente.

Otras formas de instalación:

| Si dispone de | Comando |
|---|---|
| Python 3.10 o posterior | `python -m pip install personagent` y después `personagent`. En macOS y Linux, el comando es `python3`. |
| pipx | `pipx install personagent` y después `personagent` |
| [uv](https://docs.astral.sh/uv/) | `uvx personagent` lo ejecuta sin instalarlo |
| Windows, sin terminal | Descargue **Source code (zip)** de la [última versión](https://github.com/wangkant/personagent/releases/latest), descomprímalo en una carpeta permanente y haga doble clic en `start.bat` |

Para que se abra en una ventana propia en macOS y Linux, instale el extra `app`, por ejemplo con `uv tool install --python 3.12 "personagent[app]"`.

La primera vez, la página le pide tres cosas:

1. **Idioma.** El idioma de la página y, al principio, también el del personaje.
2. **Personaje.** Elija uno predefinido, describa el suyo en una o dos frases o importe una tarjeta de personaje. Todo se puede cambiar más adelante.
3. **Modelo.** El modelo de lenguaje que escribe las respuestas. Para los modelos gratuitos de OpenRouter, inicie sesión con OpenRouter en el navegador. Para otro servicio, cree una cuenta en él, genere una clave de API (una especie de contraseña para programas) y péguela; **Obtener una clave** abre la página correspondiente. Muchos servicios exigen un pequeño pago por adelantado. Ollama y LM Studio aparecen como opción si se están ejecutando en el equipo.

El personaje se inicia junto con la aplicación y responde en todas las plataformas conectadas mientras esta permanezca abierta.

- En Windows puede seguir en funcionamiento después de cerrar la ventana e iniciarse con el equipo: active **Ejecutar en segundo plano** e **Iniciar con el equipo** en **Ajustes > General**.
- En macOS y Linux se ejecuta en la ventana del terminal, que debe permanecer abierta. La pestaña del navegador se puede cerrar. Para prescindir del terminal, consulte [Mantenerlo en ejecución](deploy.es.md#mantenerlo-en-ejecución).

Para cerrar personagent, seleccione **Salir** en el menú **Más opciones**, arriba a la derecha.

personagent es una sola página, en su propia ventana o en el navegador. Tiene cinco vistas:

| Vista | Para qué sirve |
|---|---|
| **Chats** | Su chat con el personaje y todos los chats de grupo y privados de las plataformas conectadas |
| **Contactos** | Lo que el personaje recuerda de cada persona |
| **Personaje** | Identidad, participación, memoria, notas de trasfondo y tarjetas de personaje |
| **Apps** | Conexión de las plataformas |
| **Ajustes** | Modelo, respuestas, acceso, general y datos |

![La vista Chats: la lista de chats con una solicitud en la parte superior, un grupo abierto con una línea que indica por qué el personaje no respondió y, a la derecha, un resumen y lo que el personaje recuerda del chat](pictures/page-chats.es.webp)

## El personaje

**Personaje > Identidad** reúne lo que define al personaje:

- **Nombre.** Es también el nombre con el que se le llama en un grupo. Al cambiarlo se conserva todo lo que el personaje ha aprendido.
- **Imagen.** Se muestra en la página y en las tarjetas de personaje, no en las plataformas. Puede usar una propia en formato PNG, JPEG o WebP, de hasta 2 MB.
- **Idioma.** Es independiente del idioma de la página. En cada chat, el personaje escribe en el idioma de ese chat.
- **Perfil.** El texto que describe al personaje: quién es, qué le gusta y cómo escribe. Admite hasta 16 000 caracteres. Se envía completo al modelo con cada respuesta, por lo que un perfil breve cuesta menos. Describir hábitos concretos e incluir unas líneas escritas como las escribiría el personaje da mejor resultado que enumerar cualidades.

También se puede obtener un borrador del perfil a partir de una o dos frases, con una sola solicitud al modelo. No cambia nada hasta que usted lo guarde. Los cambios se aplican a partir del mensaje siguiente.

![La identidad de un personaje: nombre, imagen, idioma y perfil](pictures/page-character.es.webp)

Al cambiar de personaje se sustituye el perfil. Se conserva lo que el personaje recuerda de las personas y los chats; lo que ha contado de sí mismo y lo que aprendió de las correcciones queda apartado y se recupera cuando usted vuelve al personaje anterior. Si una actualización mejora un personaje predefinido, la página ofrece la versión nueva; un perfil que usted haya modificado no se altera.

### Notas de trasfondo

Las notas de trasfondo, en **Personaje > Más**, son conocimientos que el personaje solo utiliza cuando el tema aparece en la conversación, por ejemplo sobre lugares, personas o la historia de su mundo. Cada nota consta de palabras clave y un texto. Cuando una palabra clave aparece en los mensajes recientes, el personaje recibe el texto de la nota; como máximo se usan cinco notas a la vez. Una nota marcada como **Siempre activa** se usa en cada respuesta y no necesita palabras clave. Se pueden importar archivos World Info de SillyTavern.

### Tarjetas de personaje

**Personaje > Más** también lee las tarjetas de personaje de SillyTavern y programas similares, en formato PNG, JSON o CHARX. Una vista previa muestra el nombre, el perfil, las notas de trasfondo, los diálogos de ejemplo y la imagen, y usted elige qué partes utilizar. Muchas tarjetas piden narración o acciones entre asteriscos. Elimine esas instrucciones en la vista previa si quiere que el personaje escriba como lo hace una persona en un chat.

Su propio personaje se puede guardar como tarjeta PNG o JSON para compartirlo. La tarjeta no contiene claves, ni recuerdos, ni nombres de las personas con las que habla.

## Chatear con el personaje

Escriba en **Chats**, en el chat que lleva el nombre del personaje, o en cualquier plataforma conectada. Sus respuestas llegan en uno o varios mensajes breves. Si usted envía varios mensajes seguidos, recibe una sola respuesta. Si está activada la opción [**Leer imágenes**](#imágenes-búsqueda-y-stickers), también puede enviar imágenes en la página.

Los chats de las plataformas conectadas se pueden leer en la página durante el tiempo que se conserve el [historial de chat](#qué-se-sabe-en-cada-chat). Para participar en uno, escriba en su plataforma. Cuando el personaje ha guardado silencio, una línea indica el motivo, por ejemplo «Sin respuesta: nadie se dirigió al personaje»; seleccione la línea para ver la explicación completa.

El menú **Más opciones** de un chat abierto contiene:

| Acción | Resultado |
|---|---|
| **Nuevo chat** | Empieza de nuevo su chat con el personaje. La memoria se conserva y el chat anterior permanece más arriba mientras se conserve el historial. |
| **Silenciar este grupo** | El personaje no responde en ese grupo ni recuerda nada de él |
| **Olvidar este chat** | Elimina el historial de ese chat y lo que se recordaba de él; consulte [Hacer que olvide](#hacer-que-olvide) |

Puede contarle cosas al personaje con sus propias palabras. Para asegurarse de que recuerde u olvide algo, utilice los [comandos de memoria](#comandos-de-memoria).

Si alguien le pregunta en serio si es una IA, el personaje responde que sí. Cuando alguien habla de suicidio o de autolesiones, no se lo toma a la ligera e indica dónde encontrar ayuda.

<a id="enseñar-al-personaje"></a>

### Correcciones

Corrija al personaje como corregiría a una persona, citando su mensaje o llamándolo por su nombre:

```text
Alex:  Nova, el despliegue ha vuelto a fallar
Nova:  mira primero los registros y luego vuelve a la versión anterior
Alex:  Nova, solo me estaba desahogando
Nova:  ya. menuda forma de acabar el día
Alex:  jaja pues sí
```

Alex dijo qué estaba mal y aceptó la segunda respuesta; esas son las dos reacciones necesarias. A partir de entonces, el personaje sabe cómo responder a Alex en ese chat. Una corrección surte efecto de este modo:

| Qué ocurrió | Resultado |
|---|---|
| La persona a la que respondía el personaje dijo qué estaba mal o aceptó el segundo intento, y otra reacción del mismo chat coincide | A partir de entonces se aplica en ese chat |
| Las reacciones no coinciden o no son claras | El personaje decide y anota el motivo |
| Solo hubo risas o comentarios de terceros | No se aprende nada nuevo |
| No hay otra reacción en 30 días | Se descarta |

**Personaje > Memoria** enumera lo aprendido. **Dejar de usar** descarta un elemento de forma definitiva. Con **Aprender de las correcciones**, en **Ajustes > Datos > Opciones de memoria**, puede elegir que solo aprenda de usted o desactivar el aprendizaje.

## Memoria

El personaje recuerda más que los últimos mensajes: lo que las personas le han contado y lo que les importa, desde cuándo las conoce y cómo se lleva con ellas, lo que ocurrió en cada chat y lo que ha contado de su propia vida. De vez en cuando ordena sus notas, lo que supone unas pocas solicitudes al modelo cada día.

| Lugar | Qué muestra |
|---|---|
| **Contactos** | Lo que el personaje recuerda de usted y de los demás, y cómo se lleva con cada uno |
| **Chats**, junto a un chat abierto | Un resumen y lo que se recuerda de ese chat |
| **Personaje > Memoria** | Lo que ha contado de sí mismo y lo que aprendió de las [correcciones](#correcciones) |

![La vista Contactos: una persona y lo que el personaje recuerda de ella](pictures/page-people.es.webp)

Para corregir o quitar un elemento, sitúe el puntero sobre él; en una pantalla táctil, abra su menú. Los elementos quitados aparecen en el mismo lugar, en **Quitados recientemente**, donde se pueden restaurar.

### Comandos de memoria

Funcionan en todos los chats, empiezan por el nombre del personaje o por una mención y no consumen solicitudes al modelo:

| Escriba | Resultado |
|---|---|
| `Nova, recuerda que Kay es vegetariana` | Crea una nota |
| `Nova, olvida que Kay es vegetariana` | Elimina todas las notas que corresponden a esas palabras y las líneas del historial de chat en las que se basan. Una nota que diga lo contrario se conserva. Si ninguna corresponde con claridad, el personaje pregunta a cuál se refiere usted. |
| `Nova, ¿qué recuerdas?` | Enumera las notas que usted puede ver |
| `Nova, ¿qué has aprendido?` | Indica qué le han corregido en ese chat y qué ha gustado |

Tres personas pueden leer una nota y hacer que el personaje la olvide: aquella de la que trata, la que la creó y usted, como [administrador](#quién-puede-chatear-con-el-personaje). Las notas que no tratan de nadie en particular las puede leer todo el grupo.

Los comandos funcionan en los diez idiomas; la guía en cada idioma los enumera.

### Qué se sabe en cada chat

| Dónde se dijo | Dónde se sabe |
|---|---|
| En privado | En ese chat privado. Lo que usted dice como administrador se sabe también en sus chats privados de otras plataformas. |
| En un grupo, sobre una persona | En ese grupo y en los chats privados con esa persona |
| En un grupo, sobre el grupo | En ese grupo |

Si activa **Compartir entre grupos**, en **Ajustes > Datos > Opciones de memoria**, lo que se sabe de una persona en un grupo se utiliza también en otros.

Las contraseñas, los códigos de un solo uso, los números de tarjeta bancaria y los números de documentos de identidad y de cuentas que se reconocen como tales no se guardan como notas. Los mensajes en sí, es decir, el historial de chat, se conservan al principio durante 30 días. **Conservar los chats**, en **Ajustes > Datos**, cambia ese plazo; con **No conservar** no se guarda ninguno.

### Hacer que olvide

| Acción | Qué se elimina | Se puede restaurar |
|---|---|---|
| Quitar un elemento en **Contactos**, junto a un chat abierto o en **Personaje > Memoria** | Ese elemento | Durante 24 horas, en **Quitados recientemente**, en el mismo lugar |
| Escribir `Nova, olvida …`; consulte [Comandos de memoria](#comandos-de-memoria) | Las notas que corresponden y las líneas en las que se basan | No |
| **Olvidar este chat**, en el menú **Más opciones** del chat | El historial del chat y todo lo que se recordaba de él. Se mantienen la aprobación y lo aprendido de las correcciones. | No |
| **Olvidar a esta persona**, en **Contactos**; no se ofrece para usted | Todo lo que se recordaba de ella, su chat privado y sus mensajes en grupos. Se mantienen lo que otras personas escribieron sobre ella, lo aprendido de las correcciones y la aprobación para chatear. | No |
| **Borrar la memoria**, en **Ajustes > Datos** | Toda la memoria y todo el historial de chat; consulte [Copia de seguridad y traslado](#copia-de-seguridad-y-traslado) | La memoria, desde la copia de seguridad guardada antes |

Los mensajes de las plataformas no se modifican. Lo que el personaje haya quitado por sí mismo se puede restaurar durante 30 días.

<a id="llevar-el-personaje-a-un-chat"></a><a id="puentes-que-ejecuta-usted"></a>

## Plataformas de chat

Abra **Apps**, elija una plataforma y siga los pasos de la página; **Todas las apps** muestra la lista completa. personagent comprueba con la plataforma los datos introducidos e indica de inmediato si la conexión funciona. Salvo en QQ y WeChat, donde se escanea un código, utilice una cuenta creada para el bot y no la suya.

| Plataforma | Qué necesita | Observaciones |
|---|---|---|
| QQ | La app QQ del teléfono, para escanear el código | Crea un bot oficial, que aparece en la app QQ en 联系人 > 机器人 (contactos, bots). Hasta que QQ lo certifique, solo puede unirse a grupos de los que usted sea propietario o administrador. En un grupo recibe únicamente los mensajes que lo mencionan, hasta que el propietario del grupo lo seleccione en la lista de miembros y le permita recibirlos todos. |
| WeChat | WeChat, para escanear el código | Conecta a su WeChat un bot independiente; sus propios chats no se ven afectados. Solo chats privados. |
| Telegram | Un token de bot de [@BotFather](https://t.me/BotFather) | Para que lea todos los mensajes de los grupos, envíe `/setprivacy` a BotFather, elija **Disable** y vuelva a añadir el bot al grupo |
| Discord | Un token de bot del [Developer Portal](https://discord.com/developers/applications) | Active allí Message Content Intent |
| Slack | Dos tokens | El enlace de la página crea la aplicación con los permisos adecuados |
| KOOK, DingTalk, Feishu / Lark, bot de IA de WeCom, Mattermost, Misskey | Uno o dos valores de la plataforma | Para Lark, el servicio internacional, cambie también la dirección del servidor en la página |
| Matrix | Una cuenta para el bot y su propio ID de Matrix | Solo salas sin cifrado de extremo a extremo. Puede crear una con Element en un equipo (la aplicación de escritorio o app.element.io). |
| Twitch | Una cuenta de Twitch para el personaje y una aplicación de Twitch gratuita | Solo canales, no susurros |
| IRC, Zulip, VK, Stoat | De uno a cuatro valores de la plataforma | |
| Aplicación de WeCom, cuenta oficial de WeChat, QQ (webhook) | Una dirección pública | Consulte la [guía de despliegue](deploy.es.md#plataformas-que-requieren-una-dirección-pública-u-otro-software) |
| OneBot v11, Satori | El otro programa, en ejecución | Consulte la misma sección |

En Twitch e IRC, el personaje solo envía texto. personagent conecta por sí mismo QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK y Stoat. Para las demás descarga [AstrBot](https://github.com/AstrBotDevs/AstrBot) la primera vez y lo ejecuta en segundo plano. Si ya ejecuta AstrBot, puede utilizarlo en su lugar; consulte [Mediante un AstrBot propio](deploy.es.md#mediante-un-astrbot-propio).

Telegram, como ejemplo:

1. En Telegram, abra [@BotFather](https://t.me/BotFather), envíe `/newbot` y elija un nombre y un nombre de usuario. BotFather le envía un token.
2. En **Apps > Telegram**, pegue el token y seleccione **Conectar**.
3. En Telegram, abra el bot nuevo y envíele un mensaje. El bot responde con un código.
4. En la parte superior de **Chats**, seleccione **Esta es mi cuenta** e introduzca el código. El personaje le responderá a partir de su siguiente mensaje.

### Quién puede chatear con el personaje

Al principio, el personaje solo responde en los chats que usted ha aprobado. Quien le escribe en privado recibe un código, y la solicitud aparece en la parte superior de **Chats**. En un grupo, la solicitud se crea cuando alguien se dirige al personaje, que avisa entonces de que el grupo aún no está aprobado; en ese caso no hay código. Los canales que usted introduce para Twitch e IRC se consideran aprobados. Una solicitud caduca a los tres días; el siguiente mensaje crea otra.

| Opción | Resultado |
|---|---|
| **Aprobar** | El personaje responde en ese chat a partir del mensaje siguiente |
| **Rechazar** | No responde, y el chat no puede volver a solicitarlo hasta que usted anule el rechazo en **Ajustes > Acceso** |
| **Esta es mi cuenta** | Para su propia cuenta. Introduzca el código de ese chat y pasará a ser el administrador en esa plataforma: el personaje sabrá que es usted, y usted podrá hacer que olvide cualquier nota. |

Si desactiva **Aprobación de chats nuevos** para una plataforma en **Apps**, el personaje responde a cualquiera que pueda escribir al bot, y cada mensaje puede consumir una solicitud al modelo. La **Lista de permitidos**, en **Ajustes > Acceso**, limita entonces las respuestas a los grupos y las personas que usted indique. En **Contactos**, bajo su nombre, figuran cómo le llama el personaje, qué relación tiene con él y cuáles son sus cuentas.

## Cuándo habla

En un chat privado responde a todos los mensajes. En un grupo responde cuando lo mencionan, lo citan o lo llaman por su nombre; en los demás casos lee la conversación y considera de vez en cuando si interviene. **Personaje > Participación** ofrece dos ajustes:

| Ajuste | Opciones |
|---|---|
| **En grupos** | Con qué frecuencia considera intervenir: **A menudo**, **A veces**, **Rara vez** o **No interviene**, que significa que solo responde cuando se dirigen a él. Al principio está en **A veces**, es decir, cada 30 mensajes aproximadamente. |
| **Escribe primero** | Si inicia una conversación, para preguntar por algo que usted tenía previsto o porque hace tiempo que no hablan: **Nunca**, **Solo a usted** o **A cualquiera**, es decir, en todos los chats aprobados. Al principio está en **Solo a usted**. |

Interviene con mucha menos frecuencia entre las 02:00 y las 07:00. Escribe primero como máximo una vez al día a cada persona y una vez cada tres horas en un grupo, nunca entre las 23:00 y las 08:00, y no vuelve a hacerlo hasta que alguien responde. **Solo a usted** requiere un chat privado en el que usted sea el administrador; también sirve el chat de la página. Estas horas siguen la zona horaria del personaje; si no es la del equipo, establézcala en **Ajustes > Respuestas**.

Para que guarde silencio:

| Dónde | Qué hacer |
|---|---|
| En todas partes | **Pausar**, en el menú **Más opciones**, arriba a la derecha. La pausa se mantiene hasta que seleccione **Iniciar**, aunque entretanto cierre personagent. |
| En un grupo | **Silenciar este grupo**, en el menú **Más opciones** del grupo |
| En los grupos, si nadie se dirige a él | **No interviene**, en **Personaje > Participación** |

## Imágenes, búsqueda y stickers

| Función | Al principio | Dónde se cambia |
|---|---|---|
| Búsqueda web | Activada, mediante DuckDuckGo y otros buscadores, sin clave | **Ajustes > Modelo > Más opciones**. Una clave gratuita de [Tavily](https://tavily.com) la hace más fiable. |
| **Leer imágenes** | Desactivada | En el mismo lugar. Requiere un modelo que admita imágenes. |
| Emojis y longitud de los mensajes | Sin emojis; mensajes con la longitud habitual de un chat | **Ajustes > Respuestas** |
| Stickers | Reúne los stickers que envían las personas, deduce qué expresan y los utiliza cuando vienen al caso | Elimine los que no desee de la carpeta `stickers`, dentro de la carpeta de personagent, que se abre desde **Ajustes > General** |

Mientras la lectura de imágenes está desactivada, el personaje sabe que se ha enviado una imagen y dice que no puede verla. De un mensaje de voz solo sabe que se ha enviado, salvo que la plataforma proporcione el texto.

## Costes y modelos

personagent es gratuito. Si el modelo es de pago, lo cobra directamente el servicio que usted elija.

| Servicio | Coste |
|---|---|
| OpenRouter, modelos gratuitos | Gratuito, con una cuenta. 50 solicitudes al día y 20 por minuto; 1000 al día después de comprar créditos por valor de 10 dólares estadounidenses. Algunas de las empresas que ofrecen estos modelos conservan lo que reciben. |
| Zhipu GLM, `glm-4.7-flash` | Gratuito, con una cuenta |
| Ollama, LM Studio | Gratuito. El modelo se ejecuta en su equipo y ningún dato sale de él. Un modelo pequeño conversa bastante peor. |
| OpenRouter (modelos de pago), DeepSeek, SiliconFlow, Alibaba Qwen, Moonshot Kimi, Volcengine Doubao, OpenAI, Google Gemini | Precios del servicio |
| Cualquier otro servicio compatible con OpenAI | Precios del servicio. Selecciónelo en **Ajustes > Modelo** e introduzca allí su dirección. |

La calidad de la conversación depende del modelo más que de ninguna otra cosa. Si el personaje resulta acartonado u olvida su perfil, pruebe primero con un modelo más grande.

Un mensaje supone normalmente una o dos solicitudes. Además, el personaje hace otras para decidir si interviene, valorar una reacción a su respuesta, buscar algo y mantener ordenada la memoria. **Uso**, en **Ajustes > Modelo**, muestra cuántas son.

Para gastar menos:

- Elija un **Modelo rápido** pequeño y económico en **Ajustes > Modelo > Más opciones**. Las respuestas siguen procediendo del modelo principal.
- Haga que intervenga con menos frecuencia en los grupos.
- Mantenga breve el perfil.
- Limite los grupos en los que responde.

Un **Modelo de respaldo**, que se configura en el mismo lugar, sustituye al principal cuando este no responde.

## Privacidad y consentimiento

personagent no tiene ningún servidor propio. Todo lo que guarda está en una sola carpeta de su equipo, la carpeta de personagent: `personagent`, dentro de su carpeta de usuario, o la carpeta descomprimida si utiliza el ZIP del código fuente. Se abre desde **Ajustes > General**.

| En la carpeta de personagent | Contenido |
|---|---|
| `.env` | Los ajustes, con sus claves |
| `persona.txt`, `data/` | El personaje y sus notas de trasfondo |
| `runtime/` | La memoria, el historial de chat y los registros |
| `platforms/` | Los inicios de sesión de las plataformas conectadas |
| `stickers/`, `backups/` | Los stickers reunidos y las copias de seguridad |

No comparta esta carpeta: contiene claves y conversaciones reales.

Datos que salen de su equipo:

| Destino | Datos |
|---|---|
| Las plataformas de chat | Los mensajes del personaje |
| Su servicio de modelos | Los mensajes del chat, el perfil y las notas necesarias para la respuesta |
| Su modelo de respaldo y su modelo de imágenes, si los ha configurado | Lo mismo, y las imágenes |
| Los buscadores o Tavily | Las palabras que busca, cuando consulta algo |
| Los sitios web enlazados en un mensaje | La solicitud de la página, para leer su título |
| pypi.org | Una vez al día, la consulta sobre si hay una versión nueva. Se desactiva con **Buscar actualizaciones a diario**, en **Ajustes > General**. |

Informe a las personas con las que habla el personaje de que es un bot cuyos mensajes se envían a un servicio de modelos, y pida su consentimiento antes de añadirlo a un grupo. Las reglas de las plataformas y las medidas que pueden tomar contra una cuenta se describen en la [guía de despliegue](deploy.es.md#qué-cuenta-usa-el-bot).

## Copia de seguridad y traslado

**Ajustes > Datos** guarda una copia de seguridad: un solo archivo con los ajustes y las claves, el personaje, su memoria, los últimos mensajes de cada chat, los stickers y los inicios de sesión de las plataformas, pero sin el historial de chat completo ni los registros. Puede guardarla en el escritorio, en la carpeta Documentos o en `backups`, dentro de la carpeta de personagent. Quien tenga el archivo puede utilizar sus cuentas; no lo comparta.

Para pasar a otro equipo:

1. Guarde una copia de seguridad y cierre personagent en el equipo antiguo; un bot no puede estar conectado desde dos lugares a la vez.
2. Copie el archivo, sin cambiarle el nombre, al escritorio o a la carpeta Documentos del equipo nuevo.
3. Instale personagent en ese equipo y seleccione **Restaurar desde una copia de seguridad** en el primer paso de la configuración inicial.

Si en ese equipo ya se ha completado la configuración inicial, restaure la copia en **Ajustes > Datos**; sustituirá lo que haya.

En **Ajustes > Datos** también se pueden eliminar los datos. Hay dos opciones y, en ambas, se guarda antes una copia de seguridad:

| Opción | Elimina | Conserva |
|---|---|---|
| **Borrar la memoria** | Lo que el personaje recuerda y ha aprendido, y todo el historial de chat | Ajustes, personaje, plataformas, aprobaciones y stickers |
| **Eliminar todo** | Todo lo anterior y, además, los ajustes, las claves, el personaje, los inicios de sesión de las plataformas y las aprobaciones | Stickers, notas de trasfondo y copias de seguridad |

<a id="desinstalar-personagent"></a><a id="actualizar-y-desinstalar-según-la-vía-de-instalación"></a>

## Actualizar y desinstalar

Cuando hay una versión nueva, el menú **Más opciones**, arriba a la derecha, lo indica, y **Actualizar**, en **Ajustes > General**, la instala: personagent se cierra durante aproximadamente un minuto y vuelve a abrirse. Este botón no está disponible con uvx, el ZIP del código fuente, Docker ni un servicio. Para actualizar o desinstalar manualmente:

| Instalado con | Actualizar | Desinstalar el programa |
|---|---|---|
| El instalador de una línea | la misma línea otra vez, o `uv tool upgrade personagent` | `uv tool uninstall personagent` |
| pip | `python -m pip install -U personagent` | `python -m pip uninstall personagent` |
| pipx | `pipx upgrade personagent` | `pipx uninstall personagent` |
| uvx | `uvx personagent@latest` | no hay nada instalado |
| El ZIP del código fuente | Descomprima el ZIP nuevo y copie su contenido sobre la carpeta anterior; sus propios archivos se conservan | elimine la carpeta, que es también la carpeta de personagent |
| Docker | `docker compose pull && docker compose up -d` | `docker compose down` |

Cierre personagent antes de actualizarlo. Se conservan los ajustes, el personaje y su memoria.

Para eliminarlo todo:

1. Si se inicia automáticamente, ejecute `personagent service remove`.
2. Quite el icono: en Windows, ejecute `personagent shortcut --remove`; en macOS, elimine `personagent.command` del escritorio; en Linux, elimine `~/.local/share/applications/personagent.desktop`.
3. Cierre personagent y desinstale el programa con el comando de la tabla.
4. Elimine la carpeta de personagent y las copias de seguridad que haya guardado en otros lugares.
5. Elimine la clave en el servicio de modelos y el bot en cada plataforma.

Es posible que el instalador haya añadido `uv` en `~/.local/bin`. Si no lo utiliza para otra cosa, [desinstálelo como indica uv](https://docs.astral.sh/uv/getting-started/installation/#uninstallation).

## Solución de problemas

Empiece por **Comprobar**, en **Ajustes > General**. Indica qué no funciona y, por lo general, qué hacer. En un terminal, `personagent doctor` hace lo mismo.

| Qué ocurre | Qué hacer |
|---|---|
| **Sin respuesta** debajo de su mensaje | A continuación figura el motivo. Clave rechazada: introdúzcala de nuevo en **Ajustes > Modelo**. Sin saldo: recargue la cuenta en el servicio. Límite alcanzado: espere; el límite diario de OpenRouter se restablece a medianoche UTC. |
| El personaje es lento o sus respuestas son extrañas | Pruebe otro modelo |
| Responde en la página, pero no en una plataforma | Compruebe si la plataforma está conectada en **Apps** y si el chat espera aprobación en la parte superior de **Chats** |
| No responde en un grupo | Llámelo por su nombre. La línea que aparece en el grupo, en **Chats**, indica el motivo. En QQ, Telegram y Discord, compruebe el ajuste descrito en la tabla de [Plataformas de chat](#plataformas-de-chat). |
| Una plataforma muestra **Sin conexión, reintentando** | No se puede acceder a la plataforma; personagent sigue intentándolo. En China continental, Telegram y Discord requieren un proxy: configúrelo en el sistema o como `HTTPS_PROXY=http://host:port` en `.env`, y reinicie personagent. |
| Un código QR ha caducado | personagent lo sustituye automáticamente |
| Se equivoca en algo sobre usted | Corríjalo en **Contactos** |
| Dejó de responder al cerrar la ventana | En Windows, active **Ejecutar en segundo plano** en **Ajustes > General**. En macOS y Linux, mantenga abierta la ventana del terminal. |
| No se inicia | En un terminal, `personagent` muestra el motivo. Los registros están en `runtime/desktop`, dentro de la carpeta de personagent. `personagent doctor --fix` cambia el nombre de los ajustes de versiones anteriores a la 1.0. |

Los registros también se encuentran en **Ajustes > General**. En un servidor, continúe en [Si el bot deja de responder](deploy.es.md#si-el-bot-deja-de-responder).

Si nada de esto ayuda, [abra una incidencia](https://github.com/wangkant/personagent/issues/new/choose) con el resultado de la comprobación. Las claves no figuran en él; revíselo antes de pegarlo y no publique conversaciones reales.

## Comandos de terminal

Para el uso diario basta con la página. Los comandos están pensados para terminales y scripts; `personagent <comando> --help` muestra las opciones. Con uvx, escriba `uvx personagent` en lugar de `personagent`. `--home DIR` después de un comando utiliza otra carpeta de personagent, por ejemplo para un segundo personaje.

| Comando | Qué hace |
|---|---|
| `personagent` | Abre la página |
| `personagent init --terminal` | Pregunta por el modelo y el personaje en el terminal |
| `personagent chat` | Chat en el terminal; con `--dm`, en privado; sin esa opción, como un grupo pequeño. Se mantiene separado de sus chats reales. |
| `personagent character import FILE`, `export FILE`, `draft "..."` | Tarjetas de personaje; un perfil a partir de una descripción |
| `personagent connect <plataforma>` | Conecta una plataforma; sin nombre, las enumera |
| `personagent access` | Muestra y resuelve las solicitudes de chats nuevos, y anula una decisión |
| `personagent memory` | Muestra, quita y restaura lo que recuerda el personaje |
| `personagent learned` | Muestra lo que aprendió de las correcciones y permite dejar de usar elementos |
| `personagent doctor` | Comprueba la configuración |
| `personagent shortcut` | Vuelve a añadir el icono (Windows) |
| `personagent up`, `run`, `page password`, `service` | Para servidores; consulte la [guía de despliegue](deploy.es.md) |

<a id="medir-el-rendimiento"></a><a id="otro-software"></a><a id="asistentes-de-programación"></a>

Un clon del repositorio contiene además [scripts](connectors.es.md#scripts-de-tools) para medir el comportamiento del personaje y para importar stickers.

Hasta la versión 1.6, personagent también se podía conectar a asistentes de programación y servir de API a otro software. Ambas funciones se han retirado. La entrada que haya quedado en un asistente se quita con `personagent connect claude-code --remove`, y del mismo modo con `codex` y `dsh`.
