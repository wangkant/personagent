// How personagent is: what needs somebody, the check of every service with a text to report, and the logs.
import { get, post } from "../api.js";
import { ask, button, busy, copy, fold, line, link, run, tell } from "../controls.js";
import { h } from "../dom.js";
import { has, moment, names, sentences, t, why } from "../i18n.js";
import { address } from "../router.js";
import { show } from "../settings.js";
import { app, redraw, setState } from "../store.js";
import { check, deeds, health, loadHealth, runtime, serviceName, verdict } from "./settings-state.js";

// The folder with everything personagent keeps.
export let home = "";
export async function loadHome() {
  ({ home } = await get("desk"));
  redraw();
}
export const openFolder = (text, id, folder) =>
  !app.state.remote && !app.state.container && button(text, { id, run: () => post("health/open", { folder }) });

/* ---- What needs somebody ---- */

async function rename(old) {
  if (!(await ask({ title: t("settings.rename_ask"), text: t("settings.rename_text", { names: names(old.map((one) => one.old)) }), yes: t("settings.rename"), danger: false }))) return;
  await run("rename", async () => {
    const { changes } = await post("health/fix");
    await loadHealth();
    tell(t("settings.renamed", { n: changes.length }));
  });
}
function failure() {
  const { service, said } = health.failure;
  const { status, job } = app.state;
  // These two say no more than that it stopped.
  const cause = job.state === "error" && !["agent_failed", "service_failed"].includes(job.error) && why(job.error);
  return line(t(`settings.log_${service}`),
    deeds({ text: sentences(t(`settings.stopped_${service}`), cause), bad: true },
      status !== "stopped" && button(t("settings.start_again"), { id: "start-again", run: async () => { setState(await post("start")); await loadHealth(); } }),
      button(t("settings.show_log"), { onclick: () => showLog(service) })),
    said && h("p.note", h("code", withoutHome(said))));
}
function retired() {
  const own = health.retired.filter((one) => one.where === ".env");
  const others = health.retired.filter((one) => one.where !== ".env");
  return line(t("settings.old_names"),
    own.length > 0 && deeds({ text: t("settings.old_names_text", { names: names(own.map((one) => one.old)) }), bad: true }, button(t("settings.rename"), { id: "rename", onclick: () => rename(own) })),
    others.map((one) => h("p.value", { key: one.old, class: "bad" }, t("settings.old_name_outside", one))));
}
export const problems = () => [
  health.failure && failure(),
  health.retired.length > 0 && retired(),
  health.findings.length > 0 && line(t("settings.to_review"), health.findings.map(({ key, kind, level }) =>
    h("p.value", { key: `${key} ${kind}`, class: level === "ERROR" && "bad" }, t(`settings.finding_${kind}`, { key })))),
];

/* ---- The check ---- */

