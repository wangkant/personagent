# personagent を使い始める

[English](start.md) · [简体中文](start.zh-CN.md) · [繁體中文](start.zh-TW.md) · 日本語 · [한국어](start.ko.md) · [Español](start.es.md) · [Français](start.fr.md) · [Deutsch](start.de.md) · [Português (Brasil)](start.pt-BR.md) · [Русский](start.ru.md) · [ガイド全文](guide.ja.md)

## 開く

事前に何かをインストールする必要はありません。インストーラーが自前の Python を用意します。ターミナルに 1 行貼り付けるだけです。

Windows では、Windows キーを押して `PowerShell` と入力し、Enter キーを押してから、次の行を貼り付けます。

```powershell
irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

macOS では「ターミナル」（「アプリケーション > ユーティリティ」内）を、Linux では任意のターミナルを開き、次の行を貼り付けます。

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | sh
```

初回の実行には数分かかります。personagent をインストールして開き、Windows ではデスクトップとスタートメニューに personagent のアイコンを、macOS ではデスクトップに `personagent.command` を、Linux ではアプリケーションメニューに項目を置きます。PyPI や GitHub への接続が遅い場合、インストーラーは自動的に中国本土のミラーを使います。`raw.githubusercontent.com` 自体に接続できない場合は、同じ 2 つのファイルが `https://cdn.jsdelivr.net/gh/wangkant/personagent@main/install.ps1` と `.../install.sh` でも公開されています。更新するには同じ行をもう一度実行し、プログラムを削除するには `uv tool uninstall personagent` を実行します。personagent フォルダーは残ります。

インストーラーの設定は環境変数で指定します。`PERSONAGENT_MIRROR`（`cn` で最初からミラーを使い、`off` で一切使いません）、`PERSONAGENT_VERSION=1.5.0`（最新版ではなく指定したバージョンをインストールします。以前のバージョンに戻すときにも使えます）、`PERSONAGENT_NO_START=1`（最後に personagent を開きません）、`PERSONAGENT_NO_MODIFY_PATH=1`（`PATH` を変更しません）があります。変数は、スクリプトを実行するシェルに渡す必要があります。Windows では先に変数を設定し、macOS と Linux では `curl` の前ではなく `sh` の前に書きます。

```powershell
$env:PERSONAGENT_MIRROR = 'cn'; irm https://raw.githubusercontent.com/wangkant/personagent/main/install.ps1 | iex
```

```sh
curl -LsSf https://raw.githubusercontent.com/wangkant/personagent/main/install.sh | PERSONAGENT_MIRROR=cn sh
```

Python 3.10 以降がすでにインストールされている場合は、代わりに PyPI からインストールすることもできます。

```sh
python -m pip install personagent
personagent
```

macOS と Linux では、コマンドは `python3` です。pip が `externally-managed-environment` と表示する場合は、代わりに上のインストーラーの行、`uv tool install personagent`、または `pipx install personagent` を使ってください。

