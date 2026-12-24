// People: you first, then everybody who wrote to the character, and what it remembers of each.
import { get, post } from "../api.js";
import { area, ask, button, empty, few, field, finder, fold, initial, line, link, row, run, search, tell } from "../controls.js";
import { h } from "../dom.js";
import { brackets, comma, date, names, short, t } from "../i18n.js";
import { loadMemory, memory, onMemory } from "../memory.js";
import { address, at, go } from "../router.js";
import { bind, change, loadSettings, mayLeave, place, setting, settingsForm } from "../settings.js";
import { app, redraw, setState } from "../store.js";
import { chatName } from "./chats.js";
import { everybody, hasTwin, personIn, personName } from "./people-names.js";
import { correcting, dueDay, entry, fact, happened, kept, newest, promise, removed, standing } from "./remembered.js";
import { appName, appOf, idOf, nameOf, whereabouts } from "./shared.js";

place("#/people/you/edit", "you.name", "you.relationship", "you.ids");
let shown = "";
let editing = false;
let sought = "";
// The events of the private chats of who is shown; GET /api/memory has none.
let events = [];

const slot = (one) => one.id || "you";
// Memories of the chat on this page name one of its threads.
const chatOf = (conv) => (conv.startsWith("private:browser:") ? "page" : conv);
const isPrivate = (chat) => chat === "page" || chat.startsWith("private:");
const isBetween = (one, conv) => isPrivate(conv) && one.chats.includes(chatOf(conv));
const listed = (id) => app.chats?.chats.find((chat) => chat.id === id);

/* ---- The list ---- */

function list() {
  const found = finder(sought);
  const rows = everybody().flatMap((one) => {
    const named = found(personName(one), one.id ? names(one.platforms.map(appName)) : app.state.adminName);
    const said = !named && one.notes.find((note) => found(note.text));
    if (!named && !said) return [];
    // What was found stands there, or what tells two of one name apart.
    const under = said ? said.text : one.id === "" ? app.state.adminName : hasTwin(one) ? comma(appName(appOf(one.id)), idOf(one.id)) : names(one.platforms.map(appName));
    return [row({
      key: slot(one), href: address("people", slot(one)), icon: initial(personName(one)), name: hasTwin(one) ? one.name : personName(one),
      at: one.last ? short(one.last) : "", line: under || undefined, current: shown === one.id,
    })];
  });
  return [
    search({ id: "search", label: t("people.search"), value: sought, among: everybody().length, onfind: (text) => { sought = text; } }),
    rows,
    memory && !rows.length && h("p.hint", t("common.nothing_found")),
    memory && !sought && !app.state.apps.length && link(t("chats.connect"), address("apps"), { class: "hint" }),
  ];
}

/* ---- One person ---- */

async function readEvents() {
  const id = shown;
  const chats = personIn(id)?.chats.filter((chat) => isPrivate(chat) && listed(chat)) || [];
  const answers = await Promise.all(chats.map((chat) => get("chats/about", { id: chat }).catch(() => null)));
  if (id !== shown) return;
  events = answers.flatMap((answer) => answer?.events || []);
  redraw();
}

// Who told it, when it was somebody else.
const teller = (note, one) =>
  note.saidBy && !note.saidBySelf && note.saidBy !== one.name && !note.conv.startsWith("private:") && t("people.told_by", { who: note.saidBy });
function body(one) {
  const items = newest([...one.notes.map(fact), ...events.map(happened)]);
  const gone = removed((old) => old.kind !== "self" && (old.person === one.id || (old.person === null && isBetween(one, old.conv))));
  if (!items.length && !gone) return empty(t("people.nothing"));
  return h("div.memories", { key: "memories" },
    items.length ? h("ul.entries", items.map((item) => entry(item, item.kind === "note" && teller(item, one)))) : h("p.dim", t("people.nothing")), gone);
}

function chatLink(id) {
  const chat = listed(id);
  if (!chat) return null;
  const name = chat.kind === "dm" ? whereabouts(chat.app, chat) : chatName(chat);
  return h("li", { key: id }, h("a.plain", { href: address("chats", id) }, name));
}
function side(one) {
  const bonds = newest(one.bonds.map(standing));
  const promised = memory.said.filter((said) => said.due && isBetween(one, said.conv));
  const chats = one.chats.filter((id) => id !== "page").map(chatLink).filter(Boolean);
  return [
    bonds.length > 0 && h("section", { key: "bond" }, h("h2", t(one.id ? "people.bond" : "people.bond_you")), few(`bond ${one.id}`, bonds.map((bond) => kept(bond)), { count: 1 })),
    promised.length > 0 && h("section", { key: "promises" }, h("h2", t("people.promises")),
      promised.map((said) => [kept(promise(said), { tag: "div" }), h("small", { key: `due ${said.id}` }, t("people.due", { day: dueDay(said) }))])),
    chats.length > 0 && h("section", { key: "chats" }, h("h2", t("people.chats")), few(`chats ${one.id}`, chats, { count: 5 })),
  ].filter(Boolean);
}

