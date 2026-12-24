// What the character said about itself, what it learned, and what was removed lately.
import { get, post } from "../api.js";
import { ask, button, empty, few, fold, select, tell, unread } from "../controls.js";
import { h } from "../dom.js";
import { comma, date, LANGUAGES, names, t } from "../i18n.js";
import { loadMemory, memory } from "../memory.js";
import { app, redraw } from "../store.js";
import { chatName } from "./chats.js";
import { correcting, dueDay, entry, going, line, newest, promise, quote, removed } from "./remembered.js";
import { appName } from "./shared.js";

const MORE = 30;
const TABS = ["in_use", "observing", "set_aside"];

let learned = null;
// Why the last reading failed.
let failed = null;
let limit = MORE;
let lang = "";
let readWhen = "";
const opened = new Set();

async function read() {
  readWhen = app.state.status;
  try {
    const [, ...answers] = await Promise.all([loadMemory(), ...TABS.map((tab) => get("learned", { tab, limit, lang }))]);
    learned = Object.fromEntries(answers.map((one) => [one.tab, one]));
    failed = null;
  } catch (error) {
    failed = error;
  }
  redraw();
}
export const enterMemory = read;
// What it learned is read again only after a change and when the character starts or stops.
export const pollMemory = async () => correcting() || (failed || readWhen !== app.state.status ? read() : loadMemory());

// "telegram:-100", "private:telegram:9"; the page's own chat has another id in every thread.
function chatWords(id) {
  const [kind] = id.replace("private:", "").split(":");
  if (kind === "browser") return t("character.own_chat");
  const chat = app.chats?.chats.find((one) => one.id === id);
  return chat ? chatName(chat) : appName(kind);
}

/* ---- What it said about itself ---- */

// What was removed from the memory of people stands with them.
function said() {
  const rows = newest(memory.said.map(promise));
  const gone = removed((one) => one.kind === "self");
  if (!rows.length && !gone) return null;
  return h("section", { key: "said" }, h("h2", t("character.said")),
    few("said", rows.map((one) =>
      entry(one, one.due && t("people.due", { day: dueDay(one) }), !one.everywhere && t("character.only_in", { chat: chatWords(one.conv) }))), { count: 6, list: "ul.entries" }),
    gone);
}

/* ---- What it learned ---- */

const VERBS = { undo: ["character.take_back", "character.taken_back"], bring_back: ["character.bring_back", "character.brought_back"] };
// What a person took back stays out of use for good.
const question = (item, action) => (action === "undo"
  ? { title: t("character.take_back_ask"), text: t("character.take_back_text"), yes: t("character.take_back") }
  : item.replaces && { title: t("character.bring_back_ask"), text: t("character.replaces", { text: item.replaces }), yes: t("character.bring_back"), danger: false });
async function decide(item, action) {
  const asked = question(item, action);
  if (asked && !(await ask(asked))) return;
  try {
    await post("learned/decide", { id: item.id, action, lang });
    tell(t(VERBS[action][1]));
  } finally {
    await read();
  }
}
function flip(id) {
  opened[opened.has(id) ? "delete" : "add"](id);
  redraw();
}
const OUT = { character: "out_character", reactions: "out_reactions", person: "out_person", rule: "out_rule", time: "out_time" };
const IN = { character: "by_character", reactions: "by_reactions", rule: "by_reactions", person: "by_person" };
function history(item) {
  const { decided, expires } = item;
  const how = decided && (item.state === "promoted" ? IN : OUT)[decided.by];
  return [
    item.lesson && item.kind === "wording" && t("character.learned_was", item),
    item.gap && t(`character.gap_${item.gap}`),
    how && t(`character.${how}`, { reason: decided.why, days: decided.days }),
    item.replacedBy && t("character.replaced_by", { text: item.replacedBy }),
    expires > 0 && t("character.expires", { date: date(expires) }),
  ].filter(Boolean);
}
const who = (event) => (event.self ? t("common.you") : event.who || t("character.someone"));
function lesson(item) {
  const from = [...new Set(item.events.map(who))];
  const open = opened.has(item.id);
  // One that rests with an earlier character comes back with it: nothing to take back.
  const action = item.actions.find((one) => item.tab === "in_use" || one !== "undo");
  return line({
    key: item.id, at: item.changed || item.when, text: item.lesson || t(item.kind === "wording" ? "character.learned_says" : "character.learned_repeat", item),
    small: [comma(...new Set([from.length > 0 && names(from), item.chat.id && chatWords(item.chat.id)]))],
    actions: [
      { id: `details-${item.id}`, text: t(open ? "character.details_hide" : "common.details"), open, run: () => flip(item.id) },
      action && going(`decide-${item.id}`, t(VERBS[action][0]), () => decide(item, action))],
    below: open && h("div.source", history(item).map((text) => h("p", text)), item.events.map((event, i) => quote(i, who(event), event.when, event.said))),
  });
}
function readMore() {
  limit += MORE;
  return read();
}
const tab = (name) => [
  h("ul.entries", learned[name].items.map(lesson)),
  learned[name].count > learned[name].items.length && button(t("common.show_more"), { id: `more-${name}`, class: "under", run: readMore }),
];
function languages() {
  const { langs, current } = learned.in_use;
  if (!langs.some((one) => one.count && !one.current)) return null;
  return select({ id: "learned-language", label: t("character.learned_language"), value: learned.in_use.lang,
    options: langs.map(({ code }) => [code, code === current ? t("character.current", { lang: LANGUAGES[code] }) : LANGUAGES[code]]),
    onpick: (code) => { lang = code; read(); } });
}
function lessons() {
  const { in_use, observing, set_aside } = learned.in_use.totals;
  if (!in_use && !observing && !set_aside && !languages()) return null;
  return h("section", { key: "learned" }, h("h2", t("character.learned")), languages(),
    in_use > 0 && tab("in_use"),
    observing > 0 && fold("noticed", t("character.noticed", { n: observing }), h("p.note", t("character.noticed_note")), tab("observing")),
    set_aside > 0 && fold("dropped", t("character.dropped", { n: set_aside }), tab("set_aside")));
}

export function memoryBody() {
  if (!memory || !learned) return failed && unread(failed, read);
  const parts = [said(), lessons()].filter(Boolean);
  return parts.length ? h("div.memories", { key: "memories" }, parts) : empty(t("character.nothing"));
}