[uv](https://docs.astral.sh/uv/) があれば、`uvx personagent` で別途インストールせずに実行できます。このページではコマンドを `personagent ...` と書きます。インストールしていない場合は前に `uvx` を付けてください。

Windows では、ページは専用のウィンドウで開きます。macOS と Linux ではブラウザーで開きますが、オプションの依存関係 `app` を入れると、そちらでもウィンドウで開けます。そのためのコマンドは、personagent のインストール方法によって異なります。

- インストーラーの行または `uv tool install` の場合：`uv tool install --python 3.12 "personagent[app]"`。インストーラーの行はこの依存関係なしで personagent をインストールするので、その行で更新したあとは、このコマンドをもう一度実行してください。
- pipx の場合：`pipx inject personagent pywebview`。Linux では `pipx inject personagent "pywebview[qt]"`。
- uvx の場合：毎回 `uvx --from "personagent[app]" personagent` で起動します。
- pip の場合：`python3 -m pip install "personagent[app]"`。

コーディングアシスタントにセットアップを任せることもできます。[setup-for-agents.md](setup-for-agents.md) を読んで personagent をセットアップするよう頼んでください。

Windows では、ソースの ZIP（[最新のリリース](https://github.com/wangkant/personagent/releases/latest)の **Source code (zip)**）をダウンロードして展開し、`start.bat` をダブルクリックする方法もあります。フォルダー内に専用の Python 環境を作り（コンピューターに Python がない場合は先に Python を取得します）、同じページを開きます。初回は、デスクトップとスタートメニューに personagent のアイコンも置きます。展開したフォルダーは personagent フォルダーでもあり、設定、キャラクター、記憶がその中に保存されます。そのまま置いておける場所に展開してください。

クローンから実行する場合は、専用の venv を用意します。`python -m venv .venv` のあと、`.venv/bin/python -m pip install -e .` と `.venv/bin/python -m persona_agent` を実行します。Windows のインタープリターは `.venv\Scripts\python.exe` です。`start.bat` をダブルクリックしてもかまいません。

## サインインしてチャットする

最初は OpenRouter の無料モデルと「温かな聞き手」のキャラクターが選ばれています。**OpenRouter でサインイン** をクリックすると、ブラウザーで OpenRouter のページが開きます。そこでサインインするかアカウントを作成し、アクセスを承認してください。personagent は OpenRouter からキーを受け取り、小さなリクエスト 1 回で確認して保存し、チャットを開きます。キーはこのコンピューターに保存されます。[openrouter.ai/keys](https://openrouter.ai/keys) で削除するまで、このキーは OpenRouter アカウントのクレジットを使用できます。無料モデルにクレジットは不要で、上限は 1 日 50 リクエストです。ブラウザーのウィンドウが開かない場合は、ページに OpenRouter のページへのリンクが表示されます。**キャンセル** で待機をやめられ、10 分以内に承認されなかった試行は期限切れになります。ターミナルでは、`personagent init --terminal` で同じサインインができます。任意のデバイスで開くアドレスが表示され、OpenRouter のページに表示されたコードの入力を求められます。

代わりにキーを貼り付けることもできます。モデルサービスを選び、API キーを貼り付けて **確認してチャットを開始** をクリックします。**API キーを取得** は、選択したサービスのキーのページを開きます。キーの確認のために送る小さなリクエスト 1 回は、有料サービスの場合にのみ料金が発生します。キーが使えるようになると、**詳細設定** のモデル名に、そのサービスが提供するモデルが OpenRouter の無料モデルに印を付けて一覧表示されます。ほかの名前を入力することもできます。**モデル名とアドレス** にはモデル名と API アドレスが、**名前・性格・言語を変更** にはキャラクターの名前、性格、会話に使う言語があります。ページ右上の言語メニューで切り替わるのは、ページ自体の表示言語だけです。

Ollama や LM Studio がすでにこのコンピューターで実行されていてモデルが読み込まれている場合、またはモデルサービスのキーが環境変数（`DEEPSEEK_API_KEY` や `OPENAI_API_KEY` など）に設定済みの場合は、ページのモデルサービスの上にその旨が表示されます。**Ollama を使用** または **このキーを使用** を 1 回クリックするだけで確認が行われ、チャットが始まります。ローカルモデルにはキーが不要で、データがこのコンピューターの外に送られることはありません。

キーはあなたのコンピューターの中に留まります。確認するには **表示** をクリックします。チャットのメッセージは選んだモデルサービスに送られ、そのサービスの通常料金がかかります。

キャラクターはページの中で返信し、スタンプや画像を送った場合はそれもページに表示されます。キャラクターが後から送るメッセージ（自分から話しかけるメッセージなど）は、数秒以内にチャットに表示されます。設定は保存されるので、次回からはすぐチャットに入れます。

セットアップが済むと、**キャラクターと設定** に **ペルソナ** 欄が現れ、キャラクターの元になる文章が入っています。キャラクターの人物像や話し方を書き直して **ペルソナを保存** をクリックします。変更はすぐに反映され、キャラクターが学んだことは残ります。アイデアから始めるには、欄の上でキャラクターを 1 文で説明し、**下書きを作成** をクリックします。Tavern キャラクターカード（PNG、JSON、CHARX）として共有されたキャラクターを取り込むには、欄の下の **キャラクターカードを取り込む** を使います。各部分が何になるかは[ガイド](guide.ja.md#キャラクターカードと下書き)で説明しています。

その下の **その他の機能** で、ウェブ検索、画像の理解、自分から話しかける機能をオンにできます。検索は既定で DuckDuckGo を使います。Tavily のキーがあれば、より安定します。その下の **詳細設定** には、これまで `.env` でしか変更できなかった設定がまとめられています。プラットフォームを連携するまで、**チャット** ビューには短い **はじめに** バーが表示されます。

プラットフォームを連携しなくても使えるビューが、ほかに 2 つあります。**練習** は台本どおりのデモを再生し、練習用のグループチャットを実行します。そこでは、キャラクターが返信する理由や黙る理由を確認できます。**アプリ** はキャラクターが依存するすべてのサービスを確認し、ログを表示するほか、更新、バックアップ、デスクトップアイコンを扱います。

**アクティビティ** は、キャラクターがいるチャット、最近の発言、記憶している内容、学習した内容を表示します。何を学習するかはキャラクター自身が判断し、記憶も自ら最新の状態に保ちます。そこにあなたの対応を待つものはありません。それでも、学習した内容はどれでも取り消すことができ、記憶している内容はどれでも削除または復元できます。

## ほかのプラットフォームに参加させる

1. **プラットフォーム連携** をクリックしてプラットフォームを選びます。連携すると、キャラクターはそのプラットフォームのグループチャットと DM に返信します。
   - **スキャンで連携**：QQ と個人の WeChat。**QR コードを取得** をクリックし、スマートフォンで確認します。
     - QQ：モバイル版 QQ でスキャンします。QQ がボットを作成するか、手持ちのボットを選べるようにし、personagent がそのキーを取得します。[QQ のボットページ](https://q.qq.com/qqbot/openclaw/login.html)で自分でボットを作った場合は、**値の貼り付けで連携** をクリックして AppID と AppSecret を入力します。
     - WeChat：WeChat でスキャンします。WeChat はこの種のボットにグループメッセージを渡さないため、ボットは DM のみです。
   - **いくつかの値を貼り付け**：Telegram（@BotFather のトークン）、Discord（ボットトークン。Message Content Intent をオンにしておきます）、KOOK、Feishu、DingTalk、Slack、WeCom AI ボット、Mattermost、Misskey、Matrix、Twitch、IRC、Zulip、VK、Stoat。どの値をプラットフォームのコンソールからコピーするかは、ページに表示されます。それ以外は既定値を使います。Twitch では、リンクからサインインを承認する操作も必要です。
   - **上級**：WeCom アプリ、WeChat 公式アカウント、QQ の Webhook には、コールバックポートに転送する公開アドレスが必要です。OneBot v11（NapCat）と Satori には、このコンピューターで動く別のソフトウェアが必要です。
2. personagent は QQ、WeChat、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat と直接連携します。ほかのプラットフォームはサードパーティのブリッジである AstrBot を経由します。そのいずれかと初めて連携するとき、personagent は AstrBot と別の Python 3.12 ランタイムをダウンロードするので、終わるまでページを開いたままにしてください。その後 AstrBot はバックグラウンドで動き、ログインするダッシュボードはありません。
3. personagent は保存する前に、認証情報をプラットフォームに確認します。プラットフォームに拒否された場合はページに表示され、何も保存されません。
4. 連携中のプラットフォームは **プラットフォーム連携** の上部に一覧で表示され、そこから設定し直したり連携を解除したりできます。
5. Open WebUI、SillyTavern、スクリプトなど、OpenAI 互換のアドレスを入力できるその他のソフトウェアでは、**プラットフォーム連携** の下部にある **その他のソフトウェア** を有効にし、そのアドレス、キー、モデルを相手のアプリにコピーします。詳しくは[ガイド全文](guide.ja.md#その他のソフトウェア)で説明しています。
6. ページを使わない場合（たとえばディスプレイのないサーバー）は、ターミナルで `personagent connect <platform>` を実行すると、QQ、WeChat、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat と同じ手順と確認で連携できます。`personagent connect` だけを実行すると、これらが一覧表示されます。このコマンドは[ガイド全文](guide.ja.md#ターミナルでプラットフォームと連携する)で説明しています。

QQ ボットを探すには、モバイル版 QQ で「連絡先 → ボット」を開きます。DM でチャットするか、自分が所有するグループに追加します。この方法は QQ 公式のボットプラットフォームを使うので、個人の QQ アカウントも追加のソフトウェアも要りません。ボットの行き先は QQ が決めます。ボットが認証されるまでは、管理者が所有するグループにしか参加できません。サンドボックスの設定は不要です。グループのオーナーがそのグループのボットのプロフィールですべてのメッセージの受信をオンにしない限り、グループでは自分を @ したメッセージだけが見えます。認証などアカウント側のことは [QQ のボットガイド](https://bot.q.qq.com/wiki/bot_new_product-intro/)に書かれています。

QR コードの期限が切れたら、新しいものを取得してください。ダウンロードに失敗したら、モデルの設定をやり直さずに再試行できます。プラットフォームを連携しても、キャラクターが応答するようになるのはそのプラットフォームのグループと DM だけで、ほかのプラットフォームでの応答範囲は変わりません。LINE は提供していません。AstrBot が LINE のコールバックを受け取れるのはダッシュボード経由だけで、personagent はダッシュボードを動かさないためです。

## 次回

personagent をもう一度開きます。設定は保持されており、連携中のプラットフォームは自動的に再開します。すでに動いていれば、開き直すとそのウィンドウが前面に戻ります。使っている間は開いたままにしてください。**終了** をクリックしてもウィンドウを閉じても、起動したプロセスは一緒に止まります。クラッシュで残ったものは次の起動時に止められます。Windows では、`personagent shortcut` でデスクトップとスタートメニューにアイコンを置けます。そこからならターミナルなしで開けます。同じく Windows では、アプリビューの **バックグラウンドで実行** を使うと、ウィンドウを閉じても personagent が通知領域にアイコンとして常駐し、キャラクターは応答を続けます。

設定（`.env`）、キャラクター（`persona.txt`）、記憶、プラットフォームのログイン情報は、1 つの personagent フォルダーに保存されます。インストーラー、pip、pipx、uv、uvx のどれでインストールしても、それはユーザーフォルダーにある `personagent` フォルダー、つまり `~/personagent`（Windows では `C:\Users\<ユーザー名>\personagent`）です。ソースの ZIP やクローンから実行している場合は、そのフォルダー自体が使われ、Docker イメージではボリューム `personagent-data` が使われます。`--home DIR` または `AGENT_HOME` で別のフォルダーを指定できます。また、`.env` と `persona.txt` の両方がすでにあるフォルダーで personagent を起動すると、`~/personagent` ではなくそのフォルダーが使われます。アプリビューの **データ** からこのフォルダーを開けます。正確な順序は[ガイド全文](guide.ja.md#インストールと-personagent-フォルダー)にあります。

PyPI に新しいバージョンが出ると、**チャット** ビューにリリースノートへのリンクと、このインストールの方法に合った更新コマンドが表示されます。ソースの ZIP から展開した場合は、代わりにリリースページから新しいソースをダウンロードするリンクが出ます。ほとんどのインストールでは、アプリビューの **更新して再起動** で更新をインストールできます。personagent が pypi.org に問い合わせるのは多くても 1 日 1 回で、リクエストに含まれるのはバージョン番号だけです。確認をオフにするには、`.env` に `UPDATE_CHECK_ENABLED=false` と設定します。

ソースの ZIP から展開した場合の更新は、personagent を終了し、新しい ZIP の中にあるフォルダーの中身を元のフォルダーに上書きコピーしてから、`start.bat` でもう一度起動します。`.env`、`persona.txt`、`runtime/`、`platforms/`、`backups/` は ZIP に含まれないので、設定、キャラクター、記憶、プラットフォームのログイン情報は残ります。`data/` の中で変更したファイルは同梱のファイルで置き換えられるので、先に別の場所へコピーしておいてください。

## ターミナルで使う

ページでできることは、ターミナルからも行えます。

- `personagent init --terminal` は、ページと同じセットアップの質問をターミナルで行います。
- `personagent chat` はキャラクターとの練習用グループチャットで、`personagent chat --dm` にすると 1 対 1 のチャットになります。ここで学習した内容は、本番のキャラクターとは別に保存されます。
- `personagent demo` は台本どおりのデモを再生します。キーは不要です。
- `personagent doctor` は、セットアップと、依存するすべてのサービスを確認します。うまく動かないときは、まずこれを実行してください。

`personagent start --terminal` はページの代わりにターミナルにメニューを表示します。`personagent up`、`run`、`connect` は、サーバー上など、ページなしで動かすためのコマンドです。どのコマンドでも、既存の `.env`、編集したペルソナ、学習した記憶は保たれます。すべてのコマンドとほかのプラットフォームについては[ガイド全文](guide.ja.md#ターミナルコマンド)を参照してください。

## 質問と不具合の報告

うまく動かないときは、ページで **アプリ** を開いて **チェックを実行** をクリックするか、ターミナルで `personagent doctor` を実行してください。よくある原因はガイドの[トラブルシューティング](guide.ja.md#トラブルシューティング)にあります。質問や報告をするには、[新しい issue](https://github.com/wangkant/personagent/issues/new/choose) を開き、4 つのフォームから 1 つを選んでください。**Question**（質問）、**Bug report**（動かない）、**Persona report**（キャラクターが言うべきでないことを言った）、**Feature request**（機能の要望）があります。