/* ---- What can be done to a person ---- */

async function forgetPerson(one) {
  const who = personName(one);
  if (!(await ask({ title: t("people.forget_ask", { who }), text: t("people.forget_text"), yes: t("common.forget") }))) return;
  await run("head-more", async () => {
    await post("people/forget", { id: one.id });
    if (at.rest[0] === one.id) go("people");
    await loadMemory();
    tell(t("people.forgotten", { who }));
  });
}
// Which accounts are yours acts at once, unlike the fields beside them.
async function acted(answer) {
  setState((await answer).state);
  await Promise.all([loadSettings(), loadMemory()]);
}
async function unlinked(id) {
  await acted(post("people/unlink", { id }));
  tell(t("people.unlinked"));
}
async function mine(one) {
  const who = personName(one);
  // Anybody can carry the name: the ID stands with it.
  const account = `${appName(appOf(one.id))} ${idOf(one.id)}`;
  if (!(await ask({ title: t("people.mine_ask", { who: one.name.trim() ? brackets(one.name, account) : account }), text: t("people.mine_text"), yes: t("chats.link"), danger: false }))) return;
  await run("head-more", async () => {
    const { you } = await get("settings");
    await acted(post("settings", { you: { ids: [...you.ids, one.id] } }));
    if (at.rest[0] === one.id) go("people", "you");
    tell(t("people.mine_done", { who }), { undo: () => run("undo", () => unlinked(one.id)) });
  });
}

/* ---- Your details ---- */

async function unlinkAccount(one) {
  const { id } = one;
  if (!(await ask({ title: t("chats.unlink_ask", { who: accountName(one) }), text: t("chats.unlink_text"), yes: t("people.unlink"), danger: false }))) return;
  await run(`unlink ${id}`, async () => {
    await unlinked(id);
    change("you.ids", setting("you.ids").filter((other) => other !== id));
  });
}
const accountName = ({ id, name }) => nameOf({ id, name: name || idOf(id) });
const account = (one) =>
  h("li", { key: one.id }, h("span", accountName(one), h("small", appName(appOf(one.id)))), button(t("people.unlink"), { id: `unlink ${one.id}`, onclick: () => unlinkAccount(one) }));
// What is typed stays as it is while it means the same.
let typed = "";
const idsIn = (text) => text.split(/[\s,]+/).filter(Boolean);
function details() {
  const ids = setting("you.ids");
  const accounts = memory ? memory.you.accounts.map(account) : [];
  return [
    field({ ...bind("you.name"), label: t("people.name") }),
    field({ ...bind("you.relationship"), label: t("people.relationship"), placeholder: t("people.relationship_example") }),
    line(t("people.accounts"), accounts.length ? h("ul.things", accounts) : h("p.value", t("people.no_accounts"))),
    fold("by-id", t("people.by_id"), area({
      ...bind("you.ids"), label: t("people.ids"), note: t("people.ids_note"), value: idsIn(typed).join() === ids.join() ? typed : ids.join("\n"),
      oninput: (event) => { typed = event.target.value; change("you.ids", idsIn(typed)); },
    }))];
}

/* ---- The view ---- */

const items = (one) => (one.id === ""
  ? [{ text: t("people.edit"), href: address("people", "you", "edit") }]
  // Not for a name the network did not confirm.
  : [!one.id.startsWith("irc:~") && { text: t("chats.mine"), run: () => mine(one) }, { text: t("people.forget"), danger: true, run: () => forgetPerson(one) }]);

export const people = {
  id: "people",
  saves: true,
  enter([slotName = "you", part]) {
    const id = slotName === "you" ? "" : slotName;
    if (id !== shown) events = [];
    shown = id;
    editing = part === "edit" && id === "";
    if (editing) loadSettings().catch(() => {});
    loadMemory().catch(() => {});
    readEvents();
  },
  leave: (next) => next.saves || mayLeave(),
  poll: async () => correcting() || loadMemory(),
  pace: () => 5000,
  draw() {
    if (editing) return { key: "you/edit", title: t("people.details"), list: list(), side: [], body: settingsForm(details) };
    const one = personIn(shown);
    if (!one) return { key: shown, title: t("people.title"), list: list(), body: memory && empty(t("error.invalid_person")), side: [] };
    return {
      key: slot(one), title: personName(one), list: list(), items: items(one), body: body(one), side: side(one),
      line: one.first && one.days ? t("people.since", { day: date(one.first), n: one.days }) : "",
    };
  },
};
onMemory(() => at.view === people && readEvents());
