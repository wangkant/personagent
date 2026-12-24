// One remembered thing, under People, under Character and beside a chat: its words, its date, and Correct, Source and
// Remove. It is corrected where it stands.
import { get } from "../api.js";
import { button, fold, grow, more, onRightClick, run } from "../controls.js";
import { $, h } from "../dom.js";
import { comma, date, moment, t, why } from "../i18n.js";
import { correct, forget, loadMemory, memory, restore } from "../memory.js";
import { characterName, drawNow, redraw } from "../store.js";

// What the lists of the server hold, as {kind, conv, id, text, at, refs}.
export const fact = (note) => ({ ...note, kind: "note", at: note.born });
export const happened = (event) => ({ ...event, kind: "episode" });
export const summary = (story) => ({ ...story, kind: "thread" });
export const standing = (bond) => ({ ...bond, kind: "core", id: "" });
export const promise = (said) => ({ ...said, kind: "self", at: said.born });
export const newest = (items) => [...items].sort((a, b) => b.at - a.at);
// The day a promise is for.
export const dueDay = (said) => date(Date.parse(`${said.due}T12:00`) / 1000);

const keyOf = ({ kind, conv, id }) => `${kind} ${conv} ${id}`;

/* ---- A line of the middle column ---- */

// Does what makes a line go. With the keyboard the focus then goes to its neighbour.
async function away(id, work) {
  const row = document.getElementById(id)?.closest("li");
  const near = row?.matches(":has(:focus-visible)") && (row.nextElementSibling || row.previousElementSibling);
  await work();
  if (near?.isConnected && !row.isConnected) $("button", near)?.focus();
}
export const going = (id, text, work) => ({ id, text, run: () => away(id, () => run(id, work)) });

// Words, date, small print under them, and what can be done: seen when it is wanted, in a menu where nothing hovers.
export function line({ key, text, at, small = [], actions, below }) {
  const all = actions.filter(Boolean);
  return h("li.entry", { key, oncontextmenu: onRightClick(() => all) },
    h("span", text), at > 0 && h("time", date(at)), small.filter(Boolean).map((words) => h("small", words)),
    all.length > 0 && h("div.hidden-actions", all.map((one) => button(one.text, { key: one.id, id: one.id, "aria-expanded": one.open, onclick: one.run }))),
    h("div.touch-actions", more(all)), below);
}

/* ---- Correcting ---- */

let editing = null;
// Meanwhile nothing is read anew: the line could go, and with it what was typed.
export const correcting = () => document.getElementById("correct") !== null;
function close() {
  const { key } = editing;
  editing = null;
  drawNow();
  document.getElementById(`act ${key}`)?.focus();
}
function cancel() {
  close();
  loadMemory().catch(() => {});
}
async function save(item) {
  const text = editing.text.trim();
  if (text === item.text) return cancel();
  try {
    await correct(item, text);
    sources.delete(editing.key);
    close();
  } catch (error) {
    editing.error = why(error);
  }
}
function editor(item) {
  const id = `save ${keyOf(item)}`;
  const send = () => run(id, () => save(item));
  return h("form.correcting", { key: "correct", onsubmit: (event) => { event.preventDefault(); send(); } },
    h("textarea.field", {
      id: "correct", rows: 1, maxlength: memory.limits[item.kind], value: editing.text, "aria-label": t("people.corrected_text"), "aria-invalid": editing.error ? "true" : undefined, after: grow,
      ref: (node) => requestAnimationFrame(() => { node.focus(); node.setSelectionRange(node.value.length, node.value.length); }),
      oninput: (event) => { Object.assign(editing, { text: event.target.value, error: "" }); redraw(); },
      onkeydown: (event) => {
        if (event.key === "Escape") {
          event.stopPropagation();
          cancel();
        } else if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
          event.preventDefault();
          send();
        }
      },
    }),
    editing.error && h("p.wrong", { role: "alert" }, editing.error),
    h("div.deeds", button(t("common.save"), { type: "submit", id }), button(t("common.cancel"), { onclick: cancel })));
}

/* ---- The messages it rests on ---- */

// A message as it was written, under its writer and its time.
export const quote = (key, who, at, text) => h("p", { key }, h("small", comma(who, moment(at, Boolean(who)))), text);

const sources = new Map();
async function source(item) {
  const key = keyOf(item);
  if (!sources.delete(key)) sources.set(key, await get("memory/source", { conv: item.conv, kind: item.kind, id: item.id }));
  redraw();
}
function sourceOf(item) {
  const found = sources.get(keyOf(item));
  if (!found) return null;
  const { lines, refs, on } = found;
  const who = (one) => (one.self ? characterName() : one.person === "" ? t("common.you") : one.name);
  return h("div.source", { key: "source" },
    lines.map((one, i) => quote(i, who(one), one.at, one.text)),
    lines.length < refs && h("small", t(!on ? "people.source_off" : lines.length ? "people.source_partly" : "people.source_gone")));
}

/* ---- One remembered thing ---- */

function actionsOf(item) {
  const key = keyOf(item);
  return [
    { id: `act ${key}`, text: t("people.correct"), run: () => { editing = { key, text: item.text, error: "" }; redraw(); } },
    item.refs > 0 && ["note", "episode"].includes(item.kind) &&
      { id: `source ${key}`, text: t(sources.has(key) ? "people.source_hide" : "people.source"), run: () => run(`source ${key}`, () => source(item)) },
    going(`forget ${key}`, t("common.remove"), () => forget(item)),
  ];
}
export function entry(item, ...small) {
  const key = keyOf(item);
  if (editing?.key === key) return h("li.entry", { key }, editor(item));
  return line({ key, text: item.text, at: item.at, small, actions: actionsOf(item), below: sourceOf(item) });
}
// The same in the narrow right column, with its actions in a menu.
export function kept(item, { tag = "li", text = item.text, ...props } = {}) {
  const key = keyOf(item);
  if (editing?.key === key) return h(tag, { key }, editor(item));
  const actions = actionsOf(item);
  return h(`${tag}.kept`, { key, oncontextmenu: onRightClick(() => actions) },
    h("span", props, text), more(actions, { id: `act ${key}` }), sourceOf(item));
}

/* ---- What was removed and can come back ---- */

const REASONS = ["replaced", "merged", "ended", "evicted", "rolled_up", "rewritten", "forgotten_page"];
const reason = (one) => (one.by === "terminal" ? t("people.why_terminal") : REASONS.includes(one.why) && t(`people.why_${one.why}`));
export const removed = (mine) => {
  const rows = memory.removed.filter((one) => one.until * 1000 > Date.now() && mine(one));
  return rows.length > 0 && fold("removed", t("people.removed_lately", { n: rows.length }), h("ul.things", rows.map((one) => {
    const back = going(`restore ${one.tid}`, t("common.restore"), () => restore(one.tid));
    return h("li", { key: one.tid }, h("span", one.text, h("small", comma(reason(one), date(one.at)))), button(back.text, { id: back.id, onclick: back.run }));
  })));
};
