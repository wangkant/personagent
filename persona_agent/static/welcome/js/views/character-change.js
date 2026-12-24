// Another character and another picture. What is chosen here acts at once, and Undo brings back what was there.
import { get, post, Refusal, upload } from "../api.js";
import { ask, button, chooseFiles, panel, roam, run, tell } from "../controls.js";
import { $, h } from "../dom.js";
import { character, portrait } from "../figure.js";
import { sentences, t } from "../i18n.js";
import { change, loadSettings, setting } from "../settings.js";
import { app, redraw, setState } from "../store.js";
import { about, cast, isOwn, OWN, roster, sample, title } from "./cast.js";
import { personaEdited } from "./character-persona.js";

/* ---- Acting at once ---- */

async function use(part, words, undo) {
  setState((await post("settings", { character: part })).state);
  await loadSettings();
  tell(words, undo && { undo: () => run("undo", () => use(undo, t("common.undone"))) });
}
// A text of one's own, or an earlier one of a ready character, is known by its words only.
async function before() {
  const { character: key, characterUpdate: earlier, name, avatar } = app.state;
  return { name, avatar, ...(key === "custom" || earlier ? { persona: (await get("persona")).text } : { key }) };
}

/* ---- Another character ---- */

// The one looked at in the panel: the page already has its colour.
let looked = "";
export const lookedAt = () => looked;
function look(id) {
  looked = id;
  redraw();
}

export async function changeCharacter() {
  const now = isOwn(app.state.character) ? OWN : app.state.character;
  look(now);
  const chosen = await panel((close) => [
    h("h2", t("character.change_character")),
    roster({ label: t("character.change_character"), current: looked, onpick: look, autofocus: true }),
    h("div.looked", h("p.dim", about(looked)), !isOwn(looked) && sample(looked, setting("character.lang"))),
    h("p.note", t("character.change_note")),
    h("div.actions",
      button(t("common.cancel"), { onclick: () => close() }),
      button(t("character.use"), { kind: "main", onclick: () => close(looked) })),
  ]);
  look("");
  if (!chosen || chosen === now) return;
  const own = app.state.character === "custom";
  const lost = sentences(own && t("character.replace_text"), personaEdited() && t("character.replace_unsaved"));
  if (lost && !(await ask({ title: t("character.replace_ask"), text: lost, yes: t("character.replace") }))) return;
  await run("change-character", async () => {
    await use({ key: chosen }, t("character.changed"), await before());
    change("character.persona", undefined);
  });
}
// A newer text of the present character.
export async function renew() {
  await use({ renew: true }, t("character.renewed"), await before());
  $("#change-character")?.focus();
}

/* ---- The picture ---- */

const KINDS = "image/png,image/jpeg,image/webp";
// A photo over the limit is made smaller, so nobody has to do that elsewhere first.
async function fitted(file) {
  const picture = await createImageBitmap(file).catch(() => { throw new Refusal("avatar_type"); });
  if (file.size <= app.catalog.ownAvatarLimit) return file;
  const scale = Math.min(1, 1280 / Math.max(picture.width, picture.height));
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width * scale, height: picture.height * scale });
  const pen = canvas.getContext("2d");
  pen.fillStyle = "#fff";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.drawImage(picture, 0, 0, canvas.width, canvas.height);
  return new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.9));
}

export async function changePicture() {
  const { avatar } = app.state;
  const drawn = cast().filter((id) => character(id).figure);
  const stop = drawn.includes(avatar) ? avatar : drawn[0];
  const chosen = await panel((close) => [
    h("h2", t("character.picture")),
    h("div.faces", { role: "radiogroup", "aria-label": t("character.picture"), onkeydown: roam("button") }, drawn.map((id) =>
      h("button.option", {
        key: id, type: "button", role: "radio", "aria-checked": id === avatar, "aria-label": title(id), title: title(id), tabindex: id === stop ? "0" : "-1", autofocus: id === stop, onclick: () => close(id),
      }, h("span.face", portrait(id, "peek"))))),
    h("p.note", t("character.picture_note")),
    h("div.actions",
      button(t("common.cancel"), { onclick: () => close() }),
      button(t("character.picture_file"), { kind: "main", onclick: () => chooseFiles(KINDS, ([one]) => close(one)) })),
  ]);
  if (!chosen || chosen === avatar) return;
  await run("picture", async () => {
    if (typeof chosen === "string") return use({ avatar: chosen }, t("character.picture_changed"), { avatar });
    setState(await upload("avatar", await fitted(chosen)));
    await loadSettings();
    tell(t("character.picture_changed"));
  });
}
export async function removePicture() {
  const { avatar } = app.state;
  if (avatar !== "own") return run("picture", () => use({ avatar: "" }, t("character.picture_removed"), { avatar }));
  if (!(await ask({ title: t("character.picture_ask"), text: t("character.picture_ask_text"), yes: t("common.remove") }))) return;
  await run("picture", async () => {
    setState(await post("avatar/remove"));
    await loadSettings();
    tell(t("character.picture_removed"));
  });
}
export const pictureChosen = () => {
  const { avatar, character: key } = app.state;
  return avatar === "own" || (avatar !== "" && avatar !== key);
};
