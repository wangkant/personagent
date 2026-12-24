// Character cards, as SillyTavern and similar programs write them: what one brings, taken over in whole or in parts, and the
// character saved as one.
import { file as fetchFile, get, post, Refusal, upload } from "../api.js";
import { ask, button, choice, chooseFiles, fold, grow, link, panel, run, select, tell } from "../controls.js";
import { h } from "../dom.js";
import { comma, names, sentences, t, why } from "../i18n.js";
import { address, go } from "../router.js";
import { discard, show, unsaved } from "../settings.js";
import { app, characterName, redraw, setState } from "../store.js";
import { canSave, here, saveFile } from "./character-files.js";
import { leftOut } from "./character-notes.js";

export const CARD_FILES = ".png,.json,.charx,image/png,application/json";
const FILE_LIMIT = 16 * 1024 * 1024;
const LONG = 4000;
const PARTS = ["picture", "name", "persona", "examples", "lorebook"];
const partName = (part) => t({ examples: "more.examples", lorebook: "more.notes" }[part] || `character.${part}`);
const FIELD = { card_name: "name", card_persona: "persona" };

// The open card: the answer of cards/read, with the name of its file and the two texts as they stand in the fields.
let card = null;
let taken = new Set();
let wrong = {};

export const cardOpen = () => card !== null;
const length = (text) => [...text].length;
const holds = { picture: () => card.picture, name: () => true, persona: () => true, examples: () => card.examples, lorebook: () => card.lore };

/* ---- Opening and closing. Whoever goes elsewhere finds the card again under More. ---- */

const written = () => card !== null && (card.texts.name !== card.name || card.texts.persona !== card.persona);
const mayClose = async () => !written() || ask({ title: t("common.discard_ask"), yes: t("common.discard") });
addEventListener("beforeunload", (event) => written() && !app.ended && event.preventDefault());

export async function openCard(file) {
  if (!(await mayClose())) return;
  await run("card-import", async () => {
    if (file.size > FILE_LIMIT) throw new Refusal("card_too_large");
    // A folder, or a file that is gone since, cannot be read.
    const bytes = await file.arrayBuffer().catch(() => null);
    if (!bytes?.byteLength) throw new Refusal("card_broken");
    const found = await upload("cards/read", bytes);
    card = { ...found, file: file.name, texts: { name: found.name, persona: found.persona } };
    taken = new Set(PARTS.filter((part) => holds[part]()));
    wrong = {};
    if (here()) go("character", "more", "card");
  });
}
const pickCard = () => chooseFiles(CARD_FILES, ([one]) => openCard(one));

async function cancel() {
  if (!(await mayClose())) return;
  card = null;
  post("cards/cancel").catch(() => {});
  go("character", "more");
}

/* ---- Taking it over ---- */

function check() {
  const { name, persona } = card.texts;
  const found = {};
  if (taken.has("name") && !name.trim()) found.name = why("card_name");
  if (taken.has("persona") && !persona.trim()) found.persona = why("card_persona");
  if (taken.has("persona") && length(persona) > card.personaLimit) found.persona = t("more.persona_over", { max: card.personaLimit, n: length(persona) });
  return found;
}
function refuse(found) {
  wrong = found;
  redraw();
  setTimeout(() => show(`card-${Object.keys(found)[0]}`));
}

const OWN = { persona: "personaOwn", examples: "examplesOwn", lorebook: "loreOwn" };
// What is there now and goes. Notes of the character's own are all there are.
function question() {
  const parts = PARTS.filter((part) => taken.has(part) && (part !== "lorebook" || card.loreOwn));
  if (!parts.length) return "";
  return sentences(
    t("more.card_replaces", { list: names(parts.map((part) => t(`more.present_${part}`))) }),
    parts.some((part) => card[OWN[part]]) && t("more.card_kept"),
    taken.has("persona") && card.learned && t("more.card_learned", { old: card.oldName }),
    replacesCharacter() && unsaved() && t("more.card_unsaved"));
}
const replacesCharacter = () => ["picture", "name", "persona"].some((part) => taken.has(part));

async function use() {
  if (!taken.size) return tell(why("card_nothing"), { bad: true });
  const found = check();
  if (Object.keys(found).length) return refuse(found);
  const text = question();
  if (text && !(await ask({ title: t("more.card_ask"), text, yes: t("more.import"), danger: false }))) return;
  await run("card-use", async () => {
    const whole = replacesCharacter();
    try {
      const { backups, notes, state } = await post("cards/apply", { id: card.id, parts: [...taken], ...card.texts });
      card = null;
      if (whole) discard();
      setState(state);
      go("character", whole ? "profile" : "more");
      tell(sentences(t("more.card_done"), backups.length > 0 && t("more.card_copies"), ...notes.map((note) => why(note))));
    } catch (error) {
      if (FIELD[error.code]) return refuse({ [FIELD[error.code]]: why(error) });
      // Another page has opened a card since.
      if (error.code === "card_expired") {
        card = null;
        go("character", "more");
      }
      throw error;
    }
  });
}

