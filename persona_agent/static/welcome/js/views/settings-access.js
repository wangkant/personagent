// Access: who may chat with the character on each app, and this page on other devices.
import { approvals, approvedRow, declinedRow, loadApprovals, policy } from "../approvals.js";
import { button, few, finder, fold, isUnfolded, line, link, search, thing } from "../controls.js";
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { address } from "../router.js";
import { change, place, refused, setting } from "../settings.js";
import { app } from "../store.js";
import { reach } from "./apps-one.js";
import { devices, loadDevices } from "./settings-devices.js";
import { pickOne } from "./settings-pick.js";
import { appName, appOf, idOf, nameOf } from "./shared.js";

place("#/settings/access", "access.groups", "access.people");

/* ---- New chats, per app ---- */

function policies() {
  // On Twitch the channels are chosen when connecting: nothing is left to approve.
  const apps = app.state.apps.filter((one) => one.approval !== null);
  if (!apps.length) return h("p", { key: "none" }, t("settings.no_apps"), " ", link(t("apps.title"), address("apps")));
  return [
    approvals.policyLocked && h("p.note", { key: "locked" }, t("error.approvals_env_locked")),
    apps.map((one) => policy(one, appName(one.id), !one.approval && reach(one, true))),
  ];
}

/* ---- Lists of chats ---- */

let sought = "";
function decided(name, entries, draw) {
  if (!entries.length) return null;
  const matches = finder(isUnfolded(name) ? sought : "");
  const found = entries.filter((one) => matches(nameOf(one), appName(one.platform)));
  return line(t(`settings.${name}`),
    isUnfolded(name) && search({ id: "search-chats", label: t("chats.search"), value: sought, among: entries.length, onfind: (text) => { sought = text; } }),
    found.length ? few(name, found.map(draw), { list: "ul.things" }) : h("p.value", t("common.nothing_found")));
}

// An id stands for a chat that is known here, or for an account that never wrote.
const known = (kind) => (app.chats?.chats || []).filter((one) => one.kind === kind && one.id !== "page")
  .map((one) => ({ id: kind === "dm" ? one.person : one.id, name: nameOf(one), note: appName(one.app) }));
function listed(id, kind) {
  const asked = approvals.approved.find((one) => one.id === id);
  return known(kind).find((one) => one.id === id) || { name: asked ? nameOf(asked) : idOf(id), note: appName(appOf(id)) };
}
const ID = /^(\d+|[a-z][\w.-]*:[^\s,，#'"]+)$/i;
function allowed({ name, kind, label, title }) {
  const now = setting(name);
  const add = async () => {
    const own = { label: t("settings.id"), note: t("settings.id_note"), fits: (id) => ID.test(id), wrong: t("settings.id_wrong") };
    const id = await pickOne({ title, items: known(kind).filter((one) => !now.includes(one.id)), own });
    if (id && !now.includes(id)) change(name, [...now, id]);
  };
  const one = (id) => {
    const { name: who, note } = listed(id, kind);
    return thing({ key: id, name: who, about: note, remove: t("common.remove"), onclick: () => change(name, now.filter((other) => other !== id)) });
  };
  return line(label,
    now.length > 0 && h("ul.things", now.map(one)),
    button(t("common.add"), { id: name, class: "under", "aria-label": title, onclick: add }),
    refused(name) && h("p.wrong", { role: "alert" }, t("settings.id_wrong")));
}

export const access = {
  load: () => Promise.all([loadApprovals(), app.state.remoteAccess && !app.state.remote && loadDevices()]),
  poll: loadApprovals,
  draw: () => approvals && [
    h("h2", { key: "new" }, t("apps.approval")),
    policies(),
    h("h2", { key: "who" }, t("settings.who")),
    decided("approved", approvals.approved.filter((one) => !one.admin), approvedRow),
    decided("declined", approvals.declined, declinedRow),
    fold("allow-list", t("settings.allow_list"),
      allowed({ name: "access.groups", kind: "group", label: t("settings.allow_groups"), title: t("settings.add_group") }),
      allowed({ name: "access.people", kind: "dm", label: t("settings.allow_people"), title: t("settings.add_account") }),
      h("p.note", t("settings.allow_note"))),
    devices(),
  ],
};
