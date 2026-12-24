"""The chat platforms the local page can connect.

QQ, WeChat, Telegram, Discord, Matrix, Twitch, IRC, Zulip, VK and Stoat are
connected by personagent itself (persona_agent.direct); the rest go through
the managed AstrBot. Each
platform asks only for what its owner must copy from the platform's own
console; for AstrBot every other adapter setting comes from its template for
that adapter, so a new AstrBot release brings its own defaults. Platforms
that need a public callback address are kept apart as advanced.
"""
from __future__ import annotations

import functools
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, urlsplit

from .astrbot_install import AstrBotInstallation

SCAN, KEY, ADVANCED = "scan", "key", "advanced"


@dataclass(frozen=True)
class Field:
    key: str
    label: tuple[str, str]          # en, zh
    secret: bool = True
    required: bool = True
    kind: str = "text"              # text, url, port
    default: str = ""
    one_of: str = ""                # of the fields that share this word one is needed


@dataclass(frozen=True)
class Platform:
    kind: str                       # AstrBot adapter type, also its id here
    name: tuple[str, str]
    group: str
    fields: tuple[Field, ...] = ()
    settings: dict = field(default_factory=dict)
    guide: str = ""
    note: tuple[str, str] = ("", "")
    # The platform delivers group chats to this kind of bot, not only DMs.
    groups: bool = True
    # Numbered how-to steps shown under the note, each (en, zh).
    steps: tuple[tuple[str, str], ...] = ()
    # "link": after the fields, the owner approves a sign-in through a link.
    sign_in: str = ""

    @property
    def connect_after(self) -> int:
        """How many steps come before the form is sent: up to the one that names Connect."""
        return next((i for i, (en, _zh) in enumerate(self.steps, 1) if "elect Connect" in en), len(self.steps))


def _token(key: str, en: str, zh: str) -> Field:
    return Field(key, (en, zh))


def _plain(key: str, en: str, zh: str, kind: str = "text", default: str = "") -> Field:
    return Field(key, (en, zh), secret=False, kind=kind, default=default)


def _port(default: int) -> Field:
    return Field("port", ("Callback port", "回调端口"), secret=False, required=False,
                 kind="port", default=str(default))


# Slack's documented pre-filled app link: Socket Mode on, and the scopes and
# events AstrBot's Slack adapter uses, so only the two tokens are left. The
# mention that invites the app to a channel comes as an app_mention only; any
# other comes twice, and the agent answers a message_id once.
_SLACK_MANIFEST = {
    "display_information": {"name": "personagent"},
    "features": {"bot_user": {"display_name": "personagent", "always_online": True},
                 "app_home": {"messages_tab_enabled": True, "messages_tab_read_only_enabled": False}},
    "oauth_config": {"scopes": {"bot": [
        "app_mentions:read", "chat:write", "users:read", "files:read", "files:write",
        "channels:history", "groups:history", "im:history", "mpim:history",
        "channels:read", "groups:read", "im:read", "mpim:read", "im:write"]}},
    "settings": {"event_subscriptions": {"bot_events": [
        "app_mention", "message.channels", "message.groups", "message.im", "message.mpim"]},
        "socket_mode_enabled": True, "org_deploy_enabled": False, "token_rotation_enabled": False},
}
SLACK_NEW_APP = ("https://api.slack.com/apps?new_app=1&manifest_json="
                 + quote(json.dumps(_SLACK_MANIFEST, separators=(",", ":")), safe=""))

# Callbacks go to the adapter's own port: the unified mode would route them
# through the dashboard, which the managed AstrBot does not run.
_OWN_PORT = {"unified_webhook_mode": False, "callback_server_host": "0.0.0.0"}

