// The persona: a text of its own beside the settings, saved with them. It is read anew when the character, its name or
// its language changed, so an unsaved name or language already shows what a ready character will be told.
import { get, post } from "../api.js";
import { area, button, busy, grow, panel, tell } from "../controls.js";
import { $, h } from "../dom.js";
import { t, why } from "../i18n.js";
import { change, edited, refused, setting } from "../settings.js";
import { app, redraw } from "../store.js";

const FIELD = "character.persona";
export const IDEA_LIMIT = 500;
// null until it was read: an empty box would invite to write over it.
let saved = null;
let shown = "";
let readFor = "";
let reading = false;

export const personaEdited = () => edited(FIELD);
function write(text) {
  shown = text;
  change(FIELD, text === saved ? undefined : text);
}

// A character card may have written another text meanwhile.
export const enterPersona = () => (readFor = "");
function request() {
  const [character, name, lang] = ["key", "name", "lang"].map((part) => setting(`character.${part}`));
  const asSaved = character === "custom" || (name === app.state.name && lang === app.state.lang);
  return asSaved ? {} : { character, name: name.trim(), lang };
}
async function read(now) {
  reading = true;
  // Without an answer the text stands as it is; the next poll asks again.
  const answer = await get("persona", request()).catch(() => null);
  reading = false;
  if (!answer || personaEdited()) return;
  saved = shown = answer.text;
  readFor = now;
  redraw();
}
function keepUp() {
  const { character, name, lang } = app.state;
  const now = personaEdited() ? "" : JSON.stringify([character, name, lang, request()]);
  if (!now) readFor = "";
  else if (!reading && now !== readFor) read(now);
}

/* ---- Written from a description ---- */

let idea = "";
let refusal = "";
// Takes the text while the panel is open; one that comes later goes nowhere.
let take = null;

async function compose() {
  refusal = "";
  try {
    const { text } = await post("cards/draft", { idea: idea.trim() });
    take?.(text);
  } catch (error) {
    refusal = why(error);
    $("#idea")?.focus();
  }
}
export async function writeFromDescription() {
  refusal = "";
  const written = await panel((close) => {
    take = close;
    return [
      h("h2", t("character.write")),
      h("textarea.field", {
        id: "idea", rows: 5, maxlength: IDEA_LIMIT, value: idea, autofocus: true, placeholder: t("character.write_example"), "aria-label": t("character.write"),
        "aria-describedby": "idea-note", "aria-invalid": refusal ? "true" : undefined,
        oninput: (event) => { idea = event.target.value; refusal = ""; redraw(); },
      }),
      h("p", { id: "idea-note", class: refusal ? "wrong" : "note", role: refusal ? "alert" : undefined }, refusal || t("character.write_note")),
      h("div.actions",
        button(t("common.cancel"), { onclick: () => close() }),
        button(t(busy("write-persona") ? "character.writing" : "character.write_run"), { kind: "main", id: "write-persona", run: compose })),
    ];
  });
  take = null;
  if (!written) return;
  const before = shown;
  write(written);
  tell(t("character.written"), { undo: () => write(before) });
}

/* ---- The field ---- */

// A box higher than the window shrinks while it is measured, and the page under it would jump.
function growInPlace(node) {
  const top = $("#body").scrollTop;
  grow(node);
  $("#body").scrollTop = top;
}
export function personaField() {
  keepUp();
  if (saved === null) return null;
  const count = { n: [...shown].length, max: app.catalog.personaLimit };
  return area({
    id: FIELD, class: "persona", label: t("character.persona"), rows: 12, value: shown, placeholder: t("character.persona_hint"), after: growInPlace,
    note: t("character.persona_count", count), error: refused(FIELD) || (count.n > count.max && t("character.persona_long", count)),
    oninput: (event) => write(event.target.value),
  });
}
