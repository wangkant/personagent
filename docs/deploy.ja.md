# デプロイガイド

[English](deploy.md) | [简体中文](deploy.zh-CN.md) | [繁體中文](deploy.zh-TW.md) | 日本語 | [한국어](deploy.ko.md) | [Español](deploy.es.md) | [Français](deploy.fr.md) | [Deutsch](deploy.de.md) | [Português (Brasil)](deploy.pt-BR.md) | [Русский](deploy.ru.md)

このページでは、サーバー、NAS、Docker など、ウィンドウのない環境で personagent を動かす方法と、すべての設定を説明します。インストールと普段の使い方は、[ユーザーガイド](guide.ja.md)を参照してください。

<a id="動く最短の設定"></a><a id="実行する"></a>

## 起動方法

| コマンド | 動作する内容 |
|---|---|
| `personagent` | ページ、キャラクター、連携済みのプラットフォーム。ページはアプリのウィンドウまたはブラウザーに表示され、閉じるまで動作します。 |
| `personagent start --no-browser` | 同じ内容で、ウィンドウやブラウザーを開かずに、ページのリンクを表示します |
| `personagent up` | キャラクターと連携済みのプラットフォーム（ページなし）。`PAGE_HOST`、`PAGE_PORT`、`PAGE_PASSWORD` のいずれかを設定するか、`--page` を付けると、ページも提供します。 |
| `personagent run` | キャラクターのみ。自分で動かす[コネクター](connectors.ja.md)は、このコマンドと `up` のどちらでも使用できます。 |
| `personagent doctor` | 設定、ページ、モデル、その他のサービスの確認 |