PLATFORMS: tuple[Platform, ...] = (
    Platform("weixin_oc", ("WeChat", "个人微信"), SCAN,
             note=("Scan with WeChat to log in a personal WeChat bot. It chats one to one; "
                   "WeChat does not deliver group messages to it.",
                   "请使用微信扫码登录个人微信机器人。该机器人仅支持私聊，微信不会向其推送群消息。"),
             groups=False),
    # Scanned through QQ's bind flow; the fields are for a bot made elsewhere.
    Platform("qq_official", ("QQ", "QQ"), SCAN,
             (_plain("appid", "AppID", "AppID"), _token("secret", "AppSecret", "AppSecret")),
             guide="https://q.qq.com/qqbot/openclaw/login.html",
             note=("Scan with mobile QQ and confirm: it creates a bot, or uses one you made, and "
                   "personagent gets its keys by itself. Then find the bot in mobile QQ to chat with it "
                   "privately or add it to a group; until the bot is certified, QQ lets it join only "
                   "groups you own or administer. In a group it receives only messages that mention it, "
                   "until the group owner selects the bot in the member list and lets it receive all "
                   "messages and speak on its own.",
                   "请使用手机 QQ 扫码并确认：将新建一个机器人或选用你已有的机器人，personagent 会自动获取其密钥。"
                   "随后在手机 QQ 中找到该机器人，即可与其私聊或将其添加到群中；机器人通过认证之前，QQ 只允许"
                   "它加入你担任群主或管理员的群。在群中，机器人默认只接收 @ 它的消息；群主可在群成员列表中"
                   "点击该机器人，允许它接收群内全部消息并主动发言。"),
             # Shown only when pasting values instead of scanning.
             steps=(
                 ("On QQ's bot page, sign in with your QQ account and create a bot, or open one you "
                  "made.",
                  "在 QQ 机器人页面使用你的 QQ 账号登录，新建一个机器人，或打开你已有的机器人。"),
                 ("Copy the bot's AppID and AppSecret, paste them here and select Connect.",
                  "复制该机器人的 AppID 和 AppSecret，粘贴到此处，然后点击「连接」。"),
                 ("In mobile QQ, find the bot and add it to a group. Until the bot is certified, QQ "
                  "lets it join only groups you own or administer.",
                  "在手机 QQ 中找到该机器人并将其添加到群中。机器人通过认证之前，QQ 只允许它加入你担任"
                  "群主或管理员的群。"),
                 ("In a group it receives only messages that mention it. To change this, the group owner "
                  "selects the bot in the member list in mobile QQ and lets it receive all messages and "
                  "speak on its own.",
                  "在群中，机器人默认只接收 @ 它的消息。如需更改，请由群主在手机 QQ 的群成员列表中点击该机器人，"
                  "允许它接收群内全部消息并主动发言。"),
             )),
    Platform("telegram", ("Telegram", "Telegram"), KEY,
             (_token("telegram_token", "Bot token", "机器人 Token"),),
             {"start_message": "", "telegram_command_register": False,
              "telegram_command_auto_refresh": False},
             guide="https://t.me/BotFather",
             steps=(
                 ("In Telegram, open a chat with @BotFather, send `/newbot` and choose a name and a username for "
                  "the bot.",
                  "在 Telegram 中打开与 @BotFather 的对话，发送 `/newbot`，并为机器人设定名称和用户名。"),
                 ("Copy the token that BotFather sends, paste it into the bot token field here and "
                  "select Connect.",
                  "复制 BotFather 发来的 Token，粘贴到此处的「机器人 Token」一栏，然后点击「连接」。"),
                 ("By default a bot in a group runs in privacy mode. It then receives only commands meant for it "
                  "(such as /start@yourbot), replies to its own messages and service messages, and no other "
                  "messages of the group. For the character to follow the conversation, send `/setprivacy` to "
                  "@BotFather, choose the bot and select Disable: the bot then receives every message. A bot that "
                  "is an administrator of the group receives every message in either case.",
                  "默认情况下，群中的机器人处于隐私模式，此时只能收到发给它的命令（例如 /start@yourbot）、对其消息"
                  "的回复以及服务消息，收不到群中的其他消息。如需让角色跟上群聊内容，请向 @BotFather 发送"
                  " `/setprivacy`，选择该机器人，然后选择 Disable，此后机器人将收到全部消息。担任群管理员的机器人无"
                  "论如何设置都会收到全部消息。"),
                 ("Add the bot to your group by its username. If you changed the privacy mode after adding it, "
                  "remove the bot from the group and add it again; the change takes effect only then. Once the bot "
                  "is in your groups, you can send `/setjoingroups` to @BotFather and select Disable, so that no "
                  "one can add it to other groups.",
                  "按用户名将机器人添加到你的群中。如果在添加之后才更改隐私模式，请将机器人移出该群后重新添加，更改"
                  "此时才会生效。机器人加入你的群后，可向 @BotFather 发送 `/setjoingroups` 并选择 Disable，使其他人"
                  "无法再将它添加到别的群。"),
             )),
    Platform("discord", ("Discord", "Discord"), KEY,
             (_token("discord_token", "Bot token", "机器人 Token"),),
             {"discord_command_register": False},
             guide="https://discord.com/developers/applications",
             steps=(
                 ("In the Discord Developer Portal, create a new application and open its Bot page.",
                  "在 Discord 开发者门户（Developer Portal）中新建一个应用，并打开其 Bot 页面。"),
                 ("On the Bot page, reset and copy the token, and turn on Message Content Intent under "
                  "Privileged Gateway Intents.",
                  "在 Bot 页面重置并复制 Token，并在 Privileged Gateway Intents 中开启 Message Content "
                  "Intent（消息内容权限）。"),
                 ("Unless other people should be able to add the bot to their servers, make it private: on "
                  "the Installation page, set Install Link to None and save, then turn Public Bot off on the "
                  "Bot page. Discord does not accept the change while an install link is set. With Public "
                  "Bot on, anyone who has the bot's invite link can add it; the character answers new "
                  "servers and people only after you approve them.",
                  "除非你希望其他人也能将机器人添加到他们的服务器，否则请将其设为私有：在 Installation 页面将 "
                  "Install Link 设为 None 并保存，然后在 Bot 页面关闭 Public Bot（公开机器人）。仍设有安装链接"
                  "时，Discord 不接受此更改。开启 Public Bot 时，任何获得邀请链接的人都可以添加该机器人；对于新的"
                  "服务器和用户，角色须经你允许后才会回复。"),
                 ("Paste the token into the bot token field here and select Connect.",
                  "将 Token 粘贴到此处的「机器人 Token」一栏，然后点击「连接」。"),
                 ("On the OAuth2 page, open URL Generator, tick the bot scope and the permissions View "
                  "Channels, Send Messages, Send Messages in Threads, Attach Files and Read Message "
                  "History, then open the generated link and add the bot to your server. The link ends "
                  "in permissions=274878008320. Adding a bot requires the Manage Server permission on "
                  "that server.",
                  "在 OAuth2 页面打开 URL Generator，勾选 bot 范围以及 View Channels、Send Messages、"
                  "Send Messages in Threads、Attach Files 和 Read Message History 权限，然后打开生成的"
                  "链接，将机器人添加到你的服务器。该链接以 permissions=274878008320 结尾。添加机器人须在该"
                  "服务器上拥有「管理服务器」权限。"),
             )),
    Platform("kook", ("KOOK", "KOOK"), KEY,
             (_token("kook_bot_token", "Bot token", "机器人 Token"),),
             guide="https://developer.kookapp.cn/app/index",
             steps=(
                 ("Sign in to the KOOK developer centre with your KOOK account and create a new "
                  "application in the application list.",
                  "使用你的 KOOK 账号登录 KOOK 开发者中心，在应用列表中新建一个应用。"),
                 ("Open the application's bot page. Keep WebSocket as the connection mode; "
                  "personagent does not use a callback address.",
                  "打开该应用的机器人页面，连接模式保持为 WebSocket；personagent 不使用回调地址。"),
                 ("Copy the bot's token and paste it into the bot token field here.",
                  "复制机器人的 Token，粘贴到此处的「机器人 Token」一栏。"),
                 ("On the same bot page, generate an invitation link with the permissions to view and "
                  "send messages, open it and add the bot to your server.",
                  "在同一机器人页面生成邀请链接，勾选查看消息和发送消息的权限，打开该链接并将机器人加入你的"
                  "服务器。"),
                 ("Select Connect.", "点击「连接」。"),
             )),
    Platform("lark", ("Feishu / Lark", "飞书"), KEY,
             (_plain("app_id", "App ID", "App ID"),
              _token("app_secret", "App Secret", "App Secret"),
              # Feishu and Lark are two services with accounts of their own.
              _plain("domain", "Server address", "服务器地址", kind="url",
                     default="https://open.feishu.cn")),
             {"lark_connection_mode": "socket"},
             guide="https://open.feishu.cn/app",
             steps=(
                 ("Sign in to the Feishu developer console at https://open.feishu.cn/app and create a custom app "
                  "for your organization (企业自建应用). Store apps cannot use a long connection. If your "
                  "organization uses Lark rather than Feishu, do this at https://open.larksuite.com/app and enter "
                  "`https://open.larksuite.com` as the server address here.",
                  "登录飞书开发者后台 https://open.feishu.cn/app，创建一个企业自建应用。商店应用无法使用长连接。如"
                  "你所在的组织使用的是 Lark（飞书国际版），请在 https://open.larksuite.com/app 操作，并将此处的服"
                  "务器地址填写为 `https://open.larksuite.com`。"),
                 ("Open the app, select 添加应用能力 (Add app capability) and add the 机器人 (bot) "
                  "capability.",
                  "打开该应用，点击「添加应用能力」，添加「机器人」能力。"),
                 ("In the app's permissions, add one scope for sending, such as `im:message:send_as_bot`, and the "
                  "scopes for receiving: `im:message.p2p_msg:readonly` for direct messages and "
                  "`im:message.group_at_msg:readonly` for group messages that mention the bot. Add "
                  "`im:message.group_msg` as well if the character should read every group message.",
                  "在应用的权限中添加一项发送消息的权限，例如 `im:message:send_as_bot`，以及接收消息的权限：单聊消"
                  "息为 `im:message.p2p_msg:readonly`，群聊中 @ 机器人的消息为 `im:message.group_at_msg:readonly`。"
                  "如需让角色读取全部群消息，请再添加 `im:message.group_msg`。"),
                 ("Add these scopes as well, or the character cannot see who is speaking or what was quoted: "
                  "`contact:contact.base:readonly` and `contact:user.base:readonly` for the names of people, "
                  "`im:chat:readonly` for the names of groups, `im:message:readonly` for pictures, files and quoted "
                  "messages, and `im:resource` for sending pictures. In groups, quoted and forwarded messages also "
                  "need `im:message.group_msg`.",
                  "另请添加以下权限，否则角色无法得知发言者的姓名和被引用的内容：成员姓名为"
                  " `contact:contact.base:readonly` 和 `contact:user.base:readonly`，群名称为 `im:chat:readonly`，"
                  "图片、文件和被引用的消息为 `im:message:readonly`，发送图片为 `im:resource`。群聊中被引用和被转发"
                  "的消息还需要 `im:message.group_msg`。"),
                 ("Under 凭证与基础信息 (Credentials and basic info), copy the App ID and the App Secret, "
                  "paste them here and select Connect, so that personagent's connection is online.",
                  "在「凭证与基础信息」中复制 App ID 和 App Secret，粘贴到此处并点击「连接」，使 "
                  "personagent 的连接保持在线。"),
                 ("Under 事件与回调 > 事件配置 (Events and callbacks > Event configuration), set the subscription "
                  "mode to 使用长连接接收事件 (receive events through a long connection) and save; saving succeeds "
                  "only while the connection is online. Then add the event `im.message.receive_v1` (接收消息 v2.0).",
                  "在「事件与回调 > 事件配置」中将订阅方式设为「使用长连接接收事件」并保存；只有在连接在线时才能保"
                  "存成功。随后添加事件 `im.message.receive_v1`（接收消息 v2.0）。"),
                 ("Create a version and publish it (创建版本并发布). Changes to the capabilities, "
                  "permissions and events take effect only in a published version.",
                  "创建版本并发布。对能力、权限和事件的更改只有在发布新版本后才会生效。"),
                 ("To use the character in a group, open the group's settings, choose 群机器人 (group "
                  "bots), and add the app's bot.",
                  "如需在群中使用，请打开群设置，选择「群机器人」，然后添加该应用的机器人。"),
             )),
    Platform("dingtalk", ("DingTalk", "钉钉"), KEY,
             (_plain("client_id", "Client ID", "Client ID"),
              _token("client_secret", "Client Secret", "Client Secret")),
             guide="https://open-dev.dingtalk.com/",
             steps=(
                 ("Sign in to the DingTalk developer console at https://open-dev.dingtalk.com and "
                  "create an app (应用开发 > 钉钉应用 > 创建应用).",
                  "登录钉钉开发者后台 https://open-dev.dingtalk.com，依次点击「应用开发 > 钉钉应用 > "
                  "创建应用」，创建一个应用。"),
                 ("Open the app, select 应用能力 > 添加应用能力 (App capabilities > Add app capability) "
                  "and add 机器人 (robot). In the robot's settings, set 消息接收模式 (message receiving "
                  "mode) to Stream 模式 (Stream mode) and publish the robot.",
                  "打开该应用，点击「应用能力 > 添加应用能力」，添加「机器人」。在机器人配置中将「消息接收"
                  "模式」设为「Stream 模式」，然后发布机器人。"),
                 ("Under 权限管理 (Permissions), turn on `qyapi_robot_sendmsg` (企业内机器人发消息权限), which the "
                  "robot needs to send messages and to open the pictures and files it receives.",
                  "在「权限管理」中开通 `qyapi_robot_sendmsg`（企业内机器人发消息权限），机器人发送消息以及打开收到"
                  "的图片和文件均需要此权限。"),
                 ("Copy the app's Client ID (AppKey) and Client Secret (AppSecret), paste them here and "
                  "select Connect.",
                  "复制该应用的 Client ID（AppKey）和 Client Secret（AppSecret），粘贴到此处，然后点击"
                  "「连接」。"),
                 ("Under 应用发布 > 版本管理与发布 (App release > Version management and release), create "
                  "a version, choose who may use the app (应用可见范围) and publish it. The robot can be "
                  "used only after the app is published.",
                  "在「应用发布 > 版本管理与发布」中创建新版本，选择应用可见范围并发布。应用发布后才能"
                  "使用该机器人。"),
                 ("To use the character in a group, open the group's settings, choose 群管理 > 机器人 > "
                  "添加机器人 (Group management > Robots > Add robot) and select the robot. The group "
                  "must be an internal group (内部群) of the same organization, and the robot receives "
                  "only the messages that mention it.",
                  "如需在群中使用，请打开群设置，点击「群管理 > 机器人 > 添加机器人」，选择该机器人。群必须"
                  "是同一组织的内部群，且机器人只能收到 @ 它的消息。"),
             )),
    Platform("slack", ("Slack", "Slack"), KEY,
             (_token("bot_token", "Bot token (xoxb-…)", "Bot Token（xoxb-…）"),
              _token("app_token", "App token (xapp-…)", "App Token（xapp-…）")),
             {"slack_connection_mode": "socket"},
             guide=SLACK_NEW_APP,
             steps=(
                 ("Open the link below. It creates the app with Socket Mode, the bot scopes and the "
                  "message events already set; choose your workspace and confirm.",
                  "打开下方链接，将创建一个已设置 Socket Mode、机器人权限和消息事件的应用；选择你的工作区并"
                  "确认。"),
                 ("Under Basic Information, scroll to App-Level Tokens and select Generate Token and Scopes. Enter "
                  "any name, add the scope `connections:write` and select Generate. Copy the token (it begins with "
                  "xapp-) into the app token field here.",
                  "在 Basic Information 页面下滚至 App-Level Tokens，点击 Generate Token and Scopes。填写任意名称，"
                  "添加 `connections:write` 权限，然后点击 Generate。将生成的 Token（以 xapp- 开头）复制到此处的"
                  " App Token 一栏。"),
                 ("On the OAuth & Permissions page, select Install to Workspace. Then copy the bot token "
                  "shown under OAuth Tokens (it begins with xoxb-) into the bot token field here.",
                  "在 OAuth & Permissions 页面点击 Install to Workspace，然后将 OAuth Tokens 下显示的机器人 "
                  "Token（以 xoxb- 开头）复制到此处的 Bot Token 一栏。"),
                 ("Select Connect.",
                  "点击「连接」。"),
                 ("In each channel the character should join, type `/invite` followed by the bot's name.",
                  "在角色需要加入的每个频道中输入 `/invite` 加机器人的名称。"),
             )),
    Platform("wecom_ai_bot", ("WeCom AI bot", "企业微信智能机器人"), KEY,
             (_plain("wecomaibot_ws_bot_id", "Bot ID", "Bot ID"),
              _token("wecomaibot_ws_secret", "Secret", "Secret")),
             {"wecom_ai_bot_connection_mode": "long_connection"},
             guide="https://work.weixin.qq.com/",
             steps=(
                 ("In the WeCom admin console, open the configuration page of the AI bot (智能机器人), "
                  "turn on API mode (API 模式) and choose long connection (长连接). API mode uses either "
                  "a long connection or a callback address, not both.",
                  "在企业微信管理后台进入智能机器人的配置页面，开启「API 模式」并选择「长连接」方式。API 模式"
                  "只能在长连接与接收消息回调地址之间二选一。"),
                 ("Copy the bot's BotID and the Secret for the long connection, paste them here and "
                  "select Connect.",
                  "复制该机器人的 BotID 和长连接专用的 Secret，粘贴到此处，然后点击「连接」。"),
                 ("Do not connect the same bot from another program at the same time: WeCom keeps only "
                  "the newest connection of a bot.",
                  "请勿同时在其他程序中连接同一机器人：企业微信只保留该机器人最新的一个连接。"),
             )),
    Platform("mattermost", ("Mattermost", "Mattermost"), KEY,
             (_plain("mattermost_url", "Server address", "服务器地址", kind="url"),
              _token("mattermost_bot_token", "Bot token", "机器人 Token")),
             guide="https://docs.mattermost.com/developers/integrate/reference/bot-accounts",
             steps=(
                 ("A system administrator enables bot account creation in the System Console, under the "
                  "integration settings for bot accounts.",
                  "由系统管理员在系统控制台（System Console）的集成设置中，启用机器人账号的创建。"),
                 ("Open the product menu, choose Integrations, then Bot Accounts, and add a bot account "
                  "with a username, for example the character's name. If the page asks when the token "
                  "expires, choose no expiry: the connection stops when the token does.",
                  "打开产品菜单，依次选择「集成（Integrations）」>「机器人账号（Bot Accounts）」，添加一个"
                  "机器人账号并填写用户名，例如角色的名字。如果页面要求选择令牌的到期时间，请选择永不过期："
                  "令牌到期后，连接会随之中断。"),
                 ("When the bot is created, copy its access token before closing the page. The token is "
                  "not shown again.",
                  "机器人创建完成后，请在关闭页面之前复制其访问令牌。该令牌不会再次显示。"),
                 ("Add the bot to your team and to each channel in which it should chat.",
                  "将机器人加入你的团队，以及它需要参与聊天的每个频道。"),
                 ("Enter the server address, for example https://chat.example.com, and the token here, "
                  "then select Connect.",
                  "在此处填写服务器地址（例如 https://chat.example.com）和令牌，然后点击「连接」。"),
             )),
    Platform("misskey", ("Misskey", "Misskey"), KEY,
             (_plain("misskey_instance_url", "Instance address", "实例地址", kind="url"),
              _token("misskey_token", "Access token", "访问令牌")),
             guide="https://misskey-hub.net/en/docs/",
             steps=(
                 ("Create a separate account for the bot on your Misskey instance. In its profile "
                  "settings, mark the account as a bot account.",
                  "在你的 Misskey 实例上为机器人单独注册一个账号，并在其个人资料设置中将该账号标记为机器人"
                  "账号。"),
                 ("Signed in to that account, open Settings, go to Privacy and set Who to allow "
                  "chatting with to Everyone. Otherwise only accounts that follow each other can send "
                  "it messages.",
                  "以该账号登录后打开「设置」，进入「隐私」，将「谁可以发起聊天」设为「任何人」，否则只有互相"
                  "关注的账号才能向其发送消息。"),
                 ("Still in Settings, open Service integration and select Generate access token. Turn on "
                  "four permissions: View your account information, Browse Chat, Compose or delete chat "
                  "messages, and Edit or delete your Drive files and folders. Confirm and copy the token.",
                  "在「设置」中打开「连接服务」，点击「生成访问令牌」。开启四项权限：「查看账户信息」、「查看私信」、"
                  "「撰写或删除消息」和「管理网盘文件」。确认后复制该令牌。"),
                 ("Enter the instance address, for example https://misskey.io, and the token here, then "
                  "select Connect.",
                  "在此处填写实例地址（例如 https://misskey.io）和令牌，然后点击「连接」。"),
             )),
    Platform("matrix", ("Matrix", "Matrix"), KEY,
             (_plain("matrix_homeserver", "Homeserver address", "服务器地址", kind="url",
                     default="https://matrix.org"),
              _plain("matrix_owner", "Your own Matrix ID, for example @you:matrix.org",
                     "你本人的 Matrix ID，例如 @you:matrix.org"),
              Field("matrix_user", ("User ID of the bot account, for example @nova:matrix.org",
                                    "机器人账号的用户 ID，例如 @nova:matrix.org"), secret=False, required=False),
              Field("matrix_password", ("Password of the bot account (used once to sign in, not stored)",
                                        "机器人账号的密码（仅用于登录一次，不会保存）"), required=False, one_of="login"),
              Field("matrix_token", ("Or: access token of the bot account",
                                     "或：机器人账号的访问令牌（Access Token）"), required=False, one_of="login")),
             guide="https://docs.element.io/latest/element-support/frequently-asked-questions/",
             steps=(
                 ("Create a second Matrix account for the bot, for example at app.element.io, on matrix.org or "
                  "on any other homeserver. Register it with an email address and a password: an account "
                  "created through Google, Apple or a similar service has no password of its own. Do not use "
                  "your own account.",
                  "为机器人另行注册一个 Matrix 账号，例如在 app.element.io 注册，可使用 matrix.org 或其他"
                  "任意服务器。请使用电子邮箱和密码注册：通过 Google、Apple 等服务创建的账号没有自己的密码。"
                  "请勿使用你本人的账号。"),
                 ("In the homeserver field, keep `https://matrix.org`, or enter the address of the server that "
                  "hosts the bot account.",
                  "「服务器地址」保留 `https://matrix.org`，或填写机器人账号所在服务器的地址。"),
                 ("In the Matrix ID field, enter your personal Matrix ID, for example @you:matrix.org. "
                  "It is shown in your own Element under All settings > Account. The bot accepts "
                  "invitations only from this ID: if it is mistyped, every invitation is declined.",
                  "在「你本人的 Matrix ID」一栏填写你日常使用的 Matrix ID，例如 @you:matrix.org。"
                  "该 ID 可在你本人的 Element 中「所有设置」>「账户」处查看。机器人只接受来自该 ID 的邀请，"
                  "如填写有误，所有邀请都会被拒绝。"),
                 ("Enter the bot account's user ID and password. personagent signs in once, keeps the "
                  "sign-in it receives, which lasts until that session is signed out, and does not store "
                  "the password. Leave the access token field empty.",
                  "填写机器人账号的用户 ID 和密码。personagent 只登录一次，保存登录后获得的凭据（在该会话被"
                  "退出之前一直有效），不会保存密码。访问令牌一栏请留空。"),
                 ("Only if the homeserver does not accept a password sign-in, paste an access token "
                  "instead. A token copied from Element's Help & About on matrix.org now expires after "
                  "a short time (it begins with mat_) and is not accepted.",
                  "仅当服务器不接受密码登录时，才改为粘贴访问令牌。在 matrix.org 上从 Element「帮助与关于」"
                  "中复制的令牌现在会在短时间内过期（以 mat_ 开头），因此不被接受。"),
                 ("Select Connect.",
                  "点击「连接」。"),
                 ("In your own Element on a computer (the desktop app or app.element.io), create a new room with "
                  "end-to-end encryption turned off and invite the bot's Matrix ID. The bot declines encrypted "
                  "rooms, and both a private room created in the Element X phone app and a chat begun with Start "
                  "chat are encrypted. Once the room exists, it can be used on the phone as well.",
                  "在电脑上用你本人的 Element（桌面应用或 app.element.io）新建一个房间，创建时关闭「启用端到端加密"
                  "」，再邀请机器人的 Matrix ID。机器人会拒绝加密的房间：在手机应用 Element X 中创建的私人房间，以"
                  "及通过「开始聊天」发起的对话，都是加密的。房间建好后，在手机上也可以使用。"),
             )),
    Platform("twitch", ("Twitch", "Twitch"), KEY,
             (_plain("twitch_client_id", "Client ID of your Twitch application",
                     "Twitch 开发者应用的 Client ID"),
              _plain("twitch_channels", "Channels to chat in, separated by commas",
                     "要加入的频道（频道名，以逗号分隔）")),
             guide="https://dev.twitch.tv/console",
             note=("The character chats in text only, and only in the Twitch channels listed here; Twitch whispers "
                   "are not supported.",
                   "角色只在此处填写的 Twitch 频道中以文字聊天，不支持 Twitch 私信（Whisper）。"),
             steps=(
                 ("Create a separate Twitch account for the character at twitch.tv. The account that approves the "
                  "sign-in in step 8 is the account that speaks. Verify its email address and turn on two-factor "
                  "authentication under Settings > Security and Privacy; Twitch requires this before an application "
                  "can be registered.",
                  "在 twitch.tv 为角色单独注册一个 Twitch 账号。第 8 步中批准登录的账号即为角色发言所用的账号。请验"
                  "证该账号的邮箱，并在「设置 > 安全和隐私」中开启两步验证；Twitch 要求开启后才能注册开发者应用。"),
                 ("While signed in to that account, open https://dev.twitch.tv/console, go to "
                  "Applications and select Register Your Application.",
                  "登录该账号后打开 https://dev.twitch.tv/console，进入 Applications，点击 Register "
                  "Your Application。"),
                 ("Name: any name that is not yet taken on Twitch. OAuth Redirect URLs: enter `http://localhost` "
                  "and select Add. personagent does not use this address, but the form requires one.",
                  "Name 填写一个在 Twitch 上尚未被占用的名称。OAuth Redirect URLs 填写 `http://localhost` 并点击"
                  " Add。personagent 不使用该地址，但表单要求填写。"),
                 ("Category: Chat Bot. Client Type: Public; a Confidential application is refused. "
                  "Complete the verification check and select Create.",
                  "Category 选择 Chat Bot，Client Type 选择 Public；选择 Confidential 将被拒绝。完成人机"
                  "验证后点击 Create。"),
                 ("Under Applications, select Manage next to the application, copy the Client ID and "
                  "paste it here. The Client ID is not a secret.",
                  "在 Applications 中点击该应用旁的 Manage，复制 Client ID 并粘贴到此处。Client ID "
                  "不属于密钥。"),
                 ("In the channels field, enter the names of the Twitch channels the character should "
                  "chat in, separated by commas, for example your own channel. The character joins only "
                  "these channels.",
                  "在「要加入的频道」一栏填写角色应加入的 Twitch 频道名，以逗号分隔，例如你本人的频道。"
                  "角色只会加入这些频道。"),
                 ("Select Connect.",
                  "点击「连接」。"),
                 ("A Twitch link appears. Open it in a browser that is signed in to the character's Twitch account "
                  "and select Authorize. If personagent does not run for about 30 days, Twitch ends this sign-in, and "
                  "it must be approved again.",
                  "页面将显示一个 Twitch 链接。请在已登录角色 Twitch 账号的浏览器中打开该链接，然后点击 "
                  "Authorize（授权）。若 personagent 连续约 30 天未运行，Twitch 会使此登录失效，届时需要重新"
                  "批准。"),
                 ("Recommended: in your channel's chat, enter `/mod` or `/vip` followed by the character's name. "
                  "This raises the character's message limit and lets it speak in slow mode and follower-only mode.",
                  "建议在你频道的聊天中输入 `/mod` 或 `/vip` 加角色名。这样可提高角色的发言上限，并使其在慢速模式和"
                  "仅限关注者模式下仍可发言。"),
             ),
             sign_in="link"),
    # A registered nickname has a password; an unregistered one has none.
    Platform("irc", ("IRC", "IRC"), KEY,
             (_plain("irc_server", "Server", "服务器", default="irc.libera.chat"),
              Field("irc_port", ("TLS port", "TLS 端口"), secret=False, kind="port", default="6697"),
              _plain("irc_nick", "Bot nickname", "机器人昵称"),
              _plain("irc_channels", "Channels to join, separated by commas", "要加入的频道（以逗号分隔）"),
              Field("irc_password", ("NickServ password", "NickServ 密码"), required=False),
              Field("irc_owner", ("Your own nickname, shown to others as the bot's operator",
                                  "你本人的昵称（向其他人显示为机器人的管理者）"), secret=False, required=False)),
             guide="https://libera.chat/guides/registration",
             note=("Text only. The bot joins only the channels listed here.",
                   "仅支持文字。机器人只加入此处填写的频道。"),
             steps=(
                 ("Choose a network. The default, `irc.libera.chat` with port `6697`, is Libera.Chat. For OFTC, "
                  "enter `irc.oftc.net` with port `6697`.",
                  "选择 IRC 网络。默认的 `irc.libera.chat`、端口 `6697` 即为 Libera.Chat；如使用 OFTC，请填写"
                  " `irc.oftc.net`、端口 `6697`。"),
                 ("Choose a nickname for the bot that no one else uses, for example NovaBot. Libera.Chat "
                  "requires a bot to have its own account, separate from yours.",
                  "为机器人选定一个无人使用的昵称，例如 NovaBot。Libera.Chat 要求机器人使用独立的账号，"
                  "不得使用你本人的账号。"),
                 ("Recommended: register the nickname. Open https://web.libera.chat, connect with the bot's "
                  "nickname and enter `/msg NickServ REGISTER` followed by a new password and your email address. "
                  "Within 24 hours, run the VERIFY command given in the email. On OFTC, use "
                  "https://webchat.oftc.net with the same REGISTER command, then open the link that NickServ sends "
                  "in reply and complete the check on that page within an hour.",
                  "建议注册该昵称：打开 https://web.libera.chat，以机器人的昵称连接，输入 `/msg NickServ REGISTER` "
                  "加新密码和你的邮箱，并在 24 小时内执行邮件中给出的 VERIFY 命令。OFTC 请使用"
                  " https://webchat.oftc.net，注册命令相同，随后打开 NickServ 回复的链接，并在一小时内于该页面完成"
                  "验证。"),
                 ("Decide which channels the bot joins, for example #mychannel, and obtain the "
                  "permission of each channel's operators first. Libera.Chat rules allow AI bots in a "
                  "channel only with the operators' explicit permission. They also require the channel's "
                  "topic or entry message to disclose AI bots, and you, or another person who has agreed "
                  "to it, to be present in every channel the bot joins. A channel with mode +B admits the "
                  "bot only with an invite exemption and accepts its messages only with voice (+v).",
                  "确定机器人要加入的频道，例如 #mychannel，并事先征得每个频道管理员的同意。Libera.Chat "
                  "规定，AI 机器人须获得频道管理员的明确许可方可进入频道。此外，频道的主题或进入消息须说明"
                  "有 AI 机器人在场，且机器人加入的每个频道中须有你本人或另一位已同意的人在场。设有 +B 模式"
                  "的频道，仅在机器人具有邀请豁免时允许其进入，仅在其具有发言权（+v）时接收其消息。"),
                 ("On this page, enter the server, the port, the bot's nickname, the channels separated "
                  "by commas and, if the nickname is registered, its password. Enter your own nickname "
                  "as well: Libera.Chat requires a bot to name the person responsible for it. Then "
                  "select Connect.",
                  "在本页填写服务器、端口、机器人昵称、频道（以逗号分隔），如已注册昵称，再填写其密码。"
                  "另请填写你本人的昵称：Libera.Chat 要求机器人标明其负责人。然后点击「连接」。"),
                 ("Close any other IRC client that uses the same nickname; otherwise the network "
                  "reports that the nickname is in use.",
                  "请关闭其他正在使用该昵称的 IRC 客户端，否则网络会提示昵称已被占用。"),
                 ("To be recognised, register your own nickname as well and identify to it: on a network that "
                  "reports services accounts, such as Libera.Chat, the bot knows you by your account. On other "
                  "networks it knows you by your nickname, and anyone who uses that nickname counts as you. Then "
                  "send the bot a private message, and confirm under Chats that the account is yours.",
                  "如需让机器人识别你本人，请同样注册你本人的昵称并登录：在会报告服务账号的网络（例如 Libera.Chat）"
                  "上，机器人按你注册的账号识别你。在其他网络上按昵称识别，任何使用该昵称的人都会被视为你本人。随后"
                  "向机器人发送一条私信，并在「聊天」中确认这是你的账号。"),
             )),
    Platform("zulip", ("Zulip", "Zulip"), KEY,
             (_plain("zulip_site", "Organization address", "组织地址", kind="url"),
              _plain("zulip_email", "Bot email", "机器人邮箱"),
              _token("zulip_api_key", "API key", "API 密钥")),
             guide="https://zulip.com/help/add-a-bot-or-integration",
             note=("Every member of the organization can send the bot direct messages, so use it only in an "
                   "organization whose members you trust.",
                   "组织内的所有成员都可以向机器人发送私信，因此请仅在成员可信的组织中使用。"),
             steps=(
                 ("Open your Zulip organization in the web or desktop application and sign in. The "
                  "address shown in the browser, for example https://yourteam.zulipchat.com, is the "
                  "organization address.",
                  "在网页版或桌面版中打开你的 Zulip 组织并登录。浏览器中显示的地址（例如 "
                  "https://yourteam.zulipchat.com）即为组织地址。"),
                 ("Select the gear icon in the upper right corner and choose Personal settings.",
                  "点击右上角的齿轮图标，选择「个人设置（Personal settings）」。"),
                 ("On the left, select Bots, then select Add a new bot.",
                  "在左侧点击「机器人（Bots）」，再点击「添加新机器人（Add a new bot）」。"),
                 ("For Bot type, choose Generic bot, not Incoming webhook or Outgoing webhook. Enter a "
                  "name, for example the character's name, and a short email name, then select Add.",
                  "「机器人类型」选择「通用机器人（Generic bot）」，不要选择 Incoming webhook 或 Outgoing "
                  "webhook。填写名称（例如角色的名字）和一个简短的邮箱名，然后点击「添加（Add）」。"),
                 ("In the bot's row, select the manage bot icon. Copy the bot email, and copy the API "
                  "key with the copy icon. The Zuliprc configuration box at the bottom shows the email, "
                  "the key and the address together.",
                  "在该机器人所在行点击「管理机器人」图标，复制机器人邮箱，并使用复制按钮复制 API 密钥。"
                  "页面底部的 Zuliprc 配置框中也会同时显示邮箱、密钥和地址。"),
                 ("Paste the organization address, the bot email and the API key here, then select "
                  "Connect.",
                  "将组织地址、机器人邮箱和 API 密钥粘贴到此处，然后点击「连接」。"),
                 ("To let the bot read a channel, open that channel's settings in Zulip and subscribe "
                  "the bot to it. The bot sees only the channels it is subscribed to and the direct "
                  "messages sent to it. It answers when it is mentioned with @ or when one of its "
                  "messages is quoted.",
                  "如需让机器人读取某个频道，请在 Zulip 中打开该频道的设置，将机器人订阅到该频道。机器人"
                  "只能看到已订阅的频道和发给它的私信；当有人 @ 它或引用它的消息时，它会作答。"),
             )),
    Platform("vk", ("VK", "VK"), KEY,
             (_token("vk_token", "Community access key", "社区访问密钥（Access key）"),),
             guide="https://dev.vk.ru/ru/api/bots/getting-started",
             note=("A VK community answers as the character in its private messages and in the group chats it has "
                   "been added to. Any VK user can write to a community whose messages are on.",
                   "由一个 VK 社区以角色身份回复社区私信，以及它被添加进的群聊。社区开启消息功能后，任何 VK 用户都"
                   "可以向它发送消息。"),
             steps=(
                 ("Sign in to vk.com and open the community (a group or public page) that will speak as "
                  "the character. If there is none, create one with Communities > Create community. You "
                  "must be its owner or an administrator.",
                  "登录 vk.com，打开将以角色身份发言的社区（群组或公共主页）。如尚无社区，请通过「社区 > "
                  "创建社区」新建。你必须是该社区的所有者或管理员。"),
                 ("Open Manage (Управление) > Messages (Сообщения) and turn community messages on.",
                  "打开「管理（Управление）> 消息（Сообщения）」，开启社区消息。"),
                 ("In the same Messages section, open Bot settings (Настройки для бота) and turn on Bot "
                  "abilities (Возможности ботов). Tick Allow adding the community to chats (Разрешать "
                  "добавлять сообщество в чаты) only if the character should take part in group chats: "
                  "with it on, any VK user can add the community to their own chat.",
                  "在同一「消息」栏目中打开「机器人设置（Настройки для бота）」，开启「机器人功能"
                  "（Возможности ботов）」。仅当角色需要参与群聊时，才勾选「允许将社区添加到聊天"
                  "（Разрешать добавлять сообщество в чаты）」：开启后，任何 VK 用户都可以将该社区"
                  "添加到自己的群聊中。"),
                 ("Open Manage > Additional (Дополнительно) > API usage (Работа с API) > Access keys "
                  "(Ключи доступа) and select Create key. Tick the rights for community management, "
                  "community messages and photos, confirm, and copy the key.",
                  "打开「管理 > 更多（Дополнительно）> API 使用（Работа с API）> 访问密钥（Ключи доступа）」，"
                  "点击「创建密钥」。勾选社区管理、社区消息和照片三项权限，确认后复制密钥。"),
                 ("On the same API usage page, open the Long Poll API tab, set Long Poll API to Enabled "
                  "and choose the newest API version in the list (5.199).",
                  "在同一「API 使用」页面打开「Long Poll API」标签，将 Long Poll API 设为「开启」，"
                  "并在版本列表中选择最新版本（5.199）。"),
                 ("On the Event types (Типы событий) tab of that page, tick Incoming message "
                  "(message_new) and save.",
                  "在该页面的「事件类型（Типы событий）」标签中勾选「收到消息（message_new）」并保存。"),
                 ("Paste the key into the community access key field here and select Connect.",
                  "将密钥粘贴到此处的「社区访问密钥」一栏，然后点击「连接」。"),
                 ("To use the character in a group chat, add the community to the chat from the chat's "
                  "member list, then give the bot access to all messages in the chat settings. Without "
                  "that access, it receives only messages that mention it or reply to it.",
                  "如需在群聊中使用，请通过群聊的成员列表将社区添加进去，再在群聊设置中授予机器人读取"
                  "全部消息的权限。未获此权限时，机器人只能收到 @ 它或回复它的消息。"),
             )),
    Platform("stoat", ("Stoat", "Stoat"), KEY,
             (_token("stoat_token", "Bot token", "机器人令牌（Bot token）"),
              _plain("stoat_api", "API address (change it only for a self-hosted server)",
                     "API 地址（仅自建服务器需要修改）", kind="url", default="https://api.stoat.chat")),
             guide="https://stoat.chat/app",
             note=("The bot answers every direct message. In servers and groups it answers only where you are a "
                   "member yourself, and only when someone mentions it, replies to it or begins a message with its "
                   "name.",
                   "机器人会回复所有私信；在服务器和群组中，它只在你本人也是成员的地方，且仅在有人 @ 它、回复它或以"
                   "它的名字开头时作答。"),
             steps=(
                 ("Open stoat.chat in a browser, or open the Stoat application, and sign in with your "
                  "own account.",
                  "在浏览器中打开 stoat.chat（或打开 Stoat 客户端），并以你本人的账号登录。"),
                 ("Open Settings (the gear icon) and choose My Bots.",
                  "打开「设置」（齿轮图标），选择「我的机器人（My Bots）」。"),
                 ("Select Create Bot, enter a username (other users see it) and select Create.",
                  "点击「创建机器人（Create Bot）」，填写用户名（其他用户可以看到），然后点击「创建（Create）」。"),
                 ("On the bot's page, copy its token and paste it into the bot token field here. Keep the API "
                  "address unchanged unless you run your own Stoat server. Then select Connect.",
                  "在机器人页面复制其令牌（token），粘贴到此处的「机器人令牌」一栏。除非你自行架设了 Stoat 服务器，"
                  "否则请保留默认的 API 地址。然后点击「连接」。"),
                 ("On the same page, leave Allow others to invite your bot unticked, so that only you can "
                  "add the bot to servers and groups.",
                  "在同一页面，请勿勾选「允许他人邀请你的机器人（Allow others to invite your bot）」，以确保只有"
                  "你能将它添加到服务器和群组中。"),
                 ("Select Invite Bot on that page, choose a server you can manage or one of your groups, "
                  "and confirm. The bot speaks only in servers and groups that you are a member of.",
                  "在该页面点击「邀请机器人（Invite Bot）」，选择一个你有管理权限的服务器或你的某个群组，然后"
                  "确认。机器人只在你本人也是成员的服务器和群组中发言。"),
                 ("To talk to the bot directly, open its profile in that server or group and select "
                  "Message. Stoat accepts a direct message to a bot only from people who share a server "
                  "or group with it.",
                  "如需与机器人单独交谈，请在该服务器或群组中打开它的资料页，点击「发送消息（Message）」。"
                  "Stoat 只接受与机器人处于同一服务器或群组的用户向它发送私信。"),
             )),
    Platform("wecom",("WeCom app", "企业微信应用"), ADVANCED,
             (_plain("corpid", "Corp ID", "企业 ID"), _token("secret", "Secret", "Secret"),
              _token("token", "Callback token", "回调 Token"),
              _token("encoding_aes_key", "EncodingAESKey", "EncodingAESKey"), _port(6195)),
             _OWN_PORT,
             note=("Needs a public address that forwards to the callback port. In the app's details in "
                   "the WeCom admin console, also add this computer's public IP address to 企业可信IP "
                   "(trusted IP addresses); WeCom refuses replies from any other address.",
                   "需要一个可转发至回调端口的公网地址。另请在企业微信管理后台的应用详情中，将本机的公网 IP "
                   "添加到「企业可信IP」；企业微信会拒绝来自其他地址的回复。"),
             # A self-built app receives only what members send to it one to one.
             groups=False),
    Platform("weixin_official_account", ("WeChat Official Account", "微信公众号"), ADVANCED,
             (_plain("appid", "AppID", "AppID"), _token("secret", "AppSecret", "AppSecret"),
              _token("token", "Token", "Token"),
              _token("encoding_aes_key", "EncodingAESKey", "EncodingAESKey"), _port(6194)),
             _OWN_PORT,
             note=("Needs a public address that forwards to the callback port.",
                   "需要一个可转发至回调端口的公网地址。"),
             # An Official Account has followers who message it, and no group chats.
             groups=False),
    Platform("qq_official_webhook", ("QQ Webhook", "QQ Webhook"), ADVANCED,
             (_plain("appid", "AppID", "AppID"), _token("secret", "AppSecret", "AppSecret"),
              _port(6196)),
             _OWN_PORT,
             note=("Most people should use QQ, which connects by scan and needs no public address. Use this one "
                   "only for a bot that must receive its messages by webhook; it needs a public address that "
                   "forwards to the callback port.",
                   "一般情况下请使用「QQ」，扫码即可连接，无需公网地址。仅当机器人必须通过 Webhook 接收消息时才使用"
                   "此项；此方式需要一个可转发至回调端口的公网地址。")),
    Platform("aiocqhttp", ("OneBot v11", "OneBot v11"), ADVANCED,
             (Field("ws_reverse_port", ("Reverse WebSocket port", "反向 WebSocket 端口"),
                    secret=False, required=False, kind="port", default="6199"),
              Field("ws_reverse_token", ("Access token", "访问令牌"), required=False)),
             {"ws_reverse_host": "127.0.0.1"},
             guide="https://luckylillia.com/guide/install_astrbot",
             note=("Connects a personal QQ account through a program that speaks OneBot v11. Most people should use "
                   "QQ instead. Such a program is not an official QQ client: the account signed in to it may be "
                   "restricted or banned, so use a secondary account, never your main one. NapCat, the usual choice "
                   "until now, ended in November 2026 and can no longer be downloaded.",
                   "通过支持 OneBot v11 的程序接入个人 QQ 账号。一般情况下请使用「QQ」扫码连接。此类程序不是腾讯官"
                   "方客户端，在其中登录的 QQ 账号有被限制甚至封禁的风险，请使用小号，切勿使用你本人的主号。此前常"
                   "用的 NapCat 已于 2026 年 11 月终止，无法再下载。"),
             steps=(
                 ("Install such a program, for example LLBot, by following its documentation, and sign in "
                  "with the secondary QQ account.",
                  "按文档安装一个此类程序（例如 LLBot），并使用 QQ 小号登录。"),
                 ("Keep the port at 6199 unless another program uses it, and select Connect.",
                  "端口保持 6199，除非已被其他程序占用，然后点击「连接」。"),
                 ("In that program, enable OneBot 11, add a reverse WebSocket connection (some call it a WebSocket "
                  "client), set its URL to `ws://127.0.0.1:6199/ws` (with your port if you changed it), enable it "
                  "and save.",
                  "在该程序中启用 OneBot 11，添加一个反向 WebSocket 连接（部分程序称为「WebSocket 客户端」），URL "
                  "填写 `ws://127.0.0.1:6199/ws`（如修改了端口，请相应替换），启用并保存。"),
                 ("If you entered an access token here, enter the same token in that connection; "
                  "otherwise leave both empty.",
                  "如在此处填写了访问令牌，请在该连接中填写相同的令牌；否则两处均留空。"),
             )),
    Platform("satori", ("Satori", "Satori"), ADVANCED,
             (_plain("satori_api_base_url", "API address", "API 地址", kind="url",
                     default="http://localhost:5140/satori/v1"),
              _plain("satori_endpoint", "WebSocket address", "WebSocket 地址", kind="url",
                     default="ws://localhost:5140/satori/v1/events"),
              Field("satori_token", ("Token", "Token"), required=False)),
             guide="https://satori.chat/en-US/",
             note=("Connects to a Satori server that you run, such as Koishi with its Satori server "
                   "plugin. The character answers on every account that server serves.",
                   "连接你自行运行的 Satori 服务器，例如安装了 Satori 服务端插件的 Koishi。角色将在该服务器"
                   "所服务的每个账号上作答。"),
             steps=(
                 ("Run a Satori server on this computer or on one it can reach, for example Koishi with "
                  "its Satori server plugin enabled, and connect your chat accounts to it there.",
                  "在本机或本机可访问的计算机上运行 Satori 服务器，例如启用了 Satori 服务端插件的 Koishi，"
                  "并在其中接入你的聊天账号。"),
                 ("Koishi listens on port 5140 by default. With the plugin's default path, the API address is "
                  "`http://localhost:5140/satori/v1` and the WebSocket address is "
                  "`ws://localhost:5140/satori/v1/events`. Change them if your server uses another address, port or "
                  "path.",
                  "Koishi 默认监听 5140 端口。插件路径保持默认时，API 地址为 `http://localhost:5140/satori/v1`，"
                  "WebSocket 地址为 `ws://localhost:5140/satori/v1/events`。如服务器使用其他地址、端口或路径，请相"
                  "应修改。"),
                 ("If a token is set in the server plugin, enter the same token here; otherwise leave "
                  "the field empty.",
                  "如服务端插件中设置了令牌，请在此处填写相同的令牌；否则请留空。"),
                 ("Select Connect.", "点击「连接」。"),
             )),
)
BY_KIND = {p.kind: p for p in PLATFORMS}

