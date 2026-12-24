// The first run: language, character, model. Each step has its address, so Back works and a reload stays where it was.
// Once the model answers, a character of one's own is made, and the chat opens.
import { get, post } from "../api.js";
import { busy, button, roam, run, tell } from "../controls.js";
import { $, h } from "../dom.js";
import { portrait } from "../figure.js";
import { language, LANGUAGES, moment, t, useLanguage, why } from "../i18n.js";
import { icon } from "../icons.js";
import { loadChats, loadState } from "../live.js";
import { address, at, go, jump } from "../router.js";
import { show } from "../settings.js";
import { app, redraw, remembered, setState } from "../store.js";
import { pickOne } from "./settings-pick.js";
import { cardAway, characterStep, makeOwn, missing, own, pickCard, settings, takeCard } from "./setup-character.js";
import { choose, chosen, forget, held, pardon, wrong } from "./setup-kept.js";
import * as connection from "./setup-model.js";

const STEPS = ["language", "character", "model"];
let backups = [];
// The language that was picked; its file may still be on the way.
let wanted = "";
// Why the character of one's own could not be made.
let unmade = null;

/* ---- From step to step ---- */

const ofCharacter = (field = "") => /^(character|you)\./.test(field);
function refuse(error) {
  const field = ofCharacter(error.field) || error.field === "signin-code" ? error.field : connection.fieldOf(error);
  wrong[field] = connection.wordsOf(error);
  const step = ofCharacter(field) ? "character" : "model";
  if (chosen.step !== step) go("setup", step);
  redraw();
  // The step is drawn first.
  if (field) setTimeout(() => show(field));
}
function next() {
  seen = true;
  pardon();
  if (chosen.step === "language") {
    remembered.set("page-language", language());
    return go("setup", "character");
  }
  const refused = missing();
  if (refused) return refuse(refused);
  if (chosen.step === "character") return go("setup", "model");
  run("next", connect);
}
async function connect() {
  // Somebody may have finished on another device meanwhile: their choice stays.
  await loadState();
  if (app.state.status !== "setup") return elsewhere();
  try {
    if (connection.signingIn()) return held.code.trim() ? await connection.sendCode(signedIn) : refuse({ code: "signin_code_required", field: "signin-code" });
    if (connection.signs()) return await connection.signIn(signedIn);
    const { state } = await post("settings", { ...settings(), model: connection.model() });
    choose({ saved: true });
    setState(state);
  } catch (error) {
    if (error.code === "offline") throw error;
    return refuse(error.code === "signin_code_invalid" ? { code: error.code, field: "signin-code" } : error);
  }
  await finish();
}
async function signedIn(error) {
  if (error) return app.state.status === "setup" ? refuse(error) : elsewhere();
  await loadState();
  await finish();
}
async function finish(card) {
  unmade = null;
  redraw();
  try {
    if (card) await takeCard(card);
    if (own()) await makeOwn();
  } catch (error) {
    unmade = error;
    return redraw();
  }
  await leave();
}
async function leave() {
  await loadChats().catch(() => {});
  forget();
  unmade = null;
  jump("chats", "page");
}
function elsewhere() {
  tell(t("setup.elsewhere"));
  return leave();
}

/* ---- Language ---- */

async function speak(code) {
  wanted = code;
  redraw();
  await useLanguage(code).catch(() => {});
  // The file of an earlier choice came last.
  if (wanted !== code) return speak(wanted);
  if (language() === code) remembered.set("page-language", code);
  wanted = language();
  redraw();
}
function languageStep() {
  const now = wanted || language();
  return h("div.languages", { role: "radiogroup", "aria-label": t("setup.language"), onkeydown: roam("button", true) }, Object.entries(LANGUAGES).map(([code, name]) =>
    h("button.option", { key: code, type: "button", role: "radio", lang: code, "aria-checked": code === now, tabindex: code === now ? "0" : "-1", onclick: () => speak(code) }, h("span", name), code === now && icon("check"))));
}

/* ---- A backup of an earlier installation ---- */

async function restore() {
  const items = backups.map((one) => ({ id: `${one.place} ${one.name}`, name: moment(one.when), note: t(`common.place_${one.place}`) }));
  const id = await pickOne({ title: t("setup.restore"), items });
  if (id) await run("restore", () => bringBack(backups.find((one) => `${one.place} ${one.name}` === id)));
}
async function bringBack({ place, name }) {
  await post("desk/restore", { place, name });
  await loadState();
  tell(t("setup.restored"));
  if (app.state.status !== "setup") await leave();
}

/* ---- Drawing ---- */

