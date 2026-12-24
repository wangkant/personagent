// Background notes: what the character is told when a keyword of one comes up in a chat. Every change is saved at once.
import { get, post } from "../api.js";
import { area, ask, busy, button, chooseFiles, field, finder, fold, more, onRightClick, panel, run, search, tell, toggle } from "../controls.js";
import { $, h } from "../dom.js";
import { comma, date, names, sentences, t, why } from "../i18n.js";
import { characterName, redraw, setState } from "../store.js";
import { canSave, readJson, saveFile } from "./character-files.js";

const FILE_LIMIT = 1_000_000;
const BLANK = { name: "", keywords: [], content: "", priority: 100, always: false };
const REASONS = ["disabled", "no_keywords", "no_text", "invalid", "duplicate", "present", "regex", "too_many"];

// GET /api/lore; `failed` says why there is none.
let lore = null;
let failed = null;
let sought = "";
let sent = [];

export async function loadNotes() {
  try {
    lore = await get("lore");
    failed = null;
  } catch (error) {
    failed = error;
  }
  redraw();
}
export const notesReady = () => lore !== null;

const length = (text) => [...text].length;
const title = (note) => note.name || note.keywords[0] || note.content;
const words = (text) => text.split(/[,，、\n]/).map((one) => one.trim()).filter(Boolean);
const same = (a) => (b) => JSON.stringify([a.name, a.keywords, a.content]) === JSON.stringify([b.name, b.keywords, b.content]);

/* ---- Saving: always the whole list ---- */

async function put(edit) {
  sent = edit(lore.entries);
  const { state } = await post("settings", { notes: { stamp: lore.stamp, entries: sent } });
  setState(state);
}
async function change(edit) {
  try {
    await put(edit);
  } catch (error) {
    if (error.code !== "lore_changed") throw error;
    // Changed elsewhere meanwhile: the same change is made to the list as it is now.
    await loadNotes();
    await put(edit);
  }
  await loadNotes();
}

function wrongField(name) {
  const { keywords, keyword, content, name: longest } = lore.limits;
  if (name === "keywords") return t("more.wrong_keywords", { n: keywords, max: keyword });
  return t(`more.wrong_${name}`, { max: name === "content" ? content : longest });
}
function refusal(error) {
  const [code, index, name] = error.code.split(":");
  if (code === "lore_invalid") return t("more.note_refused", { which: title(sent[index]), reason: wrongField(name) });
  if (code === "lore_too_many") return t("more.notes_many", { n: lore.limits.entries });
  if (error.status === 413) return t("more.notes_large");
  return why(error);
}
const attempt = (work) => run("notes", async () => {
  try {
    await work();
  } catch (error) {
    if (error.code === "offline") throw error;
    tell(refusal(error), { bad: true });
  }
});

/* ---- One note ---- */

function check({ name, keywords, content, always }) {
  const { limits } = lore;
  const found = words(keywords);
  const wrong = {};
  if (length(name.trim()) > limits.name) wrong.name = wrongField("name");
  if ((!found.length && !always) || found.length > limits.keywords || found.some((word) => length(word) > limits.keyword)) wrong.keywords = wrongField("keywords");
  if (!content.trim() || length(content.trim()) > limits.content) wrong.content = wrongField("content");
  return wrong;
}

// The character fills in {admin_name}; any other placeholder stays as it is written.
function placeholder(text) {
  const [slot] = /\{[a-z_]+\}/.exec(text) || [];
  return slot && t(slot === "{admin_name}" ? "more.placeholder_admin" : "more.placeholder", { slot });
}

const draftOf = (note) => ({ ...BLANK, ...note, keywords: comma(...note.keywords) });

