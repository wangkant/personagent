# Satori コネクター

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

このコネクターは、[personagent](https://github.com/wangkant/personagent) を [Satori](https://satori.chat) サーバーに接続します。Satori は、複数のプラットフォームに対応するチャットプロトコルです。[Koishi](https://koishi.chat)（`server-satori` プラグインを使用）や LuckyLilliaBot などのサーバーがチャットプラットフォームにログインし、このコネクターのようなクライアントは、すべてのログインのすべてのメッセージを 1 つの WebSocket で受信します。そのため、コネクターのプロセス 1 つで、サーバーにアダプターがあるすべてのプラットフォームでキャラクターが会話できます。

Satori と Koishi はサードパーティのソフトウェアです。personagent が直接接続する QQ、WeChat、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat と、ページから AstrBot を介して連携するプラットフォームには必要ありません。すでに Koishi を動かしている場合や、Koishi だけが対応しているプラットフォームを使用する場合に、このコネクターを使用してください。ページの **チャットアプリ** で **Satori** を選択してもサーバーに接続できますが、その場合は 1 つのサーバーのすべてのチャンネルが 1 つの会話として扱われます。このコネクターでは、チャンネルが区別され、転送するチャットを選択できます。

コネクターは、許可された各メッセージを共通形式のイベントとして personagent の `POST /v1/events` に転送し（[docs/connectors.md](../../docs/connectors.ja.md)）、返信を Satori を介して送信します。personagent のアウトボックスも取得するため、先に話しかけるメッセージ、確認の質問、失敗を伝えるメッセージもチャットに届きます。

Satori 側の処理（WebSocket、ログインの一覧、HTTP API）には、[satori-python](https://github.com/RF-Tar-Railt/satori-python) を使用します。このコネクターは、Satori と personagent のイベント形式を相互に変換します。署名とアウトボックスのループには、[`integrations/sdk/personagent_connector.py`](../sdk/personagent_connector.py) を使用します。

## セットアップ（Koishi の場合）

1. **Koishi：** デスクトップランチャーまたは `npm init koishi@latest` で Koishi をインストールします。コンソールで、`adapter-telegram` や `adapter-discord` など、使用するプラットフォームのアダプターを追加して設定し、ボットがオンラインであることを確認します。`server` と `server-satori` のプラグインを有効にすると、Koishi は `http://127.0.0.1:5140/satori` で Satori を提供します。このコンピューター以外からそのポートにアクセスできる場合は、`server-satori` に `token` を設定してください。

   Koishi の他のプラグインは動作を続けます。チャットモデルや自動返信など、メッセージに返信するプラグインがあると、キャラクターと同時に返信します。コネクターから止めることはできません。そのプラグインを無効にするか、転送する会話をそのプラグインの対象から外してください。

2. **personagent：** `personagent up` で personagent を起動します。[デプロイガイド](../../docs/deploy.ja.md)を参照してください。コネクターと personagent が別のコンピューターにある場合は、personagent の `.env` に `CONNECTOR_TOKEN` を設定し、HTTPS で公開します。1 台のコンピューターだけで使用する場合も、プロキシやトンネルを追加する前にトークンを設定してください。

3. **コネクター：** コネクターはこのリポジトリのスクリプトです。`satori-python` は personagent の依存関係に含まれていないため、リポジトリのコピー（クローンまたは GitHub の ZIP）と、専用の Python 環境が必要です。personagent の `.venv` があるクローンでは、その環境にインストールします。

   ```bash
   .venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   personagent を PyPI から pip でインストールした場合や、uvx で実行している場合は、コピーと同じ場所に別の venv を作成します。

   ```bash
   python -m venv connector-venv
   connector-venv/bin/python -m pip install -r integrations/satori/requirements.txt
   ```

   Windows のインタープリターは、`.venv\Scripts\python.exe` または `connector-venv\Scripts\python.exe` です。次に、設定ファイルをコピーします。

   ```bash
   cp integrations/satori/.env.example integrations/satori/.env
   ```

   `integrations/satori/.env` に、Satori サーバーの URL とトークン、personagent のベース URL と `CONNECTOR_TOKEN`、転送する会話（[許可リスト](#許可リスト)を参照）を設定します。同じインタープリターでコネクターを起動します。

   ```bash
   .venv/bin/python integrations/satori/satori_connector.py
   ```

   `--config FILE` を付けると、別の設定ファイルを読み込みます。すべての設定は環境変数でも指定でき、環境変数はファイルより優先されます。

4. **動作の確認：** サーバーのボットごとに、`Satori login telegram:7000 is ONLINE` のような行がログに表示されます。転送するグループでボットをメンションすると、personagent のログに処理が記録され、チャットに返信が届きます。何も起きない場合は、`SATORI_LOG_LEVEL=DEBUG` を設定してください。

## 設定

| 設定 | 既定値 | 意味 |
|---|---|---|
| `SATORI_URL` | `http://127.0.0.1:5140/satori` | Satori サーバー。末尾の `/v1` は省略できます。LuckyLilliaBot の既定値は `http://127.0.0.1:5600` です。 |
| `SATORI_TOKEN` | | サーバーのトークン（Koishi では `server-satori` の `token`） |
| `PERSONAGENT_URL` | `http://127.0.0.1:8080` | personagent のベース URL。`/v1/events` と `/v1/outbox` が付加されます。 |
| `CONNECTOR_TOKEN` | | personagent の `CONNECTOR_TOKEN` |
| `SATORI_GROUPS` | | 転送するグループ。チャンネル ID またはギルド ID で指定し、`platform:id` の形式も使用できます。空の場合は転送せず、`*` の場合はすべて転送します。 |
| `SATORI_DM_USERS` | | DM を転送する相手。ユーザー ID で指定し、`platform:id` の形式も使用できます。空の場合は転送せず、`*` の場合はすべて転送します。 |
| `SATORI_PLATFORMS` | すべて | 対象をこれらの Satori プラットフォームに限定します。 |
| `SATORI_PLATFORM_NAMES` | `qq=qqbot` | personagent に伝えるプラットフォーム名を変更します：`satori_name=name, ...` |
| `SATORI_OUTBOX_ENABLED` | `true` | personagent のアウトボックスを取得します。 |
| `SATORI_CONNECTOR_ID` | `SATORI_URL` から生成 | personagent でのこのコネクターの ID。変更しないでください。 |
| `SATORI_TIMEOUT_S` | `420` | 1 回の返信の制限時間。personagent の `LLM_TIMEOUT_S` の 3 倍より大きくしてください。 |
| `SATORI_INLINE_IMAGES_ENABLED` | `false` | 公開された画像の URL を personagent に渡さず、コネクターでダウンロードします。 |
| `SATORI_LOG_LEVEL` | `INFO` | |

personagent の URL は、ループバックアドレス、または `CONNECTOR_TOKEN` を設定した HTTPS でなければなりません。それ以外の場合、コネクターは起動しません。`SATORI_TOKEN` が暗号化されていない `http` で別のコンピューターに送信される場合は、ログに警告を記録します。

## 許可リスト

コネクターは、登録されたものだけを転送します。リストが空の場合は、何も転送しません。

- グループは Satori のチャンネルです。チャンネル ID またはギルド ID が `SATORI_GROUPS` に含まれている場合に転送します。そのため Discord や KOOK では、1 つのギルド ID でギルドのすべてのチャンネルが対象になります。その場合も、各チャンネルは別の会話です。
- DM は、送信者のユーザー ID が `SATORI_DM_USERS` に含まれている場合に転送します。
- `telegram:-1001234` や `discord:4242` のようにプラットフォームを指定した項目は、そのプラットフォームだけに一致します。指定のない項目は、すべてのプラットフォームに一致します。
- `*` は、すべてのグループ（またはすべての DM）を転送し、イベントに `prefiltered: false` を付けます。この場合は personagent の `ACCESS_GROUPS` と `ACCESS_DM_USERS` で判断し、登録のないプラットフォームには返信しません。

Koishi の `inspect` プラグインを使用すると、メッセージのプラットフォーム、チャンネル、ギルド、ユーザーの ID を表示できます。

## プラットフォーム名と QQ

personagent は、ID を `<platform>:<id>` として保存します。プラットフォームは、Satori のログインのプラットフォーム（`telegram`、`discord`、`onebot` など）で、手順 4 のログの行に表示されます。次の 2 つは特別な扱いになります。

- **OneBot を介した QQ**（Koishi の `adapter-onebot` と、NapCat または LuckyLilliaBot）では、ID は QQ の番号です。すでに QQ で使用している personagent の学習内容を引き継ぐには、personagent の `CONNECTOR_QQ_PLATFORMS` にプラットフォームを追加します（`CONNECTOR_QQ_PLATFORMS=onebot`）。ID は、NapCat の QQ の番号と同じように接頭辞なしで保存され、`ACCESS_GROUPS` と `ACCESS_DM_USERS` の QQ の項目が適用されます。ID が実際に QQ の番号であるプラットフォームだけに設定してください。LuckyLilliaBot 自身の Satori サーバーでは、プラットフォーム名は `ntqq` で、ID は同じく QQ の番号です。
- **公式の QQ ボット API**（Koishi の `adapter-qq`）では、プラットフォーム名は `qq` ですが、ID は QQ の番号ではなく openid です。コネクターは、プラットフォーム名を `qqbot` に変更します。この変更は `SATORI_PLATFORM_NAMES` で上書きできます。Koishi を介する場合、返信できるのはグループだけです。`server-satori` が DM への返信をグループのエンドポイントに送信し、QQ に拒否されるためです。公式の QQ ボットには、Koishi を使わずに personagent から直接接続することもできます。

## 対応状況

| 機能 | 状況 |
|---|---|
| グループと DM | 対応しています。DM は、`DIRECT` チャンネル、またはギルドのないメッセージです。Telegram のトピックはグループの会話に含まれ、返信は元のメッセージへの返信としてトピックに届きます。 |
| 呼びかけの検出（`addressed`） | ボットへの `<at>`（ID で判定し、サーバーが ID を示さない場合はボットの名前で判定）と、ボットのメッセージへの返信を検出します。`@all` は、メンションではなくテキストとして扱います。 |
| 引用されたメッセージ | `<quote>` 要素または `message.quote` から、引用されたテキスト、送信者、ID を取得します。ID だけの引用は、サーバーに問い合わせます。 |
| 転送されたメッセージ | 他の人の言葉として、サーバーが示す名前を付けて送信します。サーバーが内容を取得していないチャット履歴は、履歴が転送されたことだけを伝えます。 |
| 画像の受信 | `data:` と `internal:` の画像、Satori サーバー上の画像は、本文に含めて送信します。公開された URL は、personagent が取得できるようにそのまま渡します。プライベートネットワークの画像とダウンロードできない画像は、URL を付けずに `photo` の `media` セグメントとして送信します。1 件のメッセージにつき、ダウンロードは 4 件まで、本文に含める画像は合計 4 MB までです。 |
| スタンプと絵文字 | サーバーが画像を送信するスタンプは、スタンプであることを示す画像として届きます。`<emoji>` と QQ の `<face>` は絵文字として届き、キャラクターには見えない絵文字であることが伝わります。 |
| 音声、動画、ファイル | `media` セグメント（`voice`、`video`、名前付きの `file`）として送信します。キャラクターへの伝え方は personagent が決定します。 |
| 返信 | テキストと、`data:` URI の画像を、短い間隔を空けてそれぞれ別のメッセージとして送信します。グループでは、メンションの指定が `<at>` になります。Discord の上限が 2000 文字であるため、1950 文字を超えるテキストは分割します。 |
| 受信したメッセージへの返信だけを許可するプラットフォーム | 返信にはイベントの `referrer` を付けます。Koishi の公式 QQ ボット API 用アダプターはこれを読み取らないため、このアダプターでは返信先のメッセージを `<passive>` 要素で示します。QQ では、それ以外の送信はほとんど許可されません。 |
| アウトボックス | 先に話しかけるメッセージ、確認の質問、失敗を伝えるメッセージは、会話を受信したログインからチャンネルに送信します。コネクターは、`SATORI_TOKEN` と `CONNECTOR_TOKEN` から生成した鍵で各 `reply_handle` に署名し、署名したものにだけ送信します。どちらかのトークンを変更した場合、その会話から次のメッセージが届くと、再び送信できるようになります。personagent が `CONNECTOR_OUTBOX_ENABLED=false` の場合は 404 が返り、コネクターは 10 分ごとに再試行します。 |
| 入力中の表示 | 対応していません。Satori には、入力中を示す API がありません。 |
| 転送しないもの | 他のボットのメッセージ、編集、削除と、サーバーとの接続が切れている間に送信されたメッセージ（Koishi は再送しません）。コネクターは再接続を続けます。 |
| `owned` | 対応しています。コネクターは、キャラクターの返信以外は何も送信しません。Koishi の他のプラグインを止めることはできません（手順 1 を参照）。 |

各プラットフォームの規則は、引き続き適用されます。例えば、公式の QQ ボット API では、ボットから自発的に送信できるメッセージが厳しく制限されているため、アウトボックスの配信が `failed` になることがあります。

## テスト

`tests/test_satori_connector.py` は、satori-python とネットワークなしで実行できます。要素オブジェクト、アカウント、personagent を模擬します。