- **personagent フォルダー：** 設定（`.env`）、キャラクター、`platforms/`（ログイン情報）、`runtime/`（記憶とログ）など、すべてが 1 つのフォルダーに保存されます。既定では `~/personagent`、Docker では `/data` です。`--home DIR` または `AGENT_HOME` で別のフォルダーを指定できます。複数のキャラクターを動かす場合は、キャラクターごとに別のフォルダーを使用してください。フォルダーには書き込み権限が必要です。1 つのフォルダーを同時に使用できる personagent は 1 つだけです。
- **ログ：** personagent フォルダーの `runtime/desktop/` に、`agent.log`、`direct.log`（personagent が直接接続するプラットフォーム）、`astrbot.log`（その他のプラットフォーム）、`service.log` があります。
- **設定：** ページとターミナルのコマンドは、設定を `.env` に書き込みます。手動で変更した場合は、再起動後に反映されます。`PAGE_` で始まる設定と `personagent run` では、環境変数が優先されます。ページ、`personagent up`、Docker から起動したキャラクターでは、`.env` にある設定が、空欄のものも含めて優先されます。personagent フォルダーのその他の内容は、[personagent フォルダーのファイル](#personagent-フォルダーのファイル)を参照してください。

## サーバー、NAS、Docker で動かす

<a id="サーバーにゼロから"></a>

### サーバーにセットアップする

1. [personagent をインストール](guide.ja.md#インストールと初回起動)します。1 行のインストーラーは SSH 経由でも使用できます。インストール後、新しいターミナルを開くか、ログインし直します。
2. ページのパスワードを設定します。パスワードは 2 回入力します。入力内容は表示されず、ハッシュとして保存されます。

   ```
   personagent page password
   ```

   `personagent page password --random` を実行すると、パスワードが生成され、一度だけ表示されます。
3. 他のデバイスからページにアクセスできるようにします。personagent フォルダーの `.env` に次の行を追加します。

   ```
   PAGE_HOST=0.0.0.0
   ```

4. `personagent up` を実行します。他のデバイス用のアドレスが表示されます。`PAGE_PORT` を設定していない場合、ポートは 8090 です。
5. 別のデバイスでこのアドレスを開いてサインインし、キャラクターの選択、モデルへの接続、プラットフォームとの連携を行います。QR コードはページに表示されます。
6. Ctrl+C で停止し、`personagent service install` を実行します。すぐに起動し、以後は再起動のたびに自動的に起動します。[動かし続ける](#動かし続ける)を参照してください。

プラットフォームとは、ターミナルからも連携できます。例：`personagent connect telegram`。QQ と WeChat では、ターミナルに QR コードが表示されます。`personagent connect` を名前なしで実行すると、プラットフォームの一覧が表示されます。personagent がすでに動作している場合は、連携した後に再起動してください。サービスの場合は `personagent service restart` を実行します。ブラウザーを使わない場合は、`personagent init --terminal` でモデルとキャラクターを設定できます。スクリプトでは次のように実行します。

```
personagent init --no-input --provider deepseek --key-env MY_KEY --name Nova --persona dry-wit
personagent connect telegram --no-input --telegram-token TOKEN
```

指定できる値は、`personagent init --help` と `personagent connect --help` で確認できます。

### 別のデバイスからページを開く

| 設定 | 意味 |
|---|---|
| `PAGE_HOST` | ページが待ち受ける場所。空欄：このコンピューターのみ。`0.0.0.0` または `::`：すべてのネットワーク。このコンピューターのアドレスの 1 つ：そのネットワークとこのコンピューター |
| `PAGE_PORT` | 空欄の場合、このコンピューターのみのときは空いているポート、他のデバイスにも公開するときは 8090 |
| `PAGE_PASSWORD` | 12 文字以上で、5 種類以上の文字が必要です。`personagent page password` は、ハッシュだけを保存します。 |
| `PAGE_ALLOWED_HOSTS` | ページが応答するホスト名（`nas.local` など）。カンマで区切ります。数字のアドレスと、このコンピューターの名前は常に使用できます。 |

- personagent を実行しているコンピューターでは、**設定 > アクセス権 > 他のデバイス** で、ファイルを編集せずに同じ設定ができます。パスワードを設定すると、すぐに他のデバイスからページを開けるようになり、アドレスとサインイン中のデバイスの一覧が表示されます。
- パスワードがないか、条件を満たしていない場合、他のデバイス向けのページは起動しません。`personagent doctor` にもその内容が表示されます。
- サインインの有効期間は 7 日です。**サインアウト**、パスワードの変更、再起動でも終了します。15 分以内に 5 回パスワードを間違えたアドレスは、15 分間サインインできません。
- personagent を実行しているコンピューターでは、トークン付きのリンクから、パスワードなしでページを開けます。
- フォルダーの表示、デスクトップアイコンの作成、Windows 起動時の自動起動、終了、更新など、personagent を実行しているコンピューターに対する操作は、他のデバイスからは使用できません。バックアップの保存、復元、**すべて削除** は使用でき、ファイルはそのコンピューターに保存されます。復元しても、アクセスの許可とパスワードは、バックアップの内容ではなく、そのコンピューターの現在の設定が維持されます。

### ページに安全にアクセスする

ページは暗号化されていない HTTP で通信するため、自分で管理していないネットワークでは、パスワードが通信の途中で読み取られるおそれがあります。次のいずれかを使用してください。

- **SSH トンネル：** `PAGE_HOST` は空欄のまま、`PAGE_PORT=8090` を設定して `personagent up` を実行します。手元のコンピューターで次のコマンドを実行します。

  ```
  ssh -L 8090:127.0.0.1:8090 you@server
  ```

  続いて、`personagent up` で表示されたリンクを開きます。リンクは `personagent start --no-browser` でもう一度表示できます。パスワードは不要です。
- **Tailscale、ZeroTier などの VPN：** `PAGE_HOST=0.0.0.0` とパスワードを設定します。そのネットワークでのサーバーの名前を `PAGE_ALLOWED_HOSTS` に追加します。
- **HTTPS のリバースプロキシ：** `PAGE_HOST=127.0.0.1`、`PAGE_PORT=8090`、パスワードを設定し、公開する名前を `PAGE_ALLOWED_HOSTS` に追加します。Caddy の場合：

  ```
  personagent.example.com {
      reverse_proxy 127.0.0.1:8090
  }
  ```

  nginx では、ホストとスキームを引き渡す必要があります。

  ```
  location / {
      proxy_pass http://127.0.0.1:8090;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Forwarded-Proto $scheme;
  }
  ```

  プロキシが同じコンピューターにある場合、パスワードの間違いはアクセス元ごとに数えられます。personagent が Docker で動作している場合や、プロキシが別のコンピューターにある場合は、すべてのアクセス元が 1 つのアドレスとして扱われ、まとめて拒否されます。

### 動かし続ける

```
personagent service install     # also starts it; --dry-run only prints the steps
personagent service status
personagent service restart
personagent service remove
```

Linux と macOS のサービスは、現在の personagent フォルダーで `personagent up` を実行します。先に、セットアップを完了するかページのパスワードを設定し、personagent を終了してください。サービスの動作中にページを開くには、`.env` で `PAGE_PORT=8090` を設定します。以後は `personagent` でページが開きます。

| OS | インストールされるもの |
|---|---|
| Linux | systemd のユーザーユニット（`~/.config/systemd/user/personagent.service`）。エラーで停止すると再起動します。ログインしていない間も動かすには、lingering が必要です。`install` に有効化の権限がない場合は、実行する `sudo` コマンドが表示されます。 |
| macOS | LaunchAgent（`~/Library/LaunchAgents/com.github.wangkant.personagent.plist`）。ログインしている間、動作します。 |
| Windows | サインインすると personagent が起動します。**設定 > 一般** の **バックグラウンド実行** がオンの場合は、ウィンドウを開かずに通知領域で起動します。`restart` は使用できません。 |

Linux と macOS のサービスは、インストール時のターミナルの `PATH` を使用します。`uvx` で起動した personagent は一時的なものであるため、サービスにはできません。

### Docker

リポジトリの [`compose.yaml`](https://raw.githubusercontent.com/wangkant/personagent/main/compose.yaml) を使用する場合：

```
docker compose up -d
docker compose logs personagent      # shows the generated page password
```

Compose を使用しない場合：

```
docker run -d --name personagent --init --restart unless-stopped --stop-timeout 60 \
  -p 8090:8090 -v personagent-data:/data ghcr.io/wangkant/personagent
```

`http://<server>:8090/` を開き、ログに表示されたパスワードでサインインします。イメージは amd64 と arm64 に対応し、ユーザー 1000 として動作します。personagent フォルダーは `/data` です。バインドマウントを使用する場合は、このユーザーに書き込み権限が必要です。

- **パスワード：** 初回起動時に生成され、一度だけ表示されます。自分で決めるには、環境変数 `PAGE_PASSWORD` を設定するか、`docker compose exec personagent personagent page password` を実行します。Compose を使用しない場合は、`docker exec -it personagent personagent page password` を実行します。
- **タイムゾーン：** コンテナーの時刻は UTC です。**設定 > 返信** の **タイムゾーン** で、キャラクターのタイムゾーンを設定してください。キャラクターの時刻と、発言を控える時間帯は、この設定に従います。
- **その他の設定：** `/data/.env` にあります。例えば、`docker compose exec personagent sed -i 's/^MEMORY_CALLS_PER_DAY=.*/MEMORY_CALLS_PER_DAY=20/' /data/.env` で 1 つの設定を変更し、`docker compose restart` で反映します。
- **ネットワーク：** Docker Desktop では、どのデバイスからのアクセスも同じアドレスに見えるため、パスワードの間違いは全デバイスの合計で数えられます。信頼できないネットワークでは、ポートを `127.0.0.1:8090:8090` として公開し、SSH トンネルまたは同じコンピューターのプロキシを使用してください。
- **AstrBot を介したプラットフォーム** も使用できます。AstrBot はボリュームにダウンロードされ、数百 MB を使用します。
- **自作のコネクター** は、コンテナーのネットワークを共有します。Compose では `network_mode: "service:personagent"`、それ以外では `--network container:personagent` を指定します。送信先は `http://127.0.0.1:8080` で、`/data/.env` の `CONNECTOR_TOKEN` を使用します。

## 更新

personagent は、1 日に最大 1 回、新しいバージョンの有無を pypi.org に確認します。`UPDATE_CHECK_ENABLED=false` でオフにできます。新しいバージョンがあると、ページとターミナルに、インストール方法に応じたコマンドが表示されます。

| インストール方法 | コマンド |
|---|---|
| 1 行のインストーラーまたは `uv tool` | `uv tool upgrade personagent` |
| pipx | `pipx upgrade personagent` |
| pip | `python -m pip install -U personagent` |
| クローン | `git pull` を実行してから `python -m pip install -e .` |
| Docker（Compose を使用） | `docker compose pull && docker compose up -d` |
| Docker（Compose を使用しない） | `docker pull ghcr.io/wangkant/personagent`、`docker stop personagent && docker rm personagent` の順に実行し、最初と同じ `docker run` を実行します。ボリュームは残ります。 |

事前に **設定 > データ** でバックアップを保存してください。Docker では、`docker compose cp personagent:/data/backups .` でバックアップをコンテナーの外にコピーできます。更新の前に personagent を停止し、更新の後に起動してください。Linux と macOS のサービスでは、更新した後に `personagent service restart` を実行します。

<a id="プラットフォームと連携する"></a>

## チャットプラットフォーム

ページの **チャットアプリ** で **すべてのアプリ** を選択すると、すべてのプラットフォームと、それぞれの手順が表示されます。QQ、WeChat、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat とは、personagent が直接接続します。その他のプラットフォームは、personagent がダウンロードして実行するサードパーティのプログラム AstrBot を介します。ほとんどのプラットフォームでは、公開アドレスも他のプログラムも不要です。例外は[公開アドレスや別のソフトウェアが必要なプラットフォーム](#公開アドレスや別のソフトウェアが必要なプラットフォーム)で説明します。

### 返信する相手

ページまたは `personagent connect` で連携したプラットフォームでは、新しいチャットに承認が必要です。新しい相手には短いコードが、新しいグループには未承認であることを伝えるメッセージが届き、申請は承認待ちになります。**チャット** の一番上またはターミナルで、承認するかどうかを決定します。

```
personagent access                       # waiting requests with their codes, and decided chats
personagent access approve CODE          # or: decline CODE
personagent access admin CODE            # this is my own account
personagent access undo ID               # forget an approval or a decline
personagent access policy telegram open  # answer without approval; approve asks again
```

申請は 3 日で無効になります。**設定 > アクセス権** の **許可リスト** に登録したグループと相手には、承認なしで返信します。承認をオフにしたプラットフォームでは、登録したグループと相手にだけ返信します。自分のアカウントは、**連絡先** の自分の項目に表示されます。1 つのグループでの発言を止めるには、**チャット** でそのグループの **その他** メニューから **このグループをミュート** を選択します。すべての発言を止めるには、右上の **その他** メニューで **一時停止** を選択します。

### ボットが使用するアカウント

| 接続 | ログインするアカウント | 注意点 |
|---|---|---|
| QQ、WeChat、Telegram、Discord、Zulip、VK、Stoat と、AstrBot を介するほとんどのプラットフォーム | プラットフォームのボット。ボット用に提供されているインターフェイスを使用します。 | プラットフォームの開発者向けの規約と制限 |
| Matrix、Twitch、IRC | ボット用に作成した通常のアカウント | サーバーとチャンネルの規則。例えば Libera.Chat では、AI ボットの参加にチャンネルのオペレーターの許可が必要です。 |
| OneBot v11（NapCat、LLBot、Lagrange）と、mautrix ブリッジを介する WhatsApp、Signal など | 非公式のクライアントで操作する個人アカウント | プラットフォームがアカウントを制限または停止する可能性があります。サブアカウントを使用し、メインのアカウントは使用しないでください。 |

チャットの参加者には、相手が AI であることを伝えてください。コンピューターの外に送信される内容は、ユーザーガイドの[プライバシーと同意](guide.ja.md#プライバシーと同意)で説明しています。

### 公開アドレスや別のソフトウェアが必要なプラットフォーム

最初の 3 つは、コールバックポートでメッセージを受信します。ポートは連携時に変更できます。通常は HTTPS のリバースプロキシを使用して、インターネットからアクセスできるようにする必要があります。

| プラットフォーム | 必要なもの | 既定のポートまたはアドレス |
|---|---|---|
| WeCom アプリ | Corp ID、Secret、コールバックのトークン、EncodingAESKey。DM のみです。 | 6195 |
| WeChat 公式アカウント | AppID、AppSecret、Token、EncodingAESKey。DM のみです。 | 6194 |
| QQ（Webhook） | AppID、AppSecret。通常は、公開アドレスが不要な「QQ」の QR コードを使用してください。 | 6196 |
| OneBot v11 | NapCat などのプログラムと、QQ のサブアカウント。[NapCat（OneBot）を介した QQ](#napcatonebotを介した-qq)を参照してください。 | `ws://127.0.0.1:6199/ws` |
| Satori | Koishi などの Satori サーバー | `http://localhost:5140/satori/v1` |

Docker では、コールバックポートも公開してください。例：`-p 6195:6195`

<a id="すでに動かしている-astrbot-を通す"></a>

### すでに動かしている AstrBot を使う

すでに AstrBot を動かしている場合は、その AstrBot を介して personagent が返信できます。同じコンピューターでは、次のコマンドを実行します。

```
personagent connect astrbot                     # フォルダー、グループ、ユーザーについて質問します
personagent connect astrbot <data フォルダー>   # 質問しません
```

プラグインがインストールされ、両方に同じ `CONNECTOR_TOKEN` が書き込まれます。AstrBot を再起動して personagent を起動し、転送するチャットをプラグインの `groups` と `dm_users` に登録します。両方が空の間は、何も転送されません。personagent を更新するたびに、このコマンドをもう一度実行してください。

AstrBot が別のコンピューターまたはコンテナーにある場合は、[最新のリリース](https://github.com/wangkant/personagent/releases/latest)の `astrbot_plugin_personagent.zip` を AstrBot にインストールします。`personagent_url` に personagent の HTTPS アドレスを、`connector_token` に `CONNECTOR_TOKEN` の値を設定してください。暗号化されていない HTTP は、同じコンピューターの中でのみ使用できます。[エンドポイントを公開する](#エンドポイントを公開する)を参照してください。同じコンピューターのコンテナーでは、プラグインの README で説明しているホストネットワークも使用できます。

すべてのオプションは、[プラグインの README](../integrations/astrbot/astrbot_plugin_personagent/README.ja.md) に記載しています。Koishi などの Satori サーバーでは、[Satori コネクター](../integrations/satori/README.ja.md)も使用できます。暗号化された Matrix のルームと mautrix ブリッジには、[Matrix コネクター](../integrations/matrix/README.ja.md)が必要です。

<a id="napcatonebot経由の-qq"></a>

### NapCat（OneBot）を介した QQ

QR コードで連携する公式の QQ ボットでは、この節の内容は不要です。NapCat は、公式のボットの代わりに、QQ の個人用サブアカウントでログインします。リスクについては、[ボットが使用するアカウント](#ボットが使用するアカウント)を参照してください。

NapCat は 2026 年 11 月に提供を終了し、現在はダウンロードできません。次の手順は、すでに入手している場合のものです。[LLBot](https://luckylillia.com/guide/install_astrbot) と Lagrange も同じプロトコル（OneBot v11）に対応していますが、personagent での動作は確認していません。

1. サブアカウントで NapCat にログインします。グループには、自分でそのアカウントを参加させます。
2. **チャットアプリ** で **OneBot v11** と連携します。ポートは 6199 のままにします。
3. NapCat のウェブ画面で、URL が `ws://127.0.0.1:6199/ws` の WebSocket クライアントを追加し、有効にします。
4. `.env` の `QQ_BOT_ID` にアカウントの番号を入力し、personagent を再起動します。

自分で動かしている AstrBot を使用する場合は、手順 2 の代わりに `personagent connect astrbot <data フォルダー> --qq` を実行します。どちらの方法でも `CONNECTOR_QQ_PLATFORMS=aiocqhttp` が設定され、QQ の番号が接頭辞なしで保存されます。この設定は変更しないでください。記憶はこの ID で管理されるため、設定がないと、すべてのチャットが新しいチャットとして扱われます。

NapCat の HTTP サーバーのアドレスである `QQ_ONEBOT_URL` は任意です。設定すると、オフラインの間に届いた直近 1 時間のメンションにも返信します。

NapCat から `/v1/onebot` に直接送信する方法は非推奨で、1.x の間だけ使用できます。`QQ_BOT_ID` と `QQ_ONEBOT_URL` が必要です。NapCat が別のコンピューターで動作している場合は、`QQ_ONEBOT_SECRET` も必要です。同じアカウントで AstrBot と同時に使用しないでください。すべてのメッセージが 2 回届きます。

## 複数のプラットフォーム

すべてのプラットフォームで、1 人のキャラクターが返信します。記憶はチャットごとに保存されます。DM で伝えた内容は、自分のアカウントとして登録したアカウントの間で共有されます。同じチャットを 2 つの経路で接続しないでください。すべてのメッセージに 2 回ずつ返信することになります。

ボットからの送信をプラットフォームが許可している場合、キャラクターは先に話しかけることができます。例えば `PROACTIVE_PLATFORMS=qq_official` を設定すると、公式の QQ ボットだけに限定されます。QQ では、この種のメッセージをわずかしか送信できず、相手が受信をオフにすることもできます。

<a id="ヘルスエンドポイント"></a>

## エンドポイントを公開する

`personagent up` では、キャラクターのエンドポイントに、このコンピューターからだけアクセスできます。公開が必要なのは、別のコンピューターでコネクターを動かす場合だけです。

1. `.env` に `CONNECTOR_TOKEN` が設定されていることを確認します。ページと `personagent up` では自動的に作成されます。`personagent run` では、長いランダムな値を入力してください。
2. 同じコンピューターに HTTPS のリバースプロキシを設置し、`127.0.0.1:8080` に転送します。`personagent up` はそのまま使用できます。プロキシが別のコンピューターにある場合に限り、`SERVER_HOST=0.0.0.0` を設定し、`personagent run` で起動します。`up` は `SERVER_HOST` を無視するためです。コネクターの送信先は、同じコンピューター、またはトークンを使用する HTTPS に限られます。
3. 本文は署名の対象であるため、変更せずに転送してください。双方の時計のずれは 5 分以内にしてください。

1 台のコンピューターだけで使用する場合も、プロキシを追加する前にトークンを設定してください。プロキシを経由すると、外部からのリクエストが同じコンピューターからのものに見えることがあります。

| エンドポイント | 用途 |
|---|---|
| `POST /v1/events`、`POST /v1/outbox` | メッセージの受信と、キャラクターが自発的に送信するメッセージの受け渡し。[コネクタープロトコル](connectors.ja.md)を参照してください。 |
| `GET /health` | サービスが動作しているかどうか。誰でもアクセスでき、費用はかかりません。 |
| `GET /health/details` | モデルとその他のサービスも確認します。確認は 1 分に最大 1 回で、小さなリクエストを数回送信します。トークンを `X-Personagent-Token` で送信してください。モデルが応答しない場合は、ステータス 503 を返します。 |

<a id="調整用の設定"></a>

## 設定

すべての設定と既定値です。名前が `_S` で終わる設定の単位は秒です。必要な項目はセットアップで入力されます。その他は変更しなくてもかまいません。よく使用する設定は、[`.env.example`](../.env.example) で詳しく説明しています。

| 設定 | 既定値 | 意味 |
|---|---|---|
| **モデル** | | |
| `LLM_API_KEY` | | モデルサービスのキー |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI 互換サービスのアドレス。ローカルのサービスも指定できます。セットアップで選択したサービスが書き込まれます。 |
| `LLM_MODEL` | `deepseek-flash` | そのサービスでのモデル名 |
| `LLM_DM_MODEL` | `LLM_MODEL` | DM で使用する別のモデル |
| `LLM_JUDGE_MODEL` | 予備モデル、なければ `LLM_MODEL` | 簡単な判断と記憶の整理に使用する低価格のモデル（高速モデル） |
| `LLM_FALLBACK_MODEL` | | メインモデルが混雑しているか失敗したときに使用する予備モデル |
| `LLM_FALLBACK_BASE_URL`、`LLM_FALLBACK_API_KEY` | メインモデルと同じ | 予備モデルのサービスとキー |
| `LLM_FALLBACK_THINKING` | `false` | DeepSeek の `thinking` フィールドを、対応の有無を確認せずに予備モデルのサービスに送信します |
| `LLM_FALLBACK_DURATION_S` | `180` | 予備モデルを使用する時間。失敗したモデルを使用しない時間でもあります。 |
| `LLM_RATE_THRESHOLD`、`LLM_RATE_WINDOW_S` | `30`、`120` | この時間内のリクエストがこの数に達すると、呼びかけのない返信に予備モデルを使用します |
| `LLM_RATE_LIMIT_COOLDOWN_S` | `20` | ステータス 429 の後、そのモデルを使用しない時間 |
| `LLM_TIMEOUT_S` | `120` | 1 回のリクエストの制限時間。1 回の返信全体では、この 1.5 倍までです。 |
| `LLM_MAX_RETRIES` | `2` | 一時的なエラーの後の再試行回数 |
| **キャラクター** | | |
| `PERSONA_NAME` | | 名前。この名前で呼ばれると返信します。 |
| `PERSONA_FILE` | `persona.txt` | ペルソナのファイル（personagent フォルダー内） |
| `PERSONA_CARD_FILE` | `persona.card.json` | 返信スタイルのファイル（personagent フォルダー内） |
| `PERSONA_AVATAR` | | ページに表示する画像。用意されたキャラクターのキー（`deepseek` など）、または `own`（personagent フォルダーにある自分の画像 `avatar.png`、`.jpg`、`.webp`） |
| `PERSONA_VERSION` | | 新しいラベルにすると、訂正から学習した内容が使われなくなります。元のラベルに戻すと、再び使われます。 |
| `PERSONA_TZ_OFFSET_HOURS` | このコンピューターの設定。中国語では `8` | UTC との時差。`-12`～`14` |
| `AGENT_LANG` | `en` | `en`、`zh`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt-BR`、`ru` のいずれか |
| **アクセス権** | | ID は `platform:id` の形式で、カンマで区切ります |
| `ADMIN_IDS` | | 自分のアカウント |
| `ADMIN_NAME`、`ADMIN_RELATIONSHIP` | | キャラクターがあなたを呼ぶ名前と、キャラクターとの関係 |
| `ACCESS_APPROVAL_PLATFORMS` | | 新しいチャットに承認が必要なプラットフォーム |
| `ACCESS_GROUPS`、`ACCESS_DM_USERS` | | 返信するグループと相手。登録があるプラットフォームでは、登録したものだけに返信します。 |
| `ACCESS_PAUSED_GROUPS` | | ミュートしたグループ |
| `AGENT_ENABLED` | `true` | `false` にすると、何にも返信しません |
| **会話** | | |
| `CHAT_ONLY_WHEN_CALLED` | `false` | グループでは、呼びかけられたときだけ返信します |
| `CHAT_TRIGGER_COUNT` | `30` | 会話に参加するかどうかを判断するまでの、グループのメッセージ数 |
| `CHAT_FOLLOWUP_WINDOW_S` | `120` | 返信した後、会話の続きとして扱う時間 |
| `CHAT_CONTEXT_MESSAGES` | `120` | チャットごとに保持する最近のメッセージ数。1 回の返信で読むのは 60 件までです。 |
| `PROACTIVE_ENABLED` | `false`。新しい personagent フォルダーでは `me` | 先に話しかけるかどうか。`false`（話しかけない）、`me`（あなたとの DM のみ）、`true`（承認済みのチャットでも） |
| `PROACTIVE_PLATFORMS` | すべて | 先に話しかけることができるプラットフォーム |
| `PROACTIVE_INTERVAL_S` | `1500` | 話しかけるかどうかを検討する間隔 |
| `PROACTIVE_MIN_SILENCE_S`、`PROACTIVE_DM_MIN_SILENCE_S` | `2700`、`14400` | 話しかける前に必要な、会話のない時間（グループ、DM） |
| `PROACTIVE_COOLDOWN_S`、`PROACTIVE_DM_COOLDOWN_S` | `10800`、`86400` | 話しかける最短の間隔（グループ、DM） |
| `PROACTIVE_PROB`、`PROACTIVE_DM_PROB` | `0.25`、`0.2` | 検討するたびに話しかける確率（グループ、DM） |
| **記憶** | | |
| `MEMORY_SHARE_ROOMS` | `false` | あるグループで特定の人について知ったことを、他のグループでも使用します |
| `MEMORY_CALLS_PER_DAY` | `40` | 記憶の整理に使用する 1 日のモデルへのリクエスト数。`0` で整理をオフにします。 |
| `MEMORY_KEEP_RECENT` | `true` | 最近のメッセージを 72 時間、再起動後も保持します |
| `MEMORY_LOG_DAYS` | `30` | チャットの記録を保存する日数。`0` にすると保存せず、既存の記録も削除します。 |
| `MEMORY_MAX_PER_CONVERSATION`、`MEMORY_EPISODES_MAX` | `50`、`120` | チャットごとに保存するメモと出来事の数 |
| `MEMORY_PROMPT_CHARS` | `2400` | 1 回の返信に含める記憶の文字数 |
| `MEMORY_TIDY_EVERY` | `8` | 整理を開始する新しいメモの数。`0` で整理をオフにします。 |
| `MEMORY_FILE` | `memory.json` | メモを保存するファイル（`AGENT_RUNTIME_DIR` 内） |
| **ウェブ検索と画像** | | |
| `TAVILY_API_KEY` | | Tavily で検索します。空欄の場合は、DuckDuckGo などの検索エンジンを使用します。 |
| `VISION_MODEL`、`VISION_BASE_URL`、`VISION_API_KEY` | | 画像の内容を説明するモデル。空欄の場合、画像は読み取られません。 |
| `VISION_MAX_IMAGE_BYTES` | `5000000` | 画像の最大サイズ |
| `EMBEDDING_MODEL` | | 言葉だけでなく、意味でも記憶を検索します |
| `EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY` | メインモデルと同じ | 埋め込みモデルのサービスとキー |
| **訂正からの学習** | | |
| `REACT_LEARN_ENABLED` | `true` | 返信への反応を読み取ります |
| `REACT_LEARN_ADMIN_ONLY` | `false` | あなたの訂正だけから学習します |
| `REACT_ELICIT_ENABLED` | `true` | 返信が否定され、その後まだ返事をしていないときに、何が違っていたかを 1 回尋ねます |
| `REACT_ELICIT_DELAY_S`、`REACT_ELICIT_COOLDOWN_S` | `120`、`3600` | 尋ねるまでの時間と、次に尋ねるまでの間隔 |
| `REACT_TTL_S`、`REACT_MAX_PENDING` | `900`、`4` | 返信への反応を待つ時間と、同時に反応を待つ返信の数 |
| `REACT_FIX_WINDOW_S` | `600` | 訂正の後、次の返信を改善された返信とみなす時間 |
| `REACT_MODEL` | `LLM_JUDGE_MODEL` | 反応を読み取るモデル |
| `PROMOTE_AUTO_ENABLED` | `true` | `false` にすると、新しく学習した内容は使われません |
| `PROMOTE_MIN_EVENTS`、`PROMOTE_MIN_STRONG`、`PROMOTE_MIN_SPEAKERS` | `2`、`1`、`1` | 必要な、一致する反応の数、そのうち明確な反応の数、反応した人の数。既定値より小さくすることはできません。 |
| `PROMOTE_REQUIRE_SAME_CONVERSATION` | `true` | 同じチャットの反応だけを合計します |
| `PROMOTE_EVIDENCE_MAX_AGE_DAYS`、`PROMOTE_OBSERVE_MAX_DAYS` | `30`、`30` | 反応が数えられなくなるまでの日数と、未決定の項目を破棄するまでの日数。`0` は無期限です。 |
| `PROMOTE_JUDGE_ENABLED` | `true` | 反応だけで決まらない項目を、キャラクターが判断します |
| `PROMOTE_JUDGE_MODEL` | `REACT_MODEL` | この判断に使用するモデル |
| `PROMOTE_JUDGE_INTERVAL_S`、`PROMOTE_JUDGE_BATCH` | `900`、`5` | 判断する間隔と、一度に判断する項目の数 |
| `PROMOTE_MAX_EXAMPLES`、`PROMOTE_MAX_FEEDBACK` | `500`、`500` | 使用する学習済みの返信と訂正の数。`0` は無制限です。 |
| **ページとサービス** | | |
| `PAGE_HOST`、`PAGE_PORT`、`PAGE_PASSWORD`、`PAGE_ALLOWED_HOSTS` | | [別のデバイスからページを開く](#別のデバイスからページを開く)を参照してください |
| `SERVER_HOST`、`SERVER_PORT` | `127.0.0.1`、`8080` | キャラクターのエンドポイントが待ち受ける場所。`SERVER_HOST` は `personagent run` でのみ有効です。 |
| `SERVER_MAX_BODY_BYTES` | `8000000` | リクエストの最大サイズ |
| `SERVER_LOG_FILE` | | このファイルにもログを書き込みます。会話の内容が含まれることがあります。 |
| `UPDATE_CHECK_ENABLED` | `true` | 1 日 1 回、更新を確認します |
| `PERSONAGENT_MIRROR` | `auto` | AstrBot のダウンロードに中国本土のミラーを使用するかどうか。`auto`、`cn`、`off` のいずれか |
| `AGENT_HOME` | `~/personagent` | personagent フォルダー。クローンでは、クローンのフォルダー |
| `AGENT_RUNTIME_DIR` | `runtime` | 記憶とログのフォルダー（personagent フォルダー内） |
| `DASHBOARD_ENABLED` | `true` | `false` にすると、キャラクターの動作中にページから記憶を変更できません |
| **コネクター** | | |
| `CONNECTOR_TOKEN` | 自動生成 | コネクターと共有するシークレット |
| `CONNECTOR_QQ_PLATFORMS` | | ID が QQ の番号であるコネクターのプラットフォーム（`aiocqhttp` など） |
| `CONNECTOR_OUTBOX_ENABLED` | `true` | キャラクターが自発的に送信するメッセージを、コネクターを介して送信します |
| `CONNECTOR_MAX_EVENT_AGE_S` | `86400` | これより古いメッセージを拒否します |
| `CONNECTOR_MAX_INFLIGHT` | `64` | 同時に処理するメッセージの数 |
| **NapCat を介した QQ** | | |
| `QQ_BOT_ID` | | ボットのアカウントの QQ 番号 |
| `QQ_ONEBOT_URL` | | NapCat の HTTP サーバーのアドレス |
| `QQ_ONEBOT_IMAGE_DIR` | | NapCat がファイルのパスを渡す場合の、画像フォルダー |
| `QQ_ONEBOT_SECRET` | | 非推奨の `/v1/onebot` のシークレット |
| `QQ_ONEBOT_MAX_INFLIGHT` | `64` | 同時に処理する `/v1/onebot` へのリクエストの数 |
| **メンテナンス** | | |
| `LEDGER_EVIDENCE_WARN_BYTES`、`LEDGER_CANDIDATES_WARN_BYTES` | `50000000` | 学習のファイルについて警告を表示するサイズ |
| `BENCH_JUDGE_MODEL`、`BENCH_JUDGE_BASE_URL`、`BENCH_JUDGE_API_KEY` | | [`tools/behavior_eval.py`](connectors.ja.md#tools-のスクリプト) の判定に使用するモデル |

## personagent フォルダーのファイル

| ファイルまたはフォルダー | 内容 | 機密情報 |
|---|---|---|
| `.env` | 設定とキー（暗号化されていません） | キー |
| `persona.txt`、`persona.card.json` | ペルソナと返信スタイル | |
| `data/` | 自分で作成した背景設定、禁止語フィルター、会話例 | |
| `platforms/` | プラットフォームのログイン情報と、personagent が実行する AstrBot | ログイン情報 |
| `runtime/` | 記憶、最近のメッセージ、訂正から学習した内容、承認。チャットの記録は `log/`、ログは `desktop/` にあります。 | 会話 |
| `stickers/` | チャットから収集した画像 | 画像 |
| `backups/` | バックアップ（暗号化されていません） | キー、ログイン情報、会話 |

次のファイルは手動で作成でき、再起動後に反映されます。

- **`persona.card.json`：** キャラクターを呼ぶニックネームと、返信についての 2 つの規則です。例：`{"aliases": ["Lu"], "reply_style": {"emoji": true, "max_chars": 320}}`
- **`data/lorebook.<lang>.json`、`data/output_filter.<lang>.json`、`data/examples.<lang>.jsonl`：** 背景設定、禁止語フィルター、会話例です。`<lang>` は、中国語では `zh`、その他のすべての言語では `en` です。付属しているのはフィルターだけで、自分のファイルを作成すると置き換わります。フィルターの `pattern` は Python の正規表現です。アクションの `replace` は一致した部分を置き換え、`reject` は返信全体を破棄します。それぞれの例を順に示します。

  ```json
  {"entries": [{"keywords": ["gym", "the cave"], "content": "The group calls the gym on Fifth Street the cave.", "priority": 100}]}
  {"filters": [{"name": "no_em_dash", "pattern": "—", "action": "replace", "replacement": ", "}]}
  {"context": ["alex: the most cursed way to make instant noodles"], "reply": "watching cooking crimes at midnight is a choice"}
  ```
- **`persona.txt` の `[style]` ブロック：** DM でのふるまいを変更します。

  ```text
  [style]
  length: medium
  vent: ask
  [/style]
  ```

  括弧内の最初の値が既定値です。`length`（`short`、`medium`、`long`）は返信の長さ、`vent`（`hold`、`ask`、`solve`）は相手が不満や悩みを話したとき、`recs`（`ask_back`、`offer`）はおすすめを尋ねられたとき、`good_news`（`cheer`、`deadpan`）はよい知らせを聞いたとき、`particles`（`capped`、`free`、`none`）はつなぎの言葉、`fatigue`（`stock`、`own`）はもう十分だと感じたときの言い方です。

<a id="コスト"></a>

## 費用とバックアップ

- **モデルへのリクエスト：** 1 件のメッセージにつき、通常 1～2 リクエストを消費します。簡単な判断、学習、記憶にもモデルを使用します。当日と直近 7 日間のリクエスト数は、**設定 > モデル** の **使用量** と `personagent doctor` で確認できます。会話の質は、主にモデルによって決まります。
- **確認：** `personagent doctor` と `/health/details` は、小さなリクエストを数回送信します。無料モデルでは、1 日の上限（OpenRouter では 50）に含まれます。
- **費用を抑える：** `LLM_JUDGE_MODEL` に低価格のモデルを設定するか、`CHAT_ONLY_WHEN_CALLED` をオンにするか、`MEMORY_CALLS_PER_DAY` を減らします。
- **バックアップ：** personagent を停止して personagent フォルダーをコピーするか、**設定 > データ** でバックアップを保存します。ページで作成したバックアップには、キー、ログイン情報、各チャットの直近のメッセージが含まれます。チャットの記録全体（`runtime/log/`）とログは含まれません。

<a id="ボットが黙ったとき"></a>

## ボットが返信しないとき

まず `personagent doctor` を実行してください。ほとんどの原因と対処方法が表示されます。その後、次の順に確認します。

| 症状 | 原因と対処方法 |
|---|---|
| メッセージが届かない | プラットフォームに接続されていません。**チャットアプリ**、`direct.log`、`astrbot.log` を確認してください。WeChat では、グループのメッセージは届きません。QQ のボットに届くグループのメッセージは、グループのオーナーがすべてのメッセージを許可していない限り、ボットへのメンションだけです。 |
| 新しいチャットに、コードまたは未承認であることを伝えるメッセージが届く | 承認待ちです。**チャット** の一番上または `personagent access` で決定してください。 |
| `personagent run` またはログに `OFF:` と表示される | キー（`LLM_API_KEY`）がないか、返信がオフ（`AGENT_ENABLED`）になっています |
| どのチャットにも返信せず、ページに **一時停止中** と表示される | **開始** を選択してください |
| モデルがキーを拒否した、または残高がないとログに表示される | モデルサービスでキーまたは残高を修正してください。短時間の障害には `LLM_FALLBACK_MODEL` で対応できます。 |
| DM では返信するが、グループでは返信しない | **チャット** のグループに理由が表示されます。多くの場合、呼びかけられていないか、グループが `ACCESS_GROUPS` に含まれていないか、ミュートされています（`ACCESS_PAUSED_GROUPS`）。 |
| 夜間はほとんど会話に参加しない | キャラクターの時刻で午前 2 時から 7 時までは、主に呼びかけられたときに発言します。`PERSONA_TZ_OFFSET_HOURS` を確認してください。 |
| 再起動中に送信したメッセージに返信しない | 10 分以上前のグループのメッセージは、読みますが返信しません |
| AstrBot 自身のモデルが返信する | プラグインが personagent に接続できませんでした。理由は AstrBot のログに表示されます。`403`：トークンが一致していないか、時計のずれが 5 分を超えています。`refusing unsafe personagent_url`：同じコンピューターのアドレスまたは HTTPS を使用してください。`timed out`：`timeout_s` を `LLM_TIMEOUT_S` の 3 倍より大きくしてください。前のメッセージの処理を待つことがあるためです。 |
| NapCat を介したメンションに反応しない | `QQ_BOT_ID` がないか、正しくありません |
| 学習した内容がなくなった | 別のペルソナが選択されたか、`PERSONA_VERSION` が変更されたか、NapCat で `CONNECTOR_QQ_PLATFORMS` が設定されていません |
| personagent が起動しない | 理由が表示されます。使用中のポート、破損した記憶ファイルと復元に使用できるコピー、同じ personagent フォルダーを使用している別の personagent、1.0 より前の設定名（`personagent doctor --fix` で変更できます）などです。 |

どれにも当てはまらない場合は、`personagent doctor` の出力を添えて [Issue を作成](https://github.com/wangkant/personagent/issues/new/choose)してください。事前に、キーとアカウントの ID を削除してください。