async function edit(old, draft = draftOf(old || BLANK)) {
  const before = JSON.stringify(draftOf(old || BLANK));
  let wrong = {};
  const bind = (name) => ({
    id: `note-${name}`, value: draft[name], error: wrong[name], autocomplete: "off",
    oninput: (event) => { draft[name] = event.target.value; delete wrong[name]; redraw(); },
  });
  const save = async (close) => {
    wrong = check(draft);
    if (Object.keys(wrong).length) return setTimeout(() => $("#dialog [aria-invalid]")?.focus());
    const keywords = words(draft.keywords);
    const note = { ...draft, name: draft.name.trim() || keywords[0] || "", keywords, content: draft.content.trim() };
    try {
      await change((all) => (old && all.some(same(old)) ? all.map((one) => (same(old)(one) ? note : one)) : [...all, note]));
      if (!old) sought = "";
      close("saved");
      tell(t("common.saved"));
      setTimeout(() => $(`#note-${lore.entries.findIndex(same(note))}`)?.scrollIntoView({ block: "nearest" }));
    } catch (error) {
      wrong = { all: refusal(error) };
    }
  };
  const closed = panel((close) => [
    h("h2", t(old ? "more.note_edit" : "more.note_new")),
    h("form", { novalidate: true, onsubmit: (event) => { event.preventDefault(); run("save-note", () => save(close)); } },
      field({ ...bind("name"), label: t("more.note_name"), placeholder: t("common.optional") }),
      field({ ...bind("keywords"), label: t("more.keywords"), note: t("more.keywords_note") }),
      area({ ...bind("content"), label: t("more.text"), rows: 5, note: placeholder(draft.content) }),
      fold("note-more", t("common.more_options"),
        toggle({ id: "note-always", label: t("more.always"), on: draft.always, note: t("more.always_note"), onpick: (on) => { draft.always = on; wrong = {}; redraw(); } }),
        field({ ...bind("priority"), label: t("more.priority"), type: "number", min: lore.limits.priority[0], max: lore.limits.priority[1], note: t("more.priority_note") })),
      wrong.all && h("p.wrong", { role: "alert" }, wrong.all),
      h("div.actions",
        old && button(t("common.remove"), { class: "apart", onclick: () => close("remove") }),
        button(t("common.cancel"), { onclick: () => close() }),
        button(t("common.save"), { kind: "main", id: "save-note", type: "submit" }))),
  ]);
  // The text box can be measured only now that the dialog is open.
  redraw();
  const answer = await closed;
  if (answer === "remove") remove(old);
  else if (!answer && JSON.stringify(draft) !== before) tell(t("more.note_discarded"), { undo: () => edit(old, draft) });
}

const takeBack = (edited) => () => attempt(async () => {
  await change(edited);
  tell(t("common.undone"));
});
function remove(note) {
  const at = lore.entries.findIndex(same(note));
  return attempt(async () => {
    await change((all) => all.filter((one) => !same(note)(one)));
    // The last row takes the focus along.
    setTimeout(() => document.activeElement === document.body && $("#note-add").focus());
    tell(t("common.removed"), { undo: takeBack((all) => all.toSpliced(at, 0, note)) });
  });
}

/* ---- Files ---- */

// What a file held and cannot be taken over, or not in whole; for the notes of a card too.
export function leftOut(reasons, partly = {}) {
  const list = REASONS.filter((reason) => reasons[reason]).map((reason) => t(`more.left_${reason}`, { n: reasons[reason] }));
  return sentences(
    list.length > 0 && t("more.left_out", { list: names(list) }),
    ...["secondary", "decorators"].map((kind) => partly[kind] > 0 && t(`more.partly_${kind}`, { n: partly[kind] })));
}

export const importNotes = (file) => attempt(async () => {
  if (file.size > FILE_LIMIT) return tell(t("more.import_large"), { bad: true });
  const data = await readJson(file);
  if (!data) return tell(t("more.import_broken", { file: file.name }), { bad: true });
  const { entries, reasons, partly } = await post("lore/import", { data });
  const fresh = entries.filter((one) => !lore.entries.some(same(one)));
  const left = { ...reasons, present: entries.length - fresh.length };
  if (!fresh.length) return tell(sentences(t("more.import_none"), leftOut(left)), { bad: true });
  if (lore.entries.length + fresh.length > lore.limits.entries) return tell(t("more.import_many", { n: fresh.length, max: lore.limits.entries }), { bad: true });
  const details = leftOut(left, partly);
  if (details && !(await ask({ title: t("more.import_ask", { n: fresh.length }), text: details, yes: t("more.import"), danger: false }))) return;
  await change((all) => [...all, ...fresh]);
  sought = "";
  tell(t("more.imported", { n: fresh.length }), { undo: takeBack((all) => all.filter((one) => !fresh.some(same(one)))) });
});

