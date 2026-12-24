// The characters to choose from: how each is called and described, its figure, and an example of how it talks.
import { initial, roam } from "../controls.js";
import { h } from "../dom.js";
import { character, portrait } from "../figure.js";
import { language, pick, t } from "../i18n.js";
import { icon } from "../icons.js";
import { app } from "../store.js";

const ORDER = ["deepseek", "claude", "chatgpt", "warm-listener", "bookworm", "gamer", "dry-wit"];
export const OWN = "template";
export const isOwn = (id) => id === OWN || id === "custom";
// Later ones of the catalogue follow the known ones; one's own is the last.
const place = (id) => (id === OWN ? 99 : ORDER.indexOf(id) + 1 || 50);
export const cast = () => app.catalog.characters.map((one) => one.id).sort((a, b) => place(a) - place(b));

// The catalogue says "Bookworm: careful words, recommends books when asked": a title and a line. Some have a name.
const words = (id) => pick(character(id).name).split(/\s*[:：]\s*/);
export const presetName = (id) => character(id).defaultNames?.[language()];
export const title = (id) => (isOwn(id) ? t("character.own") : presetName(id) || words(id)[0]);
export function about(id) {
  if (isOwn(id)) return t("character.own_about");
  const text = words(id).slice(1).join(": ");
  return text.charAt(0).toLocaleUpperCase() + text.slice(1);
}

// `picture` is that of one's own, once there is one.
export const roster = ({ label, current, onpick, picture, autofocus = false }) =>
  h("div.cast", { role: "radiogroup", "aria-label": label, onkeydown: roam("button", true) }, cast().map((id) => {
    const on = id === current;
    return h("button.option", { key: id, type: "button", role: "radio", "aria-checked": on, tabindex: on ? "0" : "-1", autofocus: autofocus && on, onclick: () => onpick(id) },
      h("span.figure", portrait(id) || (id === OWN && picture) || h("span.blank", id === OWN ? icon("plus") : initial(title(id)))), h("b", title(id)));
  }));

// Bubbles as in a chat.
export function sample(id, lang) {
  const { samples } = character(id);
  const turns = [];
  for (const [self, text] of (samples[lang] || samples.en)[0].lines) {
    if (turns.at(-1)?.self !== self) turns.push({ self, lines: [] });
    turns.at(-1).lines.push(text);
  }
  return h("div.excerpt", { key: id, role: "group", "aria-label": t("character.sample") }, turns.map(({ self, lines }) =>
    h("div.turn", { class: self ? "self" : "mine" }, lines.map((text) => h("div.message", h("div.bubble", text))))));
}