# Adapter types whose source folder in AstrBot is spelled differently; log
# lines name the folder (`[telegram.tg_adapter:275]`).
_SOURCES = {"qq_official": "qqofficial", "qq_official_webhook": "qqofficial_webhook"}
# Slack's own library logs a refused app token, and keeps retrying.
_LIBRARY_REFUSALS = {"slack": r"|\[socket_mode\.async_client:\d+\]: Failed to retrieve WSS URL"}


def failure_pattern(kind: str) -> re.Pattern:
    """An error AstrBot logs when this adapter is refused or cannot start."""
    source = re.escape(_SOURCES.get(kind, kind))
    return re.compile(rf"\[ERRO\].*(\[{source}\.|\[platform\.manager:\d+\]:.*\b{re.escape(kind)}\b"
                      rf"{_LIBRARY_REFUSALS.get(kind, '')})")


_TEMPLATE_CODE = (
    "import json, sys\n"
    "from astrbot.core.config.default import CONFIG_METADATA_2 as M\n"
    "found = [v for v in M['platform_group']['metadata']['platform']['config_template'].values()\n"
    "         if v.get('type') == sys.argv[1]]\n"
    "print(json.dumps(found[0] if found else {}))\n"
)


def is_direct(kind: str) -> bool:
    """Connected by personagent itself rather than through AstrBot."""
    from .direct import KINDS

    return kind in KINDS


