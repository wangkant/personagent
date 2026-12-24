// Chats: requests on top, then the chat of this page and all others, newest first.
import { get, post } from "../api.js";
import { approvalOf, loadApprovals, withdraw } from "../approvals.js";
import { ask, button, empty, finder, initial, link, row, run, search, tell } from "../controls.js";
import { h } from "../dom.js";
import { face } from "../figure.js";
import { comma, sentences, short, t, upper } from "../i18n.js";
import { loadChats } from "../live.js";
import { mark } from "../marks.js";
import { loadMemory, onMemory } from "../memory.js";
import { address, at, entrySeen, go } from "../router.js";
import { app, catalogApp, characterName, redraw } from "../store.js";
import { failed, lineCame, openLog, reason, slug, thread, threadState } from "../thread.js";
import { side } from "./chats-side.js";
import { requestOf, requestView } from "./chats-request.js";
import { personIn, personName } from "./people-names.js";
import { correcting } from "./remembered.js";
import { appName, nameOf, whereabouts } from "./shared.js";
import * as own from "./chat-own.js";

let sought = "";
let shown = "page";
let opened = 0;
let log = own.ownLog;
// GET /api/chats/about of the open chat.
let about = null;
// What the log held when that was asked for.
let asked = "";
const held = () => `${log.cut} ${log.last}`;
// The open chat or request as it was last listed: it may be gone the next time.
let listed = null;

const chatOf = (id) => app.chats?.chats.find((chat) => chat.id === id);
// Before the first list came, any address may be right.
const isGone = (id) => Boolean(app.chats) && !chatOf(id);

/* ---- Names ---- */

export const chatName = (chat) => (chat.id === "page" ? characterName() || t("chats.title") : nameOf(chat));

// Why it said nothing stands in the chat; here only what somebody should look at.
const broken = (chat) => chat.quiet && failed(chat.quiet);
function lastLine(chat) {
  if (chat.answering) return t("chats.typing");
  if (broken(chat)) return upper(reason(chat.quiet));
  if (!chat.last && chat.id === "page") return undefined;
  if (!chat.last) return whereabouts(chat.app, chat);
  const { self, name, text } = chat.last;
  const by = self ? (chat.id === "page" ? "" : characterName()) : chat.id === "page" ? t("common.you") : chat.kind === "group" ? name : "";
  return by ? t("chats.by", { who: by, text }) : text;
}

/* ---- The list ---- */

// The chat of this page stands first until something was said in it.
const when = (chat) => chat.at || (chat.id === "page" ? Infinity : 0);
const requestRow = (one) =>
  row({ key: one.id, href: address("chats", one.id), icon: mark(one.app, appName(one.app)), name: nameOf(one), at: short(one.at), line: t("chats.asks"), tone: "alert", current: one.id === shown });
const chatRow = (chat) =>
  row({
    key: chat.id, href: address("chats", chat.id), name: chatName(chat), line: lastLine(chat), at: chat.at ? short(chat.at) : "",
    icon: chat.id === "page" ? face() || initial(characterName()) : mark(chat.app, appName(chat.app)),
    count: chat.muted || (chat.id === shown && entrySeen()) ? 0 : chat.new, current: chat.id === shown, tone: broken(chat) ? "bad" : chat.answering ? "alert" : "", items: () => items(chat),
  });
function list() {
  if (!app.chats) return [];
  const { chats, requests, full } = app.chats;
  const found = finder(sought);
  const asking = requests.filter((one) => found(nameOf(one), appName(one.app), one.words));
  // One that has to ask again stands above, not twice.
  const rest = chats.filter((chat) => !requestOf(chat.id)).sort((a, b) => when(b) - when(a)).filter((chat) => found(chatName(chat), chat.id === "page" ? "" : appName(chat.app), chat.last?.text));
  return [
    search({ id: "search", label: t("chats.search"), value: sought, among: chats.length, onfind: (text) => { sought = text; } }),
    asking.map(requestRow),
    !sought && [...new Set(full.map((one) => one.split(":")[0]))].map((kind) => h("p.hint", { key: `full ${kind}` }, t("chats.full", { app: appName(kind) }))),
    rest.map(chatRow),
    !asking.length && !rest.length && h("p.hint", t("common.nothing_found")),
    !sought && !app.state.apps.length && link(t("chats.connect"), address("apps"), { class: "hint" }),
  ];
}

