// The settings of the server and what was changed on the page but not saved yet, for Character and Settings together:
// one bar, one request. A name is <part>.<field> as in GET /api/settings.
import { get, post } from "./api.js";
import { ask, button, forgetSecrets, run, tell } from "./controls.js";
import { $, h } from "./dom.js";
import { t, why } from "./i18n.js";
import { redraw, setState } from "./store.js";

let saved = null;
let edits = {};
let errors = {};

export const loaded = () => saved !== null;
export async function loadSettings() {
  saved = await get("settings");
  redraw();
}

const inside = (tree, name) => name.split(".").reduce((part, key) => part?.[key], tree);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

export const setting = (name) => (name in edits ? edits[name] : inside(saved, name));
export const edited = (name) => name in edits;
export const stored = (name) => inside(saved, name);
export const refused = (name) => errors[name] && why(errors[name], setting("model.provider"));
export const unsaved = () => Object.keys(edits).length > 0;

export function change(name, value) {
  if (same(value, inside(saved, name) ?? undefined)) delete edits[name];
  else edits[name] = value;
  delete errors[name];
  redraw();
}
export function discard() {
  edits = {};
  errors = {};
  forgetSecrets();
  redraw();
}

// Where a refused field stands: "character.name" -> "#/character/profile". A view names its fields once.
const places = {};
export const place = (address, ...fields) => fields.forEach((name) => (places[name] = address));

async function save() {
  const body = {};
  for (const [name, value] of Object.entries(edits)) {
    const [part, key] = name.split(".");
    (body[part] ||= {})[key] = value;
  }
  const sent = { ...edits };
  errors = {};
  try {
    const answer = await post("settings", body);
    saved = answer.settings;
    setState(answer.state);
    // What was typed while it was being saved stays unsaved.
    for (const [name, value] of Object.entries(sent)) if (same(edits[name], value)) delete edits[name];
    if (!unsaved()) forgetSecrets();
    tell(t("common.saved"));
  } catch (error) {
    if (!error.field) throw error;
    errors[error.field] = error;
    if (places[error.field] && location.hash !== places[error.field]) location.hash = places[error.field];
    redraw();
    // The view of the field is drawn first.
    setTimeout(() => show(error.field) || tell(refused(error.field), { bad: true }));
  }
}
// Opens what is folded over a field and puts the focus into it; false where it is not shown.
export function show(name) {
  const node = document.getElementById(name);
  if (!node) return false;
  const fold = node.closest("details");
  if (fold) fold.open = true;
  node.focus();
  node.scrollIntoView({ block: "center" });
  return true;
}

// The fields of one section, once the settings were read. Enter saves.
function saveOnEnter(event) {
  if (event.key === "Enter" && !event.isComposing && event.target.matches("input")) $("#save-changes")?.click();
}
export const settingsForm = (fields) => loaded() && h("div.form", { key: "form", onkeydown: saveOnEnter }, fields());

// What field(), toggle() and the others need of a setting.
export const bind = (name) => ({ id: name, value: setting(name) ?? "", error: refused(name), oninput: (event) => change(name, event.target.value) });
export const bindChoice = (name) => ({ id: name, value: setting(name), error: refused(name), onpick: (value) => change(name, value) });

export const saveBar = () => unsaved() && h("div.save", { role: "region", "aria-label": t("common.unsaved") },
  h("span", t("common.unsaved")),
  button(t("common.discard"), { onclick: discard }),
  button(t("common.save"), { kind: "main", id: "save-changes", run: save }));

// For leave() of a view with settings: true when it may be left.
export async function mayLeave() {
  if (!unsaved()) return true;
  const answer = await ask({ title: t("common.discard_ask"), yes: t("common.discard") });
  if (answer) discard();
  return Boolean(answer);
}
