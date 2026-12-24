// What Model and General both show: how the services are, and this copy of personagent with its use of the model.
import { get, post } from "../api.js";
import { run } from "../controls.js";
import { h } from "../dom.js";
import { has, names, t } from "../i18n.js";
import { app, redraw } from "../store.js";

// GET /api/health/state and GET /api/runtime; null until they were read.
export let health = null;
export let runtime = null;

let readFor = "";
export async function loadHealth() {
  readFor = app.state.status;
  health = await get("health/state");
  redraw();
}
// Again when the character started or stopped, and while a check runs that another page began.
export const watchHealth = async () => (health.checking || readFor !== app.state.status) && loadHealth();
export async function loadRuntime() {
  runtime = await get("runtime");
  redraw();
}
export async function setRuntime(path, payload) {
  runtime = await post(path, payload);
  redraw();
}

// One within the last minute is taken again, unless something had failed.
export const check = () => run("check", async () => {
  await post("health/check", { fresh: health?.last?.ok === false });
  await loadHealth();
});

export const serviceName = ({ id, name }) => (has(`settings.probe_${id}`) ? t(`settings.probe_${id}`) : name);

// What a check found, the worst first. `model`: the model service is the cause.
export function verdict({ services }) {
  const told = (key, model, fields) => ({ text: t(`settings.verdict_${key}`, fields), bad: key !== "ok", model });
  const chat = services.filter(({ id }) => id === "dm" || id === "chat");
  if (chat.length && chat.every((one) => one.ok === null)) return told("nokey", true);
  const silent = chat.find((one) => one.ok === false);
  if (silent) return told(silent.reason || "other", true);
  const needed = services.find((one) => one.critical && one.ok !== true);
  if (needed) return needed.id === "onebot" ? told("bridge") : told("other", true);
  const failed = services.filter((one) => one.ok === false);
  return failed.length ? told("partly", false, { names: names(failed.map(serviceName)) }) : told("ok", false);
}

// A sentence, or {text, bad}, with the buttons that belong to it.
export const deeds = (words, ...buttons) =>
  h("div.deeds", h("span.value", { role: "status", class: words?.bad && "bad" }, words?.text ?? words), h("div", buttons));
