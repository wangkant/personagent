<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent y sus siete personajes, uno al lado del otro" width="100%">
</p>

<h3 align="center">Un agente que se comporta como una persona, en todas las plataformas que usted utiliza.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Licencia: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> | <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> | <strong>Español</strong> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português (Brasil)</a> | <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

personagent lleva un personaje de IA a sus chats: en Telegram, Discord, Slack, WeChat, QQ y muchas otras plataformas, o a solas con usted en su equipo. El personaje escribe mensajes breves, como las personas, recuerda a quienes hablan con él y decide por sí mismo cuándo responder.

personagent es gratuito y se ejecuta en su propio equipo, con el modelo de lenguaje que usted elija; también hay modelos gratuitos. El personaje responde mientras personagent está abierto.

[**Instalación**](#instalación) | [Plataformas](#plataformas) | [Cuánto cuesta](#cuánto-cuesta) | [Guía](https://github.com/wangkant/personagent/blob/main/docs/guide.es.md) | [Novedades](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (en inglés)

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/talk.es.webp" alt="Un chat de grupo sobre los juegos de mesa del viernes. Dani no puede ir y no dice por qué. Nova, el personaje, recuerda que el sábado por la mañana es el cuarto examen de conducir de Dani, le aconseja que mire los espejos y promete guardarle la silla." width="920">
</p>

## Sabe cuándo hablar

En un grupo responde cuando alguien se dirige a él e interviene cuando tiene algo que decir. El resto del tiempo guarda silencio, y personagent le muestra a usted el motivo. Nadie más lo ve.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/quiet.es.webp" alt="Dos momentos de un chat de grupo. Marta pregunta quién tiene la otra llave y Javi contesta; el personaje no dice nada y una línea indica: «Sin respuesta: nada que añadir». Después, el grupo vota si la tortilla va con o sin cebolla; Javi la quiere sin cebolla y el personaje, con cebolla." width="920">
</p>

## Recuerda a las personas

Lo que le han contado, desde cuándo las conoce y lo que tienen previsto. Usted puede leer, corregir y quitar lo que recuerda.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/memory.es.webp" alt="Lo que el personaje recuerda de Elena, cada recuerdo con su fecha; entre ellos, una alergia a las almendras. En el chat, por ese motivo, le desaconseja el pollo en pepitoria." width="920">
</p>

## Siete personajes, o el suyo propio

Elija un personaje predefinido, describa uno en una frase o importe una tarjeta de personaje. Si alguien le pregunta en serio si es una IA, cualquiera de ellos responde que sí.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/cast.es.webp" alt="Los siete personajes predefinidos, cada uno con un breve ejemplo de cómo habla: DeepSeek-chan, Claude-chan, GPT-chan, el oyente cercano, la amante de los libros, el jugador y la amiga de humor seco" width="920">
</p>

## Todo en una sola página

Los chats de todas sus plataformas, los contactos, el personaje y los ajustes están en una sola página en su equipo. El personaje es el mismo en todas las plataformas y solo responde en los chats que usted aprueba.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/pictures/page-chats.es.webp" alt="La página de personagent: a la izquierda, los chats de todas las plataformas; en el centro, un chat de grupo abierto con una línea que indica por qué el personaje no respondió; a la derecha, el personaje" width="920">
</p>

## Instalación

No hace falta instalar nada antes. Una sola línea instala personagent y lo abre; más adelante, la misma línea lo actualiza.

**Windows:** pulse la tecla Windows, escriba `PowerShell` y pulse Intro. Pegue esta línea y pulse Intro:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

**macOS y Linux:** abra un terminal (en macOS, Terminal, en Aplicaciones > Utilidades). Pegue esta línea y pulse Intro:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

A continuación, elija el idioma, el personaje y el modelo, y escriba al personaje. En la guía encontrará [otras formas de instalación](https://github.com/wangkant/personagent/blob/main/docs/guide.es.md#instalación-y-primer-inicio) y, en la guía de despliegue, la instalación en [servidores, NAS y Docker](https://github.com/wangkant/personagent/blob/main/docs/deploy.es.md#en-un-servidor-un-nas-o-en-docker).

## Plataformas

| Forma de conexión | Plataformas |
|---|---|
| Escanear un código QR | QQ, WeChat (chats privados) |
| Crear un bot en la plataforma y pegar de uno a cuatro valores | Telegram, Discord, KOOK, Feishu / Lark, DingTalk, Slack, bot de IA de WeCom, Mattermost, Misskey, Matrix, Twitch, IRC, Zulip, VK, Stoat |
| Disponer de una dirección pública o de otro software | Aplicación de WeCom, cuenta oficial de WeChat, QQ mediante webhook, OneBot v11, Satori |

Los desarrolladores pueden [conectar otras plataformas](https://github.com/wangkant/personagent/blob/main/docs/connectors.es.md).

## Cuánto cuesta

personagent es gratuito. El modelo lo proporciona el servicio que usted elija, a los precios de ese servicio, y de él depende sobre todo la calidad de la conversación. Opciones gratuitas:

- Los modelos gratuitos de OpenRouter: basta con iniciar sesión, sin pagar nada; 50 solicitudes al día, de las que cada mensaje consume una o dos
- `glm-4.7-flash` de Zhipu GLM, con una cuenta
- Ollama o LM Studio en su propio equipo

También funcionan DeepSeek, SiliconFlow, Qwen, Kimi, Doubao, OpenAI, Gemini y cualquier otro servicio compatible con OpenAI. En [Costes y modelos](https://github.com/wangkant/personagent/blob/main/docs/guide.es.md#costes-y-modelos) se explica qué consume solicitudes.

## Privacidad

Los ajustes, la memoria y los inicios de sesión permanecen en una sola carpeta de su equipo; no existe ningún servidor de personagent. El servicio de modelos que elija recibe los mensajes que el personaje lee y responde. Cuando el personaje busca algo, los buscadores reciben los términos de búsqueda; si un mensaje contiene un enlace, se abre la página para leer su título. Una vez al día, personagent consulta en pypi.org si hay una versión nueva; esta consulta se puede desactivar. Informe a las personas con las que habla el personaje de que es un bot y pídales su consentimiento: [Privacidad y consentimiento](https://github.com/wangkant/personagent/blob/main/docs/guide.es.md#privacidad-y-consentimiento).

## Documentación

| Documento | Contenido |
|---|---|
| [Guía](https://github.com/wangkant/personagent/blob/main/docs/guide.es.md) | Instalación, personaje, memoria, plataformas de chat, solución de problemas |
| [Guía de despliegue](https://github.com/wangkant/personagent/blob/main/docs/deploy.es.md) | Servidores, Docker, acceso desde otros dispositivos, todos los ajustes |
| [Protocolo de conectores](https://github.com/wangkant/personagent/blob/main/docs/connectors.es.md) | Conexión de otras plataformas |
| [Registro de cambios](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (en inglés) | Novedades de cada versión |
| [Cómo contribuir](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (en inglés) | Cómo colaborar en el código y en las traducciones |
| [Aviso legal](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.es.md) | Cuentas, privacidad y licencias |

Si algo no funciona o el personaje ha dicho algo que no debía, [abra una incidencia](https://github.com/wangkant/personagent/issues/new/choose) o pregunte en los [debates](https://github.com/wangkant/personagent/discussions). Comunique los problemas de seguridad mediante el [formulario privado](https://github.com/wangkant/personagent/security/advisories/new).

## Licencia

[Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang. Los conectores de `integrations/` se publican con la licencia MIT. Las imágenes de tres personajes se publican con la licencia [CC BY-NC-SA 4.0](https://github.com/wangkant/personagent/blob/main/persona_agent/static/figures/LICENSE.md), que no permite el uso comercial. [NOTICE](https://github.com/wangkant/personagent/blob/main/NOTICE) enumera todas las partes que tienen una licencia propia.

A muchas plataformas se accede a través de [AstrBot](https://github.com/AstrBotDevs/AstrBot); la conexión con WeChat sigue las notas de Tencent sobre el protocolo [openclaw-weixin](https://github.com/Tencent/openclaw-weixin).
