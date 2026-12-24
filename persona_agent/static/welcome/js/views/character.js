// Character: four sections. What is changed here and under Settings is saved together by the bar below.
import { button, choice, field, fold, initial, line, row, select } from "../controls.js";
import { h } from "../dom.js";
import { character as known, face } from "../figure.js";
import { LANGUAGES, names, sentences, t } from "../i18n.js";
import { icon } from "../icons.js";
import { address } from "../router.js";
import { bind, bindChoice, change, loaded, loadSettings, mayLeave, place, setting, settingsForm } from "../settings.js";
import { app, characterName } from "../store.js";
import { title } from "./cast.js";
import { changeCharacter, changePicture, lookedAt, pictureChosen, removePicture, renew } from "./character-change.js";
import { enterMemory, memoryBody, pollMemory } from "./character-memory.js";
import { more } from "./character-more.js";
import { enterPersona, personaEdited, personaField, writeFromDescription } from "./character-persona.js";
import { appName } from "./shared.js";

const SECTIONS = ["profile", "speaking", "memory", "more"];
place("#/character/profile", "character.name", "character.lang", "character.persona");
place("#/character/speaking", "speaks.joins", "speaks.first", "speaks.firstApps");
let shown = SECTIONS[0];

/* ---- Profile ---- */

const picture = () => line(t("character.picture"),
  h("div.beside", h("span.face.large", face() || initial(characterName())),
    button(t("character.picture_change"), { id: "picture", onclick: changePicture }),
    pictureChosen() && button(t("common.remove"), { onclick: removePicture })));

// A name nobody chose is written as the new language writes it.
function speak(code) {
  const usual = known(app.state.character)?.defaultNames || {};
  if (usual[code] && Object.values(usual).includes(setting("character.name"))) change("character.name", usual[code]);
  change("character.lang", code);
}
const profile = () => [
  picture(),
  field({ ...bind("character.name"), label: t("character.name"), maxlength: 64 }),
  select({ ...bindChoice("character.lang"), label: t("character.language"), options: Object.entries(LANGUAGES), onpick: speak }),
  line(t("character.title"),
    h("p.value", title(app.state.character)),
    app.state.characterUpdate && !personaEdited() && h("p.note", t("character.renew_note"), " ", button(t("character.renew"), { id: "renew", class: "flat", run: renew })),
    h("div.deeds",
      button(t("character.change_character"), { id: "change-character", onclick: changeCharacter }),
      button(t("character.write"), { id: "write-from", onclick: writeFromDescription }))),
  personaField(),
];

/* ---- Speaking ---- */

const JOINS = { rarely: 90, sometimes: 30, often: 10 };
function joins() {
  const now = setting("speaks.joins");
  const usual = Object.entries(JOINS).map(([key, n]) => [n, t(`character.joins_${key}`), t("character.joins_after", { n })]);
  const own = now !== "called" && !usual.some(([n]) => n === now) && [[now, t("character.joins_own"), t("character.joins_after", { n: now })]];
  return choice({ ...bindChoice("speaks.joins"), label: t("character.joins"), stacked: true,
    options: [["called", t("character.joins_called"), t("character.joins_called_about")], ...usual, ...(own || [])] });
}
function first() {
  const only = setting("speaks.firstApps").map(appName);
  const who = setting("speaks.first");
  return choice({ ...bindChoice("speaks.first"), label: t("character.first"), options: ["never", "me", "all"].map((key) => [key, t(`character.first_${key}`)]),
    note: who !== "never" && sentences(t("character.first_note"), only.length && t("character.first_only", { apps: names(only) })) });
}
// None chosen means all of them. One that is no longer connected stays as it was.
function firstApps() {
  const now = setting("speaks.firstApps");
  const label = t("character.first_apps");
  const ours = app.state.apps.map((one) => one.id);
  const flip = (id) => change("speaks.firstApps", [...now.filter((one) => !ours.includes(one)), ...ours.filter((one) => now.includes(one) !== (one === id))]);
  return line(label,
    h("div.chips", { id: "speaks.firstApps", role: "group", "aria-label": label }, ours.map((id) =>
      h("button", { key: id, type: "button", role: "checkbox", "aria-checked": now.includes(id), onclick: () => flip(id) }, now.includes(id) && icon("check"), appName(id)))),
    h("p.note", t("character.first_apps_note")));
}
const speaking = () => [
  joins(),
  first(),
  app.state.apps.length > 0 && setting("speaks.first") !== "never" && fold("speaking-more", t("common.more_options"), firstApps()),
];

/* ---- The view ---- */

const bodies = {
  profile: () => ({ body: settingsForm(profile) }), speaking: () => ({ body: settingsForm(speaking) }), memory: () => ({ body: memoryBody() }), more: () => more.draw(),
};

export const character = {
  id: "character",
  saves: true,
  enter([id = SECTIONS[0], ...rest]) {
    shown = SECTIONS.includes(id) ? id : SECTIONS[0];
    loadSettings().catch(() => {});
    if (shown === "profile") enterPersona();
    if (shown === "memory") enterMemory();
    if (shown === "more") more.enter(rest);
  },
  leave: (next) => next.saves || mayLeave(),
  async poll() {
    if (!loaded()) await loadSettings();
    if (shown === "memory") await pollMemory();
  },
  pace: () => 5000,
  draw: () => ({
    key: shown, title: t(`character.${shown}`), stand: true, colourOf: lookedAt(),
    list: SECTIONS.map((id) => row({ key: id, href: address("character", id), name: t(`character.${id}`), current: id === shown })),
    ...bodies[shown](),
  }),
};