def catalog() -> list[dict]:
    """What the page shows; no stored value is part of it."""
    return [{"id": p.kind, "name": list(p.name), "group": p.group, "guide": p.guide,
             "note": list(p.note), "direct": is_direct(p.kind), "groups": p.groups,
             "steps": [list(step) for step in p.steps], "connectAfter": p.connect_after, "signIn": p.sign_in,
             "fields": [{"key": f.key, "label": list(f.label), "secret": f.secret,
                         "required": f.required, "kind": f.kind, "default": f.default, "oneOf": f.one_of}
                        for f in p.fields]}
            for p in PLATFORMS]


def platform(kind: str) -> Platform:
    found = BY_KIND.get(str(kind))
    if found is None:
        raise ValueError("invalid_platform")
    return found


class FieldError(ValueError):
    """field_required or invalid_field, naming the field it is about."""

    def __init__(self, code: str, key: str = ""):
        super().__init__(code)
        self.key = key


def clean_field(item: Field, raw) -> str | int:
    """One submitted value, checked: its default when empty, a port as a number."""
    text = (str(raw) if isinstance(raw, (str, int)) else "").strip() or item.default
    if not text:
        if item.required:
            raise FieldError("field_required", item.key)
        return ""
    if len(text) > 4096 or any(c in text for c in "\r\n\0"):
        raise FieldError("invalid_field", item.key)
    if item.kind == "port":
        if not text.isdigit() or not 1 <= int(text) <= 65535:
            raise FieldError("invalid_field", item.key)
        return int(text)
    if item.kind == "url":
        parts = urlsplit(text)
        if parts.scheme not in ("https", "http", "wss", "ws") or not parts.hostname:
            raise FieldError("invalid_field", item.key)
        text = text.rstrip("/")
    return text