// While the model is checked, or once it is saved, there is no way back.
const under = () => chosen.saved || busy("next");
function steps() {
  const now = STEPS.indexOf(chosen.step);
  return h("nav.stages", { key: "steps", "aria-label": t("setup.title") }, STEPS.map((id, i) => {
    const back = i < now && !under();
    return h(back ? "a.place" : "span.place", { key: id, href: back && address("setup", id), "aria-current": i === now ? "step" : undefined }, h("span", t(`setup.${id}`)));
  }));
}
// What the page holds: a step, the sign-in, or the character of one's own on the way.
function stage() {
  if (unmade) return "unmade";
  if (chosen.saved && own()) return "making";
  if (connection.signingIn()) return "signing";
  return chosen.step === "model" && !connection.looked() ? "looking" : chosen.step;
}
const titles = {
  unmade: () => t(chosen.card ? "setup.not_imported" : "setup.not_written"),
  making: () => t(chosen.card ? "setup.importing" : "setup.writing"),
  signing: () => t("settings.signin"),
  looking: () => t("setup.model_title"),
};
const bodies = {
  language: languageStep, character: characterStep, model: connection.modelStep, signing: connection.signingStep,
  unmade: () => h("p.wrong", { role: "alert" }, why(unmade)),
  making: () => h("p.dim", { role: "status", "aria-busy": "true" }, t("setup.a_moment")),
  looking: () => h("p.dim", { role: "status", "aria-busy": "true" }, t("setup.looking")),
};

// What goes on or went wrong, beside the buttons.
function message() {
  if (!app.online) return h("p.wrong", { role: "alert" }, t(app.state.remote ? "state.offline_remote" : "state.offline"));
  if (wrong[""]) return h("p.wrong", { role: "alert" }, wrong[""]);
  const signing = connection.signingIn();
  const checks = signing ? signing.state === "verifying" || busy("next") : busy("next") && !connection.signs() && !chosen.saved;
  const note = busy("restore") ? "setup.restoring" : checks ? "setup.checking" : signing && !signing.byCode && "setup.waiting";
  return note && h("p.note", { role: "status" }, t(note));
}
const main = (words, props) => button(t(words), { kind: "main", id: "next", ...props });
const back = (words, onclick) => !busy("next") && button(t(words), { id: "back", onclick });
const before = () => back("setup.back", () => go("setup", STEPS[STEPS.indexOf(chosen.step) - 1]));
const feet = {
  language: () => [backups.length > 0 && button(t("setup.restore"), { id: "restore", onclick: restore }), main("setup.next", { onclick: next })],
  character: () => [before(), main("setup.next", { onclick: next })],
  looking: () => [before()],
  model: () => [before(), main(connection.signs() ? "settings.signin" : "setup.start", { onclick: next })],
  // On this computer the page of OpenRouter answers by itself.
  signing: ({ byCode, state }) => [back("common.cancel", connection.stopSigning), byCode && state === "waiting" && main("setup.start", { onclick: next })],
  making: () => [],
  unmade: () => [
    button(t("setup.skip"), { onclick: leave }),
    cardAway() ? main("setup.card", { onclick: () => pickCard((card) => run("next", () => finish(card))) }) : main("common.retry", { run: () => finish() })],
};

// The choice that is on, or the first field; not at the first sight of the page.
let seen = false;
const focusStep = (node) => seen && requestAnimationFrame(() => (node.querySelector("[aria-checked='true']") || node.querySelector("input, a, button"))?.focus({ preventScroll: true }));

export const setup = {
  id: "setup",
  enter([id]) {
    if (app.state.status !== "setup") {
      // A reload in the middle of the last step goes on with it.
      if (chosen.saved) run("next", finish);
      else if (chosen.signing) connection.resume(signedIn);
      else jump("chats");
      return;
    }
    if (!STEPS.includes(id)) return jump("setup", chosen.step);
    seen ||= id !== chosen.step;
    if (chosen.signing && id !== "model") connection.stopSigning();
    else if (chosen.signing) connection.resume(signedIn);
    choose({ step: id });
    if (id !== "character") connection.look();
    if (id === "language") get("desk").then((desk) => { backups = desk.backups; redraw(); }, () => {});
  },
  // Asked only once the state is no longer "setup": somebody else has finished.
  poll: async () => under() || chosen.signing || busy("restore") || elsewhere(),
  draw() {
    const now = stage();
    const figure = !STEPS.slice(0, 2).includes(now) && portrait(chosen.character);
    return {
      key: now, steps: steps(), colourOf: chosen.character, foot: h("div.next", message(), feet[now](connection.signingIn())),
      full: h("div.step", { key: now, class: figure && "with-guest", ref: focusStep },
        h("div", h("h1", titles[now] ? titles[now]() : t(`setup.${now}_title`)), bodies[now]()),
        figure && h("div.guest", { "aria-hidden": "true" }, figure)),
    };
  },
};

// Enter goes on from a field or from the choice that is on; a key held down goes one step only.
addEventListener("keydown", (event) => {
  if (at.view !== setup || event.key !== "Enter" || event.repeat || event.isComposing || event.keyCode === 229 || $("#dialog").open) return;
  if (event.target !== document.body && !event.target.matches("input, [aria-checked='true'], #body")) return;
  event.preventDefault();
  $("#next")?.click();
});
