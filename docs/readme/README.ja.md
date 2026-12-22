<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/assets/personagent-cover.webp" alt="personagent" width="100%">
</p>

<h3 align="center">お使いのすべてのプラットフォームで、人のようにふるまうエージェントです。<br>独自のキャラクターを持ち、記憶し、話した相手から学び、いつ発言するかを自分で判断します。</h3>

<p align="center">
  <a href="https://pypi.org/project/personagent/"><img src="https://img.shields.io/pypi/v/personagent?style=flat-square&label=PyPI&labelColor=24292f&color=0969da&cacheSeconds=3600" alt="PyPI"></a>
  <a href="https://github.com/wangkant/personagent/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/wangkant/personagent/ci.yml?branch=main&style=flat-square&label=CI&labelColor=24292f" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-0969da?style=flat-square&labelColor=24292f" alt="Python 3.10–3.14"></a>
  <a href="https://github.com/wangkant/personagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-0969da?style=flat-square&labelColor=24292f" alt="ライセンス：Apache 2.0"></a>
</p>

<p align="center"><a href="https://github.com/wangkant/personagent/blob/main/README.md">English</a> · <a href="https://github.com/wangkant/personagent/blob/main/README.zh-CN.md">简体中文</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.zh-TW.md">繁體中文</a> · <strong>日本語</strong> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ko.md">한국어</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.es.md">Español</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.fr.md">Français</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.de.md">Deutsch</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.pt-BR.md">Português</a> · <a href="https://github.com/wangkant/personagent/blob/main/docs/readme/README.ru.md">Русский</a></p>

*これは英語版 README の翻訳です。基準となるのは英語版で、こちらより新しい場合があります。*

personagent はあなた自身のコンピューターで動き、保存する内容はすべてそのコンピューターに残ります。QQ、WeChat、Telegram、Discord とさらに 18 のプラットフォームのグループチャットと DM（ダイレクトメッセージ）、あなたのコンピューター上のウィンドウ、Claude Code や Codex などのコーディングアシスタントなど、普段使っている場所ならどこでも動きます。キャラクターは選ぶことも自分で書くこともでき、OpenAI 互換の任意のモデルで動作します。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/chat.jpg" alt="ローカルページのチャット。会話は例。キャラクターは短いメッセージに分けて答え、相手が食べないものを覚えている。サイドバーの一番上にキャラクターがあり、その下に「アクティビティ」「プラットフォーム連携」「練習」、下部に「アプリ」「キャラクターと設定」「終了」が並んでいる" width="960">
</p>

<p align="center"><em>ローカルページのチャットです。会話は例として示しています。</em></p>

## personagent を選ぶ理由

