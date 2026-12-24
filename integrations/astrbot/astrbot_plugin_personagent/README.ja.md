# astrbot_plugin_personagent

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

このプラグインは、[AstrBot](https://github.com/AstrBotDevs/AstrBot) を [personagent](https://github.com/wangkant/personagent) に接続します。登録したチャットをキャラクターに転送し、返信をチャットに送信します。

必要になるのは、すでに AstrBot を動かしている場合だけです。personagent のページの **チャットアプリ** で連携するプラットフォームは、このプラグインを使用しないか、自動的にインストールします。

## インストール

AstrBot を一度起動し、personagent をインストールしておく必要があります。

**同じコンピューターの場合：** 次のコマンドを実行します。

```bash
personagent connect astrbot                     # フォルダー、グループ、ユーザーについて質問します
personagent connect astrbot <data フォルダー>   # 質問しません。リストは空の状態です
```

`<data フォルダー>` は AstrBot の `data` フォルダーです。このコマンドはプラグインをコピーし、両方に同じトークンを書き込みます。もう一度実行しても、登録したリストは保持されます。personagent を更新するたびに実行してください。主なオプションは次のとおりで、いずれも data フォルダーと一緒に指定します。

| オプション | 効果 |
|---|---|
| `--qq`、`--no-qq` | NapCat を介した QQ の転送を開始または停止します |
| `--platform <name> --token <token>` | AstrBot で Telegram、Discord、Slack、KOOK、Lark、QQ のいずれかも有効にします |
| `--url https://...` | 別の場所にある personagent のアドレス |

**別のコンピューターの場合：** [最新のリリース](https://github.com/wangkant/personagent/releases/latest)から `astrbot_plugin_personagent.zip` をダウンロードし、AstrBot のプラグインページの **Install from File** でアップロードします。続いて、`personagent_url` と `connector_token` を設定します。更新するときも同じ手順です。AstrBot 4.29 より前のバージョンでは、先に古いプラグインをアンインストールし、設定ファイルは残してください。

その後、AstrBot を再起動し、personagent を起動して（`personagent up` または `personagent run`）、登録したグループでキャラクターの名前を呼びます。

## 設定

| キー | 既定値 | 意味 |
| --- | --- | --- |
| `groups` | `[]` | 転送するグループ。空の場合は転送しません |
| `dm_users` | `[]` | DM を転送する相手。空の場合は転送しません |
| `personagent_url` | `http://127.0.0.1:8080` | personagent のアドレス。ループバック、またはトークンを使用する HTTPS |
| `connector_token` | `""` | personagent の `CONNECTOR_TOKEN` |
| `timeout_s` | `420` | 返信を待つ秒数。personagent の `LLM_TIMEOUT_S` の 3 倍より大きくしてください |
| `excluded_platforms` | `["aiocqhttp"]` | 転送しないアダプター。`aiocqhttp` は NapCat を介した QQ です |
| `block_default` | `true` | キャラクターのチャットで、AstrBot 自身のモデルの返信を止めます |
| `forward_quoted_text` | `true` | 引用されたメッセージの本文と送信者を送信します |
| `quote_max_chars` | `200` | 引用する本文の最大文字数 |
| `max_inline_image_bytes` | `4000000` | メッセージとともに送信する画像の最大サイズ。これより大きい画像は、縮小して送信します |
| `outbox_enabled` | `true` | キャラクターが自発的に送信するメッセージを届けます |
| `outbox_wait_s` | `25` | そのメッセージを取得する 1 回のリクエストの待ち時間（秒）。最大 30 |
| `connector_id` | `""` | この AstrBot の名前。空欄の場合は一度だけ生成して保持します。2 つの AstrBot には別々の名前が必要です |

チャットで `/sid` を送信すると、チャットの ID が表示されます。`groups` と `dm_users` では、ID だけの項目はすべてのアダプターに、`telegram:ID` は 1 つのアダプターに一致します。`telegram:*` は、そのアダプターの同じ種類のチャットをすべて転送します。単独の `*` はすべてを転送し、personagent の `ACCESS_GROUPS` と `ACCESS_DM_USERS` で判断します。

### personagent を動かせる場所

- **同じコンピューター：** 既定のアドレスのままにします。
- **別のコンピューター：** HTTPS を使用し、両方に同じトークンを設定します。暗号化されていない HTTP での別のコンピューターへの送信は拒否されます。
- **Docker の AstrBot：** コンテナーの中では、`127.0.0.1` はコンテナー自身です。ホストネットワーク（`network_mode: host`。Docker Desktop では 4.34 以降でホストネットワークを有効にします）または HTTPS のアドレスを使用してください。

<a id="napcat-経由の-qq"></a>

## NapCat を介した QQ

公式の QQ ボットには、AstrBot も NapCat も必要ありません。NapCat は 2026 年 11 月に提供を終了し、現在はダウンロードできません。すでに入手している NapCat で QQ アカウントを使用する場合は、次のように設定します。

1. `personagent connect astrbot <data フォルダー> --qq` を実行します。`excluded_platforms` から `aiocqhttp` が削除され、personagent に `CONNECTOR_QQ_PLATFORMS=aiocqhttp` が設定されます。どちらも変更しないでください。変更すると、QQ のチャットの記憶が見つからなくなります。
2. personagent の `.env` の `QQ_BOT_ID` に、アカウントの番号を設定します。
3. `groups` にグループを登録します。personagent の `ACCESS_GROUPS` に QQ のグループを登録している場合は、そこにも追加してください。DM に返信するのは、`ADMIN_IDS` または `ACCESS_DM_USERS` のアカウントだけです。
4. 発言の多いグループでは、AstrBot の `platform_settings.rate_limit` の値を上げるか、オフにします。既定では、1 分間に 30 件を超えるメッセージが遅延します。

NapCat での手順とアカウントのリスクは、[デプロイガイド](https://github.com/wangkant/personagent/blob/main/docs/deploy.ja.md#napcatonebotを介した-qq)で説明しています。

## プラットフォーム

キャラクターは、プラットフォームが提供する範囲で、テキスト、メンション、引用、画像、スタンプ、音声メッセージを受信し、そのプラットフォームの形式で返信します。プラットフォームと AstrBot のアダプターには、次の制限があります。

| アダプター | 制限 |
| --- | --- |
| `aiocqhttp` | Markdown は入力したとおりに表示されます |
| `qq_official`、`qq_official_webhook` | グループでは、ボットへのメンションだけが届きます。名前は QQ が送信する場合だけ使用でき、メンションはできません。返信できるのは 60 分以内で、自発的な送信はできません |
| `telegram` | BotFather のプライバシーモードがオンの場合、グループではコマンド、メンション、返信だけが届きます。アニメーションのスタンプは表示できません。メンションされた人は、一度発言した後に認識されます |
| `discord` | Message Content Intent が必要です |
| `slack` | キャラクターが自発的に送信するメッセージは、スレッドではなくチャンネルに届きます |
| `kook` | AstrBot 4.25.5 では、画像、ファイル、音声メッセージ、動画だけのメッセージが破棄されます。4.30.5 では転送されます |
| `lark` | グループのすべてのメッセージを読む権限がない場合、ボットへのメンションだけが届きます。名前、引用、転送されたメッセージ、画像には、それぞれ権限が必要です。必要な権限は、personagent のページに表示されます |
| `dingtalk` | グループでは、ボットへのメンションだけが届きます。返信でメンションと引用は使用できません |
| `line` | 引用された本文は届かず、返信でメンションは使用できません。画像の送信には、公開された HTTPS の `callback_api_base` が必要です。キャラクターが自発的に送信するメッセージは、プッシュメッセージの上限に含まれます |
| `mattermost` | 他のボットと Webhook のメッセージは転送されません |
| `misskey` | チャットとルームだけに対応し、公開ノートは転送されません。新しいアカウントでは、プライバシー設定を変更するまで、相互フォローの相手からのメッセージだけが届きます |
| `satori` | 1 つのサーバーのすべてのチャンネルが、1 つの会話として扱われます |
| `webchat` | DM のみです |
| `wecom` | DM のみで、引用には対応していません。カスタマーサービスモードでは、自発的な送信はできません |
| `wecom_ai_bot` | グループでは、ボットへのメンションだけが届きます。メンションと自発的な送信はできません。長時間接続で画像を送信するには、`msg_push_webhook_url` が必要です。AstrBot で `wecom_ai_bot_name` を設定してください |
| `weixin_official_account` | DM のみです。パッシブモードでは、1 件のメッセージに対して 5 秒以内に 1 回だけ返信でき、画像は使用できません。自発的な送信はできません |
| `weixin_oc` | DM のみです |

## トラブルシューティング

AstrBot のログでは、このプラグインの行は `personagent:` で始まります。

| ログのメッセージ | 対処方法 |
| --- | --- |
| `refusing unsafe personagent_url`、`outbox off` | ループバック、または `connector_token` を設定した HTTPS を使用してください |
| `agent refused the request (403): invalid request envelope` | 両方のトークンを一致させ、時計を合わせてください。プロキシが本文を変更しないようにしてください |
| `agent refused the request (403): stale or invalid sent_at` | メッセージが personagent の `CONNECTOR_MAX_EVENT_AGE_S` より古いものです。多くの場合、長い停止の後に発生します |
| `agent refused the request (403): authentication required`、`only local requests accepted` | 両方に同じトークンを設定してください |
| `agent at capacity (429)` | personagent の `CONNECTOR_MAX_INFLIGHT` を上げてください |
| `agent rejected the body as too large (413)` | personagent の `SERVER_MAX_BODY_BYTES` を上げてください |
| `timed out waiting for the agent` | `timeout_s` を上げるか、より速いモデルを選択してください |
| `agent request failed` | personagent が動作していないか、アドレスが正しくありません。`/v1/events` を付けないベースアドレスを指定してください |
| `outbox: agent has no outbox` | personagent の `CONNECTOR_OUTBOX_ENABLED` がオフになっています |
| `outbox: no running platform` | AstrBot で、アダプターがオフになったか、名前が変更されました |

AstrBot 自身のモデルが返信する場合は、personagent に接続できていないか、チャットがリストに登録されていません。誰も返信しない場合は、キャラクターが返信しないことを選んだか、チャットが承認待ちです（`personagent access`）。`personagent doctor` を実行してから、personagent のログを確認してください。

プロトコルは [docs/connectors.md](https://github.com/wangkant/personagent/blob/main/docs/connectors.ja.md) で説明しています。