/* ---- What is known of the open chat ---- */

function read() {
  log.open();
  readBeside();
}
function readBeside() {
  readAbout();
  if (shown !== "page") loadApprovals().catch(() => {});
}
async function readAbout() {
  const id = shown;
  asked = held();
  const answer = await get("chats/about", { id }).catch(() => null);
  if (id !== shown) return;
  about = answer;
  redraw();
}

/* ---- Actions of a chat ---- */

const items = (chat) => (chat.id === "page" ? own.items() : [
  chat.link && { text: t("chats.open_in", { app: appName(chat.app) }), href: chat.link },
  chat.kind === "dm" && personIn(chat.person) && { text: t("chats.open_person"), href: address("people", chat.person || "you") },
  chat.kind === "group" && { text: t(chat.muted ? "chats.unmute" : "chats.mute"), run: () => mute(chat) },
  approvalItem(chat),
  { text: t("chats.forget"), danger: true, run: () => forget(chat) },
]);
// Nothing to offer where the app answers everyone.
function approvalItem(chat) {
  const one = approvalOf(chat);
  if (!one || app.state.apps.find(({ id }) => id === chat.app)?.approval === false) return null;
  return { text: t(one.admin ? "chats.unlink" : "chats.withdraw"), run: () => withdraw(one, chat.id, "head-more") };
}
const mute = (chat, muted = !chat.muted) => run("mute", async () => {
  await post("chats/mute", { id: chat.id, muted });
  await loadChats();
  tell(t(muted ? "chats.muted_done" : "chats.unmuted_done"), { undo: () => mute(chat, !muted) });
});
async function forget(chat) {
  if (!(await ask({ title: t("chats.forget_ask"), text: t("chats.forget_text", { app: appName(chat.app) }), yes: t("common.forget") }))) return;
  // The three dots say that it works: their menu is closed.
  await run("head-more", async () => {
    await post("chats/forget", { id: chat.id });
    if (at.rest[0] === chat.id) go("chats");
    await loadChats();
    tell(t("chats.forgotten"));
  });
}

/* ---- The lines of a chat on an app ---- */

// A row of the character holds what was sent in one go: a message a line. Code stays whole.
const rowsOf = () => log.rows.flatMap((line, at) => {
  const row = line.person && !line.name ? { ...line, name: personName({ id: line.person, name: "" }) } : line;
  const several = row.kind === "self" && !row.text.includes("```");
  const parts = several ? row.text.split("\n").filter((part) => part.trim()) : [];
  const next = log.rows[at + 1];
  const goesOn = next?.kind === "self" && next.mode === row.mode;
  if (parts.length < 2) return [{ ...row, goesOn, ...(row.seq === null && { key: `waiting-${at}` }) }];
  return parts.map((text, i) => ({ ...row, text, goesOn, key: `${row.kind}-${row.seq ?? `waiting-${at}`}-${i}`, inside: i < parts.length - 1 }));
});

// Why it wrote: said unasked for what it began by itself, once under several in a row; for any message from its menu.
const explained = new Set();
const explain = (row) => {
  const name = `${log.id} ${row.seq}`;
  if (!explained.delete(name)) explained.add(name);
  redraw();
};
const joined = (row) => ["judge", "proactive"].includes(row.mode);
function origin(row) {
  const open = explained.has(`${log.id} ${row.seq}`);
  if (row.kind !== "self" || !row.mode || row.inside || !(open || row.searched || (joined(row) && !row.goesOn))) return null;
  const why = row.reason === "addressed" && chatOf(shown)?.kind === "dm" ? "addressed_dm" : slug(row.reason);
  return h("div.origin", { key: "origin" },
    h("button", { type: "button", "aria-expanded": open, onclick: () => explain(row) }, t(joined(row) ? `chats.${row.mode}` : row.searched ? "chats.searched" : "chats.replied")),
    open && h("p", sentences(row.why, t(`chats.why_${why}`), row.searched && t("chats.why_searched"))));
}
const reasonItem = (row) => row.kind === "self" && row.mode && { text: t("chats.why"), run: () => explain(row) };