<table>
<tr>
<td width="220" valign="top"><strong>独自のキャラクターを持っています。</strong></td>
<td valign="top">
既成のキャラクターが 7 つあります。そのうち DeepSeekちゃん、GPTちゃん、Claudeちゃんの 3 つは、コミュニティですでに描かれてきたキャラクターです。立ち絵はまばたきし、考え、話します。<br>
ペルソナはいつでも書き直せます。キャラクターが学んだことは残ります。<br>
Tavern キャラクターカードを 1 つのファイルとして取り込むことも、キャラクターを 1 文で説明してペルソナの下書きを作らせることもできます。自分のキャラクターは、共有用のカードとして保存できます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>人のように話します。</strong></td>
<td valign="top">
人がチャットで書くように書きます。会話で使われている言語で、短く平易な文を使い、箇条書きや見出し、アシスタント風の決まり文句は使いません。知らないことは知らないと言います。<br>
ほとんどのプラットフォームでは、返信は短いメッセージに分けて届き、メッセージの間には入力にかかる程度の間が置かれます。Telegram、Discord、Matrix では入力中の表示も出ます。<br>
送られてきたスタンプを集めて場面に合うときに使い、深夜は呼ばれないかぎり会話にほとんど加わりません。<br>
有効にすると、長く静かな時間が続いたあとに自分から話しかけ、話題に出た予定についてあとから尋ねます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>記憶します。</strong></td>
<td valign="top">
チャットごとに独立した記憶を持ちます。再起動しても失われない最近のメッセージ、これまでの会話の要約、日付付きの出来事、人についてのメモで、これらを自ら最新の状態に保ちます。<br>
要約、出来事、メモはアクティビティビューに一覧表示され、どの項目も削除または復元できます。<br>
キャラクターが認識したパスワード、ワンタイムコード、銀行カードの番号、中国の身分証番号が、メモとして保存されることはありません。ただし、メッセージ自体はそのチャットの記録に残り、設定を変えないかぎり 30 日間保持されます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>確かな訂正から学びます。</strong></td>
<td valign="top">
訂正で教わったこと（たとえば、グループでトレーニングジムを何と呼んでいるか）は、そのチャットでのその後のすべての返信に反映されます。<br>
荒らしや通りすがりの人が学習し直させることはできません。<br>
反応だけでは判断できない変更は、キャラクターが自分で判断し、その理由を記録します。誰かが承認する必要はありません。<br>
すべての変更は記録され、どれでも元に戻せます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>黙るべきときを心得ています。</strong></td>
<td valign="top">
グループでは、呼ばれれば答えます。それ以外のときは、人ならここで口を挟むかをモデルが判断します。<br>
メッセージが立て続けに届いても、返信は 1 回です。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>すべてのプラットフォームと連携します。</strong></td>
<td valign="top">
22 のチャットプラットフォームを 1 つのページから、スマートフォンでのスキャンかいくつかの値を貼り付けるだけで連携できます。その多くはグループチャットにも DM にも対応します。<br>
連携したプラットフォームでは、あなたが承認したチャットにだけ返信します。知らない人には短いコードが届き、あなたはそれをページで承認します。そこで <strong>自分です</strong> を選ぶと、あなたが管理者にもなります。<br>
同じエージェントが、あなたのコンピューター上のウィンドウでも、Claude Code、Codex、DeepSeek Harness の中でも応答します。<br>
Open WebUI や SillyTavern など、OpenAI 互換のアドレスを入力できるソフトウェアからも、同じキャラクターと会話できます。<br>
その他のプラットフォームは、AstrBot、Koishi、Matrix のブリッジ、または自分で書くコネクターを通じて追加できます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>お手持ちの環境で動作します。</strong></td>
<td valign="top">
OpenAI 互換の任意のモデルを使えます。OpenRouter の無料モデル、有料サービス、または Ollama で自分のコンピューター上で動かすモデルです。<br>
何もインストールされていないコンピューターでも、1 行で自前の Python ごとインストールできます。ページの表示は英語、中国語、ほか 8 つの言語から選べ、ブラウザーで OpenRouter にサインインするか、モデルのキーを 1 つ貼り付ければチャットを始められます。Ollama や LM Studio がすでに動いていれば、クリック 1 回で始められます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>調べものをします。</strong></td>
<td valign="top">
確認が必要なことをメッセージで尋ねられると、返信する前にウェブを検索します。キーは不要です。Tavily のキーがあれば、検索がより安定します。<br>
検索やツールから何も得られなかったときは、そのことがキャラクターに伝えられます。そのため、知っているかのように答えるのではなく、確認できなかったと言えます。<br>
MCP サーバーの README にあるブロックを貼り付けると、キャラクターはそのサーバーのツールを通じて調べものや操作ができます。1 回の返信につき 1 つのツールを使い、自分の口調で答えます。<br>
各ツールにはスイッチがあり、使用のきっかけにできる人を選べます。あなただけか、キャラクターが返信するすべての人です。サーバーが破壊的と示しているツールは、あなただけが使用のきっかけにできます。
</td>
</tr>
<tr>
<td width="220" valign="top"><strong>必要な場所で動きます。</strong></td>
<td valign="top">
自分のコンピューターのウィンドウでも、サーバー、NAS、Docker でも動き、<code>personagent service install</code> で動かし続けられます。<br>
ページのパスワードを設定すれば、同じページをスマートフォンや別のコンピューターからサインインして開けます。
</td>
</tr>
</table>

