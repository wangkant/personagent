// The second step: a ready character, or one's own from a description or a character card.
import { post, upload } from "../api.js";
import { area, button, chooseFiles, field, run } from "../controls.js";
import { h } from "../dom.js";
import { language, t, why } from "../i18n.js";
import { show } from "../settings.js";
import { setState } from "../store.js";
import { about, OWN, presetName, roster, sample } from "./cast.js";
import { CARD_FILES } from "./character-cards.js";
import { IDEA_LIMIT } from "./character-persona.js";
import { choose, chosen, held, wrong } from "./setup-kept.js";

const PARTS = ["name", "persona", "examples", "lorebook", "picture"];

export const own = () => chosen.character === OWN;
// A name nobody typed follows the character and the language.
const name = () => chosen.name ?? ((own() && chosen.card?.name) || presetName(chosen.character) || t("setup.default_name"));

export const settings = () => ({ character: { key: chosen.character, name: name().trim(), lang: language() }, you: { name: chosen.you.trim() } });
// What is missing before the next step, as a refusal.
export function missing() {
  if (own() && !chosen.card && !chosen.idea.trim()) return { code: "draft_idea", field: "character.idea" };
  if (!name().trim()) return { code: "name_required", field: "character.name" };
  return null;
}

/* ---- One's own: written or imported once there is a model ---- */

export async function makeOwn() {
  if (!chosen.card) {
    const { text } = await post("cards/draft", { idea: chosen.idea.trim() });
    return setState((await post("settings", { character: { persona: text } })).state);
  }
  // Read again, so that the text of the card names the character and the reader as they are called now.
  const { id, persona } = held.file ? await read(held.file) : chosen.card;
  setState((await post("cards/apply", { id, parts: PARTS, name: name().trim(), persona })).state);
}

const read = (blob) => upload(`cards/read?lang=${language()}`, blob);
export async function takeCard(blob) {
  const card = await read(blob);
  Object.assign(held, { file: blob, picture: card.picture || "" });
  choose({ card: { id: card.id, name: card.name, persona: card.persona } }, "character.idea");
}
// After a reload the server may no longer have the card, and the page has not kept the file.
export const cardAway = () => Boolean(chosen.card) && !held.file;
export const pickCard = (use) => chooseFiles(CARD_FILES, ([one]) => use(one));
// The button that was pressed gives way to the other one.
const focusCard = () => setTimeout(() => show("card"));
const add = (blob) => run("card", async () => {
  try {
    await takeCard(blob);
    focusCard();
  } catch (error) {
    if (error.code === "offline") throw error;
    choose({});
    wrong["character.idea"] = why(error);
  }
});
function drop() {
  Object.assign(held, { file: null, picture: "" });
  post("cards/cancel").catch(() => {});
  choose({ card: null });
  focusCard();
}

/* ---- Drawing ---- */

const description = () =>
  h("div.talk", { key: "own" },
    chosen.card
      ? h("div.imported", { key: "card" },
        h("p.clamp", chosen.card.persona),
        button(t("common.remove"), { id: "card", class: "under", onclick: drop }))
      : [
        area({ id: "character.idea", label: t("setup.idea"), value: chosen.idea, maxlength: IDEA_LIMIT, placeholder: t("character.write_example"),
          note: t("setup.idea_note"), error: wrong["character.idea"], oninput: (event) => choose({ idea: event.target.value }, "character.idea") }),
        button(t("setup.card"), { id: "card", onclick: () => pickCard(add) }),
      ]);

export function characterStep() {
  return [
    roster({
      label: t("setup.character"), current: chosen.character, onpick: (id) => choose({ character: id }, "character.name"),
      picture: held.picture && h("img.own", { src: held.picture, alt: "" }),
    }),
    h("div.chosen",
      !own() && h("p.dim", { key: "about" }, about(chosen.character)),
      h("div.given", { key: "given" },
        field({ id: "character.name", label: t("character.name"), value: name(), maxlength: 64, error: wrong["character.name"], oninput: (event) => choose({ name: event.target.value }, "character.name") }),
        field({ id: "you.name", label: t("setup.you"), value: chosen.you, maxlength: 64, placeholder: t("common.optional"), error: wrong["you.name"], oninput: (event) => choose({ you: event.target.value }, "you.name") })),
      own() ? description() : sample(chosen.character, language())),
  ];
}
