// The third step: an OpenRouter account, the key of a service, or a model on the computer personagent runs on.
import { get, post } from "../api.js";
import { button, field, fold, line, link, roam, select } from "../controls.js";
import { h } from "../dom.js";
import { language, pick, t, why } from "../i18n.js";
import { show } from "../settings.js";
import { app, redraw } from "../store.js";
import { settings } from "./setup-character.js";
import { choose, chosen, held, wrong } from "./setup-kept.js";

const FREE = "openrouter/free";
// GET /api/detect; null until it has answered.
let found = null;
// {state, url, byCode} of the sign-in at OpenRouter while it is under way.
let signing = null;
let timer = 0;

export async function look() {
  found = await get("detect").catch(() => found || { local: [], keys: [] });
  redraw();
}
export const looked = () => found !== null;

const service = (id) => app.catalog.providers.find((one) => one.id === id);
const services = () => app.catalog.providers.filter((one) => one.id !== "ollama");
const locals = () => found?.local.flatMap((server) => server.models.map((model) => ({ id: `${server.id} ${model}`, server, model }))) || [];
const local = () => locals().find((one) => one.id === chosen.local) || locals()[0];
const way = () => chosen.way || (local() ? "local" : found?.keys.length ? "key" : "openrouter");
const provider = () => ({ openrouter: "openrouter", local: "ollama" })[way()] || chosen.provider || found?.keys[0]?.provider || "deepseek";
const modelOf = (id) => chosen.models[id] ?? service(id).model;
const addressOf = (id) => chosen.addresses[id] ?? service(id).baseUrl;
// The variable of this computer that holds a key for this service.
const variable = (id) => found.keys.find((one) => one.provider === id)?.variable;
const typedKey = (id) => (held.keys[id] || "").trim();

// The part `model` of POST /api/settings.
export function model() {
  const here = way() === "local" && local();
  if (here) {
    const { id, provider: kind, baseUrl } = here.server;
    // LM Studio takes any key, but one has to be there.
    return { provider: kind, baseUrl, model: here.model, ...(kind !== "ollama" && { key: id }) };
  }
  const id = provider();
  const key = id === "ollama" ? {} : variable(id) && !typedKey(id) ? { keyFrom: variable(id) } : { key: typedKey(id) };
  return { provider: id, model: modelOf(id), baseUrl: addressOf(id), ...key };
}

/* ---- Signing in at OpenRouter ---- */

export const signs = () => way() === "openrouter";
export const signingIn = () => signing;

export async function signIn(told) {
  signing = await post("signin/start", { provider: "openrouter", settings: { ...settings(), model: { model: modelOf("openrouter") } }, pageLang: language() });
  held.code = "";
  choose({ way: "openrouter", signing: signing.id });
  follow(told);
}
export async function sendCode(told) {
  await take(await post("signin/code", { code: held.code.trim() }), told);
}
export function stopSigning() {
  signing = null;
  choose({ signing: "" });
  post("signin/cancel").catch(() => {});
}
// Asks how it stands until it ends; `told(error)` hears the end. Also after a reload.
export async function resume(told) {
  const now = await get("signin").catch(() => null);
  await (now ? take(now, told) : follow(told));
}
function follow(told) {
  clearTimeout(timer);
  timer = setTimeout(() => resume(told), 1500);
}
async function take(now, told) {
  if (!chosen.signing) return;
  const mine = now.id === chosen.signing;
  // Another number: somebody began a sign-in elsewhere, which ended this one. No longer in setup: somebody has finished.
  if (mine && (now.state === "verifying" || (now.state === "waiting" && app.state.status === "setup"))) {
    signing = now;
    redraw();
    return follow(told);
  }
  if (mine) post("signin/cancel").catch(() => {});
  signing = null;
  const saved = mine && now.state === "done";
  choose({ signing: "", saved });
  await told(saved ? null : { code: mine && now.state === "failed" ? now.error : "signin_link_invalid" });
}

/* ---- Drawing ---- */

