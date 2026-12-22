<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">Um agente que se comporta como uma pessoa, em todas as plataformas que você usa.<br>Tem personalidade própria, lembra, aprende com as pessoas com quem conversa e decide por conta própria quando falar.</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="Licença: Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ja.md">日本語</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <strong>Português</strong> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

*Esta é uma tradução do README em inglês, que é a versão de referência e pode estar mais atualizada.*

O personagent roda no seu próprio computador e guarda ali tudo o que armazena. Ele funciona onde você precisar: em conversas em grupo e conversas privadas no QQ, no WeChat, no Telegram, no Discord e em outras dezoito plataformas, em uma janela no seu computador e dentro de assistentes de programação como o Claude Code e o Codex. Você escolhe ou escreve a personalidade dele, e ele funciona com qualquer modelo compatível com OpenAI.

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.jpg" alt="A conversa na página local, com um diálogo de exemplo: o personagem responde em mensagens curtas e separadas e lembra o que a pessoa não come. A barra lateral tem o personagem no topo, depois “Atividade”, “Conectar plataformas” e “Prática”, e na parte inferior “Aplicativo”, “Personagem e configurações” e “Sair”" width="960">
</p>

<p align="center"><em>A conversa na página local, com um diálogo de exemplo.</em></p>

## Por que o personagent