def clean_values(spec: Platform, values: dict) -> dict:
    """The submitted fields, checked; anything not asked for is dropped."""
    if not isinstance(values, dict):
        raise FieldError("invalid_field")
    clean = {item.key: clean_field(item, values.get(item.key)) for item in spec.fields}
    either = [item.key for item in spec.fields if item.one_of]
    if either and not any(clean[key] for key in either):
        raise FieldError("field_required", either[0])
    return clean


_PAGE_I18N = Path(__file__).resolve().parent / "static" / "welcome" / "i18n"


@functools.lru_cache(maxsize=None)
def _page_catalog(lang: str) -> dict:
    try:
        return json.loads((_PAGE_I18N / f"{lang}.json").read_text(encoding="utf-8")).get("catalog", {})
    except (OSError, ValueError, AttributeError):
        return {}


def say(pair: tuple[str, str], lang: str) -> str:
    """A name, label, note or step of the catalog in `lang`, as the page shows it."""
    en, zh = pair
    if lang == "zh":
        return zh
    if lang == "en" or not en:
        return en
    return _page_catalog(lang).get(en, zh if lang == "zh-TW" else en)


def astrbot_template(installation: AstrBotInstallation, kind: str) -> dict:
    """AstrBot's own defaults for one adapter, read with AstrBot's Python;
    empty if this AstrBot no longer ships a template for it."""
    try:
        done = subprocess.run([str(installation.python), "-c", _TEMPLATE_CODE, kind],
                              cwd=installation.root, env=installation.environment(),
                              capture_output=True, timeout=120, check=True)
        value = json.loads(done.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return {}
    return value if isinstance(value, dict) else {}


def entry(template: dict, spec: Platform, values: dict) -> dict:
    """One item of AstrBot's `platform` list."""
    result = {k: v for k, v in template.items() if k != "hint"}
    result.update(spec.settings)
    result.update(values)
    result.update({"id": spec.kind, "type": spec.kind, "enable": True})
    return result


def _main_config(data: Path) -> tuple[Path, dict]:
    path = data / "cmd_config.json"
    return path, json.loads(path.read_text(encoding="utf-8-sig"))


def _write(path: Path, cfg: dict) -> None:
    from .storage import atomic_write_text

    atomic_write_text(path, json.dumps(cfg, ensure_ascii=False, indent=4) + "\n")


def connected(data: Path) -> list[str]:
    """The catalog platforms switched on in AstrBot's config, in catalog order."""
    return [p.kind for p in PLATFORMS if saved_entry(data, p.kind)]


def saved_entry(data: Path, kind: str) -> dict | None:
    """The item of a platform switched on in AstrBot's config."""
    try:
        _, cfg = _main_config(data)
    except (OSError, ValueError):
        return None
    return next((p for p in cfg.get("platform", [])
                 if p.get("enable") and p.get("id") == p.get("type") == kind), None)


def save_entry(data: Path, item: dict) -> None:
    """Add or replace the entry with this id, keeping every other one."""
    path, cfg = _main_config(data)
    platforms = cfg.get("platform", [])
    for i, existing in enumerate(platforms):
        if existing.get("id") == item["id"]:
            platforms[i] = item
            break
    else:
        platforms.append(item)
    cfg["platform"] = platforms
    _write(path, cfg)


def remove_entry(data: Path, kind: str) -> None:
    path, cfg = _main_config(data)
    cfg["platform"] = [p for p in cfg.get("platform", [])
                       if p.get("id") != kind]
    _write(path, cfg)


def scope(plugin_cfg: dict, kind: str, *, allow: bool) -> dict:
    """Open (or close) one platform's groups and DMs to the character, and
    only that platform: the plugin matches `<adapter type>:*`."""
    wanted = f"{kind}:*"
    for key in ("groups", "dm_users"):
        listed = [str(v) for v in plugin_cfg.get(key, []) if str(v) != wanted]
        plugin_cfg[key] = listed + [wanted] if allow else listed
    return plugin_cfg
