// Chat apps: the connected ones, six for the language of the page, then all. One app is a form, a connection on its way
// or a page of its own.
import { loadApprovals } from "../approvals.js";
import { button, finder, row, search } from "../controls.js";
import { h } from "../dom.js";
import { language, t } from "../i18n.js";
import { mark } from "../marks.js";
import { address, entrySeen } from "../router.js";
import { show } from "../settings.js";
import { app, catalogApp, redraw } from "../store.js";
import { loadOwn, ownConnected, ownView } from "./apps-astrbot.js";
import { forgetForm, formBody, loadForm } from "./apps-form.js";
import { connected, oneBody, oneItems, oneLine, standing } from "./apps-one.js";
import { stageBody } from "./apps-stage.js";
import { appName } from "./shared.js";

const FIRST = {
  zh: ["qq_official", "weixin_oc", "lark", "dingtalk", "wecom_ai_bot", "kook"],
  "zh-TW": ["telegram", "discord", "slack", "matrix", "weixin_oc", "qq_official"],
  ja: ["discord", "slack", "telegram", "misskey", "matrix", "twitch"],
  ru: ["telegram", "vk", "discord", "matrix", "twitch", "slack"],
  other: ["telegram", "discord", "slack", "matrix", "mattermost", "twitch", "zulip", "irc"],
};
// The page of an AstrBot of one's own, beside those of the catalogue.
const OWN = "astrbot";
let shown = "";
let editing = false;
let everything = false;
let sought = "";

const kinds = (advanced) => app.catalog.platforms.filter((one) => (one.group === "advanced") === advanced).map((one) => one.id);
const free = () => [...new Set([...(FIRST[language()] || []), ...FIRST.other, ...kinds(false)])].filter((id) => !connected(id));
const coming = () => app.state.job.state === "working" && app.state.job.action !== "disconnect" && app.state.job.platform;
const nameOf = (id) => (id === OWN ? t("apps.own") : appName(id));

/* ---- The list ---- */

function entry(id) {
  const one = connected(id);
  return row({
    key: id, href: address("apps", id), icon: mark(id, id === OWN ? "AstrBot" : nameOf(id)), name: nameOf(id), current: id === shown,
    line: (coming() === id ? t("apps.status_connecting") : one && standing(one)) || undefined, tone: one?.status === "failed" && coming() !== id ? "bad" : "",
  });
}
const heading = (key, words) => h("h2", { key }, words);
function found() {
  const matches = finder(sought);
  const those = [...kinds(false), ...kinds(true), OWN].filter((id) => matches(...(id === OWN ? ["AstrBot", nameOf(OWN)] : [id, nameOf(id), ...catalogApp(id).name])));
  return those.length ? those.map(entry) : h("p.hint.dim", t("common.nothing_found"));
}
function list() {
  const ours = [...app.state.apps.map((one) => one.id), ownConnected() && OWN].filter(Boolean);
  const others = free();
  const advanced = [...kinds(true), OWN].filter((id) => !ours.includes(id));
  // The open one and one on its way are there in any case.
  const six = [...new Set([...others.slice(0, 6), shown, coming()])].filter((id) => id && !ours.includes(id));
  return [
    search({ id: "search", label: t("apps.search"), value: sought, onfind: (text) => { sought = text; } }),
    sought.trim() ? found() : [
      ours.length > 0 && [heading("ours", t("apps.connected")), ours.map(entry)],
      heading("others", t(ours.length ? "apps.add" : "apps.first")),
      (everything ? others : six).map(entry),
      everything && [heading("advanced", t("apps.advanced")), advanced.map(entry)],
      !everything && button(t("apps.all"), { key: "all", class: "hint", onclick: () => { everything = true; redraw(); } }),
    ],
  ];
}

/* ---- The view ---- */

const load = (anew) => Promise.all([loadOwn(anew), connected(shown) && loadApprovals(), editing && loadForm(catalogApp(shown))]);

export const apps = {
  id: "apps",
  enter([id, part]) {
    shown = id === OWN || catalogApp(id) ? id : app.state.apps[0]?.id || free()[0];
    editing = part === "edit" && id === shown && Boolean(connected(id)) && catalogApp(id).fields.length > 0;
    load(true).catch(() => {});
  },
  leave() {
    everything = false;
    sought = "";
  },
  // What is decided elsewhere, and what did not answer the first time.
  poll: load,
  pace: () => 5000,
  // The form shows a refusal itself.
  tells(job) {
    if (job.platform !== shown) return false;
    if (job.state === "error") {
      const here = entrySeen() && job.action !== "disconnect" && (editing || !connected(shown));
      if (here && document.activeElement === document.body) setTimeout(() => show(job.field ? `app-${job.field}` : "connect-app"));
      return here;
    }
    forgetForm(shown);
    if (editing) location.replace(address("apps", shown));
    return false;
  },
  draw() {
    const page = { title: nameOf(shown), list: list(), side: [] };
    if (shown === OWN) return { ...page, key: OWN, ...ownView() };
    const spec = catalogApp(shown);
    const one = connected(shown);
    if (coming() === shown) return { ...page, key: `${shown} on its way`, body: stageBody(spec), mood: "look" };
    if (!one || editing) return { ...page, key: `${shown} form`, body: formBody(spec, Boolean(one)) };
    return { ...page, key: shown, line: oneLine(one), items: oneItems(one), body: oneBody(one), mood: one.hello && !app.chats?.chats.some((chat) => chat.app === shown) ? "wave" : "" };
  },
};