<table>
<tr>
<td width="220" valign="top"><strong>Ele tem personalidade própria.</strong></td>
<td valign="top">
Sete personalidades prontas. Três são personagens que a comunidade já desenha: a garota-baleia do DeepSeek, a garota-dragão do GPT e a senhorita Claude, com retratos que piscam, pensam e falam.<br>
Reescreva a persona quando quiser. O que o personagem aprendeu é mantido.<br>
Traga um cartão de personagem do Tavern como um único arquivo, ou descreva um personagem em uma frase e receba um rascunho da persona. O seu próprio personagem pode ser salvo como cartão para compartilhar.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele fala como uma pessoa.</strong></td>
<td valign="top">
Ele escreve como as pessoas escrevem em um chat: frases curtas e simples no idioma da conversa, sem listas, títulos nem frases de assistente, e diz que não sabe quando não sabe.<br>
Na maioria das plataformas, a resposta chega em algumas mensagens curtas, com uma pausa de digitação entre elas; o Telegram, o Discord e o Matrix também mostram o indicador de digitação.<br>
Ele guarda as figurinhas que as pessoas enviam e as usa quando combinam, e de madrugada quase não participa, a menos que seja chamado.<br>
Se você ativar, ele inicia uma conversa depois de um longo silêncio e retoma os planos que as pessoas mencionaram.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele lembra.</strong></td>
<td valign="top">
Cada conversa tem sua própria memória: mensagens recentes que sobrevivem a um reinício, um resumo da conversa anterior, eventos datados e fatos sobre as pessoas, que ele mantém atualizados por conta própria.<br>
O resumo, os eventos e os fatos aparecem na tela Atividade, onde qualquer item pode ser esquecido ou trazido de volta.<br>
Senhas, códigos de uso único, números de cartão bancário e números de identidade chineses que ele reconhece nunca são salvos como anotações; o histórico da própria conversa ainda guarda a mensagem, por 30 dias, a menos que você altere esse prazo.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele aprende com correções que se sustentam.</strong></td>
<td valign="top">
O que uma correção ensina, como o nome que o grupo dá para a academia, vale para todas as respostas seguintes naquela conversa.<br>
Um troll ou alguém de fora não consegue retreiná-lo.<br>
Quando as reações não conseguem resolver uma mudança, ele mesmo decide e registra o motivo; ninguém precisa aprovar nada.<br>
Toda mudança fica registrada, e qualquer uma pode ser desfeita.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele sabe quando ficar quieto.</strong></td>
<td valign="top">
Em um grupo, responde quando é chamado. Fora isso, um modelo avalia se uma pessoa entraria na conversa.<br>
Uma rajada de mensagens recebe uma única resposta.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele se conecta a todas as suas plataformas.</strong></td>
<td valign="top">
Vinte e duas plataformas de chat se conectam por uma única página, lendo um QR code com o celular ou colando alguns valores. A maioria aceita tanto conversas em grupo quanto conversas privadas.<br>
Uma plataforma que você conecta responde apenas às conversas que você aprova: um desconhecido recebe um código curto, e você o aprova na página, onde <strong>Sou eu</strong> também torna você o administrador.<br>
O mesmo agente responde em uma janela no seu computador e dentro do Claude Code, do Codex e do DeepSeek Harness.<br>
Qualquer programa que aceite um endereço compatível com OpenAI, como Open WebUI ou SillyTavern, pode conversar com o mesmo personagem.<br>
Qualquer outra plataforma pode ser adicionada por meio de uma ponte AstrBot, Koishi ou Matrix, ou de um conector que você mesmo escreva.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele funciona com o que você já tem.</strong></td>
<td valign="top">
Qualquer modelo compatível com OpenAI: os modelos gratuitos do OpenRouter, um serviço pago ou um modelo executado no seu próprio computador com o Ollama.<br>
Uma linha o instala, com um Python próprio, em um computador que não tem nada instalado. A página está em inglês, chinês ou mais oito idiomas, e basta entrar com o OpenRouter no navegador, ou colar uma chave de modelo, para começar a conversar; com o Ollama ou o LM Studio já em execução, basta um clique.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele pesquisa informações.</strong></td>
<td valign="top">
Quando uma mensagem pede algo que ele deve verificar, ele pesquisa na web antes de responder. Nenhuma chave é necessária; uma chave do Tavily torna a pesquisa mais confiável.<br>
Quando uma pesquisa ou uma ferramenta não retorna nada, ele é informado disso e pode dizer que não conseguiu verificar, em vez de responder como se soubesse.<br>
Cole o bloco do README de um servidor MCP, e o personagem pode consultar informações ou agir pelas ferramentas desse servidor, uma por resposta, respondendo com a própria voz.<br>
Cada ferramenta tem um interruptor e a escolha de quem pode fazer com que seja usada: só você ou qualquer pessoa a quem o personagem responde. Uma ferramenta que o servidor dela marca como destrutiva fica reservada a você.
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>Ele é executado onde você precisa.</strong></td>
<td valign="top">
No seu próprio computador, em uma janela, ou em um servidor, um NAS ou no Docker, mantido em execução por <code>personagent service install</code>.<br>
Com uma senha da página definida, a mesma página abre em um celular ou em outro computador, protegida por login.
</td>
</tr>
</table>

