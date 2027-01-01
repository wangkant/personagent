// The lines of one chat: reading them from the server piece by piece, and drawing them. Used by the own chat and by all others.
import { file, get, post } from "./api.js";
import { button, copy, onRightClick, run, unread } from "./controls.js";
import { $, h } from "./dom.js";
import { day, has, hours, moment, sentences, t, time } from "./i18n.js";
import { icon } from "./icons.js";
import { entrySeen } from "./router.js";
import { app, characterName, drawNow, redraw } from "./store.js";
import { onlyEmoji, words } from "./words.js";

/* ---- Reading ---- */

const nameOf = (row) => row.key || (row.seq === null ? null : `${row.kind}-${row.from ?? row.seq}`);

// The rows of one chat as far as they were read, and how to read on. Rows are those of GET /api/chats/messages.
export function openLog(id) {
  const log = { id, rows: [], last: 0, more: false, kept: true, cut: "", state: "loading", error: null };
  let loadingOlder = false;

  function take(answer, after) {
    const { rows, last, more, cut, kept } = answer;
    if (after === undefined) Object.assign(log, { rows, more });
    else {
      // Lines the server sent again, or no longer has, start at `after`; a silence that grew has moved behind them.
      const sent = new Set(rows.map(nameOf));
      log.rows = [...log.rows.filter((row) => row.seq !== null && row.seq < after && !sent.has(nameOf(row))), ...rows];
    }
    Object.assign(log, { last, cut, kept, state: "ready", error: null });
    redraw();
  }
  log.take = async (answer, after) => {
    // Something was forgotten: what is shown is read anew.
    if (after !== undefined && answer.cut !== log.cut) await log.read(Math.max(60, log.rows.length));
    else take(answer, after);
  };
  log.read = async (limit = 60) => take(await get("chats/messages", { id, limit: Math.min(200, limit) }));
  log.poll = async () => {
    if (log.state !== "ready") return log.open();
    const after = log.last;
    const answer = await get("chats/messages", { id, after });
    if (after === log.last) await log.take(answer, after);
  };
  log.open = async () => {
    try {
      await log.read();
    } catch (error) {
      Object.assign(log, { state: "failed", error });
      redraw();
    }
  };
  // Reads the page before the first line and keeps what is on screen where it is.
  log.older = async () => {
    if (loadingOlder || !log.more) return;
    loadingOlder = true;
    try {
      const first = log.rows.find((row) => row.seq !== null).seq;
      const answer = await get("chats/messages", { id, before: first });
      const known = new Set(log.rows.map(nameOf));
      const body = $("#body");
      const [height, top] = [body.scrollHeight, body.scrollTop];
      log.rows = [...answer.rows.filter((row) => !known.has(nameOf(row))), ...log.rows];
      log.more = answer.more;
      drawNow();
      body.scrollTop = top + body.scrollHeight - height;
    } finally {
      loadingOlder = false;
    }
  };
  // Tells the server how far this chat was read, once per line.
  let seen = 0;
  log.markSeen = () => {
    if (log.last <= seen || document.hidden || !end.near || !entrySeen()) return;
    seen = log.last;
    const chat = app.chats?.chats.find((one) => one.id === id);
    if (chat) chat.new = 0;
    post("chats/seen", { id, seq: seen }).catch(() => {});
  };
  return log;
}

/* ---- Staying at the end, without pulling a reader down ---- */

export const end = { near: true };
const nearEnd = (body) => body.scrollHeight - body.scrollTop - body.clientHeight < 48;
export function toEnd() {
  const body = $("#body");
  body.scrollTop = body.scrollHeight;
  end.near = true;
  redraw();
}
// After every drawing: whoever reads the last lines goes on seeing them.
export function settle() {
  const body = $("#body");
  if (end.near && $(".thread", body)) body.scrollTop = body.scrollHeight;
}
let lines = 0;
const newLines = () => (end.near ? 0 : lines);
// Told by the view when a line came; it counts only for who reads further up.
export const lineCame = (n = 1) => (lines = end.near ? 0 : lines + n);