/* ---- The preview ---- */

const box = (part) => h("input", {
  type: "checkbox", id: `take-${part}`, checked: taken.has(part),
  onchange: (event) => { taken[event.target.checked ? "add" : "delete"](part); wrong = {}; redraw(); },
});
// One part with a box before its name; one that is not taken steps back.
const offer = (id, inside, ...lines) =>
  h("div.line.part", { key: id },
    h("label.label", { for: `take-${id}` }, holds[id]() && box(id), partName(id)),
    h("div", { inert: !taken.has(id) }, inside,
      wrong[id] ? h("p.wrong", { id: `card-${id}-note`, role: "alert" }, wrong[id]) : lines.filter(Boolean).map((line) => h("p.note", { key: line }, line))));

const typed = (name) => ({
  id: `card-${name}`, value: card.texts[name], "aria-label": partName(name), autocomplete: "off", spellcheck: "false",
  "aria-invalid": wrong[name] ? "true" : undefined, "aria-describedby": wrong[name] ? `card-${name}-note` : undefined,
  oninput: (event) => { card.texts[name] = event.target.value; wrong = {}; redraw(); },
});

function preview() {
  const { name, persona } = card.texts;
  const size = length(persona);
  return h("div.form", { key: "card" },
    (card.picture || card.pictureNote) && offer("picture", card.picture && h("img.card-picture", { src: card.picture, alt: "" }), card.pictureNote && t(`more.${card.pictureNote}`)),
    offer("name", h("input.field", { type: "text", maxlength: 64, ...typed("name") }),
      card.nameCut && t("more.name_cut"), card.nickname && card.nickname !== name.trim() && t("more.nickname", { nick: card.nickname })),
    offer("persona", h("textarea.field", { rows: 4, after: grow, ...typed("persona") }),
      card.instructions && t("more.persona_instructions"),
      card.macros.length > 0 && t("more.persona_macros", { list: comma(...card.macros.map((macro) => `{{${macro}}}`)) }),
      size > LONG && t("more.persona_long", { n: size })),
    card.examples + card.examplesLeft > 0 && offer("examples", h("p.value", t("more.dialogues", { n: card.examples })), card.examplesLeft > 0 && t("more.dialogues_left", { n: card.examplesLeft })),
    (card.lore > 0 || leftOut(card.loreSkipped, card.lorePartly)) && offer("lorebook", h("p.value", t("more.notes_n", { n: card.lore })), leftOut(card.loreSkipped, card.lorePartly)),
    card.greeting && fold("card-greeting", t("more.greeting"), h("p.quote", card.greeting), h("p.note", sentences(t("more.greeting_unused"), card.alternates > 0 && t("more.greeting_more", { n: card.alternates })))),
    card.creatorNotes && fold("card-author", t("more.creator_notes"), h("p.quote", card.creatorNotes)));
}

export const cardPage = () => ({
  key: "card", title: card.name, line: comma(card.file, card.creator && t("more.by", { who: card.creator })), body: preview(),
  foot: h("div.save", { key: "card" }, h("span"), button(t("common.cancel"), { onclick: cancel }), button(t("more.import"), { kind: "main", id: "card-use", onclick: use })),
});

/* ---- Saving the character as a card ---- */

async function exportCard() {
  const folders = canSave() ? [] : await run("card-export", async () => (await get("cards")).targets);
  if (!folders) return;
  if (!canSave() && !folders.length) return tell(t("more.no_folder"), { bad: true });
  let format = "png";
  let to = folders[0]?.id;
  let refused = "";
  const save = async (close) => {
    try {
      if (canSave()) saveFile(await fetchFile(`cards/file?format=${format}`), `${characterName()}.card.${format}`);
      const saved = canSave() ? null : await post("cards/export", { to, format });
      close();
      tell(saved ? t("common.saved_to", { path: saved.path }) : t("more.exported"));
    } catch (error) {
      refused = why(error);
    }
  };
  await panel((close) => [
    h("h2", t("more.export_title")),
    h("p", t("more.export_text")),
    choice({ id: "card-format", label: t("more.format"), value: format, options: [["png", "PNG"], ["json", "JSON"]], onpick: (value) => { format = value; redraw(); } }),
    folders.length > 0 && select({ id: "card-folder", label: t("common.save_to"), value: to, options: folders.map(({ id }) => [id, t(`common.place_${id}`)]), onpick: (value) => { to = value; refused = ""; redraw(); } }),
    refused && h("p.wrong", { role: "alert" }, refused),
    h("div.actions",
      button(t("common.cancel"), { onclick: () => close() }),
      button(t("more.export"), { kind: "main", id: "card-save", run: () => save(close) })),
  ]);
}

export const cards = () => h("section", { key: "cards" },
  h("header", h("h2", t("more.card")),
    button(t("more.import"), { id: "card-import", onclick: pickCard }),
    button(t("more.export"), { id: "card-export", onclick: exportCard })),
  h("p.dim", t("more.card_kinds")),
  card && link(t("more.card_open", { who: card.name }), address("character", "more", "card"), { class: "under" }));