チャットで頼めば、覚えることも忘れることもできます（ノヴァは既定のキャラクターの名前です）：`ノヴァ、覚えて：ケイはベジタリアン`、`ノヴァ、ベジタリアンのこと忘れて`（[記憶コマンド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#記憶コマンド)）。何をどのくらいの期間保持するかは、ガイドの[記憶](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#記憶)の節に記載しています。

## はじめに

事前に何かをインストールする必要はありません。ターミナルに 1 行貼り付けるだけです。

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS と Linux：

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

インストーラーは自前の Python を用意し、personagent をインストールして開きます。Windows ではデスクトップにアイコンも作成します。PyPI や GitHub への接続が遅い場合は、自動的に中国本土のミラーに切り替えます。もう一度実行すると personagent を更新します。

Python 3.10 以降がすでにインストールされている場合は、`python -m pip install personagent` のあとに `personagent` を実行しても同じです。[uv](https://docs.astral.sh/uv/) があれば、`uvx personagent` で個別のインストールなしに実行できます。macOS と Linux では、コマンドはたいてい `python3` です。pip が `externally-managed-environment` と表示して拒否する場合は、代わりに `uvx personagent`、`uv tool install personagent`、`pipx install personagent` のいずれかを使ってください。Windows では、ソースの ZIP をダウンロードして `start.bat` をダブルクリックする方法もあります。コンピューターに Python がない場合は、`start.bat` が Python も取得します。

Windows では専用のウィンドウで開き、macOS と Linux ではブラウザーで開きます。初回は、ページの表示言語、キャラクター、モデルを 3 つの手順で尋ねられます。最後の手順で **OpenRouter でサインイン** を押してブラウザーで承認するか、モデルの API キーを貼り付けて **確認してチャットを開始** をクリックします。最初から選ばれている OpenRouter の無料モデルにもアカウントかキーが必要ですが、どちらも無料です。`personagent demo` はキーなしで、台本どおりの 3 つの場面を再生します。[はじめに](https://github.com/wangkant/personagent/blob/main/docs/start.ja.md)では、ページを画面ごとに説明しています。

ページを使わずに、ターミナルでセットアップして試すこともできます。`personagent init --terminal` は、セットアップの質問をターミナルで行います。`personagent chat` はキャラクターとの練習用チャットで、既定では模擬グループチャット、`--dm` を付けると 1 対 1 になります。そこで学んだことは、実際のチャットとは別に保存されます。うまく動かないときは、`personagent doctor` でセットアップを確認できます。インストールしていない場合は、各コマンドの前に `uvx` を付けてください。すべてのコマンドはガイドの[ターミナルコマンド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#ターミナルコマンド)にあります。

personagent 自体は無料です。料金は、選んだモデルサービスに、そのサービスの料金で支払います。1 件のメッセージで複数回のモデルリクエストが発生することがあります。返信のほかに、グループで発言するかどうかの判断、返信がどう受け止められたかの判断、記憶の整理を行うことがあるためです。OpenRouter の無料モデルは 1 日 50 リクエストまで使え、無料のプロバイダーの中には受け取った内容を保持するところもあります。Ollama ならキーなしで自分のコンピューター上でモデルを動かせます。

## プラットフォームを連携する

ローカルページで **プラットフォーム連携** を開きます。

<p align="center">
  <img src="https://raw.githubusercontent.com/wangkant/personagent/main/docs/welcome.jpg" alt="ローカルページの「プラットフォーム連携」画面。スキャンまたはいくつかの値の貼り付けで連携できるプラットフォーム、折りたたまれた上級のプラットフォーム、参加できるコーディングアシスタントが表示されている" width="960">
</p>

| ページ上の表示 | プラットフォーム | 必要なもの |
|---|---|---|
| スキャンで連携 | QQ、個人 WeChat | スマートフォン。WeChat のボットは DM のみ |
| いくつかの値を貼り付け | Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat、KOOK、Feishu/Lark、DingTalk、Slack、WeCom AI ボット、Mattermost、Misskey | プラットフォームのコンソールで取得する値。どの値かはページに表示されます |
| 上級 | WeCom アプリ、WeChat 公式アカウント、QQ（Webhook）、OneBot v11（NapCat）、Satori | 公開アドレス、またはこのコンピューター上の他のソフトウェア |

連携中のプラットフォームは personagent を起動するたびに再び起動します。スキャンで連携するプラットフォームと Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat とは personagent が直接連携し、それ以外は personagent がダウンロードしてバックグラウンドで動かす [AstrBot](https://github.com/AstrBotDevs/AstrBot) を経由します。ディスプレイのないサーバーでは、personagent が直接連携するこれらのプラットフォームと、ターミナルから `personagent connect <platform>` を使ってページと同じ手順と確認で連携でき、`personagent up` でブラウザーなしですべてを起動できます。プラットフォームごとの設定方法は[ユーザーガイド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#チャットに入れる)に、QQ をゼロから連携する詳しい手順は、[中国語版のデプロイガイド](https://github.com/wangkant/personagent/blob/main/docs/deploy.zh-CN.md)にのみ掲載しています。

それ以外のものには、同じページの **その他のソフトウェア** があります。有効にして、アドレス、キー、モデル名を OpenAI 互換のアドレスを入力できるアプリにコピーすれば、そのアプリからキャラクターと会話でき、記憶もほかの場所と共通です。詳しくは[ガイド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#その他のソフトウェア)を参照してください。ターミナルからは `personagent connect api` で同じ操作ができます。

すでに AstrBot、Koishi、Matrix を運用している場合は、personagent をその背後でエージェントとして動かすことができます。[自分で動かすブリッジ](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#自分で動かすブリッジ)、[Satori コネクター](https://github.com/wangkant/personagent/blob/main/integrations/satori/README.ja.md)、[Matrix コネクター](https://github.com/wangkant/personagent/blob/main/integrations/matrix/README.ja.md)を参照してください。

## サーバーで動かす

```sh
personagent page password --random   # ページのパスワードを表示
# 次に、~/personagent/.env で PAGE_HOST=0.0.0.0 を設定
personagent up                        # サービス、プラットフォーム、ページ（ポート 8090）を起動
personagent service install           # 再起動後も動かし続ける（Linux、macOS）
```

任意のデバイスで `http://<サーバーのアドレス>:8090/` を開き、ページのパスワードでサインインします。パスワードがないと、ページはこのコンピューターの外に向けて待ち受けません。暗号化されていない HTTP では、通過するネットワークにパスワードが見えてしまうため、家庭内のネットワークの外では SSH トンネル、Tailscale、または HTTPS のリバースプロキシを使ってください。Docker では、リポジトリのクローンで `docker compose up -d` を実行すると公開済みのイメージを取得して起動し（`docker compose up -d --build` ならクローンからビルドします）、`docker compose logs` に初回起動時に作られたパスワードが表示されます。イメージはリリースごとに `ghcr.io/wangkant/personagent` で公開されます。各手順は[デプロイガイド](https://github.com/wangkant/personagent/blob/main/docs/deploy.ja.md#サーバーnasdocker-で動かす)にあります。

## コーディングアシスタント

**セットアップを任せる。** あなたのコンピューターでコマンドを実行できるコーディングアシスタントに、下の 1 行を渡してください。モデルのキーはローカルページにあなた自身が貼り付けるので、キーがコーディングアシスタントを経由することはありません。

```text
https://raw.githubusercontent.com/wangkant/personagent/main/docs/setup-for-agents.md を読んで、personagent をセットアップしてください。
```

**作業しながらキャラクターと話す。** Claude Code、Codex、DeepSeek Harness（`dsh`）から、ローカルページと同じチャットと記憶でキャラクターに話しかけられます。

```bash
personagent connect claude-code
personagent connect codex
personagent connect dsh
```

`--remove` で元に戻せます。**プラットフォーム連携** の **コーディングアシスタント** を使えば、どちらの操作もページから行えます。権限と、ターンの終わりにキャラクターがコメントできるようにする `--react` については、[ガイド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#コーディングアシスタント)で説明しています。

## アップデートとアンインストール

PyPI に新しいバージョンが出ると、ページに通知と、インストール方法に合ったアップデートコマンドが表示されます。ターミナルでは `personagent up`、`personagent chat`、`personagent doctor` が同じコマンドを表示します（ソースの ZIP の場合は、代わりにリリースページへのリンクを表示します）。pip の場合は `python -m pip install -U personagent` です。uvx の場合は何もインストールされていないので、`uvx personagent@latest` で新しいバージョンが起動します。ほかのインストール方法での更新のしかたは、ガイドの[インストール方法ごとの更新と削除](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#インストール方法ごとの更新と削除)にあります。ほとんどのインストールでは、ページのアプリビューにある **更新して再起動** がこのコマンドを代わりに実行します。設定、キャラクター、学習内容、連携中のプラットフォームはそのまま引き継がれます。

これらはすべて、プログラムとは別に personagent フォルダーに保存されています。personagent フォルダーは `~/personagent`（Windows では `C:\Users\<name>\personagent`）です。ただし、ソースの ZIP やクローンから実行する場合はそのフォルダー、`.env` と `persona.txt` がすでにあるフォルダーで起動した場合はそのフォルダー、`--home` または `AGENT_HOME` で指定した場合は指定したフォルダーになります。Docker では `personagent-data` ボリュームです。ページのアプリビューにある **データ** にこのフォルダーのパスが表示され、そこから開けます。削除するには、ガイドの[personagent を削除する](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#personagent-を削除する)に従ってください。

## プライバシー

personagent が保存するものはすべて、あなたのマシン上の 1 つの personagent フォルダーに置かれます。選んだモデルプロバイダーは、自分が応答する会話を見ることになります。また personagent は 1 日に 1 回、新しいバージョンが出ていないか pypi.org に問い合わせます（`UPDATE_CHECK_ENABLED=false` で止められます）。実在の人がいるチャットと連携する前に、ボットであることを伝えて同意を得てください。何がどこに送られるかは[ガイド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#プライバシーと同意)に記載しています。

## ドキュメント

- [ユーザーガイド](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md)：設定、コネクター、教え方、アクティビティビュー、トラブルシューティング。
- [デプロイガイド](https://github.com/wangkant/personagent/blob/main/docs/deploy.ja.md)：本番運用、コスト、ボットが黙ってしまったときの確認事項。
- [コネクタープロトコル](https://github.com/wangkant/personagent/blob/main/docs/connectors.ja.md)：独自のコネクターを書くためのものです。
- [ツール](https://github.com/wangkant/personagent/blob/main/docs/tools.ja.md)：`tools/` 内のスクリプト。クローンから実行するためのものです。
- [変更履歴](https://github.com/wangkant/personagent/blob/main/CHANGELOG.md)（英語） · [コントリビューション](https://github.com/wangkant/personagent/blob/main/.github/CONTRIBUTING.md)（英語） · [セキュリティポリシー](https://github.com/wangkant/personagent/blob/main/.github/SECURITY.md)（英語） · [免責事項](https://github.com/wangkant/personagent/blob/main/docs/DISCLAIMER.ja.md)

## ヘルプとフィードバック

不具合の報告、質問、アイデアを歓迎します。小さなものでもかまいません。それぞれに専用のフォームがあります。[新しい issue を作成](https://github.com/wangkant/personagent/issues/new/choose)して、合うものを選んでください。フォームは英語です。

- うまく動かない：**Bug report**。バージョン（`personagent --version`）、インストール方法、`personagent doctor` の出力を書いてください。インストールしていない場合は、どちらのコマンドも前に `uvx` を付けてください。
- 返信の内容がおかしい：**Persona report**。返信の前の数件のメッセージ、返信そのもの、本来どう言うべきだったかを書いてください。
- アイデアや、まだできないこと：**Feature request**。issue 1 件につき 1 つにしてください。
- 質問：**Question**。[ディスカッション](https://github.com/wangkant/personagent/discussions)で尋ねることもできます。
- セキュリティの問題：公開の issue には書かず、[アドバイザリのフォーム](https://github.com/wangkant/personagent/security/advisories/new)から非公開で報告してください。

issue には API キーやトークンを書かず、貼り付ける内容に含まれる名前や ID は書き換えてください。返信に失敗したときは、可能な場合、ローカルページのチャットと `personagent chat` に原因が表示されます。Bug report の前に、ページのアプリビューにある **チェックを実行**（ターミナルでは `personagent doctor`）と、ガイドの[トラブルシューティング](https://github.com/wangkant/personagent/blob/main/docs/guide.ja.md#トラブルシューティング)を試すと、原因が分かることがよくあります。そのあと **結果をコピー** を押すと、チェックの結果がコピーされ、そのまま報告に貼り付けられます。ボットが返信しないときの確認項目は[ボットが黙ったとき](https://github.com/wangkant/personagent/blob/main/docs/deploy.ja.md#ボットが黙ったとき)にあります。アプリビューには、ガイド、フォーム、ディスカッションへのリンクもあります。同じ窓口は [SUPPORT.md](https://github.com/wangkant/personagent/blob/main/.github/SUPPORT.md)（英語）にもまとめてあります。

## ライセンス

personagent は [Apache License 2.0](https://github.com/wangkant/personagent/blob/main/LICENSE) で公開されています（© 2026 Qiankang (Kant) Wang）。商用目的を含め、無料で利用・改変・共有できます。`integrations/` 以下のコネクターは MIT ライセンスです。1.4.0 以前のバージョンは MIT ライセンスで、1.4.1 から 1.5.0 までは PolyForm Noncommercial License 1.0.0 で公開されました。3 枚のキャラクターの立ち絵は CC BY-NC-SA 4.0 でライセンスされており、商用目的では利用できません。クレジットは [persona_agent/static/characters/LICENSE.md](https://github.com/wangkant/personagent/blob/main/persona_agent/static/characters/LICENSE.md) にあります。

## 謝辞

- ほかのチャットプラットフォームへは、[AstrBot](https://github.com/AstrBotDevs/AstrBot)、[NapCat](https://github.com/NapNeko/NapCatQQ)、[Koishi](https://koishi.chat) と [satori-python](https://github.com/RF-Tar-Railt/satori-python)、そして [matrix-nio](https://github.com/matrix-nio/matrix-nio) と [mautrix ブリッジ](https://docs.mau.fi/bridges/)を通じて接続しています。WeChat との接続は Tencent の [openclaw-weixin プロトコルノート](https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md)に従っています。
- 反応からの学習は [Self-Feeding Chatbot](https://arxiv.org/abs/1901.05415)、[Alexa self-learning](https://arxiv.org/abs/1911.02557)、[BlenderBot 3x](https://arxiv.org/abs/2306.04707) を参考にしています。ロアブックは [SillyTavern](https://github.com/SillyTavern/SillyTavern) の World Info にならっています。
