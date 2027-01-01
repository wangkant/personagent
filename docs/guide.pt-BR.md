# Guia do usuário

[English](guide.md) | [简体中文](guide.zh-CN.md) | [繁體中文](guide.zh-TW.md) | [日本語](guide.ja.md) | [한국어](guide.ko.md) | [Español](guide.es.md) | [Français](guide.fr.md) | [Deutsch](guide.de.md) | Português (Brasil) | [Русский](guide.ru.md)

- [Instalação e primeira execução](#instalação-e-primeira-execução)
- [O personagem](#o-personagem)
- [Conversar com o personagem](#conversar-com-o-personagem)
- [Memória](#memória)
- [Apps de mensagens](#apps-de-mensagens)
- [Quando o personagem fala](#quando-o-personagem-fala)
- [Imagens, pesquisa e figurinhas](#imagens-pesquisa-e-figurinhas)
- [Custos e modelos](#custos-e-modelos)
- [Privacidade e consentimento](#privacidade-e-consentimento)
- [Backup e transferência](#backup-e-transferência)
- [Atualizar e remover](#atualizar-e-remover)
- [Solução de problemas](#solução-de-problemas)
- [Comandos de terminal](#comandos-de-terminal)

Para executar o personagent em um servidor, em um NAS ou no Docker, leia também o [guia de implantação](deploy.pt-BR.md).

<a id="instalação-e-a-pasta-do-personagent"></a>

## Instalação e primeira execução

Não é preciso instalar nada antes. Abra um terminal, cole a linha do seu sistema e pressione Enter. Para abrir o terminal no Windows, pressione a tecla Windows, digite `PowerShell` e pressione Enter; no macOS, abra o Terminal em Aplicativos > Utilitários.

Windows:

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS e Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

A instalação leva alguns minutos e, ao terminar, abre o personagent. Para abri-lo novamente mais tarde:

| Sistema | Abre em | Para abrir novamente |
|---|---|---|
| Windows | uma janela própria | o ícone na área de trabalho ou no menu Iniciar |
| macOS | o navegador | `personagent.command` na área de trabalho |
| Linux | o navegador | personagent no menu de aplicativos |

Se não for possível acessar `raw.githubusercontent.com`, substitua `https://raw.githubusercontent.com/wangkant/personagent/main/` por `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/`. Na China continental, o instalador usa espelhos automaticamente.

Outras formas de instalar:

| Você tem | Comando |
|---|---|
| Python 3.10 ou posterior | `python -m pip install personagent` e, em seguida, `personagent`. No macOS e no Linux, o comando é `python3`. |
| pipx | `pipx install personagent` e, em seguida, `personagent` |
| [uv](https://docs.astral.sh/uv/) | `uvx personagent` executa o programa sem instalá-lo |
| Windows, sem terminal | Baixe **Source code (zip)** da [versão mais recente](https://github.com/wangkant/personagent/releases/latest), extraia o arquivo em uma pasta definitiva e clique duas vezes em `start.bat` |

Para ter uma janela própria no macOS e no Linux, instale o extra `app`, por exemplo com `uv tool install --python 3.12 "personagent[app]"`.

Na primeira vez, a página pede três informações:

1. **Idioma.** É o idioma da página e, no início, também o do personagem.
2. **Personagem.** Escolha um personagem pronto, descreva o seu em uma ou duas frases ou importe um cartão de personagem. Tudo pode ser alterado depois.
3. **Modelo.** É o modelo de linguagem que escreve as respostas. Para usar os modelos gratuitos do OpenRouter, faça login no OpenRouter pelo navegador. Para usar outro serviço, crie uma conta nele, gere uma chave de API (um tipo de senha para programas) e cole a chave; **Obter uma chave** abre a página correta. Muitos serviços exigem um pequeno pagamento antecipado. O Ollama ou o LM Studio aparece como opção quando está em execução no computador.

O personagem é iniciado junto com o programa e responde em todos os apps conectados enquanto o programa está aberto.

- No Windows, ele pode continuar em execução depois que a janela é fechada e iniciar junto com o Windows: ative **Executar em segundo plano** e **Iniciar com o computador** em **Configurações > Geral**.
- No macOS e no Linux, ele é executado na janela do terminal, que deve permanecer aberta. A aba do navegador pode ser fechada. Para dispensar o terminal, consulte [Manter em execução](deploy.pt-BR.md#manter-em-execução).

Para encerrar o programa, selecione **Sair** no menu **Mais opções**, no canto superior direito.

O personagent funciona em uma única página, em uma janela própria ou no navegador. Ela tem cinco áreas:

| Área | Para que serve |
|---|---|
| **Conversas** | A sua conversa com o personagem e todos os grupos e conversas privadas dos apps conectados |
| **Contatos** | O que o personagem lembra de cada pessoa |
| **Personagem** | Perfil, participação, memória, notas de contexto e cartões de personagem |
| **Apps** | Conexão dos apps de mensagens |
| **Configurações** | Modelo, respostas, acesso, opções gerais e dados |

![A área Conversas: a lista de conversas com uma solicitação no topo, um grupo aberto com uma linha que diz por que o personagem não respondeu e, à direita, um resumo e o que o personagem lembra](pictures/page-chats.pt-BR.webp)

## O personagem

**Personagem > Perfil** reúne o que define o personagem:

- **Nome.** É também o nome pelo qual o personagem é chamado em um grupo. Se você mudar o nome, tudo o que ele aprendeu será mantido.
- **Imagem.** Aparece na página e nos cartões de personagem, não nos apps de mensagens. Você também pode usar uma imagem sua, em PNG, JPEG ou WebP, de até 2 MB.
- **Idioma.** É independente do idioma da página. Em uma conversa, o personagem escreve no idioma dessa conversa.
- **Persona.** É o texto que descreve o personagem: quem ele é, do que gosta, como escreve. Tem no máximo 16.000 caracteres. Cada resposta envia o texto inteiro ao modelo, portanto uma persona curta custa menos. Hábitos concretos e algumas falas escritas como o personagem as escreveria têm mais efeito do que uma lista de qualidades.

Também é possível gerar um rascunho de persona a partir de uma ou duas frases, o que usa uma solicitação ao modelo. Nada muda até você salvar. As alterações valem a partir da próxima mensagem.

![O perfil de um personagem: nome, imagem, idioma e persona](pictures/page-character.pt-BR.webp)

Quando você troca de personagem, a persona é substituída. O que o personagem lembra das pessoas e das conversas é mantido; o que ele disse sobre si e o que aprendeu com as correções ficam guardados e voltam a valer quando você retoma o personagem anterior. Quando uma atualização melhora um personagem pronto, a nova versão é oferecida; uma persona que você editou não é alterada.

### Notas de contexto

As notas de contexto, em **Personagem > Mais**, são informações que o personagem só usa quando o assunto surge, por exemplo lugares, pessoas ou a história do mundo dele. Cada nota tem palavras-chave e um texto. Quando uma palavra-chave aparece nas mensagens recentes, o personagem recebe o texto da nota; são no máximo cinco notas por vez. Uma nota definida como **Sempre em uso** acompanha todas as respostas e não precisa de palavra-chave. É possível importar arquivos World Info do SillyTavern.

### Cartões de personagem

Em **Personagem > Mais**, também é possível importar os cartões de personagem do SillyTavern e de programas semelhantes, em PNG, JSON ou CHARX. Uma prévia mostra o nome, a persona, as notas de contexto, os diálogos de exemplo e a imagem; você escolhe o que usar. Muitos cartões pedem narração ou ações entre asteriscos. Remova essas instruções na prévia para que o personagem escreva como uma pessoa em uma conversa.

Você também pode salvar o seu personagem como um cartão PNG ou JSON para compartilhar. O cartão não contém chaves, memória nem nomes das pessoas com quem ele conversa.

## Conversar com o personagem

Escreva em **Conversas**, na conversa que leva o nome do personagem, ou em qualquer app conectado. As respostas chegam como uma ou várias mensagens curtas. Várias mensagens seguidas recebem uma única resposta. Com [**Ler imagens**](#imagens-pesquisa-e-figurinhas) ativado, também é possível enviar imagens na página.

As conversas dos apps conectados podem ser lidas na página enquanto o [histórico das conversas](#o-que-fica-onde) for mantido. Para participar de uma delas, escreva no próprio app. Quando o personagem não responde, uma linha indica o motivo, por exemplo, “Sem resposta: ninguém chamou o personagem”; selecione a linha para ver a explicação completa.

O menu **Mais opções** de uma conversa aberta contém:

| Ação | Resultado |
|---|---|
| **Nova conversa** | Recomeça do início a sua conversa com o personagem. A memória é mantida, e a conversa anterior permanece acima enquanto o histórico das conversas for mantido. |
| **Silenciar este grupo** | O personagem não responde nem memoriza nada nesse grupo |
| **Esquecer esta conversa** | Remove o histórico dela e o que foi memorizado a partir dela; consulte [Fazer o personagem esquecer](#fazer-o-personagem-esquecer) |

Para contar algo ao personagem, basta escrever com as suas próprias palavras. Para garantir que ele guarde ou esqueça algo, use os [comandos de memória](#comandos-de-memória).

Se alguém perguntar a sério se ele é uma IA, ele responde que sim. Quando alguém fala de suicídio ou automutilação, ele leva o assunto a sério e indica onde buscar ajuda.

### Correções

Corrija o personagem como corrigiria uma pessoa, citando a mensagem dele ou chamando-o pelo nome:

```text
Alex:  Nova, o deploy falhou de novo
Nova:  olha os logs primeiro, depois faz o rollback
Alex:  Nova, eu só queria desabafar
Nova:  justo. que jeito ruim de terminar o dia
Alex:  kkk pois é
```

Alex disse o que estava errado e aceitou a segunda resposta; essas são as duas reações necessárias. A partir daí, o personagem sabe como responder a Alex nessa conversa. O efeito de uma correção depende das reações:

| O que aconteceu | Resultado |
|---|---|
| A pessoa a quem ele respondeu disse o que estava errado, ou aceitou a segunda tentativa, e outra reação na mesma conversa confirmou isso | A correção passa a ser usada nessa conversa |
| As reações se contradizem ou não são claras | O personagem decide e registra o motivo |
| Houve apenas risadas ou comentários de terceiros | Nada novo é aprendido |
| Não houve nova reação em 30 dias | A correção é descartada |

**Personagem > Memória** lista o que ele aprendeu. **Deixar de usar** descarta um item em definitivo. Com **Aprender com correções**, em **Configurações > Dados > Opções de memória**, é possível aceitar somente as suas correções ou desativar o aprendizado.

## Memória

O personagem lembra mais do que as últimas mensagens: o que as pessoas contaram e o que é importante para elas, há quanto tempo ele as conhece e como é a convivência com elas, o que aconteceu em cada conversa e o que ele disse sobre a própria vida. De tempos em tempos, ele organiza as anotações, o que usa algumas solicitações ao modelo por dia.

| Onde | O que mostra |
|---|---|
| **Contatos** | O que o personagem lembra de você e de cada pessoa, e como é a convivência |
| **Conversas**, ao lado de uma conversa aberta | Um resumo e as memórias dessa conversa |
| **Personagem > Memória** | O que ele disse sobre si e o que aprendeu com as [correções](#correções) |

![A área Contatos: uma pessoa e o que o personagem lembra dela](pictures/page-people.pt-BR.webp)

Passe o cursor sobre uma memória para corrigi-la ou removê-la; em uma tela sensível ao toque, abra o menu dela. Uma memória removida fica no mesmo lugar, em **Removidas recentemente**, onde pode ser restaurada.

### Comandos de memória

Estes comandos funcionam em todas as conversas, começam com o nome do personagem ou com uma menção a ele e não usam solicitações ao modelo:

| Diga | Resultado |
|---|---|
| `Nova, lembre que o Sam é vegetariano` | Cria uma anotação |
| `Nova, esqueça que o Sam é vegetariano` | Exclui todas as anotações que correspondem a essas palavras e as linhas do histórico das conversas em que elas se baseiam. Uma anotação que diz o contrário permanece. Se nenhuma corresponder claramente, o personagem pergunta a qual você se refere. |
| `Nova, o que você lembra?` | Lista as anotações que você pode ver |
| `Nova, o que você aprendeu?` | Diz o que as pessoas corrigiram ou aprovaram nessa conversa |

Uma anotação pode ser lida e apagada pela pessoa a quem ela se refere, por quem pediu que ela fosse feita e por você, como [administrador](#quem-pode-conversar-com-o-personagem). Uma anotação que não se refere a ninguém em particular pode ser lida por todo o grupo.

Os comandos funcionam nos dez idiomas; o guia em cada idioma lista todos eles.

### O que fica onde

| O que foi dito | O personagem sabe disso |
|---|---|
| Em particular | nessa conversa privada. O que você diz como administrador também vale nas suas conversas privadas em outros apps. |
| Em um grupo, sobre uma pessoa | nesse grupo e nas conversas privadas com essa pessoa |
| Em um grupo, sobre o grupo | nesse grupo |

Com **Compartilhar entre grupos**, em **Configurações > Dados > Opções de memória**, o personagem também usa em outros grupos o que soube de uma pessoa em um deles.

Senhas, códigos de uso único, números de cartão bancário e números reconhecíveis de documentos e de contas não são salvos como anotações. As mensagens em si, isto é, o histórico das conversas, são mantidas inicialmente por 30 dias. **Manter conversas**, em **Configurações > Dados**, altera esse prazo; com **Não manter**, nenhuma é guardada.

### Fazer o personagem esquecer

| O que fazer | O que é excluído | Pode ser restaurado |
|---|---|---|
| Remover uma memória em **Contatos**, ao lado de uma conversa aberta ou em **Personagem > Memória** | A memória | Por 24 horas, no mesmo lugar, em **Removidas recentemente** |
| Dizer `Nova, esqueça …`; consulte [Comandos de memória](#comandos-de-memória) | As anotações correspondentes e as linhas em que elas se baseiam | Não |
| **Esquecer esta conversa**, no menu **Mais opções** da conversa | O histórico da conversa e tudo o que foi memorizado a partir dela. A aprovação e o que ele aprendeu com as correções permanecem. | Não |
| **Esquecer este contato**, em **Contatos** (não disponível para você mesmo) | Tudo o que foi memorizado sobre a pessoa, a conversa privada com ela e as mensagens dela em grupos. O que outras pessoas escreveram sobre ela e o que o personagem aprendeu com as correções permanecem, assim como a permissão para conversar. | Não |
| **Limpar a memória**, em **Configurações > Dados** | Toda a memória e o histórico de todas as conversas; consulte [Backup e transferência](#backup-e-transferência) | A memória, a partir do backup salvo antes |

As mensagens nos próprios apps não são alteradas. O que o personagem removeu por conta própria pode ser restaurado por até 30 dias.

<a id="coloque-em-um-chat"></a><a id="pontes-que-você-mesmo-executa"></a>

## Apps de mensagens

Abra **Apps**, escolha um app e siga as etapas na página; **Todos os apps** mostra a lista completa. O personagent verifica com o app os valores informados e indica imediatamente se a conexão funciona. Exceto no QQ e no WeChat, em que basta escanear o código, use uma conta criada para o bot, e não a sua.

| App | Do que você precisa | Observações |
|---|---|---|
| QQ | O QQ no celular, para escanear o código | Cria um bot oficial, que aparece no QQ do celular em Contatos > Bots. Até que o QQ o certifique, ele só pode entrar em grupos dos quais você é dono ou administrador. Em um grupo, recebe somente as mensagens que o mencionam, até que o dono do grupo o selecione na lista de membros e permita que ele receba todas. |
| WeChat | O WeChat, para escanear o código | Conecta um bot separado ao seu WeChat; as suas próprias conversas não são afetadas. Somente conversas privadas. |
| Telegram | Um token de bot do [@BotFather](https://t.me/BotFather) | Para que ele leia grupos inteiros, envie `/setprivacy` ao BotFather, escolha **Disable** e adicione o bot ao grupo novamente |
| Discord | Um token de bot do [Developer Portal](https://discord.com/developers/applications) | Ative Message Content Intent nesse portal |
| Slack | Dois tokens | O link na página cria o aplicativo com as permissões corretas |
| KOOK, DingTalk, Feishu / Lark, Bot de IA do WeCom, Mattermost, Misskey | Um ou dois valores do app | Para o Lark, o serviço internacional, altere também o endereço do servidor na página |
| Matrix | Uma conta para o bot e o seu próprio Matrix ID | Somente salas sem criptografia de ponta a ponta. O Element no computador pode criar uma. |
| Twitch | Uma conta da Twitch para o personagem e um aplicativo gratuito da Twitch | Somente canais, sem sussurros (whispers) |
| IRC, Zulip, VK, Stoat | De um a quatro valores do app | |
| Aplicativo do WeCom, Conta Oficial do WeChat, QQ (webhook) | Um endereço público | Consulte o [guia de implantação](deploy.pt-BR.md#apps-que-exigem-um-endereço-público-ou-outro-software) |
| OneBot v11, Satori | O outro programa, em execução | Consulte a mesma seção |

Na Twitch e no IRC, o personagem envia somente texto. QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK e Stoat são conectados pelo próprio personagent. Para os demais, ele baixa o [AstrBot](https://github.com/AstrBotDevs/AstrBot) na primeira vez e o executa em segundo plano. Também é possível usar o seu próprio AstrBot; consulte [Por meio do seu próprio AstrBot](deploy.pt-BR.md#por-meio-do-seu-próprio-astrbot).

Exemplo com o Telegram:

1. No Telegram, abra o [@BotFather](https://t.me/BotFather), envie `/newbot` e escolha um nome e um nome de usuário. O BotFather envia um token.
2. Em **Apps > Telegram**, cole o token e selecione **Conectar**.
3. No Telegram, abra o novo bot e envie uma mensagem a ele. Ele responde com um código.
4. No topo de **Conversas**, selecione **Esta é a minha conta** e informe o código. O personagem responde a partir da sua próxima mensagem.

### Quem pode conversar com o personagem

No início, o personagem só responde a quem você aprovou. Quem escreve para ele em particular recebe um código, e a solicitação aparece no topo de **Conversas**. Em um grupo, a solicitação é feita quando alguém chama o personagem; ele então avisa que o grupo ainda não foi aprovado, e não há código. Os canais que você informa para a Twitch e o IRC já são considerados aprovados. Uma solicitação expira após três dias; a mensagem seguinte gera uma nova.

| Escolha | Resultado |
|---|---|
| **Aprovar** | O personagem responde a essa conversa a partir da próxima mensagem |
| **Recusar** | Ele não responde, e a conversa não pode fazer outra solicitação até você desfazer a recusa em **Configurações > Acesso** |
| **Esta é a minha conta** | Para a sua própria conta. Informe o código recebido nessa conversa para se tornar o administrador nesse app: o personagem sabe que é você, e você pode pedir que qualquer anotação seja esquecida. |

Se você desativar **Aprovação de novas conversas** de um app em **Apps**, o personagem responderá a todos que conseguem escrever para o bot, e cada mensagem poderá custar uma solicitação ao modelo. A **Lista de permissões**, em **Configurações > Acesso**, limita então as respostas aos grupos e às pessoas que você incluir. Em **Contatos**, no seu próprio nome, ficam a forma como o personagem chama você, a relação entre vocês e as suas contas.

## Quando o personagem fala

Em uma conversa privada, ele responde a todas as mensagens. Em um grupo, responde quando é mencionado, citado ou chamado pelo nome; fora isso, acompanha a conversa e avalia de tempos em tempos se deve participar. **Personagem > Participação** oferece duas escolhas:

| Escolha | Opções |
|---|---|
| **Em grupos** | Com que frequência ele avalia se deve participar: **Com frequência**, **Às vezes**, **Raramente** ou **Nunca por conta própria**, em que ele responde apenas quando é chamado. No início, a opção é **Às vezes**, aproximadamente a cada 30 mensagens. |
| **Inicia conversas** | Se ele inicia uma conversa para perguntar sobre algo que você planejou ou porque vocês não se falam há algum tempo: **Nunca**, **Com você** ou **Com todos**, ou seja, em todas as conversas aprovadas. No início, a opção é **Com você**. |

Entre 2h e 7h, ele participa por conta própria com muito menos frequência. Ele inicia conversas no máximo uma vez por dia com cada pessoa e uma vez a cada três horas em cada grupo, nunca entre 23h e 8h, e não o faz de novo antes que alguém tenha respondido. **Com você** requer uma conversa privada em que você seja o administrador; a conversa na página também vale. Esses horários seguem o fuso horário do personagem; se ele vive em um lugar diferente do seu computador, defina o fuso em **Configurações > Respostas**.

Para interromper o personagem:

| O que interromper | O que fazer |
|---|---|
| tudo | **Pausar**, no menu **Mais opções** do canto superior direito. A pausa dura até você selecionar **Iniciar**, mesmo que o personagent seja fechado nesse intervalo. |
| um grupo | **Silenciar este grupo**, no menu **Mais opções** do grupo |
| participações espontâneas em grupos | **Nunca por conta própria**, em **Personagem > Participação** |

## Imagens, pesquisa e figurinhas

| Recurso | No início | Onde alterar |
|---|---|---|
| Pesquisa na web | Ativada, pelo DuckDuckGo e por outros buscadores, sem chave | **Configurações > Modelo > Mais opções**. Uma chave gratuita do [Tavily](https://tavily.com) torna a pesquisa mais confiável. |
| Leitura de imagens | Desativada | **Ler imagens**, no mesmo lugar. Requer um modelo capaz de ler imagens. |
| Emojis e comprimento das mensagens | Sem emojis; mensagens do tamanho habitual em uma conversa | **Configurações > Respostas** |
| Figurinhas | Ele guarda as figurinhas que as pessoas enviam, identifica o que elas expressam e as usa quando convém | Exclua as indesejadas na pasta `stickers` da pasta do personagent, que pode ser aberta em **Configurações > Geral** |

Enquanto **Ler imagens** está desativado, o personagem sabe que uma imagem foi enviada e diz que não consegue vê-la. No caso de uma mensagem de voz, ele sabe apenas que ela foi enviada, a menos que o app forneça o texto.

## Custos e modelos

O personagent é gratuito. O uso do modelo é cobrado diretamente pelo serviço que o oferece.

| Serviço | Custo |
|---|---|
| OpenRouter, modelos gratuitos | Gratuito, com uma conta. São 50 solicitações por dia e 20 por minuto; 1.000 por dia depois da compra de 10 dólares em créditos. Algumas das empresas que oferecem esses modelos guardam o que recebem. |
| Zhipu GLM, `glm-4.7-flash` | Gratuito, com uma conta |
| Ollama, LM Studio | Gratuito. O modelo é executado no seu computador, e nada sai dele. Um modelo pequeno conversa nitidamente pior. |
| OpenRouter (modelos pagos), DeepSeek, SiliconFlow, Alibaba Qwen, Moonshot Kimi, Volcengine Doubao, OpenAI, Google Gemini | Preços do serviço |
| Qualquer outro serviço compatível com a OpenAI | Preços do serviço. Selecione-o em **Configurações > Modelo** e informe ali o endereço. |

A qualidade da conversa depende mais do modelo do que de qualquer outra coisa. Se o personagem parecer artificial ou se afastar da persona, experimente primeiro um modelo maior.

Uma mensagem costuma usar uma ou duas solicitações. Outras são usadas para avaliar se ele deve participar, interpretar uma reação à resposta dele, pesquisar algo e manter a memória em ordem. **Configurações > Modelo** mostra o total em **Uso**.

Para gastar menos:

- Escolha um modelo pequeno e barato como **Modelo rápido** em **Configurações > Modelo > Mais opções**. As respostas continuam vindo do modelo principal.
- Reduza a frequência com que ele participa em grupos.
- Mantenha a persona curta.
- Limite os grupos em que ele responde.

Um **Modelo reserva**, definido no mesmo lugar, assume quando o principal não responde.

## Privacidade e consentimento

O personagent não tem servidor próprio. Tudo o que ele guarda fica em uma pasta no seu computador, a pasta do personagent: `personagent` na sua pasta de usuário ou, se você usa o ZIP do código-fonte, a pasta extraída. Ela pode ser aberta em **Configurações > Geral**.

| Na pasta do personagent | Conteúdo |
|---|---|
| `.env` | As configurações, com as suas chaves |
| `persona.txt`, `data/` | O personagem e as notas de contexto dele |
| `runtime/` | A memória, o histórico das conversas, os registros |
| `platforms/` | Os logins dos apps conectados |
| `stickers/`, `backups/` | As figurinhas guardadas, os backups |

Não compartilhe essa pasta: ela contém chaves e conversas reais.

O que sai do seu computador:

| Destino | O que é enviado |
|---|---|
| Os apps de mensagens | As mensagens do personagem |
| O seu serviço de modelo | As mensagens da conversa, a persona e as anotações necessárias para a resposta |
| O seu modelo reserva e o seu modelo para imagens, se definidos | O mesmo e as imagens |
| Os mecanismos de busca ou o Tavily | Os termos da pesquisa, quando ele procura algo |
| Os sites cujos links aparecem em uma mensagem | A requisição da página, para ler o título dela |
| pypi.org | Uma vez por dia, uma consulta para saber se há uma nova versão. Para desativá-la, use **Verificação diária de atualizações**, em **Configurações > Geral**. |

Informe às pessoas com quem o personagem conversa que ele é um bot cujas mensagens vão para um serviço de modelo e peça o consentimento delas antes de adicioná-lo a um grupo. As regras dos apps e o que eles podem fazer com uma conta estão no [guia de implantação](deploy.pt-BR.md#qual-conta-o-bot-usa).

## Backup e transferência

Em **Configurações > Dados**, é possível salvar um backup: um único arquivo com as configurações e as chaves, o personagem, a memória dele, as figurinhas e os logins dos apps. Ele inclui as mensagens mais recentes de cada conversa, mas não o histórico completo nem os registros. Você escolhe a área de trabalho, a pasta Documentos ou `backups` na pasta do personagent. Quem tem o arquivo pode usar as suas contas, portanto não o compartilhe.

Para transferir o personagent para outro computador:

1. No computador antigo, salve um backup e encerre o personagent; um bot não pode estar conectado em dois lugares ao mesmo tempo.
2. Copie o backup, sem alterar o nome do arquivo, para a área de trabalho ou para a pasta Documentos do novo computador.
3. Instale o personagent nele e selecione **Restaurar de um backup** na primeira etapa da configuração inicial.

Se a configuração inicial já estiver concluída, restaure o backup em **Configurações > Dados**; ele substitui o que existe ali.

Em **Configurações > Dados**, também é possível excluir dados. Nos dois casos, um backup é salvo antes:

| Escolha | Exclui | Mantém |
|---|---|---|
| **Limpar a memória** | O que ele lembra e aprendeu e o histórico de todas as conversas | Configurações, personagem, apps, aprovações, figurinhas |
| **Excluir tudo** | Tudo isso e também as configurações, as chaves, o personagem, os logins dos apps e as aprovações | Figurinhas, notas de contexto, backups |

<a id="remover-o-personagent"></a><a id="atualizar-e-remover-conforme-a-forma-de-instalação"></a>

## Atualizar e remover

Quando há uma nova versão, ela aparece no menu **Mais opções**, no canto superior direito, e **Atualizar**, em **Configurações > Geral**, faz a instalação: o personagent é fechado por cerca de um minuto e abre novamente. Esse botão não existe com o uvx, o ZIP do código-fonte, o Docker ou um serviço. Para atualizar manualmente:

| Instalado com | Atualizar | Remover o programa |
|---|---|---|
| O instalador de uma linha | A mesma linha novamente ou `uv tool upgrade personagent` | `uv tool uninstall personagent` |
| pip | `python -m pip install -U personagent` | `python -m pip uninstall personagent` |
| pipx | `pipx upgrade personagent` | `pipx uninstall personagent` |
| uvx | `uvx personagent@latest` | Nada fica instalado |
| O ZIP do código-fonte | Extraia o novo ZIP e copie o conteúdo para a pasta antiga, substituindo os arquivos; os seus próprios arquivos são mantidos | Exclua a pasta, que é também a pasta do personagent |
| Docker | `docker compose pull && docker compose up -d` | `docker compose down` |

Encerre o personagent antes de atualizar. As suas configurações, o personagem e a memória dele são mantidos.

Para remover tudo:

1. Se ele inicia automaticamente, execute `personagent service remove`.
2. Remova o ícone: no Windows, execute `personagent shortcut --remove`; no macOS, exclua `personagent.command` da área de trabalho; no Linux, exclua `~/.local/share/applications/personagent.desktop`.
3. Encerre o personagent e remova o programa com o comando da tabela acima.
4. Exclua a pasta do personagent e os backups que você salvou em outros lugares.
5. Exclua a chave no serviço de modelo e o bot em cada app.

O instalador pode ter adicionado o `uv` em `~/.local/bin`. Se você não o usa para outra finalidade, [remova-o conforme a documentação do uv](https://docs.astral.sh/uv/getting-started/installation/#uninstallation).

## Solução de problemas

Comece pela verificação em **Configurações > Geral**. Ela indica o que não funciona e, em geral, o que fazer. No terminal, `personagent doctor` faz o mesmo.

| O que você vê | O que fazer |
|---|---|
| **Sem resposta** abaixo da sua mensagem | O motivo aparece em seguida. Chave recusada: informe-a novamente em **Configurações > Modelo**. Sem saldo: adicione créditos no serviço. Limite atingido: aguarde; o limite diário do OpenRouter é renovado à meia-noite UTC. |
| Ele é lento ou dá respostas estranhas | Experimente outro modelo |
| Ele responde na página, mas não em um app | O app está conectado em **Apps**? A conversa aguarda aprovação no topo de **Conversas**? |
| Ele não responde em um grupo | Chame-o pelo nome. A linha no grupo, em **Conversas**, indica o motivo. No QQ, no Telegram e no Discord, verifique a configuração indicada na tabela de [Apps de mensagens](#apps-de-mensagens). |
| Um app mostra **Reconectando** | Não é possível acessar o app; o personagent continua tentando. Na China continental, o Telegram e o Discord precisam de um proxy: defina-o no sistema ou como `HTTPS_PROXY=http://host:port` no `.env` e reinicie. |
| Um QR code expirou | O personagent o substitui automaticamente |
| Ele se engana sobre você | Corrija a informação em **Contatos** |
| Ele parou quando a janela foi fechada | No Windows, ative **Executar em segundo plano** em **Configurações > Geral**. No macOS e no Linux, mantenha aberta a janela do terminal. |
| O programa não abre | No terminal, `personagent` mostra o motivo. Os registros estão em `runtime/desktop`, na pasta do personagent. `personagent doctor --fix` renomeia configurações de versões anteriores à 1.0. |

Os registros também estão em **Configurações > Geral**. Em um servidor, continue em [Quando o bot fica em silêncio](deploy.pt-BR.md#quando-o-bot-fica-em-silêncio).

Se isso não resolver, [abra uma issue](https://github.com/wangkant/personagent/issues/new/choose) com o resultado da verificação. As chaves não aparecem nele; revise o texto antes de colá-lo e não publique conversas reais.

## Comandos de terminal

Para o uso diário, a página é suficiente. Os comandos destinam-se a terminais e scripts; `personagent <command> --help` lista as opções. Com o uvx, escreva `uvx personagent` em vez de `personagent`. `--home DIR` depois de um comando usa outra pasta do personagent, por exemplo, para um segundo personagem.

| Comando | O que faz |
|---|---|
| `personagent` | Abre a página |
| `personagent init --terminal` | Pede o modelo e o personagem no terminal |
| `personagent chat` | Conversa no terminal; com `--dm`, em particular; sem essa opção, como um pequeno grupo. Fica separada das suas conversas reais. |
| `personagent character import FILE`, `export FILE`, `draft "..."` | Importa e exporta cartões de personagem; cria um rascunho de persona a partir de uma descrição |
| `personagent connect <platform>` | Conecta um app; sem um nome, lista os apps |
| `personagent access` | Lista e decide as solicitações de novas conversas e desfaz uma decisão |
| `personagent memory` | Mostra, remove e restaura o que ele lembra |
| `personagent learned` | Mostra o que ele aprendeu com as correções e permite deixar de usar itens |
| `personagent doctor` | Verifica a configuração |
| `personagent shortcut` | Adiciona o ícone novamente (Windows) |
| `personagent up`, `run`, `page password`, `service` | Para servidores; consulte o [guia de implantação](deploy.pt-BR.md) |

<a id="meça"></a><a id="outros-programas"></a><a id="assistentes-de-programação"></a>

Um clone do repositório também contém [scripts](connectors.pt-BR.md#scripts-em-tools) para medir o comportamento do personagem e para importar figurinhas.

Até a versão 1.6, o personagent também podia ser conectado a assistentes de programação e servir de API para outros softwares. As duas funções foram removidas. Para remover uma entrada que tenha restado em um assistente, execute `personagent connect claude-code --remove`; o mesmo vale para `codex` e `dsh`.
