# コネクタープロトコル

[English](connectors.md) | [简体中文](connectors.zh-CN.md) | [繁體中文](connectors.zh-TW.md) | 日本語 | [한국어](connectors.ko.md) | [Español](connectors.es.md) | [Français](connectors.fr.md) | [Deutsch](connectors.de.md) | [Português (Brasil)](connectors.pt-BR.md) | [Русский](connectors.ru.md)

コネクターは、1 つのチャットプラットフォーム、または複数のプラットフォームに対応するプログラムを、personagent に接続します。受信したメッセージを共通形式のイベントに変換して `POST /v1/events` に送信し、レスポンスに含まれる返信をチャットに送信します。先に話しかけるメッセージなど、キャラクターが自発的に送信するメッセージは、`POST /v1/outbox` から取得します。

| コネクター | プラットフォーム | コード |
|---|---|---|
| 組み込み | QQ、WeChat、Telegram、Discord、Matrix、Twitch、IRC、Zulip、VK、Stoat | `persona_agent/direct/` |
| [AstrBot プラグイン](../integrations/astrbot/astrbot_plugin_personagent/README.ja.md) | AstrBot が対応するプラットフォーム | `integrations/astrbot/` |
| [Satori](../integrations/satori/README.ja.md) | Koishi などの Satori サーバーが対応するプラットフォーム | `integrations/satori/` |
| [Matrix](../integrations/matrix/README.ja.md) | 暗号化された Matrix のルームと、mautrix ブリッジを介した WhatsApp、Signal など | `integrations/matrix/` |

## コネクターを書く