// For the root of a thread: `ref` of h("div.thread").
function follow(node) {
  const body = $("#body");
  end.near = true;
  lines = 0;
  // Also when a picture has loaded, the window changed or the message field grew.
  const keep = new ResizeObserver(() => {
    if (!node.isConnected) return keep.disconnect();
    if (end.near) body.scrollTop = body.scrollHeight;
  });
  keep.observe(node);
  keep.observe(body);
}
export function listenForScroll() {
  const body = $("#body");
  let top = 0;
  body.addEventListener("scroll", () => {
    const up = body.scrollTop < top;
    top = body.scrollTop;
    const near = nearEnd(body);
    // Only a reader leaves the end: a picture that loads moves it away as well.
    if (near === end.near || !(near || up) || !$(".thread", body)) return;
    end.near = near;
    if (near) lines = 0;
    redraw();
  }, { passive: true });
}

/* ---- Pictures ---- */

const pictures = new Map();
// The address of a picture of the own chat; "" while it loads, null when it is gone.
function picture(name) {
  if (!pictures.has(name)) {
    pictures.set(name, "");
    file(`chat/picture/${encodeURIComponent(name)}`).then((url) => pictures.set(name, url), () => pictures.set(name, null)).then(redraw);
  }
  return pictures.get(name);
}
const pictureFrame = (url, alt) =>
  url === null ? h("p.gone", t("chats.picture_gone")) : h("a.picture", { href: url || undefined, target: "_blank" }, url && h("img", { src: url, alt }));

/* ---- Earlier messages ---- */

// Reads on before a reader who scrolls up is at the first line. After a failure the button is left.
function readAhead(node, log) {
  const watch = new IntersectionObserver(async (seen) => {
    if (!node.isConnected) return watch.disconnect();
    if (!seen.at(-1).isIntersecting) return;
    const { length } = log.rows;
    await run("older", log.older);
    if (log.rows.length === length) return;
    // What came may be short: it looks again.
    watch.unobserve(node);
    watch.observe(node);
  }, { root: $("#body"), rootMargin: "600px 0px 0px" });
  watch.observe(node);
}

/* ---- Drawing ---- */

const HOUR = 3600;
const speaker = (row) => (row.kind === "self" ? "self" : row.person ? row.person : "you");

// Rows to what stands under each other: times, runs of one speaker, silences, new chats.
function arrange(rows) {
  const items = [];
  let before = 0;
  for (const row of rows) {
    const name = nameOf(row);
    if (row.at && row.kind !== "quiet" && (row.at - before > HOUR || day(row.at) !== day(before))) {
      // Under the date of the same day the hour alone.
      if (row.kind !== "break") items.push({ kind: "time", key: `time-${name}`, text: before && day(row.at) === day(before) ? time(row.at) : moment(row.at) });
    }
    // A silence stands after its lines and may have begun days before the last of them.
    if (row.at && row.kind !== "quiet") before = row.at;
    const last = items.at(-1);
    if (row.kind === "break") items.push({ kind: "break", key: name });
    // A failure is not one of the silences it chose.
    else if (row.kind === "quiet" && last?.kind === "quiet" && failed(row) === failed(last.rows[0])) last.rows.push(row);
    else if (row.kind === "quiet") items.push({ kind: "quiet", key: name, rows: [row] });
    else if (last?.kind === "turn" && last.who === speaker(row)) last.rows.push(row);
    else items.push({ kind: "turn", key: `turn-${name}`, who: speaker(row), name: row.name, rows: [row] });
  }
  return items;
}

const FAILURES = ["model failed", "delivery failed", "blocked"];
export const failed = (row) => FAILURES.includes(row.reason);
export const slug = (reason) => reason.replaceAll(" ", "_");
export const reason = (row) => (has(`quiet.${slug(row.reason)}`) ? t(`quiet.${slug(row.reason)}`) : t("quiet.other"));
const reasonAtLength = (row) => (has(`quiet.${slug(row.reason)}_long`) ? t(`quiet.${slug(row.reason)}_long`) : t("quiet.other_long"));