function foot(chat) {
  const kind = appName(chat.app);
  const there = app.state.apps.find((one) => one.id === chat.app);
  const { status } = app.state;
  // "paused" is that of the character as well: alone it means that the connection ended.
  const cut = chat.gone || ["failed", "retrying"].includes(there?.status) || (there?.status === "paused" && status === "running");
  const note = chat.gone ? t("chats.app_gone", { app: kind }) : cut ? t("chats.app_failed", { app: kind })
    : chat.muted ? t("chats.muted_note") : ["paused", "stopped"].includes(status) ? t(`chats.${status}`)
      : !chat.link && t(chat.kind === "group" ? "chats.read_only" : "chats.read_only_dm", { app: kind });
  return h("div.instead", { key: "read-only" },
    note && h("span", note),
    cut ? catalogApp(chat.app) && link(t(there ? "common.check" : "apps.connect"), address("apps", chat.app))
      : chat.muted ? button(t("chats.unmute"), { id: "mute", onclick: () => mute(chat) })
        : chat.link && link(t("chats.open_in", { app: kind }), chat.link, { class: "under" }));
}
const nothing = (chat) => (log.kept
  ? empty(sentences(t("chats.no_lines"), chat.kind === "dm" && approvalOf(chat) && t("chats.next_line")))
  : empty(t("chats.not_kept"), link(t("chats.open_data"), address("settings", "data"))));
const SLOW = 600;
const lines = (chat) =>
  threadState(log) || (log.state === "loading"
    ? Date.now() - opened > SLOW && empty(t("chats.loading"))
    : log.rows.length
      ? thread({
        log, rows: rowsOf(), group: chat.kind === "group", partner: chat.kind === "dm", typing: chat.answering,
        extra: origin, actions: reasonItem, person: (id) => address("people", id),
      })
      : nothing(chat));

/* ---- The view ---- */

const gone = () => ({
  key: shown, title: listed ? chatName(listed) : t("chats.title"), list: list(), side: [],
  body: app.chats && empty(t(listed?.words === undefined ? "error.invalid_chat" : "error.approvals_gone")),
});

export const chats = {
  id: "chats",
  enter([id = "page"]) {
    if (id === shown && log.state === "ready") return readAbout();
    shown = id;
    about = null;
    listed = requestOf(id) || chatOf(id) || null;
    log = id === "page" ? own.ownLog : openLog(id);
    opened = Date.now();
    setTimeout(redraw, SLOW + 50);
    if (!isGone(id)) read();
    loadMemory().catch(() => {});
  },
  async poll() {
    listed = requestOf(shown) || chatOf(shown) || listed;
    if (isGone(shown)) return;
    const before = log.last;
    // Approved in the app meanwhile, or not answered before.
    if (!about && listed) readBeside();
    await log.poll();
    const came = log.rows.filter((row) => row.seq > before && (row.kind === "said" || row.kind === "self")).length;
    if (before && came) {
      lineCame(came);
      redraw();
    }
    // Something was said, remembered or forgotten.
    if (asked !== held() && !correcting()) readAbout().then(loadMemory).catch(() => {});
    // Back in this window without a new line, nothing is drawn.
    log.markSeen();
  },
  // The own chat says itself why nobody answers.
  tells: (job) => shown === "page" && job.action === "start" && job.state === "error",
  pace: () => (shown === "page" ? own.pace() : chatOf(shown)?.answering ? 1000 : 3000),
  draw() {
    const request = requestOf(shown);
    if (request) return { ...requestView(request, read), list: list() };
    if (shown === "page")
      return {
        key: "page", title: characterName(), line: "", items: own.items(), list: list(), body: own.body(), foot: own.foot(), side: own.firstDay() ? [] : side(shown, about),
        mood: own.firstDay() ? "wave" : own.typing() ? "talk" : own.writing() ? "look" : "",
      };
    const chat = chatOf(shown);
    if (!chat) return gone();
    return {
      key: shown, title: chatName(chat), items: items(chat), list: list(), side: side(shown, about), foot: foot(chat), mood: chat.answering ? "talk" : "",
      line: comma(whereabouts(chat.app, chat), chat.muted && t("chats.muted")),
      body: lines(chat),
    };
  },
};
onMemory(() => at.view === chats && !requestOf(shown) && readAbout());