// As a World Info file of SillyTavern, which can be imported here again as well.
function exportNotes() {
  const entries = Object.fromEntries(lore.entries.map(({ name, keywords, content, priority, always = false }, uid) =>
    [uid, { uid, key: keywords, keysecondary: [], comment: name, content, constant: always, selective: false, order: Number(priority), position: 0, disable: false }]));
  const blob = new Blob([`${JSON.stringify({ entries }, null, 2)}\n`], { type: "application/json" });
  saveFile(URL.createObjectURL(blob), `${characterName()}.notes.json`);
  tell(t("more.exported"));
}

async function removeAll() {
  if (!(await ask({ title: t("more.notes_remove_ask"), text: t("more.notes_remove_text"), yes: t("common.remove") }))) return;
  attempt(async () => {
    await change(() => []);
    sought = "";
    tell(t("more.notes_removed"));
  });
}

/* ---- The list ---- */

const items = () => [
  { text: t("more.import"), run: () => chooseFiles(".json,application/json", ([one]) => importNotes(one)) },
  lore.entries.length > 0 && canSave() && { text: t("more.export"), run: exportNotes },
  lore.own && { text: t("more.notes_remove"), danger: true, run: removeAll },
];

const entry = ({ note, at }) =>
  h("li", { key: at },
    h("button.note-row", {
      type: "button", id: `note-${at}`, onclick: () => edit(note),
      oncontextmenu: onRightClick(() => [{ text: t("more.note_edit"), run: () => edit(note) }, { text: t("common.remove"), run: () => remove(note) }]),
    },
      h("span.what", h("strong", title(note)), h("span", note.always ? t("more.always") : comma(...note.keywords.filter((word) => word !== title(note))))),
      note.used > 0 && h("time", t("more.used", { day: date(note.used) })),
      h("span.text", note.content)));

const brokenFile = (what, { path, error }) =>
  h("p.wrong", { key: what, role: "alert" }, sentences(t(`more.broken_${what}`, { path }), t(`more.broken_${error.reason}`, error), what === "notes" && t("more.broken_new")));

function list() {
  const matches = finder(sought);
  // In the order in which the character takes them.
  const found = lore.entries.map((note, at) => ({ note, at }))
    .filter(({ note }) => matches(note.name, ...note.keywords, note.content))
    .sort((a, b) => Boolean(b.note.always) - Boolean(a.note.always) || b.note.priority - a.note.priority);
  return [
    search({ id: "search", label: t("more.notes_search"), value: sought, among: lore.entries.length, onfind: (text) => { sought = text; } }),
    lore.error.reason ? brokenFile("notes", lore) : !lore.entries.length && h("p.dim", t("more.notes_none")),
    !sought && lore.skipped > 0 && h("p.note", t("more.notes_skipped", { n: lore.skipped })),
    h("ul.notes", { "aria-busy": busy("notes") }, found.map(entry)),
    sought && !found.length && h("p.dim", t("common.nothing_found")),
    ["filters", "examples"].map((what) => lore[what].error.reason && brokenFile(what, lore[what])),
  ];
}

export const notes = () => h("section", { key: "notes" },
  h("header", h("h2", t("more.notes")), lore && [button(t("common.add"), { id: "note-add", onclick: () => edit(null) }), more(items(), { id: "notes-more" })]),
  lore ? list() : failed && [h("p.dim", { role: "alert" }, why(failed)), button(t("common.retry"), { id: "notes-retry", class: "under", run: loadNotes })]);