const open = new Set();
function quiet({ key, rows }, log) {
  const [row] = rows;
  const count = rows.reduce((sum, one) => sum + one.count, 0);
  const name = `${log.id} ${key}`;
  const shown = open.has(name);
  return h("div.quiet", { key, class: rows.some(failed) && "bad" },
    h("button", {
      type: "button", "aria-expanded": shown, onclick: () => { if (!open.delete(name)) open.add(name); redraw(); },
    }, rows.length > 1 ? t("quiet.several", { n: count }) : t("quiet.line", { reason: row.why || reason(row) })),
    shown && rows.map((one) => h("p", { key: one.from },
      // A single reason stands above already.
      h("time", hours(one.at, one.until)), sentences(rows.length > 1 && one.why, reasonAtLength(one), one.count > 1 && t("quiet.count", { n: one.count })))));
}

function bubble(row, extra, actions) {
  const name = nameOf(row);
  const items = () => [row.text && { text: t("common.copy"), run: () => copy(row.text) }, actions?.(row)];
  const large = row.text && onlyEmoji(row.text);
  return h("div.message", { key: name, class: [row.fresh && "fresh", row.waiting && "waiting"] },
    row.picture && h("div.bubble.framed", { key: "picture" }, pictureFrame(row.url ?? picture(row.picture), t("chats.picture"))),
    row.text && h(large ? "div.emoji" : "div.bubble", {
      key: "text", tabindex: "-1", title: row.at ? moment(row.at) : undefined, oncontextmenu: onRightClick(items),
      onkeydown: (event) => {
        if (event.key !== "c" || !(event.ctrlKey || event.metaKey) || getSelection().toString()) return;
        event.preventDefault();
        copy(row.text);
      },
    }, large ? row.text : words(row.text)),
    extra?.(row));
}

// {log, rows, group, partner, typing, extra, actions, person}: `rows` are drawn instead of the log's own;
// `partner`: a private chat of somebody else, who then stands at the right; `extra(row)` adds under one message,
// `actions(row)` to its menu; `person(id)` is the address of whoever wrote.
export function thread({ log, rows = log.rows, group = false, partner = false, typing = false, extra, actions, person }) {
  const items = arrange(rows);
  const turn = (item) => {
    const who = item.who === "self" ? "self" : item.who === "you" || partner ? "mine" : "other";
    return h("div.turn", { key: item.key, class: who },
      group && who === "other" && h("a.by", { key: "by", href: person(item.who), tabindex: "-1" }, item.name),
      group && who === "self" && h("span.by", { key: "by" }, characterName()),
      item.rows.map((row) => bubble(row, extra, actions)));
  };
  return h("div.thread", { key: log.id, ref: follow, after: (root) => { rove(root); log.markSeen(); }, onkeydown: walk, role: "log", "aria-label": t("chats.messages"), "aria-live": "off" },
    log.more && h("div.older", { ref: (node) => readAhead(node, log) }, button(t("chats.older"), { id: "older", run: log.older })),
    items.map((item) =>
      item.kind === "time" ? h("div.time", { key: item.key }, item.text)
        : item.kind === "break" ? h("div.break", { key: item.key }, h("span", t("chats.new_chat")))
          : item.kind === "quiet" ? quiet(item, log)
            : turn(item)),
    typing && h("div.typing", { key: "typing", role: "status" }, t("chats.typing")),
    !end.near && h("div.jump", { key: "jump" }, h("button", { type: "button", onclick: toEnd }, newLines() ? t("chats.new_messages", { n: newLines() }) : t("chats.to_end"), icon("down"))));
}

// One stop of the Tab key for all messages: the last one, or where the arrow keys went.
function rove(root) {
  if (root.contains(document.activeElement)) return;
  const all = [...root.querySelectorAll(".bubble:not(.framed), .emoji")];
  for (const node of all) if (node !== all.at(-1) && node.tabIndex === 0) node.setAttribute("tabindex", "-1");
  all.at(-1)?.setAttribute("tabindex", "0");
}
function walk(event) {
  if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key) || !event.target.matches(".bubble, .emoji")) return;
  event.preventDefault();
  const all = [...event.currentTarget.querySelectorAll(".bubble:not(.framed), .emoji")];
  const from = all.indexOf(event.target);
  const next = all[{ ArrowUp: Math.max(0, from - 1), ArrowDown: Math.min(all.length - 1, from + 1), Home: 0, End: all.length - 1 }[event.key]];
  event.target.setAttribute("tabindex", "-1");
  next.setAttribute("tabindex", "0");
  next.focus();
}

export const threadState = (log) => (log.state === "failed" ? unread(log.error, log.open) : null);
