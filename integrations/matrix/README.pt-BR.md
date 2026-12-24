# Conector Matrix

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português (Brasil) | [Русский](README.ru.md)

Este conector leva o [personagent](https://github.com/wangkant/personagent) a salas do Matrix e, por meio das [pontes mautrix](https://docs.mau.fi/bridges/), ao WhatsApp, Signal, Messenger, Instagram, Google Messages e a outras redes. As pontes são softwares de terceiros que você mesmo executa, em um homeserver sob o seu controle. O personagent não precisa delas para as plataformas que conecta pela página local.

O personagent também conecta o Matrix por conta própria, sem este conector: a área **Apps** da página local ou `personagent connect matrix` pede o endereço do homeserver, a senha ou o token de acesso da conta do bot e o seu próprio Matrix ID. Essa conexão integrada lê somente salas sem criptografia de ponta a ponta e entra somente nas salas para as quais você convida o bot a partir desse Matrix ID. Use este conector quando o bot precisar ler salas criptografadas, responder em portais de pontes ou em salas para as quais outras pessoas o convidam, ou seguir listas de permissões de salas e pessoas.

O conector é um pequeno processo independente baseado no [matrix-nio](https://github.com/matrix-nio/matrix-nio), que oferece criptografia de ponta a ponta sem a libolm. Ele faz login em um homeserver como um usuário comum do Matrix, encaminha cada mensagem de uma sala permitida para o `POST /v1/events` do personagent como um evento neutro em relação à plataforma ([docs/connectors.md](../../docs/connectors.pt-BR.md)) e publica as respostas na sala. Ele também consulta a caixa de saída do personagent, de modo que aberturas de conversa programadas, perguntas de acompanhamento e desculpas também chegam ao Matrix.

## O que ele faz

Na entrada, para cada mensagem em uma sala permitida:

- O evento usa a plataforma `matrix` e os IDs do Matrix sem prefixo; o personagent armazena `matrix:@alex:example.org` e `matrix:!room:example.org`.
- Uma sala conta como conversa privada quando está no `m.direct` do bot ou quando tem exatamente um membro além do bot e dos usuários em `MATRIX_IGNORE_USERS`. Uma conversa privada é identificada pela pessoa, e um grupo, pela sala. Uma sala indicada pelo ID em `MATRIX_GROUPS` é sempre um grupo.
- `addressed` é verdadeiro quando a mensagem menciona o bot, responde a uma mensagem dele ou está em um tópico iniciado por uma delas. Uma menção é `m.mentions` ou, em clientes antigos demais para enviar `m.mentions`, uma menção formatada (pill) ou o ID de usuário do bot no texto.
- Uma resposta traz o remetente e o texto da mensagem citada. O conector os obtém de um cache de eventos recentes ou busca o evento original. Ele remove a cópia da mensagem citada que clientes antigos colocam no início das respostas (`> <@alex:example.org> ...`), para que o personagent nunca leia as palavras de outra pessoa como se fossem do remetente.
- Imagens e figurinhas de até 4 MB são baixadas, descriptografadas em salas criptografadas e enviadas ao personagent como bytes. Mensagens de voz, vídeos, arquivos e imagens que ele não consegue baixar são enviados como segmentos `media`; um arquivo mantém o nome. De uma imagem maior em uma sala sem criptografia, é enviada a prévia do homeserver.
- As mensagens de uma sala chegam ao personagent na ordem em que foram enviadas. Uma mensagem enviada depois de uma imagem aguarda até que a imagem seja baixada. O personagent ainda pode processar vários turnos ao mesmo tempo.
- O horário é o `origin_server_ts` do homeserver.
- O conector ignora as mensagens do próprio bot, as mensagens `m.notice` (o tipo que bots enviam), edições, reações, as mensagens de `MATRIX_IGNORE_USERS`, as mensagens acumuladas que a primeira sincronização devolve ao iniciar e tudo o que for mais antigo do que `MATRIX_MAX_EVENT_AGE_S`, como o histórico que uma ponte insere em uma sala nova.

Na saída:

- As respostas de texto são `m.text`. Quando o personagent pede para mencionar alguém em um grupo, a resposta começa com uma menção formatada (pill) e indica essa pessoa em `m.mentions`. Todas as outras respostas levam um `m.mentions` vazio, para que nenhum cliente transforme um nome no texto em uma notificação.
- As imagens das respostas são enviadas ao homeserver, já criptografadas quando a sala é criptografada.
- Um indicador de digitação aparece enquanto o personagent processa uma mensagem privada ou uma mensagem dirigida ao bot.
- Uma mensagem em um tópico é respondida nesse tópico.
- Quando o personagent assume a conversa, o bot marca a mensagem como lida (`MATRIX_READ_RECEIPTS_ENABLED`). Com uma ponte, isso aparece na outra rede como confirmação de leitura.
- As entregas da caixa de saída vão para a sala de onde a conversa veio por último. O `reply_handle` do evento é o ID da sala.

## Instalação

São necessários um personagent em execução e uma conta do Matrix para o bot. Crie uma conta dedicada em vez de compartilhar a de uma pessoa.

O conector é um script deste repositório; ele precisa de uma cópia do repositório (um clone ou o ZIP do GitHub) e de um ambiente Python próprio, porque o `matrix-nio` não é uma das dependências do personagent. Em um clone que já tem o `.venv` do personagent, instale nesse ambiente:

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Se você instalou o personagent do PyPI com o pip ou o executa com o uvx, crie um venv separado ao lado da cópia:

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

No Windows, o interpretador é `.venv\Scripts\python.exe` ou `connector-venv\Scripts\python.exe`. Em seguida, copie o arquivo de configurações:

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

Edite `integrations/matrix/.env`:

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

Depois, inicie o conector ao lado do personagent, com o mesmo interpretador:

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# ou: .venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

Convide o bot para uma sala listada em `MATRIX_GROUPS`, e ele entra. No Element, o ID da sala está nas configurações da sala, em Avançado.

### Login

O login com senha é a forma mais simples de começar. O conector salva a sessão obtida (ID de usuário, ID de dispositivo e token de acesso) em `MATRIX_STORE_DIR/session.json` e a reutiliza na próxima inicialização, de modo que reiniciar não cria um novo dispositivo. Exclua esse arquivo para fazer login novamente.

Para usar um token de acesso existente, defina `MATRIX_ACCESS_TOKEN`. O conector pergunta ao homeserver a qual conta o token pertence. Não use o token de uma sessão que você mesmo usa, porque encerrar essa sessão também desconecta o bot.

Quando o homeserver desconecta o bot (`M_UNKNOWN_TOKEN`), o conector para com um erro que informa isso. Depois de um login com senha, basta iniciá-lo novamente para que ele faça login outra vez. Com `MATRIX_ACCESS_TOKEN`, defina antes um novo token. Qualquer outra falha de sincronização leva a uma nova tentativa, após uma espera que dobra até um minuto.

### Onde o personagent pode ser executado

O protocolo define a regra. `PERSONAGENT_URL` precisa ser um endereço de loopback ou HTTPS com `CONNECTOR_TOKEN` igual ao `CONNECTOR_TOKEN` do personagent. Caso contrário, o conector se recusa a iniciar. Defina o token nos dois lados antes de colocar qualquer proxy ou túnel na frente do personagent, mesmo em um único computador.

## Configurações

O [.env.example](.env.example) lista todas as configurações. As listas são separadas por vírgulas e aceitam padrões glob; `@*:example.org`, por exemplo, corresponde a um servidor inteiro. Com uma lista vazia, ninguém recebe resposta. Um `*` sozinho corresponde a todos e marca o evento com `prefiltered: false`. Nesse caso, somente `ACCESS_GROUPS` e `ACCESS_DM_USERS` do personagent decidem, e uma plataforma sem entradas ali é recusada.

| Configuração | Padrão | Significado |
|---|---|---|
| `MATRIX_GROUPS` | | Salas de grupo em que responder, pelo ID da sala. `*` significa todas as salas em que o bot entrou. |
| `MATRIX_DM_USERS` | | Pessoas que podem falar com o bot em uma conversa privada. `*` significa todas. |
| `MATRIX_INVITE_FROM` | | Usuários cujos convites o bot aceita. Convites para salas indicadas em `MATRIX_GROUPS` e convites de `MATRIX_DM_USERS` para conversas privadas são sempre aceitos. Os demais ficam pendentes. |
| `MATRIX_IGNORE_USERS` | | Nunca recebem resposta e não contam como membros quando o conector distingue uma conversa privada de um grupo. |
| `MATRIX_E2EE_ENABLED` | `false` | Criptografia de ponta a ponta. Consulte abaixo. |
| `MATRIX_TIMEOUT_S` | `420` | Quanto tempo um turno pode levar. Mantenha o valor acima de 3 × o `LLM_TIMEOUT_S` do personagent. |
| `MATRIX_OUTBOX_ENABLED` | `true` | Consultar a caixa de saída do personagent. |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | Marcar as mensagens como lidas quando o personagent assume a conversa. |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | Mensagens mais antigas são ignoradas. |

## Pontes: WhatsApp, Signal, Messenger, Instagram e outras redes

Uma ponte mautrix faz login em outra rede com uma conta dessa rede e espelha as conversas dela em salas do Matrix, chamadas portais. Cada pessoa do outro lado aparece no Matrix como um usuário fantasma, como `@whatsapp_4912345:example.org`. Quando a conta do Matrix do bot é a que fez login na ponte, o personagem passa a existir nessa rede. Um contato do WhatsApp escreve para o número do personagem, a ponte publica a mensagem em uma sala portal, este conector a encaminha, e a resposta volta pelo mesmo caminho.

| Rede | Ponte |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger, mensagens diretas do Instagram | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages (RCS e SMS por um celular Android) | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice, LinkedIn, mensagens diretas do Twitter/X e do Bluesky, Google Chat, iMessage | As outras [pontes mautrix](https://github.com/mautrix) |
| Telegram, Discord, Slack, Zulip, IRC | Existem pontes, mas não são necessárias para essas redes. O personagent conecta o Telegram, o Discord, o Zulip e o IRC por conta própria, e o Slack, pelo AstrBot que a página local executa. |

Para configurar uma ponte:

1. Execute um homeserver sob o seu controle (o Synapse ou outro servidor compatível com application services) e instale a ponte de acordo com [a documentação dela](https://docs.mau.fi/bridges/). Dê à conta do bot o nível de permissão `user` em `permissions`, na configuração da ponte.
2. Entre no Element com a conta do bot, abra uma conversa com o bot da ponte (por exemplo, `@whatsappbot:example.org`) e envie `login`. Vincule a conta da rede que o personagem usará. No WhatsApp, no Signal e no Google Messages, escaneie o QR code com o celular do personagem. No Messenger e no Instagram, informe o login da Meta. Consulte [Using bridges](https://docs.mau.fi/bridges/general/using-bridges.html) (em inglês).
3. Permita que o conector entre nos portais e exclua as mensagens da própria ponte:

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   A segunda entrada de `MATRIX_IGNORE_USERS` é o fantasma que a ponte cria para o número do próprio personagem. Sem o [double puppeting](https://docs.mau.fi/bridges/general/double-puppeting.html), uma mensagem digitada no celular do personagem chega ao Matrix por esse fantasma, e o bot responderia a si mesmo. `MATRIX_GROUPS=*` encaminha todos os portais de grupo em que o bot está, e o personagent responde então somente nas salas que `ACCESS_GROUPS` lista como `matrix:!room:server`. Para escolher as salas no conector, liste os IDs delas aqui.

### Uso de uma conta pessoal

- A ponte é um cliente não oficial da rede, com login em uma conta de usuário comum (um dispositivo vinculado ou uma sessão web). Ela não usa uma API de bots, e nada na rede identifica a conta como um bot.
- O personagem precisa de uma conta própria, em geral com um número de telefone próprio, e o celular precisa permanecer acessível. O WhatsApp desconecta os dispositivos vinculados quando o celular fica cerca de duas semanas sem conexão, e o Google Messages só funciona enquanto o celular Android está conectado.
- Em conversas em grupo, a conta do personagem parece a de qualquer outro membro. Informe às pessoas que elas estão falando com um bot.
- Reações, edições, exclusões, enquetes e chamadas não são encaminhadas ao personagent.

### Termos de cada rede

Leia os termos de cada rede antes de conectá-la.

- O [WhatsApp](https://www.whatsapp.com/legal/terms-of-service) inclui o envio automático de mensagens entre as comunicações não permitidas, proíbe o uso não pessoal que não tenha autorizado e pode banir contas em ambos os casos. O caminho aprovado para automação é a WhatsApp Business Platform, que uma ponte não usa.
- O [Signal](https://signal.org/legal/) também inclui o envio automático de mensagens entre os usos não permitidos.
- O [Facebook](https://www.facebook.com/terms.php) e o [Instagram](https://help.instagram.com/581066165581870) proíbem o acesso automatizado sem a permissão da Meta, que pode bloquear uma conta que faz login por um cliente que ela não reconhece.
- O Google Messages está sujeito aos [termos do Google](https://policies.google.com/terms) e aos termos da sua operadora para SMS e RCS, que podem cobrar por mensagens automatizadas ou restringi-las.

Use uma conta dedicada que você possa perder e somente em conversas em que as pessoas sabem que estão falando com um bot. Consulte também [Qual conta o bot usa](../../docs/deploy.pt-BR.md#qual-conta-o-bot-usa).

## Criptografia de ponta a ponta

Com `MATRIX_E2EE_ENABLED=false` (o padrão), o bot lê somente salas sem criptografia. Em uma sala criptografada, ele registra que não consegue descriptografar a mensagem e nunca envia ali uma resposta em texto simples.

Com `MATRIX_E2EE_ENABLED=true`:

- `MATRIX_STORE_DIR` (por padrão, `runtime/` ao lado do script, que o git ignora) contém as chaves do dispositivo e o token de sincronização. Preserve esse diretório. Se ele for perdido, o bot passa a ser um novo dispositivo, que não consegue ler nada criptografado antes desse momento.
- O dispositivo precisa permanecer o mesmo após reiniciar. Um login com senha o mantém por meio da sessão salva. Com um token de acesso, defina `MATRIX_DEVICE_ID` como o dispositivo do token.
- O bot compartilha as chaves com todos os dispositivos da sala, verificados ou não. Ele não consegue se verificar de forma interativa; para as outras pessoas, o dispositivo dele aparece como não verificado. Ele não tem backup de chaves nem assinatura cruzada.
- Uma mensagem cuja chave não chegou é registrada e ignorada, sem nova tentativa.
- Uma ponte mautrix pode criptografar os próprios portais ([end-to-bridge encryption](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)). A ponte guarda essas chaves no seu servidor; a proteção termina ali, e a outra rede transporta a mensagem com a criptografia dela. Se a sua ponte criptografa os portais, ative `MATRIX_E2EE_ENABLED`.

## Testes

`tests/test_matrix_connector.py` simula o cliente Matrix e o personagent, de modo que é executado sem o matrix-nio e sem rede:

```bash
python -m pytest tests/test_matrix_connector.py
```
