// Data: how long chats are kept, backups made and restored, and the ways to begin again.
import { get, post } from "../api.js";
import { loadApprovals, proved } from "../approvals.js";
import { ask, button, few, field, fold, line, panel, redrawDialog, run, select, tell, toggle } from "../controls.js";
import { h } from "../dom.js";
import { comma, has, language, moment, t } from "../i18n.js";
import { bindChoice, change, discard, edited, place, setting } from "../settings.js";
import { app, redraw, remembered } from "../store.js";

place("#/settings/data", "memory.days", "memory.learn", "memory.learnOnlyMe", "memory.shareRooms");

// GET /api/desk: the places for a backup and the backups found there; null until it was read.
let desk = null;
async function loadDesk() {
  desk = await get("desk");
  redraw();
}

/* ---- What is kept ---- */

const DAYS = [0, 7, 30, 90, 365, 3650];
const length = (n) => t(has(`settings.days_${n}`) ? `settings.days_${n}` : "settings.days", { n });
function days() {
  const now = setting("memory.days");
  const shorter = edited("memory.days") && now < app.chats?.days;
  return select({
    ...bindChoice("memory.days"), label: t("settings.keep"), options: [...new Set([...DAYS, now])].sort((a, b) => a - b).map((n) => [n, length(n)]),
    onpick: (value) => change("memory.days", Number(value)), note: shorter && t(now ? "settings.keep_less" : "settings.keep_none"),
  });
}
const LEARN = { all: [true, false], me: [true, true], off: [false, false] };
function memoryOptions() {
  const who = !setting("memory.learn") ? "off" : setting("memory.learnOnlyMe") ? "me" : "all";
  return fold("memory-more", t("settings.memory_options"),
    select({ id: "memory.learn", label: t("settings.learn"), value: who, options: Object.keys(LEARN).map((key) => [key, t(`settings.learn_${key}`)]),
      note: who === "me" && !setting("you.ids").length && !proved().length && t("settings.learn_nobody"),
      onpick: (key) => ["memory.learn", "memory.learnOnlyMe"].forEach((name, i) => change(name, LEARN[key][i])) }),
    toggle({ id: "memory.shareRooms", label: t("settings.share"), on: setting("memory.shareRooms"), note: t("settings.share_note"), onpick: (on) => change("memory.shareRooms", on) }));
}

/* ---- Backups ---- */

const target = () => (desk.targets.find(({ id }) => id === remembered.get("backup-target")) || desk.targets[0]).id;
const backUp = async () => {
  const { path, backups } = await post("desk/backup", { to: target() });
  desk = { ...desk, backups };
  tell(t("common.saved_to", { path }));
};
const weight = (bytes) =>
  new Intl.NumberFormat(language(), bytes < 1e6 ? { style: "unit", unit: "kilobyte", maximumFractionDigits: 0 } : { style: "unit", unit: "megabyte", minimumFractionDigits: 1, maximumFractionDigits: 1 })
    .format(bytes / (bytes < 1e6 ? 1e3 : 1e6));

// Everything on the page belongs to what was there before: it is loaded anew once this was read.
async function anew(title, { safety }) {
  discard();
  await panel((close) => [
    h("h2", title),
    h("p", t("settings.safety")), h("pre.command", h("code", safety)),
    h("div.actions", button(t("common.continue"), { kind: "main", onclick: () => close() })),
  ]);
  location.reload();
}
async function restore(one) {
  if (!(await ask({ title: t("settings.restore_ask"), text: t("settings.restore_text", { when: moment(one.when, true) }), yes: t("common.restore") }))) return;
  const done = await run(`restore-${one.name}`, () => post("desk/restore", { place: one.place, name: one.name }));
  if (done) await anew(t("settings.restored"), done);
}
const found = (one) => h("li", { key: `${one.place} ${one.name}` },
  h("span", moment(one.when), h("small", comma(weight(one.size), t(`common.place_${one.place}`)))),
  button(t("common.restore"), { id: `restore-${one.name}`, "aria-label": `${t("common.restore")}: ${moment(one.when)}`, onclick: () => restore(one) }));
const backups = () => [
  line(t("settings.backup"),
    h("div.beside",
      h("select.field", { id: "backup-target", "aria-label": t("common.save_to"), value: target(), onchange: (event) => { remembered.set("backup-target", event.target.value); redraw(); } },
        desk.targets.map(({ id }) => h("option", { key: id, value: id }, t(`common.place_${id}`)))),
      button(t("settings.back_up"), { id: "back-up", run: backUp })),
    h("p.note", t("settings.backup_note"))),
  line(t("settings.restore"),
    desk.backups.length ? few("backups", desk.backups.map(found), { list: "ul.things" }) : h("p.value", t("settings.restore_none"))),
  fold("move", t("settings.move"), h("ol.numbered", ["save", "copy", "open"].map((step) => h("li", { key: step }, t(`settings.move_${step}`))))),
];

/* ---- Beginning again ---- */

async function forget() {
  if (!(await ask({ title: t("settings.forget_ask"), text: t("settings.forget_text"), yes: t("settings.forget_yes") }))) return;
  const done = await run("forget", () => post("desk/forget"));
  if (done) await anew(t("settings.forgotten"), done);
}
// It takes everything: one word is typed, so that no slip of the hand does it.
function askReset() {
  const word = t("settings.reset_word");
  let typed = "";
  let wrong = false;
  return panel((close) => [
    h("h2", t("settings.reset_ask")),
    h("p", t("settings.reset_text")),
    h("form", { onsubmit: (event) => {
      event.preventDefault();
      if (typed.trim().toLocaleLowerCase() === word.toLocaleLowerCase()) return close(true);
      wrong = true;
      redrawDialog();
    } },
      field({ id: "reset-word", label: t("settings.reset_type", { word }), value: typed, error: wrong && t("settings.reset_wrong", { word }), oninput: (event) => { typed = event.target.value; } }),
      h("div.actions",
        button(t("common.cancel"), { onclick: () => close(false) }),
        button(t("settings.reset"), { kind: "main", class: "danger", type: "submit" }))),
  ]);
}
async function reset() {
  if (!(await askReset())) return;
  const done = await run("reset", () => post("desk/reset"));
  if (done) await anew(t("settings.was_reset"), done);
}

export const data = {
  load: () => Promise.all([loadDesk(), loadApprovals()]),
  draw: () => [
    days(),
    memoryOptions(),
    desk && backups(),
    line(t("settings.memory"), h("div.deeds", button(t("settings.forget"), { id: "forget", class: "danger", onclick: forget })), h("p.note", t("settings.forget_note"))),
    line(t("settings.over"), h("div.deeds", button(t("settings.reset"), { id: "reset", class: "danger", onclick: reset })), h("p.note", t("settings.reset_note"))),
  ],
};