function ways() {
  const [key] = found.keys;
  const here = local();
  const all = [
    ["openrouter", t("setup.openrouter"), t("setup.openrouter_about")],
    ["key", t("settings.key"), key ? t("setup.found", { what: key.variable }) : t("setup.key_about")],
    ["local", t("setup.local"), here ? t("setup.found", { what: `${here.model} (${here.server.name})` }) : t("setup.local_about")],
  ];
  return h("div.options", { role: "radiogroup", "aria-label": t("setup.model_title"), onkeydown: roam("button", true) },
    all.map(([id, name, about]) =>
      h("button", { key: id, type: "button", role: "radio", "aria-checked": id === way(), tabindex: id === way() ? "0" : "-1", onclick: () => choose({ way: id }) }, h("span", name), h("small", about))));
}

const modelField = (id) =>
  field({ id: "model.model", label: t("settings.model"), value: modelOf(id), error: wrong["model.model"], note: modelOf(id) === FREE && t("setup.free"),
    oninput: (event) => choose({ models: { ...chosen.models, [id]: event.target.value } }, "model.model") });
const addressField = (id) =>
  field({ id: "model.baseUrl", label: t("settings.address"), value: addressOf(id), placeholder: "https://", error: wrong["model.baseUrl"],
    oninput: (event) => choose({ addresses: { ...chosen.addresses, [id]: event.target.value } }, "model.baseUrl") });
const options = (...inside) => fold("setup-more", t("common.more_options"), inside);

function keyField(id) {
  const type = (text) => {
    held.keys[id] = text;
    choose({}, "model.key");
  };
  const { keyUrl } = service(id);
  const from = variable(id) && t("setup.key_from", { variable: variable(id) });
  if (from && !(id in held.keys))
    return line(t("settings.key"), h("div.beside", h("span.value", from), button(t("common.replace"), { id: "model.key", onclick: () => { type(""); setTimeout(() => show("model.key")); } })),
      wrong["model.key"] && h("p.wrong", { role: "alert" }, wrong["model.key"]));
  const { visible } = held;
  return field({
    id: "model.key", label: t("settings.key"), type: visible ? "text" : "password", value: held.keys[id] || "", placeholder: from, error: wrong["model.key"], oninput: (event) => type(event.target.value),
    beside: [
      button(t(visible ? "signin.hide" : "signin.show"), { "aria-pressed": visible, onclick: () => { held.visible = !visible; redraw(); } }),
      keyUrl && link(t("settings.get_key"), keyUrl)],
  });
}

const forms = {
  openrouter: () => [h("p.dim", t("setup.openrouter_key")), options(modelField("openrouter"))],
  key: () => {
    const id = provider();
    const { note } = service(id);
    return [
      select({ id: "model.provider", label: t("settings.service"), value: id, options: services().map((one) => [one.id, pick(one.name)]), note: id !== "openrouter" && pick(note),
        onpick: (picked) => choose({ provider: picked }, "model.key") }),
      id === "other" && addressField(id),
      keyField(id),
      modelField(id),
      id !== "other" && options(addressField(id)),
    ];
  },
  local: () => (local()
    ? select({ id: "model.model", label: t("settings.model"), value: local().id, options: locals().map((one) => [one.id, `${one.model} (${one.server.name})`]),
      error: wrong["model.model"], onpick: (id) => choose({ local: id }, "model.model") })
    : [
      h("p.dim", t("setup.none"), " ", button(t("setup.search_again"), { id: "search-again", run: look })),
      options(modelField("ollama"), addressField("ollama")),
    ]),
};

export const signingStep = () =>
  h("div.form",
    h("p.dim", t(signing.byCode ? "settings.signin_by_code" : "settings.signin_waiting")),
    signing.url && link(t("settings.signin_open"), signing.url, { class: "under" }),
    signing.byCode && field({ id: "signin-code", label: t("settings.signin_code"), value: held.code, error: wrong["signin-code"], oninput: (event) => { held.code = event.target.value; choose({}, "signin-code"); } }));
export const modelStep = () => [ways(), h("div.form", { key: way() }, forms[way()]())];

const fields = () => ({ local: ["model.model", !local() && "model.baseUrl"], openrouter: ["model.model"], key: ["model.key", "model.model", "model.baseUrl"] })[way()];
// Without a network every address looks wrong: that is said beside the button, not under the address.
const NO_FIELD = ["model_unreachable", "model_no_network"];
// Where a refusal is said: the field on the page, or "" for beside the button.
export const fieldOf = (error) => (fields().includes(error.field) && !NO_FIELD.includes(error.code) ? error.field : "");
export const wordsOf = (error) => why(error, provider());