1. メッセージを受信します。ボット自身のメッセージと、メッセージ以外のイベントは無視します。
2. [イベント](#イベントpost-v1events)を組み立てて送信します。
3. `replies` を順番に、それぞれ別のメッセージとして送信します。`owned` が true の場合は、他のボットに返信させないでください。
4. ボットから自発的に送信できるプラットフォームでは、[アウトボックス](#アウトボックスpost-v1outbox)のループも実行します。

Python のヘルパー [`integrations/sdk`](../integrations/sdk/README.ja.md) は、リクエストに署名し、チャットごとにメッセージの順序を保ち、personagent の再起動を待ち、アウトボックスのループを実行します。README に、そのまま動作するコネクターの例があります。

personagent に組み込まれているプラットフォームは、`persona_agent/direct/` の 1 つのモジュールで、`base.py` の `Platform` を実装しています。`persona_agent/direct/__init__.py` に登録し、ページに表示する入力欄と手順は `persona_agent/connections.py` に記述します。簡潔な例として `zulip.py` があります。

コネクターを試すには、動作中の `personagent up`、またはキャラクターのみを動かす `personagent run` を使用し、`curl http://127.0.0.1:8080/health` で確認します。ポートは `.env` の `SERVER_PORT` です。8080 が使用中の場合、`up` は別のポートを書き込みます。

## アドレスと署名

送信先は、ループバックアドレス、またはトークンを使用する HTTPS に限定し、それ以外には送信しないでください。サーバー側の設定は、[エンドポイントを公開する](deploy.ja.md#エンドポイントを公開する)で説明しています。

`CONNECTOR_TOKEN` は、ページと `personagent up` が `.env` に作成します。空欄の間は、同じコンピューターのプログラムだけを、ヘッダーなしで受け付けます。設定すると、すべてのリクエストに次のヘッダーが必要です。

| ヘッダー | 値 |
|---|---|
| `X-Personagent-Token` | トークン |
| `X-Personagent-Timestamp` | Unix 時刻（秒）。personagent の時計とのずれは 5 分以内 |
| `X-Personagent-Nonce` | 毎回新しいランダムな値。128 文字まで |
| `X-Personagent-Signature` | `sha256=` に続けて、`timestamp + "." + nonce + "." + body` の HMAC-SHA256 を 16 進数で表した値。鍵はトークンです |

署名の対象は、実際に送信する本文のバイト列です。トークンは署名の鍵でもあるため、ログに記録しないでください。

personagent は、ID を `telegram:-1001234` のように `platform:id` の形式で保存します。コネクターは元の ID を送信し、接頭辞は personagent が付けます。プラットフォーム名には、`:` を含まない小文字の名前を 1 つ決め、以後は変更しないでください。記憶はこの名前で管理されます。`CONNECTOR_QQ_PLATFORMS` に登録したプラットフォームだけは、ID を QQ の番号として接頭辞なしで保存します。

<a id="受信post-v1events"></a>

## イベント：`POST /v1/events`

```json
{
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "conversation_name": "Climbing",
  "sender_id": "42",
  "sender_name": "Alex",
  "bot_id": "7000",
  "message_id": "881",
  "sent_at": 1790320000,
  "addressed": true,
  "segments": [{"type": "text", "text": "Nova, how was your day?"}],
  "connector_id": "my-bot-1",
  "reply_handle": "-1001234",
  "capabilities": ["outbox", "quote_text"]
}
```

| フィールド | 意味 |
|---|---|
| `platform`、`conversation_type`、`sender_id`、`message_id`、`sent_at` | 必須。`conversation_type` は `group` または `dm`、`sent_at` は Unix 時刻（秒） |
| `conversation_id` | グループでは必須 |
| `conversation_name`、`sender_name`、`bot_id` | 参加者に表示される名前と、ボット自身の ID |
| `conversation_link` | グループを開く `https://` のアドレス。512 文字まで。ページのチャットに表示され、後のメッセージで省略しても保持されます。 |
| `parent_id` | この会話が Discord のようなスレッドの場合、スレッドが属するグループ。スレッドの文脈と記憶は独立しています。スレッド自体が登録されていない限り、返信、承認待ち、拒否、ミュートの扱いはグループと同じです。`conversation_name` にはグループの名前を指定してください。 |
| `thread_name` | スレッドの名前。127 文字まで。ページでは、グループの名前の後に表示されます。 |
| `addressed` | メッセージがボットへのメンションまたは返信の場合は true。転送されたメッセージに含まれるメンションは対象外です。 |
| `segments` | 内容（順番どおり）。次の表を参照してください。 |
| `connector_id`、`reply_handle` | アウトボックスに必要な文字列。`connector_id` は、コネクターごとに異なる固定の ID で、128 文字まで。`reply_handle` は、後でそのチャットに送信するために必要な値で、512 文字まで。条件に合わない値は、エラーにならずに無視されます。 |
| `capabilities` | `outbox`：アウトボックスをポーリングする。`quote_text`：引用されたテキストを送信する。`text_only`：チャットに画像を表示できない |
| `prefiltered` | 既定値は true。`ACCESS_GROUPS` または `ACCESS_DM_USERS` にそのプラットフォームの登録がない限り、転送したすべてのメッセージに返信します。false の場合は、登録されたものだけに返信します。新しいチャットで承認を求めるには、`.env` の `ACCESS_APPROVAL_PLATFORMS` にプラットフォーム名を追加します。 |
| `proactive` | [アウトボックスを使わずに話しかける](#アウトボックスを使わずに話しかける)を参照してください |

| セグメント | フィールド |
|---|---|
| `text` | `text` |
| `mention` | `user_id`、`name`。`user_id` が `bot_id` と同じ場合は、ボットへのメンションです。 |
| `image` | `url` または `b64`。画像として送信されたスタンプには `sticker: true` を付けます。 |
| `emoji` | カスタム絵文字またはプラットフォームのスタンプの `name` と `id` |
| `media` | `kind`：`voice`、`video`、`file`、`photo`、`sticker` のいずれか。ファイルには `name`、音声メッセージには `transcript`、スタンプには `emoji` を付けます。キャラクターが見ることのできない内容に使用します。 |
| `forward` | 元の送信者の `name`。以降のセグメントは転送された内容で、送信者自身の言葉ではありません。 |
| `reply` | 引用されたメッセージの `message_id`、`text`、`sender_id`、`sender_name` |

メディアは必ず `media` セグメントで表してください。「（音声メッセージ）」のような文字列にすると、送信者が入力した言葉として読まれます。

レスポンス：

```json
{"handled": true, "owned": true, "replies": [
  {"type": "text", "text": "not bad, rained all afternoon", "mention_user_id": "telegram:42"},
  {"type": "image", "b64": "..."}
]}
```

- `owned`：personagent がメッセージを引き受けたことを示します。キャラクターが返信しないことを選び、`replies` が空の場合も true です。false は、チャットが登録されていないか、personagent が返信できないことを示します。その場合は、他のボットが返信してもかまいません。
- `mention_user_id`：この相手にメンションします。値は `platform:id` の形式です。使用する前に接頭辞を取り除いてください。
- `reason: "excuse"`：モデルの失敗により送信される短いメッセージです。他のメッセージと同じように送信してください。
- `handled`：何かが送信されたことを示します。統計のための値です。

規則：

- **制限時間：** リクエストは、1 回の返信が終わるまで続きます。前のメッセージの処理を待つことがあるため、`LLM_TIMEOUT_S` の 3 倍以上（既定値では 360 秒）を確保してください。
- **続けて届いたメッセージ：** 1 回の返信にまとめられます。返信は最後のメッセージのリクエストにだけ含まれ、他のリクエストは返信なしの `owned: true` を返します。
- **重複したメッセージ：** 再び返信することはなく、返信なしの `owned: true` を返します。タイムアウトした場合は、メッセージを再送しないでください。再起動中など、接続に失敗した場合は、同じイベントを同じ `message_id` で再送してください。
- **記憶コマンド：** 返信の処理中に届いた場合、結果は後でアウトボックス、または待機中のリクエストのレスポンスで返されます。
- **古いメッセージ：** 起動の直後に届いた、10 分以上前のグループのメッセージは、読みますが返信しません。

## アウトボックス：`POST /v1/outbox`

personagent は、メッセージが用意されるか、`wait_s`（最大 30）秒が経過するまで、リクエストを保持します。次のリクエストで、前回の結果を報告します。

```json
{"kind": "outbox.pull", "connector_id": "my-bot-1", "wait_s": 25, "max_deliveries": 10,
 "acks": [{"delivery_id": "d_5c1f", "status": "sent", "sent_items": 1}]}
```

```json
{"deliveries": [{
  "delivery_id": "d_9a07",
  "conversation_key": "telegram:-1001234",
  "reply_handle": "-1001234",
  "platform": "telegram",
  "conversation_type": "group",
  "conversation_id": "-1001234",
  "reason": "proactive",
  "expires_in_s": 300,
  "items": [{"type": "text", "text": "anyone still up?"}]
}], "next_wait_s": 25}
```

`items` の形式は `replies` と同じです。`reason` は `proactive`、`follow_up`、`excuse` のいずれかです。チャットに送信できるのは、そのチャットから `reply_handle` の付いたメッセージが届いた後です。

| `status` | 意味 |
|---|---|
| `sent` | すべて送信した |
| `partial` | 最初の `sent_items` 件を送信した |
| `failed` | 何も送信できなかった |
| `expired` | `expires_in_s` 秒以内に送信を開始できなかった |
| `refused` | コネクターがこのチャットを扱わなくなった |
| `unsupported` | このチャットへの送信をプラットフォームが許可していない。`reply_handle` が変わるまで、personagent は送信を試みません。 |

- 配信は一度だけ渡されます。同じ `delivery_id` を 2 回送信しないでください。
- 1 つのチャットへの配信は順番に送信し、その後すぐに次のリクエストを送信してください。報告されたメッセージだけが、発言したものとして扱われます。
- 90 秒間リクエストを送信していないコネクターは、停止したとみなされ、そのコネクターへの配信は用意されません。
- `outbox_disabled` の `404` を受け取った場合は、次のリクエストまで 10 分ほど待ってください。

<a id="アウトボックスなしで自分から話しかける"></a>

## アウトボックスを使わずに話しかける

独自のスケジューラーから、DM で会話を始めることができます。`"proactive": true` と新しい `message_id` を付けて、`dm` イベントを送信してください。テキストには、「今朝が試験だった」のように、話しかけるきっかけとなる内容を 500 文字以内で指定します。相手の言葉としては保存されません。キャラクターが発言しないこともあります。`PROACTIVE_DM_COOLDOWN_S` の間隔は、この方法で話しかける場合にも適用されます。グループでは効果がありません。

## エラー

エラーの場合は `{"error": "...", "code": "..."}` を返します。`code` は変わりませんが、`error` の文は変わることがあります。

| ステータス | `code` | 原因 |
|---|---|---|
| 400 | `invalid_schema` | フィールドがないか正しくない、または本文がもう一方のエンドポイントのものです。`error` に該当する項目が示されます。 |
| 400 | `client_disconnected` | 送信中に、呼び出し側が接続を閉じました |
| 403 | `unauthenticated` | `CONNECTOR_TOKEN` が設定されておらず、呼び出し側が別のコンピューターにあります |
| 403 | `non_local_request` | `CONNECTOR_TOKEN` が設定されておらず、リクエストがブラウザー、プロキシ、または別のホスト名を経由しています |
| 403 | `invalid_envelope` | トークンまたは署名が正しくない、ヘッダーがない、時計のずれが 5 分を超えている、または nonce が使用済みです |
| 403 | `forbidden` | `/health/details`：トークンがないか正しくありません |
| 403 | `stale_event` | `sent_at` が `CONNECTOR_MAX_EVENT_AGE_S` を超えてずれているか、ミリ秒で指定されています |
| 404 | `outbox_disabled` | アウトボックスまたはキャラクターの返信がオフになっています |
| 408 | `body_timeout` | 本文の受信に 30 秒を超えました |
| 413 | `body_too_large` | 本文が `SERVER_MAX_BODY_BYTES` を超えています。多くの場合、原因は画像です。 |
| 429 | `capacity_exceeded` | 同時のリクエストが多すぎます。`Retry-After` の時間だけ待ってください。 |

## その他のエンドポイント

- `GET /health` は `{"status": "ok", "agent_enabled": true}` を返します。false は、モデルのキーが設定されていないか、返信がオフになっていることを示します。`GET /health/details` については、[エンドポイントを公開する](deploy.ja.md#エンドポイントを公開する)を参照してください。
- `/api/dashboard/` は、同じコンピューターのページと `personagent memory` が使用します。`runtime/dashboard.token` のトークンが必要です。公開されたインターフェイスではなく、形式はバージョンによって変わることがあります。スクリプトでは `personagent memory list --json` を使用してください。

## `tools/` のスクリプト

リポジトリのクローンで作業する場合に使用します。使い方は、各ファイルの冒頭に記載しています。

| スクリプト | 用途 | モデルへのリクエスト |
|---|---|---|
| `behavior_eval.py` | 発言するタイミング、キャラクターの一貫性、学習、記憶を、`tools/evals/` のテストケースで評価します。スイート `persona` と `learning` には、判定に使用する 2 つ目のモデル（`BENCH_JUDGE_MODEL`）が必要です。 | 多数。`--suite memory` では不要 |
| `import_stickers_folder.py` | フォルダー内の画像をスタンプに追加します | 画像ごとに 1 回。`--no-tag` または `--dry-run` では不要 |
| `bootstrap_from_history.py` | NapCat を介して、QQ のグループからスタンプとメッセージの長さを収集します | 不要 |
| `sticker_holdout_eval.py` | スタンプの選択を、自分で付けたラベルと照合します | 画像ごとに数回 |
| `package_smoke.py`、`welcome_smoke.py`、`window_smoke.py`、`docker_smoke.py` | インストールしたパッケージ、ページ、アプリのウィンドウ、イメージを最初から最後まで試します | 不要 |
| `locale_gaps.py`、`release_notes.py`、`make_app_icon.py`、`make_figures.py` | 不足している翻訳、リリースノート、アプリのアイコン、キャラクターのポーズの画像 | 不要 |
