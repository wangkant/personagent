# Guia de implantação

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | [日本語](deploy.ja.md) | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | Português (Brasil) | [Русский](deploy.ru.md)

Esta página explica como executar o personagent sem janela: em um servidor, em um NAS ou no Docker. Ela também lista todas as configurações. O [guia do usuário](guide.pt-BR.md) trata da instalação e do uso diário.

## Formas de iniciar

| Comando | O que é executado |
|---|---|
| `personagent` | A página, na janela do programa ou em um navegador, com o personagem e os apps conectados, até ser fechada |
| `personagent start --no-browser` | O mesmo, sem abrir nada; o comando exibe o link da página |
| `personagent up` | O personagem e os apps conectados, sem a página. A página também fica disponível quando `PAGE_HOST`, `PAGE_PORT` ou `PAGE_PASSWORD` está definido ou com a opção `--page` |
| `personagent run` | Somente o personagem. Os [conectores](connectors.pt-BR.md) que você mesmo executa funcionam com este comando e com `up` |
| `personagent doctor` | Uma verificação das configurações, da página, do modelo e dos demais serviços |

- **Pasta do personagent.** Tudo fica em uma única pasta, por padrão `~/personagent` e, no Docker, `/data`: as configurações (`.env`), o personagem, `platforms/` (logins) e `runtime/` (memória e registros). `--home DIR` ou `AGENT_HOME` seleciona outra; use uma pasta para cada personagem. É preciso ter permissão de escrita na pasta, e apenas um personagent pode usá-la por vez.
- **Registros.** `runtime/desktop/`, na pasta do personagent, contém `agent.log`, `direct.log` (os apps que o próprio personagent conecta), `astrbot.log` (os demais) e `service.log`.
- **Configurações.** A página e os comandos de terminal gravam no `.env`; uma alteração feita manualmente só vale depois de reiniciar o personagent. As variáveis de ambiente têm precedência nas configurações `PAGE_` e com `personagent run`. Um personagem iniciado pela página, por `personagent up` ou no Docker usa os valores do `.env` para todas as configurações presentes nesse arquivo, inclusive as que estão em branco. O restante do conteúdo da pasta está descrito em [Arquivos na pasta do personagent](#arquivos-na-pasta-do-personagent).

## Em um servidor, um NAS ou no Docker

### Configurar um servidor do zero

1. [Instale o personagent](guide.pt-BR.md#instalação-e-primeira-execução). Os instaladores de uma linha funcionam por SSH. Depois, abra um novo terminal ou faça login novamente.
2. Defina a senha da página. Ela é digitada duas vezes, não aparece na tela e é salva como hash:

   ```
   personagent page password
   ```

   `personagent page password --random` gera uma senha e a exibe uma única vez.
3. Permita que outros dispositivos acessem a página. Adicione ao `.env`, na pasta do personagent:

   ```
   PAGE_HOST=0.0.0.0
   ```

4. Execute `personagent up`. O comando exibe o endereço para outros dispositivos, na porta 8090, a menos que `PAGE_PORT` esteja definido.
5. Abra esse endereço em outro dispositivo, faça login, escolha um personagem, conecte o modelo e, em seguida, os apps. Os QR codes aparecem na página.
6. Encerre com Ctrl+C e execute `personagent service install`. O serviço é iniciado imediatamente e a cada reinicialização do servidor; consulte [Manter em execução](#manter-em-execução).

Também é possível conectar um app no terminal, por exemplo com `personagent connect telegram`; o QQ e o WeChat exibem ali o QR code. `personagent connect` sem um nome lista os apps. Se o personagent já estiver em execução, reinicie-o depois; no caso de um serviço, com `personagent service restart`. Sem um navegador, `personagent init --terminal` pede o modelo e o personagem. Em um script:

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

`personagent init --help` e `personagent connect --help` listam os valores.

### A página em outro dispositivo

| Configuração | Significado |
|---|---|
| `PAGE_HOST` | Onde a página recebe conexões. Em branco: somente neste computador. `0.0.0.0` ou `::`: em todas as redes. Um endereço deste computador: nessa rede e neste computador |
| `PAGE_PORT` | Em branco: uma porta livre quando a página é só para este computador, 8090 para outros dispositivos |
| `PAGE_PASSWORD` | Pelo menos 12 caracteres, 5 deles diferentes. `personagent page password` salva somente um hash |
| `PAGE_ALLOWED_HOSTS` | Nomes de host aos quais a página responde, como `nas.local`, separados por vírgulas. Endereços numéricos e o nome deste computador sempre funcionam |

- No próprio computador, **Configurações > Acesso > Outros dispositivos** faz o mesmo sem o arquivo: pede uma senha, abre a página para outros dispositivos imediatamente, mostra o endereço e lista os dispositivos com sessão ativa.
- Sem uma senha adequada, a página não é iniciada para outros dispositivos, e `personagent doctor` informa isso.
- Um login vale por 7 dias ou até que você selecione **Encerrar sessão**, altere a senha ou reinicie o personagent. Após cinco senhas erradas em 15 minutos, o endereço de origem fica bloqueado por 15 minutos.
- No próprio computador, o link com o token abre a página sem senha.
- As funções que atuam no computador em que o personagent é executado, como abrir pastas, criar o ícone na área de trabalho, iniciar com o computador, sair e atualizar, não estão disponíveis em outros dispositivos. O backup, a restauração e **Excluir tudo** continuam disponíveis; os arquivos ficam naquele computador. Uma restauração mantém o acesso e a senha definidos ali, não os do backup.

### Acessar a página com segurança

A página usa HTTP simples; em uma rede que você não controla, a senha pode ser interceptada. Use uma destas opções:

- **Túnel SSH.** Deixe `PAGE_HOST` em branco, defina `PAGE_PORT=8090` e execute `personagent up`. No seu próprio computador:

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  Depois, abra o link que `personagent up` exibiu; `personagent start --no-browser` o exibe novamente. Nenhuma senha é necessária.
- **Tailscale, ZeroTier ou outra VPN.** Defina `PAGE_HOST=0.0.0.0` e a senha. Adicione o nome do servidor nessa rede a `PAGE_ALLOWED_HOSTS`.
- **Proxy reverso com HTTPS.** Defina `PAGE_HOST=127.0.0.1`, `PAGE_PORT=8090` e a senha, e inclua o nome público em `PAGE_ALLOWED_HOSTS`. Caddy:

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  O nginx precisa repassar o host e o esquema:

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  Com o proxy no mesmo computador, as senhas erradas são contadas por visitante. Com o personagent no Docker ou o proxy em outro computador, todos os visitantes contam como um único endereço e são bloqueados em conjunto.

### Manter em execução

```
personagent service install     # também o inicia; --dry-run apenas exibe as etapas
personagent service status
personagent service restart
personagent service remove
```

No Linux e no macOS, o serviço executa `personagent up` para a pasta do personagent atual. Antes, conclua a configuração inicial (ou defina a senha da página) e encerre o personagent. Para abrir a página enquanto o serviço está em execução, defina `PAGE_PORT=8090` no `.env`; o comando `personagent` passa a abri-la.

| Sistema | O que é instalado |
|---|---|
| Linux | Uma unidade de usuário do systemd, `~/.config/systemd/user/personagent.service`. Ela reinicia após uma falha. Para funcionar sem uma sessão aberta, é preciso ativar o lingering; quando `install` não tem permissão para isso, exibe o comando `sudo` necessário |
| macOS | Um LaunchAgent, `~/Library/LaunchAgents/com.github.wangkant.personagent.plist`. Ele funciona enquanto a sua sessão está aberta |
| Windows | O personagent é iniciado quando você entra no Windows. Se **Executar em segundo plano** estiver ativado em **Configurações > Geral**, aparece apenas o ícone na área de notificação; caso contrário, a janela é aberta. `restart` não está disponível |

No Linux e no macOS, o serviço mantém o `PATH` do terminal em que foi instalado. Uma cópia iniciada com `uvx` é temporária e não pode ser um serviço.

### Docker

Com o [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) do repositório:

```
docker compose up -d
docker compose logs personagent      # mostra a senha gerada para a página
```

Sem o Compose:

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

Abra `http://<server>:8090/` e faça login com a senha que aparece no registro. A imagem está disponível para amd64 e arm64, é executada como o usuário 1000 e mantém a pasta do personagent em `/data`; em um bind mount, esse usuário precisa ter permissão de escrita.

- **Senha.** A primeira inicialização gera uma senha e a exibe uma única vez. Para escolher a sua, defina `PAGE_PASSWORD` no ambiente ou execute `docker compose exec personagent personagent page password`; sem o Compose, `docker exec -it personagent personagent page password`.
- **Fuso horário.** Um contêiner usa o horário UTC. Defina o fuso horário do personagem em **Configurações > Respostas**; o relógio e os horários de silêncio dele seguem esse fuso.
- **As demais configurações** estão em `/data/.env`. Por exemplo, `docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` altera uma delas, e `docker compose restart` aplica a alteração.
- **Redes.** O Docker Desktop apresenta à página um único endereço para todos os dispositivos, e as senhas erradas contam para todos em conjunto. Em uma rede na qual você não confia, publique a porta como `127.0.0.1:8090:8090` e use um túnel SSH ou um proxy no mesmo computador.
- **Os apps conectados pelo AstrBot** também funcionam. O AstrBot é baixado para o volume e ocupa algumas centenas de megabytes.
- **Um conector próprio** compartilha a rede do contêiner: `network_mode: "service:personagent"` no Compose ou `--network container:personagent`. Ele envia para `http://127.0.0.1:8080` com o `CONNECTOR_TOKEN` que está em `/data/.env`.

## Atualizações

O personagent consulta o pypi.org no máximo uma vez por dia em busca de atualizações; `UPDATE_CHECK_ENABLED=false` desativa a consulta. Quando há uma nova versão, a página e o terminal mostram o comando para a sua instalação:

| Instalado com | Comando |
|---|---|
| O instalador de uma linha ou `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| Um clone | `git pull` e, em seguida, `python -m pip install -e .` |
| Docker com o Compose | `docker compose pull && docker compose up -d` |
| Docker sem o Compose | `docker pull ghcr.io/wangkant/personagent`, `docker stop personagent && docker rm personagent` e, em seguida, `docker run` como antes; o volume é mantido |

Antes, salve um backup em **Configurações > Dados**; no Docker, `docker compose cp personagent:/data/backups .` o copia para fora do contêiner. Encerre o personagent antes da atualização e inicie-o depois; no caso de um serviço no Linux ou no macOS, execute `personagent service restart` após a atualização.

## Apps de mensagens

A página lista todos os apps em **Apps > Todos os apps**, com as etapas de cada um. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK e Stoat são conectados pelo próprio personagent. Os demais passam pelo AstrBot, um programa de terceiros que o personagent baixa e executa. A maioria não precisa de endereço público nem de outro programa; as exceções estão [abaixo](#apps-que-exigem-um-endereço-público-ou-outro-software).

### Quem recebe resposta

Um app conectado na página ou com `personagent connect` pede aprovação: uma pessoa nova recebe um código curto, um grupo novo recebe o aviso de que ainda não foi aprovado, e a solicitação aguarda a sua decisão. Decida no topo de **Conversas** ou no terminal:

```
personagent access                       # solicitações pendentes, com os códigos, e conversas já decididas
personagent access approve CODE          # ou: decline CODE
personagent access admin CODE            # esta é a minha própria conta
personagent access undo ID               # desfaz uma aprovação ou uma recusa
personagent access policy telegram open  # responde sem aprovação; approve volta a pedi-la
```

Uma solicitação expira após 3 dias. A **Lista de permissões**, em **Configurações > Acesso**, contém os grupos e as pessoas que não precisam de aprovação; em um app com a aprovação desativada, somente os que constam nela recebem resposta. As suas próprias contas ficam no seu nome, em **Contatos**. **Silenciar este grupo**, no menu **Mais opções** de um grupo em **Conversas**, interrompe o personagem em um grupo; **Pausar**, no menu **Mais opções** do canto superior direito, o interrompe em todas as conversas.

### Qual conta o bot usa

| Conexão | Conta usada | O que observar |
|---|---|---|
| QQ, WeChat, Telegram, Discord, Zulip, VK, Stoat e a maioria dos apps conectados pelo AstrBot | Um bot do próprio app, pela interface destinada a bots | Os termos para desenvolvedores e os limites do app |
| Matrix, Twitch, IRC | Uma conta comum que você cria para o bot | As regras do servidor e do canal. A Libera.Chat, por exemplo, exige a permissão dos operadores do canal para um bot de IA |
| OneBot v11 (NapCat, LLBot, Lagrange); WhatsApp, Signal e outros por pontes mautrix | Uma conta pessoal operada por um cliente não oficial | O app pode restringir ou banir a conta. Use uma conta secundária, nunca a principal |

Informe às pessoas de uma conversa que elas estão falando com uma IA. O guia do usuário descreve [o que sai do computador](guide.pt-BR.md#privacidade-e-consentimento).

### Apps que exigem um endereço público ou outro software

Os três primeiros recebem mensagens em uma porta de callback, que pode ser alterada ao conectar e precisa ser acessível pela internet, em geral por um proxy reverso com HTTPS.

| App | Do que você precisa | Porta ou endereço padrão |
|---|---|---|
| Aplicativo do WeCom | Corp ID, Secret, token de callback, EncodingAESKey. Somente conversas privadas | 6195 |
| Conta Oficial do WeChat | AppID, AppSecret, Token, EncodingAESKey. Somente conversas privadas | 6194 |
| QQ (webhook) | AppID, AppSecret. Para a maioria dos bots, é preferível escanear o QR code na opção QQ, que não exige endereço público | 6196 |
| OneBot v11 | Um programa como o NapCat, com uma conta secundária do QQ; consulte [abaixo](#qq-pelo-napcat-onebot) | `ws://127.0.0.1:6199/ws` |
| Satori | Um servidor Satori, como o Koishi | `http://localhost:5140/satori/v1` |

No Docker, publique também a porta de callback, por exemplo `-p 6195:6195`.

### Por meio do seu próprio AstrBot

Se você já executa o AstrBot, o personagent pode responder por meio dele. No mesmo computador:

```
personagent connect astrbot                 # pede a pasta, os grupos e as pessoas
personagent connect astrbot <data folder>   # não pede nada
```

O comando instala o plugin e grava o mesmo `CONNECTOR_TOKEN` nos dois lados. Reinicie o AstrBot, inicie o personagent e informe as conversas a encaminhar em `groups` e `dm_users`, na configuração do plugin; enquanto as duas listas estiverem vazias, nada é encaminhado. Execute o comando novamente após cada atualização do personagent.

Para um AstrBot em outro computador ou em um contêiner, instale nele o `astrbot_plugin_personagent.zip` da [versão mais recente](https://github.com/wangkant/personagent/releases/latest). Defina `personagent_url` como um endereço HTTPS do personagent e `connector_token` com o valor de `CONNECTOR_TOKEN`; HTTP simples só funciona dentro de um mesmo computador. Consulte [Expor os endpoints](#expor-os-endpoints). Em um contêiner no mesmo computador, a rede do host também funciona, como descreve o README do plugin.

O [README do plugin](../integrations/astrbot/astrbot_plugin_personagent/README.pt-BR.md) lista todas as opções. O Koishi e outros servidores Satori também podem usar o [conector Satori](../integrations/satori/README.pt-BR.md). Salas criptografadas do Matrix e pontes mautrix precisam do [conector Matrix](../integrations/matrix/README.pt-BR.md).

### QQ pelo NapCat (OneBot)

O bot oficial do QQ, conectado por QR code, não precisa de nada desta seção. Já o NapCat entra em uma conta pessoal secundária do QQ; o risco está descrito [acima](#qual-conta-o-bot-usa).

O NapCat foi encerrado em novembro de 2026 e não pode mais ser baixado; as etapas valem para uma cópia que você já tenha. O [LLBot](https://luckylillia.com/guide/install_astrbot) e o Lagrange usam o mesmo protocolo, o OneBot v11; o personagent não foi testado com eles.

1. Faça login no NapCat com a conta secundária. Adicione você mesmo essa conta aos grupos.
2. Em **Apps**, conecte o **OneBot v11** e mantenha a porta 6199.
3. Na interface web do NapCat, adicione um cliente WebSocket com a URL `ws://127.0.0.1:6199/ws` e ative-o.
4. Informe o número da conta em `QQ_BOT_ID`, no `.env`, e reinicie o personagent.

Com o seu próprio AstrBot, execute `personagent connect astrbot <data folder> --qq` em vez da etapa 2. As duas formas definem `CONNECTOR_QQ_PLATFORMS=aiocqhttp`, que armazena os números do QQ sem prefixo. Mantenha essa configuração: a memória é organizada por esses IDs e, sem ela, todas as conversas recomeçam do zero.

`QQ_ONEBOT_URL`, o endereço do servidor HTTP do NapCat, é opcional. Com ele, o personagent também responde às menções da última hora que perdeu enquanto estava desconectado.

O envio direto do NapCat para `/v1/onebot` está obsoleto e permanece disponível durante a série 1.x. Ele precisa de `QQ_BOT_ID` e `QQ_ONEBOT_URL` e também de `QQ_ONEBOT_SECRET` quando o NapCat está em outro computador. Não o use junto com o AstrBot para a mesma conta; do contrário, cada mensagem chega duas vezes.

<a id="mais-de-uma-plataforma"></a>

## Mais de um app

Todos os apps compartilham um único personagem. Cada conversa mantém a sua própria memória; o que você conta ao personagem em particular é compartilhado entre as contas indicadas como suas. Não conecte a mesma conversa por dois caminhos; do contrário, cada mensagem recebe duas respostas.

O personagem pode iniciar conversas nos apps que permitem isso a um bot. `PROACTIVE_PLATFORMS=qq_official`, por exemplo, limita isso ao bot oficial do QQ. O QQ permite poucas mensagens desse tipo, e os usuários podem desativá-las.

## Expor os endpoints

`personagent up` mantém os endpoints do personagem acessíveis somente neste computador. Só é preciso expô-los para um conector em outro computador:

1. Confirme que `CONNECTOR_TOKEN` está definido no `.env`. A página e `personagent up` criam um; para `personagent run`, informe um valor aleatório longo.
2. Coloque um proxy reverso com HTTPS no mesmo computador e encaminhe para `127.0.0.1:8080`; `personagent up` pode continuar em execução. Somente para um proxy em outro computador, defina `SERVER_HOST=0.0.0.0` e inicie com `personagent run`, porque `up` ignora `SERVER_HOST`. Os conectores enviam apenas para o próprio computador ou para HTTPS com o token.
3. Repasse o corpo sem alterações, porque ele é assinado, e mantenha a diferença entre os dois relógios abaixo de cinco minutos.

Defina o token antes de adicionar qualquer proxy, mesmo em um único computador: um proxy pode fazer uma requisição externa parecer local.

| Endpoint | Finalidade |
|---|---|
| `POST /v1/events`, `POST /v1/outbox` | A entrada das mensagens e a saída das que o personagem envia por conta própria; consulte o [protocolo de conectores](connectors.pt-BR.md) |
| `GET /health` | Indica se o serviço está em execução; aberto a todos e sem custo |
| `GET /health/details` | Também consulta o modelo e os demais serviços, no máximo uma vez por minuto, com algumas solicitações pequenas. Envie o token em `X-Personagent-Token`. Status 503 quando o modelo não responde |

<a id="configurações-de-ajuste-fino"></a>

## Configurações

Todas as configurações, com o valor padrão. As que terminam em `_S` são em segundos. A configuração inicial preenche o necessário; o restante pode ficar como está. O [`.env.example`](../.env.example) explica as mais comuns com mais detalhes.

| Configuração | Padrão | Significado |
|---|---|---|
| **Modelo** | | |
| `LLM_API_KEY` | | Chave do serviço de modelo |
| `LLM_BASE_URL` | `https://api.deepseek.com` | Endereço de qualquer serviço compatível com a OpenAI, inclusive local. A configuração inicial grava o serviço que você escolhe |
| `LLM_MODEL` | `deepseek-flash` | Nome do modelo nesse serviço |
| `LLM_DM_MODEL` | `LLM_MODEL` | Outro modelo para conversas privadas |
| `LLM_JUDGE_MODEL` | o modelo reserva ou, sem ele, `LLM_MODEL` | Modelo de baixo custo para decisões rápidas e para organizar a memória |
| `LLM_FALLBACK_MODEL` | | Modelo reserva para quando o principal está ocupado ou falha |
| `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY` | os do modelo principal | Serviço e chave do modelo reserva |
| `LLM_FALLBACK_THINKING` | `false` | Envia o campo `thinking` do DeepSeek ao serviço reserva sem testar antes |
| `LLM_FALLBACK_DURATION_S` | `180` | Por quanto tempo o modelo reserva assume e um modelo que falhou é ignorado |
| `LLM_RATE_THRESHOLD`, `LLM_RATE_WINDOW_S` | `30`, `120` | Após esse número de solicitações nesse período, as respostas que ninguém pediu usam o modelo reserva |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | Por quanto tempo um modelo é ignorado após o status 429 |
| `LLM_TIMEOUT_S` | `120` | Tempo limite de uma solicitação; um turno pode levar 1,5 vez esse tempo |
| `LLM_MAX_RETRIES` | `2` | Novas tentativas após um erro temporário |
| **Personagem** | | |
| `PERSONA_NAME` | | O nome; o personagem atende por ele |
| `PERSONA_FILE` | `persona.txt` | O texto da persona, na pasta do personagent |
| `PERSONA_CARD_FILE` | `persona.card.json` | O estilo das respostas, na pasta do personagent |
| `PERSONA_AVATAR` | | Imagem na página: a chave de um personagem pronto, como `deepseek`, ou `own` para a sua própria imagem na pasta do personagent (`avatar.png`, `.jpg` ou `.webp`) |
| `PERSONA_VERSION` | | Um rótulo novo deixa de lado o que foi aprendido com as correções; o rótulo antigo o traz de volta |
| `PERSONA_TZ_OFFSET_HOURS` | o deste computador; `8` para chinês | Diferença em horas em relação ao UTC, de `-12` a `14` |
| `AGENT_LANG` | `en` | `en`, `zh`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt-BR` ou `ru` |
| **Acesso** | | Os IDs têm a forma `platform:id` e são separados por vírgulas |
| `ADMIN_IDS` | | As suas próprias contas |
| `ADMIN_NAME`, `ADMIN_RELATIONSHIP` | | Como o personagem chama você e qual é a relação entre vocês |
| `ACCESS_APPROVAL_PLATFORMS` | | Apps em que novas conversas aguardam aprovação |
| `ACCESS_GROUPS`, `ACCESS_DM_USERS` | | Grupos e pessoas a quem ele responde; em um app com entradas aqui, somente elas recebem resposta |
| `ACCESS_PAUSED_GROUPS` | | Grupos silenciados |
| `AGENT_ENABLED` | `true` | Com `false`, nada é respondido |
| **Conversa** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | Em grupos, responde somente quando é chamado |
| `CHAT_TRIGGER_COUNT` | `30` | Mensagens em um grupo antes de ele avaliar se deve participar |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | Por quanto tempo após uma resposta ele acompanha a conversa |
| `CHAT_CONTEXT_MESSAGES` | `120` | Mensagens recentes mantidas por conversa; uma resposta lê no máximo 60 |
| `PROACTIVE_ENABLED` | `false`; `me` em uma pasta nova | Inicia conversas: `false` (nunca), `me` (somente com você, em particular) ou `true` (também em conversas aprovadas) |
| `PROACTIVE_PLATFORMS` | todos | Apps em que ele pode iniciar conversas |
| `PROACTIVE_INTERVAL_S` | `1500` | Com que frequência ele avalia isso |
| `PROACTIVE_MIN_SILENCE_S`, `PROACTIVE_DM_MIN_SILENCE_S` | `2700`, `14400` | Silêncio exigido antes, em um grupo e em particular |
| `PROACTIVE_COOLDOWN_S`, `PROACTIVE_DM_COOLDOWN_S` | `10800`, `86400` | Intervalo mínimo entre duas dessas mensagens, em um grupo e em particular |
| `PROACTIVE_PROB`, `PROACTIVE_DM_PROB` | `0.25`, `0.2` | Probabilidade em cada avaliação, em um grupo e em particular |
| **Memória** | | |
| `MEMORY_SHARE_ROOMS` | `false` | Usa também em outros grupos o que o personagem soube de uma pessoa em um deles |
| `MEMORY_CALLS_PER_DAY` | `40` | Solicitações ao modelo por dia para organizar a memória; `0` desativa a organização |
| `MEMORY_KEEP_RECENT` | `true` | Mantém as mensagens recentes por 72 horas, mesmo após reiniciar |
| `MEMORY_LOG_DAYS` | `30` | Dias em que o histórico das conversas é mantido; `0` não mantém nenhum e exclui o existente |
| `MEMORY_MAX_PER_CONVERSATION`, `MEMORY_EPISODES_MAX` | `50`, `120` | Fatos e eventos mantidos por conversa |
| `MEMORY_PROMPT_CHARS` | `2400` | Caracteres de memória em uma resposta |
| `MEMORY_TIDY_EVERY` | `8` | Número de novas anotações que aciona uma organização da memória; `0` a desativa |
| `MEMORY_FILE` | `memory.json` | Arquivo dos fatos, em `AGENT_RUNTIME_DIR` |
| **Pesquisa e imagens** | | |
| `TAVILY_API_KEY` | | Pesquisa com o Tavily; em branco, usa o DuckDuckGo e outros buscadores |
| `VISION_MODEL`, `VISION_BASE_URL`, `VISION_API_KEY` | | Modelo que descreve imagens; em branco, as imagens não são lidas |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | Tamanho máximo de uma imagem |
| `EMBEDDING_MODEL` | | Encontra memórias pelo significado, além das palavras |
| `EMBEDDING_BASE_URL`, `EMBEDDING_API_KEY` | os do modelo principal | Serviço e chave do modelo de embeddings |
| **Aprender com correções** | | |
| `REACT_LEARN_ENABLED` | `true` | Lê as reações às respostas do personagem |
| `REACT_LEARN_ADMIN_ONLY` | `false` | Aprende somente com você |
| `REACT_ELICIT_ENABLED` | `true` | Após uma rejeição que ficou sem resposta, pergunta uma vez o que estava errado |
| `REACT_ELICIT_DELAY_S`, `REACT_ELICIT_COOLDOWN_S` | `120`, `3600` | Espera antes de perguntar e intervalo entre duas perguntas |
| `REACT_TTL_S`, `REACT_MAX_PENDING` | `900`, `4` | Por quanto tempo uma resposta aguarda uma reação e quantas aguardam ao mesmo tempo |
| `REACT_FIX_WINDOW_S` | `600` | Por quanto tempo após uma correção a próxima resposta conta como a versão melhorada |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | Modelo que lê as reações |
| `PROMOTE_AUTO_ENABLED` | `true` | Com `false`, nada que tenha sido aprendido a partir daí é usado |
| `PROMOTE_MIN_EVENTS`, `PROMOTE_MIN_STRONG`, `PROMOTE_MIN_SPEAKERS` | `2`, `1`, `1` | Reações concordantes necessárias, quantas delas claras e de quantas pessoas diferentes. Os valores padrão são também os mínimos |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | Soma somente as reações da mesma conversa |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`, `PROMOTE_OBSERVE_MAX_DAYS` | `30`, `30` | Dias até uma reação deixar de contar e até um caso em aberto ser descartado; `0` significa nunca |
| `PROMOTE_JUDGE_ENABLED` | `true` | O personagem decide os casos que as reações deixam em aberto |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | Modelo para essas decisões |
| `PROMOTE_JUDGE_INTERVAL_S`, `PROMOTE_JUDGE_BATCH` | `900`, `5` | Com que frequência ele decide e quantos casos por vez |
| `PROMOTE_MAX_EXAMPLES`, `PROMOTE_MAX_FEEDBACK` | `500`, `500` | Respostas e correções aprendidas em uso; `0` significa sem limite |
| **Página e serviço** | | |
| `PAGE_HOST`, `PAGE_PORT`, `PAGE_PASSWORD`, `PAGE_ALLOWED_HOSTS` | | Consulte [A página em outro dispositivo](#a-página-em-outro-dispositivo) |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `8080` | Onde os endpoints do personagem recebem conexões; `SERVER_HOST` vale somente para `personagent run` |
| `SERVER_MAX_BODY_BYTES` | `8000000` | Tamanho máximo de uma requisição |
| `SERVER_LOG_FILE` | | Grava também o registro nesse arquivo; ele pode conter conversas |
| `UPDATE_CHECK_ENABLED` | `true` | Verifica uma vez por dia se há atualizações |
| `PERSONAGENT_MIRROR` | `auto` | Espelhos na China continental para baixar o AstrBot: `auto`, `cn` ou `off` |
| `AGENT_HOME` | `~/personagent` | A pasta do personagent; em um clone, o próprio clone |
| `AGENT_RUNTIME_DIR` | `runtime` | Pasta da memória e dos registros, dentro da pasta do personagent |
| `DASHBOARD_ENABLED` | `true` | Com `false`, a página não pode alterar a memória enquanto o personagem está em execução |
| **Conectores** | | |
| `CONNECTOR_TOKEN` | gerado | Segredo compartilhado com os conectores |
| `CONNECTOR_QQ_PLATFORMS` | | Plataformas de conector cujos IDs são números do QQ, como `aiocqhttp` |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | Envia pelo conector o que o personagem diz por conta própria |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | Mensagens mais antigas são recusadas |
| `CONNECTOR_MAX_INFLIGHT` | `64` | Mensagens processadas ao mesmo tempo |
| **QQ pelo NapCat** | | |
| `QQ_BOT_ID` | | O número do QQ da conta do bot |
| `QQ_ONEBOT_URL` | | Endereço do servidor HTTP do NapCat |
| `QQ_ONEBOT_IMAGE_DIR` | | Pasta de imagens do NapCat, quando ele informa caminhos de arquivos |
| `QQ_ONEBOT_SECRET` | | Segredo do endpoint obsoleto `/v1/onebot` |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | Requisições a `/v1/onebot` processadas ao mesmo tempo |
| **Manutenção** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`, `LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | Tamanho a partir do qual os arquivos de aprendizado geram um aviso |
| `BENCH_JUDGE_MODEL`, `BENCH_JUDGE_BASE_URL`, `BENCH_JUDGE_API_KEY` | | Modelo avaliador para [`tools/behavior_eval.py`](connectors.pt-BR.md#scripts-em-tools) |

## Arquivos na pasta do personagent

| Arquivo ou pasta | Conteúdo | Privado |
|---|---|---|
| `.env` | Configurações e chaves em texto simples | Chaves |
| `persona.txt`, `persona.card.json` | O texto da persona e o estilo das respostas | |
| `data/` | As suas próprias notas de contexto, filtros de palavras e diálogos de exemplo | |
| `platforms/` | Os logins dos apps e o AstrBot que o personagent executa | Logins |
| `runtime/` | A memória, as mensagens recentes, o que foi aprendido com as correções, as aprovações; o histórico das conversas em `log/` e os registros em `desktop/` | Conversas |
| `stickers/` | As imagens guardadas das conversas | Imagens |
| `backups/` | Os backups, sem criptografia | Chaves, logins, conversas |

Estes arquivos podem ser criados e editados manualmente e valem depois de reiniciar o personagent:

- **`persona.card.json`** contém os apelidos pelos quais o personagem atende e duas regras para as respostas: `{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`.
- **`data/lorebook.<lang>.json`, `data/output_filter.<lang>.json` e `data/examples.<lang>.jsonl`** são as notas de contexto, os filtros de palavras e os diálogos de exemplo. `<lang>` é `zh` para chinês e `en` para todos os outros idiomas. Somente os filtros vêm com o programa, e um arquivo seu os substitui. O `pattern` de um filtro é uma expressão regular do Python; a ação `replace` substitui o trecho encontrado, e `reject` descarta a resposta inteira. Um exemplo de cada um, nessa ordem:

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **Um bloco `[style]` no `persona.txt`** altera o comportamento do personagem em conversas privadas:

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  O primeiro valor é o padrão: `length`, o comprimento (`short`, `medium`, `long`), `vent`, para quando alguém desabafa (`hold`, `ask`, `solve`), `recs`, para quando alguém pede uma recomendação (`ask_back`, `offer`), `good_news`, para boas notícias (`cheer`, `deadpan`), `particles`, para palavras de preenchimento (`capped`, `free`, `none`), e `fatigue`, para quando ele já não quer continuar (`stock`, `own`).

<a id="custos"></a>

## Custos e backup

- **Solicitações ao modelo.** Uma mensagem costuma usar uma ou duas solicitações; as decisões rápidas, o aprendizado e a memória também usam o modelo. **Configurações > Modelo** e `personagent doctor` mostram as solicitações de hoje e dos últimos 7 dias. A qualidade da conversa depende principalmente do modelo.
- **Verificações.** `personagent doctor` e `/health/details` enviam algumas solicitações pequenas. Em um modelo gratuito, elas contam para o limite diário, que é de 50 no OpenRouter.
- **Gastar menos.** Defina um `LLM_JUDGE_MODEL` de baixo custo, ative `CHAT_ONLY_WHEN_CALLED` ou reduza `MEMORY_CALLS_PER_DAY`.
- **Backup.** Encerre o personagent e copie a pasta do personagent ou salve um backup em **Configurações > Dados**. Um backup feito na página contém as chaves, os logins e as mensagens mais recentes de cada conversa, mas não o histórico completo (`runtime/log/`) nem os registros.

## Quando o bot fica em silêncio

Execute primeiro `personagent doctor`, que indica a maioria das causas e como resolvê-las. Depois, verifique nesta ordem:

| Sintoma | Causa e solução |
|---|---|
| Nenhuma mensagem chega | O app não está conectado: consulte **Apps**, `direct.log` ou `astrbot.log`. O WeChat nunca entrega mensagens de grupos. Um bot do QQ recebe somente as mensagens de grupo que o mencionam, a menos que o dono do grupo permita todas |
| Uma conversa nova recebe um código ou o aviso de que ainda não foi aprovada | Ela aguarda aprovação, no topo de **Conversas** ou em `personagent access` |
| `personagent run` ou o registro mostra `OFF:` | Falta a chave (`LLM_API_KEY`), ou as respostas estão desativadas (`AGENT_ENABLED`) |
| Nenhuma conversa recebe resposta, e a página mostra **Em pausa** | Selecione **Iniciar** |
| O registro informa que o modelo recusou a chave ou que o saldo acabou | Corrija a chave ou o saldo no serviço de modelo. `LLM_FALLBACK_MODEL` cobre falhas temporárias |
| Ele responde em particular, mas não em um grupo | A linha no grupo, em **Conversas**, indica o motivo. Em geral, ninguém o chamou, o grupo não está em `ACCESS_GROUPS` ou está silenciado (`ACCESS_PAUSED_GROUPS`) |
| Ele quase não participa à noite | Entre 2h e 7h no relógio dele, ele fala quase somente quando é chamado. Verifique `PERSONA_TZ_OFFSET_HOURS` |
| Mensagens enviadas durante uma reinicialização ficam sem resposta | Mensagens de grupo com mais de 10 minutos são lidas, mas não respondidas |
| O modelo do próprio AstrBot responde | O plugin não alcançou o personagent; o registro do AstrBot indica o motivo. `403`: os tokens são diferentes ou os relógios têm mais de cinco minutos de diferença. `refusing unsafe personagent_url`: use o endereço do mesmo computador ou HTTPS. `timed out`: aumente `timeout_s` para mais de três vezes `LLM_TIMEOUT_S`, porque uma mensagem pode ter de aguardar a anterior |
| As menções pelo NapCat não são percebidas | `QQ_BOT_ID` está ausente ou incorreto |
| O que ele aprendeu desapareceu | Outra persona foi escolhida, `PERSONA_VERSION` mudou ou, no caso do NapCat, falta `CONNECTOR_QQ_PLATFORMS` |
| O personagent não inicia | Ele exibe o motivo: uma porta ocupada, um arquivo de memória danificado e a cópia a restaurar, um segundo personagent na mesma pasta ou nomes de configurações anteriores à 1.0, que `personagent doctor --fix` renomeia |

Se nada disso se aplicar, [abra uma issue](https://github.com/wangkant/personagent/issues/new/choose) com a saída de `personagent doctor`. Antes, remova as chaves e os IDs das contas.