Ele também lembra e esquece o que lhe for solicitado no chat (Nova é o nome do personagem padrão): `Nova, remember Sam is vegetarian`, `Nova, forget vegetarian` ([comandos de memória](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#comandos-de-memória)). O que ele guarda, e por quanto tempo, está na seção [memória](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#memória) do guia.

## Comece aqui

Não é preciso instalar nada antes. Cole uma linha em um terminal.

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS e Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

O instalador traz o próprio Python, instala o personagent e o abre; no Windows, também coloca um ícone na área de trabalho. Quando o PyPI ou o GitHub estão lentos, ele passa sozinho a usar espelhos na China continental. Executá-lo de novo atualiza o personagent.

Com o Python 3.10 ou posterior já instalado, `python -m pip install personagent` e depois `personagent` fazem o mesmo, e com o [uv](https://docs.astral.sh/uv/), `uvx personagent` o executa sem uma etapa de instalação separada. No macOS e no Linux, o comando costuma ser `python3`; se o pip recusar com `externally-managed-environment`, use `uvx personagent`, `uv tool install personagent` ou `pipx install personagent` no lugar. No Windows, você também pode baixar o ZIP do código-fonte e dar dois cliques em `start.bat`, que também baixa o Python quando o computador não o tem.

No Windows, ele abre em uma janela própria; no macOS e no Linux, no navegador. Na primeira vez, a página pergunta em três etapas o idioma dela, o personagem e o modelo. Na última, pressione **Entrar com o OpenRouter** e aprove no navegador, ou cole uma chave de API de modelo e clique em **Verificar e iniciar a conversa**. Os modelos gratuitos do OpenRouter já vêm selecionados, mas também precisam de uma conta ou de uma chave, que são gratuitas. `personagent demo` mostra três cenas roteirizadas sem chave nenhuma. O [guia de primeiros passos](https://github.com/wangkant/personagent/blob/main/docs/start.pt-BR.md) percorre a página tela por tela.

Você também pode configurá-lo e experimentá-lo em um terminal, sem a página. `personagent init --terminal` faz ali as perguntas de configuração. `personagent chat` é uma conversa de prática com o personagem, um grupo simulado por padrão e individual com `--dm`; o que ele aprende ali fica separado das suas conversas reais. `personagent doctor` verifica a configuração quando algo dá errado. Se você não o instalou, coloque `uvx` na frente de cada comando. O guia lista [todos os comandos](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#comandos-de-terminal).

O personagent é gratuito. Você paga o serviço de modelo que escolher, pelos preços dele. Uma mensagem pode gerar mais de uma solicitação ao modelo: além da resposta, o personagem às vezes decide se fala em um grupo, avalia como uma resposta foi recebida ou organiza a própria memória. Os modelos gratuitos do OpenRouter permitem 50 solicitações por dia, e alguns provedores gratuitos guardam o que recebem; o Ollama executa um modelo no seu próprio computador, sem chave.

## Conecte suas plataformas

Abra **Conectar plataformas** na página local:

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="A tela Conectar plataformas da página local: as plataformas que se conectam com QR code ou colando alguns valores, as plataformas avançadas recolhidas e os assistentes de programação em que ele pode entrar" width="960">
</p>

| Na página | Plataformas | O que é necessário |
|---|---|---|
| Conectar com QR code | QQ, WeChat pessoal | O seu celular. Os bots do WeChat só participam de conversas privadas |
| Colar alguns valores | Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK, Stoat, KOOK, Feishu/Lark, DingTalk, Slack, Bot de IA do WeCom, Mattermost, Misskey | Valores do console da plataforma; a página indica quais |
| Avançado | Aplicativo do WeCom, Conta Oficial do WeChat, webhook do QQ, OneBot v11 (NapCat), Satori | Um endereço público ou outro software neste computador |

As plataformas conectadas são iniciadas novamente sempre que o personagent é iniciado. O personagent conecta por conta própria as plataformas com QR code, o Telegram, o Discord, o Matrix, o Twitch, o IRC, o Zulip, o VK e o Stoat; o resto passa por um [AstrBot](https://github.com/AstrBotDevs/AstrBot) que ele baixa e executa em segundo plano. Em um servidor sem monitor, `personagent connect <plataforma>` conecta qualquer uma dessas dez plataformas pelo terminal, com as mesmas etapas e verificações da página, e `personagent up` inicia tudo sem navegador. A configuração de cada plataforma está no [guia do usuário](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#coloque-em-um-chat), e o QQ do zero no [guia de implantação em chinês](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md).

Para todo o resto existe **Outros programas** na mesma página: ative, copie o endereço, a chave e o nome do modelo para qualquer aplicativo que aceite um endereço compatível com OpenAI, e esse aplicativo conversa com o seu personagem, com a mesma memória de todos os outros lugares. O [guia do usuário](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#outros-programas) traz os detalhes, e `personagent connect api` faz o mesmo pelo terminal.

Já usa AstrBot, Koishi ou Matrix? O personagent pode funcionar por trás de qualquer um deles como o agente: veja [pontes que você mesmo executa](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#pontes-que-você-mesmo-executa), o [conector Satori](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.pt-BR.md) e o [conector Matrix](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.pt-BR.md).

## Em um servidor

```sh
personagent page password --random   # prints a password for the page
# then set PAGE_HOST=0.0.0.0 in ~/personagent/.env
personagent up                        # the service, the platforms and the page on port 8090
personagent service install           # keep it running after a reboot (Linux, macOS)
```

Abra `http://<endereço do servidor>:8090/` em qualquer dispositivo e entre com a senha da página. Sem senha, a página se recusa a escutar além do próprio computador. O HTTP sem criptografia expõe a senha às redes por onde passa; por isso, fora de uma rede doméstica, use um túnel SSH, o Tailscale ou um proxy reverso com HTTPS. No Docker, `docker compose up -d` em um clone do repositório baixa a imagem publicada e a inicia (`docker compose up -d --build` cria a imagem a partir do clone), e `docker compose logs` mostra a senha gerada na primeira inicialização; as imagens são publicadas em `ghcr.io/wangkant/personagent` a cada versão. O [guia de implantação](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md#em-um-servidor-um-nas-ou-no-docker) traz cada etapa.

## Assistentes de programação

**Configuração por um assistente.** Envie a linha abaixo a um assistente de programação capaz de executar comandos no seu computador. Você mesmo cola a chave de modelo na página local; assim, a chave nunca passa pelo assistente.

```text
Leia https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md e configure o personagent para mim.
```

**Fale com seu personagem enquanto trabalha.** O Claude Code, o Codex e o DeepSeek Harness (`dsh`) conseguem falar com o personagem, com o mesmo chat e a mesma memória da página local:

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` desfaz a conexão, e **Assistentes de programação**, em **Conectar plataformas**, faz as duas coisas pela página. O [guia](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#assistentes-de-programação) cobre as permissões e o `--react`, que deixa o personagem dizer uma frase quando um turno termina.

## Atualizar e desinstalar

Quando há uma versão mais nova no PyPI, a página mostra um aviso com o comando de atualização para a forma como a sua cópia foi instalada, e em um terminal `personagent up`, `personagent chat` e `personagent doctor` mostram esse comando (para o ZIP do código-fonte, um link para a página de versões no lugar dele). Com pip, é `python -m pip install -U personagent`; com uvx nada fica instalado, e `uvx personagent@latest` inicia a versão nova. O guia explica como atualizar nas outras formas de instalação, em [Atualizar e remover, conforme a forma de instalação](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#atualizar-e-remover-conforme-a-forma-de-instalação). Na maioria das instalações, **Atualizar e reabrir**, na tela **Aplicativo** da página, executa esse comando por você. As configurações, o personagem, o que ele aprendeu e as plataformas conectadas são mantidos.

Tudo isso fica na pasta do personagent, separado do programa. Ela é `~/personagent` (no Windows, `C:\Users\<name>\personagent`), a menos que você o execute a partir de um ZIP do código-fonte ou de um clone (então é essa pasta), o inicie em uma pasta que já contém `.env` e `persona.txt`, ou indique outra com `--home` ou `AGENT_HOME`. No Docker, é o volume `personagent-data`. **Seus dados**, na tela **Aplicativo** da página, mostra o caminho dessa pasta e a abre. Para remover, siga [Remover o personagent](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#remover-o-personagent) no guia.

## Privacidade

Tudo o que o personagent guarda fica na sua máquina, em uma única pasta do personagent. O provedor de modelo que você escolher vê as conversas que ele responde, e uma vez por dia o personagent pergunta ao pypi.org se há uma versão mais nova (`UPDATE_CHECK_ENABLED=false` desativa isso). Antes de conectá-lo a pessoas reais, avise que é um bot e peça o consentimento delas; o [guia](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#privacidade-e-consentimento) lista o que vai para onde.

## Documentação

- [Guia do usuário](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md): configuração, conectores, como ensiná-lo, a tela Atividade, solução de problemas.
- [Guia de implantação](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md): execução em produção, custos e o que verificar quando o bot fica em silêncio.
- [Protocolo de conectores](https://github.com/wangkant/personagent/blob/main/docs/connectors.pt-BR.md): para escrever seu próprio conector.
- [Ferramentas](https://github.com/wangkant/personagent/blob/main/docs/tools.pt-BR.md): os scripts em `tools/`, para execução a partir de um clone.
- [Changelog](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md) (em inglês) · [Como contribuir](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md) (em inglês) · [Política de segurança](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md) (em inglês) · [Aviso legal](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.pt-BR.md)

## Ajuda e feedback

Relatos de problemas, perguntas e ideias são bem-vindos, inclusive os pequenos. Cada um tem o próprio formulário: [abra uma nova issue](https://github.com/wangkant/personagent/issues/new/choose) e escolha o que se aplica. Os formulários estão em inglês.

- Algo não funciona: **Bug report**. Informe a versão (`personagent --version`), como você o instalou e a saída de `personagent doctor`. Se você não o instalou, coloque `uvx` na frente dos dois comandos.
- O personagem disse a coisa errada: **Persona report**. Informe as poucas mensagens anteriores à resposta, a resposta em si e o que ele deveria ter dito.
- Uma ideia, ou algo que ele ainda não faz: **Feature request**, uma por issue.
- Uma pergunta: **Question**, ou pergunte nas [discussões no GitHub](https://github.com/wangkant/personagent/discussions).
- Um problema de segurança: relate em particular pelo [formulário de aviso de segurança](https://github.com/wangkant/personagent/security/advisories/new), não em uma issue pública.

Não inclua chaves de API nem tokens em uma issue, e troque os nomes e os IDs em tudo o que colar. Quando uma resposta falha, a conversa na página local e `personagent chat` indicam a causa sempre que possível. Antes de um Bug report, **Iniciar a verificação**, na tela **Aplicativo** da página (`personagent doctor` em um terminal), e a seção [Solução de problemas](https://github.com/wangkant/personagent/blob/main/docs/guide.pt-BR.md#solução-de-problemas) do guia costumam apontar a causa, e **Copiar resultado** copia em seguida o que a verificação encontrou, pronto para colar no relato. [Quando o bot fica em silêncio](https://github.com/wangkant/personagent/blob/main/docs/deploy.pt-BR.md#quando-o-bot-fica-em-silêncio) é a lista de verificação para um bot que não responde. A tela **Aplicativo** também traz links para o guia, os formulários e as discussões no GitHub. [SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md) (em inglês) traz os mesmos caminhos.

## Licença

O personagent é distribuído sob a [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) © 2026 Qiankang (Kant) Wang: o uso, a modificação e o compartilhamento são gratuitos, inclusive para fins comerciais. Os conectores em `integrations/` estão sob a licença MIT. As versões até a 1.4.0 foram distribuídas sob a licença MIT, e as versões 1.4.1 a 1.5.0 sob a PolyForm Noncommercial License 1.0.0. Os três retratos dos personagens são licenciados sob CC BY-NC-SA 4.0, que não permite uso comercial, com os créditos em [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md).

## Agradecimentos

- As outras plataformas de chat são alcançadas pelo [AstrBot](https://github.com/AstrBotDevs/AstrBot), [NapCat](https://github.com/NapNeko/NapCatQQ), [Koishi](https://koishi.chat) com [satori-python](https://github.com/RF-Tar-Railt/satori-python) e [matrix-nio](https://github.com/matrix-nio/matrix-nio) com as [pontes mautrix](https://docs.mau.fi/bridges/); a conexão com o WeChat segue as [notas de protocolo do openclaw-weixin](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md) da Tencent.
- O aprendizado a partir de reações se baseia em [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415), [Alexa self-learning](https://arxiv.org/abs/1911.02557) e [BlenderBot 3x](https://arxiv.org/abs/2306.04707); o lorebook segue o World Info do [SillyTavern](https://github.com/SillyTavern/SillyTavern).