// The home folder names the account of the reader: it does not belong into a text for others.
const HOMES = [
  [/[A-Za-z]:[\\/]{1,4}Users[\\/]{1,4}(?:[^\\/:*?"<>|\r\n]+(?=[\\/])|[^\\/:*?"<>|\s']+)/gi, "~"],
  [/(^|[^\w.-])(?:\/var|\/usr|\/mnt\/[a-z])?\/(?:Users|home)\/(?:[^\\/:*?"<>|\r\n]+(?=\/)|[^\\/:*?"<>|\s',;)]+)/g, "$1~"],
];
const ACCOUNT = /^.*?[\\/](?:Users|home)[\\/][^\\/]+/i;
// Written with any slashes, as in JSON or a log.
function anySlashes(folder) {
  const parts = folder.split(/[\\/]/).map((part) => part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp(`(^|[^\\w.-])${parts.join("[\\\\/]{1,4}")}(?![\\w-]|\\.\\w)`, "gi");
}
function withoutHome(text) {
  const own = app.state.container ? "" : home;
  const account = own.match(ACCOUNT)?.[0];
  if (account) text = text.replace(anySlashes(account), "$1~");
  for (const [pattern, short] of HOMES) text = text.replace(pattern, short);
  if (own.length > 3) for (const form of [own, own.replaceAll("\\", "\\\\"), own.replaceAll("\\", "/")]) text = text.replaceAll(form, "~");
  return text;
}
// "" where the page runs on another system than personagent: another device, a container, WSL.
function system() {
  const here = navigator.userAgentData?.platform || navigator.platform;
  if (app.state.remote || app.state.container || /^Win/i.test(here) !== /^(?:[A-Za-z]:|\\\\)/.test(home)) return "";
  return /^Win/i.test(here) ? "Windows" : /^mac/i.test(here) ? "macOS" : "Linux";
}

const stateOf = ({ ok }) => t(ok === null ? "settings.service_off" : ok ? "settings.service_ok" : "settings.service_bad");
// The words of the service itself are in English and may name a setting; these say the same in the words of the page.
function advice({ id, ok, detail }) {
  if (ok !== false) return "";
  if (id === "searchdecide") return detail.includes("did not call the search tool") && t("settings.advice_searchdecide", { field: t("settings.quick_model") });
  return has(`settings.advice_${id}`) && t(`settings.advice_${id}`);
}
// What works comes after what does not, what is not set up last.
const inOrder = (list) => [false, true, null].flatMap((ok) => list.filter((one) => one.ok === ok));
function report() {
  const { services: list, checkedAt } = health.last;
  return withoutHome([
    [`personagent ${app.state.version}`, system(), runtime?.updateKind].filter(Boolean).join(", "),
    t("settings.checked_at", { when: moment(checkedAt, true) }), verdict(health.last).text, "",
    ...inOrder(list).flatMap((one) => [`- ${serviceName(one)}: ${stateOf(one)}${one.ok === null ? "" : ` (${one.ms} ms)`}`, ...(one.detail ? one.detail.split("\n").map((row) => `  ${row}`) : [])]),
  ].join("\n"));
}
const service = (one) => h("li", { key: `${one.id} ${one.name}` },
  h("span", serviceName(one), advice(one) && h("small", advice(one)), one.ok === false && one.detail && h("small", h("code", withoutHome(one.detail)))),
  h("span", { class: one.ok === false ? "bad" : one.ok === null && "dim" }, stateOf(one)));

export function services() {
  const { last } = health;
  const found = last && verdict(last);
  const working = busy("check") || health.checking;
  return [
    line(t("settings.state"),
      deeds(working ? t("settings.checking") : found || t("settings.never_checked"),
        !working && found?.model && link(t("settings.open_model"), address("settings", "model")),
        button(t("settings.run_check"), { id: "check", onclick: check })),
      last && h("p.note", t("settings.checked_at", { when: moment(last.checkedAt, true) }))),
    last && fold("services", t("settings.services"), h("ul.things", inOrder(last.services).map(service)),
      h("div.deeds", button(t("settings.copy_report"), { onclick: () => copy(report()) }))),
  ];
}

/* ---- Logs ---- */

const STEP = 60;
const MOST = 200;
// Of what is open: {name, lines}. `count`: how many lines are asked for.
let log = null;
let count = 80;

export async function loadLog(name = log?.name || health.failure?.service || health.logs[0]?.name) {
  if (!name) return;
  log = await get("health/log", { name, lines: count });
  redraw();
}
const pickLog = (name) => run("log", () => {
  count = 80;
  return loadLog(name);
});
export async function showLog(name) {
  await pickLog(name);
  setTimeout(() => show("log"));
}
const lines = () => withoutHome(log.lines.join("\n"));
export function logs() {
  const again = () => loadLog(log.name);
  return fold("logs", t("settings.logs"),
    h("div.beside",
      h("select.field", { id: "log", "aria-label": t("settings.log"), value: log?.name, onchange: (event) => pickLog(event.target.value) },
        health.logs.map(({ name }) => h("option", { key: name, value: name }, t(`settings.log_${name}`)))),
      button(t("settings.reload"), { id: "reload-log", run: again }),
      log?.lines.length > 0 && button(t("common.copy"), { onclick: () => copy(lines()) })),
    log && h("div.log", { key: `${log.name} log`, tabindex: "0", role: "region", "aria-label": t(`settings.log_${log.name}`) }, h("pre", log.lines.length ? lines() : t("settings.log_empty"))),
    log?.lines.length > 0 && h("p.note", t("settings.log_note")),
    h("div.deeds",
      log?.lines.length >= count && count < MOST && button(t("settings.more_lines"), { id: "more-lines", run: () => { count = Math.min(MOST, count + STEP); return again(); } }),
      openFolder(t("settings.open_logs"), "open-logs", "logs")));
}
