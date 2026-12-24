# Matrix コネクター

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português (Brasil)](README.pt-BR.md) | [Русский](README.ru.md)

このコネクターは、[personagent](https://github.com/wangkant/personagent) を Matrix のルームに接続します。[mautrix ブリッジ](https://docs.mau.fi/bridges/)を介して、WhatsApp、Signal、Messenger、Instagram、Google Messages などのネットワークにも接続できます。ブリッジはサードパーティのソフトウェアで、自分で管理するホームサーバー上で、自分で運用します。personagent のページから連携するプラットフォームには、ブリッジは必要ありません。

personagent は、このコネクターを使わずに Matrix に直接接続することもできます。ページの **チャットアプリ** または `personagent connect matrix` で、ホームサーバーのアドレス、ボットのアカウントのパスワードまたはアクセストークン、自分の Matrix ID を入力します。この組み込みの接続では、エンドツーエンド暗号化を使わないルームだけを読み、その Matrix ID から招待したルームにだけ参加します。暗号化されたルームを読む場合、ブリッジのポータルや他の人に招待されたルームで返信する場合、または返信するルームと相手を許可リストで指定する場合は、このコネクターを使用してください。

コネクターは、[matrix-nio](https://github.com/matrix-nio/matrix-nio) を使用した小さな独立したプロセスです。matrix-nio は、libolm なしでエンドツーエンド暗号化に対応しています。コネクターは通常の Matrix ユーザーとしてホームサーバーにログインし、許可されたルームの各メッセージを共通形式のイベントとして personagent の `POST /v1/events` に転送し（[docs/connectors.md](../../docs/connectors.ja.md)）、返信をルームに投稿します。アウトボックスもポーリングするため、先に話しかけるメッセージ、確認の質問、失敗を伝えるメッセージも Matrix に届きます。

## 機能

受信（許可されたルームのメッセージごと）：

- イベントのプラットフォームは `matrix` で、元の Matrix ID を使用します。personagent には `matrix:@alex:example.org` や `matrix:!room:example.org` として保存されます。
- ボットの `m.direct` に含まれるルームと、ボットと `MATRIX_IGNORE_USERS` のユーザーを除くメンバーが 1 人だけのルームは、DM として扱います。DM は相手ごと、グループはルームごとに区別します。`MATRIX_GROUPS` に ID で登録したルームは、常にグループです。
- メッセージがボットへのメンションまたは返信である場合と、ボットのメッセージのスレッドにある場合、`addressed` は true です。メンションは `m.mentions` で判定します。`m.mentions` を送信しない古いクライアントでは、本文中のピルまたはボットのユーザー ID で判定します。
- 返信には、引用されたメッセージの送信者とテキストが付きます。コネクターは最近のイベントのキャッシュを使用するか、親のイベントを取得します。古いクライアントが先頭に付ける引用（`> <@alex:example.org> ...`）は取り除くため、他の人の言葉が送信者の言葉として読まれることはありません。
- 4 MB までの画像とスタンプはダウンロードし、暗号化されたルームでは復号して、バイト列で personagent に送信します。音声メッセージ、動画、ファイル、ダウンロードできない画像は `media` セグメントとして送信し、ファイルには名前を付けます。暗号化されていないルームの 4 MB を超える画像については、代わりにホームサーバーのプレビューを送信します。
- 1 つのルームのメッセージは、送信された順序で personagent に届きます。画像の後のメッセージは、画像のダウンロードが完了するまで待ちます。personagent は複数の返信を同時に処理できます。
- 時刻には、ホームサーバーの `origin_server_ts` を使用します。
- ボット自身のメッセージ、`m.notice` のメッセージ（ボットが送信する種類）、編集、リアクション、`MATRIX_IGNORE_USERS` のメッセージ、起動時の最初の同期で返される過去のメッセージ、`MATRIX_MAX_EVENT_AGE_S` より古いメッセージ（ブリッジが新しいルームに追加する履歴など）は無視します。

送信：

- テキストの返信は `m.text` です。グループで誰かをメンションする場合、返信はピルで始まり、その相手を `m.mentions` に含めます。その他の返信の `m.mentions` は空であるため、本文中の名前がクライアントで通知になることはありません。
- 画像の返信はアップロードし、暗号化されたルームでは暗号化します。
- DM またはボット宛てのメッセージを処理している間は、入力中の表示を送信します。
- スレッドのメッセージには、そのスレッドで返信します。
- personagent がメッセージを引き受けると、ボットはメッセージを既読にします（`MATRIX_READ_RECEIPTS_ENABLED`）。ブリッジを介している場合は、相手のネットワークで既読として表示されます。
- アウトボックスのメッセージは、その会話のメッセージが最後に届いたルームに送信します。イベントの `reply_handle` はルーム ID です。

## インストール

動作中の personagent と、ボット用の Matrix アカウントが必要です。人が使用しているアカウントと共用せず、専用のアカウントを作成してください。

コネクターはこのリポジトリのスクリプトです。`matrix-nio` は personagent の依存関係に含まれていないため、リポジトリのコピー（クローンまたは GitHub の ZIP）と、専用の Python 環境が必要です。personagent の `.venv` があるクローンでは、その環境にインストールします。

```bash
.venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

personagent を PyPI から pip でインストールした場合や、uvx で実行している場合は、コピーと同じ場所に別の venv を作成します。

```bash
python -m venv connector-venv
connector-venv/bin/python -m pip install -r integrations/matrix/requirements.txt
```

Windows のインタープリターは、`.venv\Scripts\python.exe` または `connector-venv\Scripts\python.exe` です。次に、設定ファイルをコピーします。

```bash
cp integrations/matrix/.env.example integrations/matrix/.env
```

`integrations/matrix/.env` を編集します。

```ini
MATRIX_URL=https://matrix.example.org
MATRIX_USER_ID=@nova:example.org
MATRIX_PASSWORD=...
MATRIX_GROUPS=!AbCdEf:example.org
MATRIX_DM_USERS=@alex:example.org
PERSONAGENT_URL=http://127.0.0.1:8080
```

personagent と同じコンピューターで、同じインタープリターを使用してコネクターを起動します。

```bash
.venv/bin/python integrations/matrix/matrix_connector.py
# or: .venv/bin/python integrations/matrix/matrix_connector.py --config /path/to/matrix.env
```

`MATRIX_GROUPS` に登録したルームにボットを招待すると、ボットが参加します。Element では、ルーム ID はルーム設定の詳細に表示されます。

### ログイン

最も簡単なのは、パスワードでログインする方法です。コネクターは、取得したセッション（ユーザー ID、デバイス ID、アクセストークン）を `MATRIX_STORE_DIR/session.json` に保存し、次の起動時に再利用します。そのため、再起動しても新しいデバイスは作成されません。もう一度ログインするには、このファイルを削除します。

既存のアクセストークンを使用するには、`MATRIX_ACCESS_TOKEN` を設定します。コネクターは、トークンのアカウントをホームサーバーに問い合わせます。自分が使用しているセッションのトークンは使用しないでください。そのセッションからログアウトすると、ボットもログアウトします。

ホームサーバーがボットをログアウトさせると（`M_UNKNOWN_TOKEN`）、コネクターはその内容を示すエラーで停止します。パスワードでログインしている場合は、もう一度起動するとログインし直します。`MATRIX_ACCESS_TOKEN` を使用している場合は、先に新しいトークンを設定してください。その他の理由で同期に失敗した場合は、間隔を 2 倍ずつ、最長 1 分まで延ばしながら再試行します。

### personagent を動かせる場所

この規則はプロトコルで定められています。`PERSONAGENT_URL` は、ループバックアドレス、または `CONNECTOR_TOKEN` に personagent の `CONNECTOR_TOKEN` と同じ値を設定した HTTPS でなければなりません。それ以外の場合、コネクターは起動しません。1 台のコンピューターだけで使用する場合も、プロキシやトンネルを設置する前に、両方にトークンを設定してください。

## 設定

すべての設定は [.env.example](.env.example) に記載しています。リストはカンマで区切ります。グロブを使用でき、`@*:example.org` はサーバー全体に一致します。空のリストでは、誰にも返信しません。単独の `*` は全員に一致し、イベントに `prefiltered: false` を付けます。この場合は、personagent の `ACCESS_GROUPS` と `ACCESS_DM_USERS` だけで判断し、登録のないプラットフォームには返信しません。

| 設定 | 既定値 | 意味 |
|---|---|---|
| `MATRIX_GROUPS` | | 返信するグループのルーム ID。`*` は、ボットが参加しているすべてのルームです。 |
| `MATRIX_DM_USERS` | | DM でボットと会話できる相手。`*` は全員です。 |
| `MATRIX_INVITE_FROM` | | 招待を受け入れる相手。`MATRIX_GROUPS` に登録したルームへの招待と、`MATRIX_DM_USERS` の相手からの DM への招待は、常に受け入れます。その他の招待は保留されます。 |
| `MATRIX_IGNORE_USERS` | | 返信しない相手。DM とグループを区別するときのメンバーにも数えません。 |
| `MATRIX_E2EE_ENABLED` | `false` | エンドツーエンド暗号化。[エンドツーエンド暗号化](#エンドツーエンド暗号化)を参照してください。 |
| `MATRIX_TIMEOUT_S` | `420` | 1 回の返信の制限時間。personagent の `LLM_TIMEOUT_S` の 3 倍より大きくしてください。 |
| `MATRIX_OUTBOX_ENABLED` | `true` | personagent のアウトボックスをポーリングします。 |
| `MATRIX_READ_RECEIPTS_ENABLED` | `true` | personagent がメッセージを引き受けると、既読にします。 |
| `MATRIX_MAX_EVENT_AGE_S` | `300` | これより古いメッセージを無視します。 |

## ブリッジ：WhatsApp、Signal、Messenger、Instagram など

mautrix ブリッジは、他のネットワークにそのネットワークのアカウントでログインし、チャットをポータルと呼ばれる Matrix のルームに反映します。相手は全員、`@whatsapp_4912345:example.org` のようなゴーストユーザーとして Matrix に表示されます。ボットの Matrix アカウントでブリッジにログインすると、キャラクターがそのネットワークで会話できます。例えば、WhatsApp の相手がキャラクターの番号にメッセージを送信すると、ブリッジがポータルのルームに投稿し、このコネクターが転送します。返信は同じ経路で戻ります。

| ネットワーク | ブリッジ |
|---|---|
| WhatsApp | [mautrix-whatsapp](https://github.com/mautrix/whatsapp) |
| Signal | [mautrix-signal](https://github.com/mautrix/signal) |
| Facebook Messenger、Instagram の DM | [mautrix-meta](https://github.com/mautrix/meta) |
| Google Messages（Android スマートフォンを介した RCS と SMS） | [mautrix-gmessages](https://github.com/mautrix/gmessages) |
| Google Voice、LinkedIn、Twitter/X の DM、Bluesky の DM、Google Chat、iMessage | その他の [mautrix ブリッジ](https://github.com/mautrix) |
| Telegram、Discord、Slack、Zulip、IRC | ブリッジもありますが、ブリッジなしで接続できます。personagent は、Telegram、Discord、Zulip、IRC には直接、Slack にはページから実行する AstrBot を介して接続します。 |

設定手順：

1. 自分で管理するホームサーバー（Synapse など、アプリケーションサービスに対応したサーバー）を用意し、[ドキュメント](https://docs.mau.fi/bridges/)に従ってブリッジをインストールします。ブリッジの `permissions` で、ボットのアカウントに `user` の権限を設定します。
2. Element にボットとしてサインインし、ブリッジのボット（例：`@whatsappbot:example.org`）とのチャットを開いて、`login` を送信します。キャラクターが使用するネットワークのアカウントを連携します。WhatsApp、Signal、Google Messages では、キャラクター用のスマートフォンで QR コードをスキャンします。Messenger と Instagram では、Meta のログイン情報を入力します。[ブリッジの使い方](https://docs.mau.fi/bridges/general/using-bridges.html)を参照してください。
3. コネクターがポータルに参加し、ブリッジ自身のメッセージを無視するように設定します。

   ```ini
   MATRIX_INVITE_FROM=@whatsappbot:example.org
   MATRIX_IGNORE_USERS=@whatsappbot:example.org,@whatsapp_4900000000:example.org
   MATRIX_DM_USERS=@whatsapp_*:example.org
   MATRIX_GROUPS=!groupPortal:example.org
   ```

   `MATRIX_IGNORE_USERS` の 2 番目の項目は、キャラクター自身の番号に対応するブリッジのゴーストです。[ダブルパペッティング](https://docs.mau.fi/bridges/general/double-puppeting.html)を使用しない場合、キャラクター用のスマートフォンで入力したメッセージがこのゴーストから Matrix に届き、ボットが自分自身に返信してしまいます。`MATRIX_GROUPS=*` では、ボットが参加しているすべてのグループのポータルを転送し、personagent は `ACCESS_GROUPS` に `matrix:!room:server` として登録したルームだけに返信します。コネクター側でルームを選択するには、ここにルーム ID を登録します。

### ブリッジでのアカウントの扱い

- ブリッジは、そのネットワークの非公式のクライアントです。通常のユーザーアカウントで（リンクされたデバイスまたは Web セッションとして）ログインします。ボット用の API は使用せず、アカウントがボットであることもネットワークには表示されません。
- キャラクターには専用のアカウントが必要です。通常は専用の電話番号も必要で、スマートフォンを接続できる状態に保つ必要があります。WhatsApp は、スマートフォンが約 2 週間オフラインになると、リンクされたデバイスを切断します。Google Messages は、Android スマートフォンがオンラインの間だけ動作します。
- グループチャットでは、キャラクターのアカウントは他のメンバーと同じように表示されます。参加者には、相手がボットであることを伝えてください。
- リアクション、編集、削除、投票、通話は personagent に転送されません。

### 各ネットワークの規約

接続する前に、各ネットワークの規約を確認してください。

- [WhatsApp](https://www.whatsapp.com/legal/terms-of-service) は、自動メッセージの送信を認められない通信として挙げ、許可していない個人以外の利用を禁止しています。違反したアカウントは停止されることがあります。自動化のために認められている手段は WhatsApp Business Platform で、ブリッジはこれを使用しません。
- [Signal](https://signal.org/legal/) も、自動メッセージの送信を認めていません。
- [Facebook](https://www.facebook.com/terms.php) と [Instagram](https://help.instagram.com/581066165581870) は、Meta の許可のない自動アクセスを禁止しています。Meta は、認識できないクライアントからログインしたアカウントをロックすることがあります。
- Google Messages には、[Google の利用規約](https://policies.google.com/terms)と、SMS と RCS に関する携帯電話会社の規約が適用されます。自動メッセージに料金や制限が課されることがあります。

失っても問題のない専用のアカウントを使用し、相手がボットであることを知っている会話だけで使用してください。[ボットが使用するアカウント](../../docs/deploy.ja.md#ボットが使用するアカウント)も参照してください。

## エンドツーエンド暗号化

`MATRIX_E2EE_ENABLED=false`（既定値）の場合、ボットは暗号化されていないルームだけを読みます。暗号化されたルームでは、メッセージを復号できないことをログに記録し、暗号化されていない返信を送信することはありません。

`MATRIX_E2EE_ENABLED=true` の場合：

- `MATRIX_STORE_DIR`（既定ではスクリプトと同じ場所の `runtime/`。Git の対象外です）に、デバイスの鍵と同期トークンを保存します。このフォルダーは削除しないでください。失うと、ボットは新しいデバイスになり、それ以前に暗号化された内容を読めなくなります。
- 再起動しても同じデバイスを使用する必要があります。パスワードでログインしている場合は、保存されたセッションによって維持されます。アクセストークンを使用している場合は、`MATRIX_DEVICE_ID` にトークンのデバイスを設定します。
- ボットは、検証済みかどうかにかかわらず、ルームのすべてのデバイスと鍵を共有します。対話形式の検証はできないため、他の参加者にはデバイスが未検証と表示されます。鍵のバックアップとクロス署名はありません。
- 鍵が届いていないメッセージは、ログに記録して無視します。再試行はしません。
- mautrix ブリッジは、ポータルを暗号化できます（[エンドツーブリッジ暗号化](https://docs.mau.fi/bridges/general/end-to-bridge-encryption.html)）。鍵はサーバー上のブリッジが保持するため、この暗号化による保護はブリッジまでです。その先では、相手のネットワーク独自の暗号化が使用されます。ブリッジがポータルを暗号化している場合は、`MATRIX_E2EE_ENABLED` をオンにしてください。

## テスト

`tests/test_matrix_connector.py` は、Matrix のクライアントと personagent を模擬します。matrix-nio とネットワークなしで実行できます。

```bash
python -m pytest tests/test_matrix_connector.py
```
