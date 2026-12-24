// General: this page and this copy of personagent, its version, how it is, its logs and folder.
import { get, post } from "../api.js";
import { ask, button, busy, copy, line, link, run, select, tell, toggle } from "../controls.js";
import { h } from "../dom.js";
import { language, LANGUAGES, moment, t, useLanguage, why } from "../i18n.js";
import { loadSettings, setting } from "../settings.js";
import { app, redraw, remembered } from "../store.js";
import { home, loadHome, loadLog, logs, openFolder, problems, services, showLog } from "./settings-status.js";
import { deeds, health, loadHealth, loadRuntime, runtime, setRuntime, watchHealth } from "./settings-state.js";

const REPOSITORY = "https://github.com/wangkant/personagent";

const pickLanguage = (code) => run("page-language", async () => {
  await useLanguage(code);
  remembered.set("page-language", code);
});

/* ---- This computer ---- */

// The window belongs to this computer, whoever looks at the page.
const hides = () => runtime?.canHide && !app.state.remote;

// GET /api/desk/shortcuts; null on another device and until it was read.
let shortcuts = null;
async function loadShortcuts() {
  shortcuts = await get("desk/shortcuts");
  redraw();
}
const shortcut = (which, label, note) =>
  toggle({ id: which, label, on: (shortcuts[which] === "on") !== busy(which), note: shortcuts[which] === "other" ? t("settings.shortcut_other") : note,
    onpick: (on) => run(which, async () => { shortcuts = await post("desk/shortcut", { which, on }); }) });
function computer() {
  // Without a window it is started by whoever runs the service.
  if (!shortcuts || app.state.headless) return null;
  if (!shortcuts.supported) return line(t("settings.autostart"), h("p.value", t("settings.autostart_service")));
  if (shortcuts.uvx) return line(t("settings.autostart"), h("p.value", t("error.desk_uvx")));
  return [shortcut("login", t("settings.autostart")), shortcut("icon", t("settings.icon"), t("settings.icon_note"))];
}

/* ---- Version ---- */

async function update() {
  const { version } = runtime.update;
  if (!(await ask({ title: t("state.update_to", { version }), text: t("settings.update_text"), yes: t("settings.update"), danger: false }))) return;
  await run("update", async () => {
    try {
      await post("runtime/update");
      tell(t("settings.update_started"));
    } catch (error) {
      // Where only the way by hand is left, the page then says why.
      await loadRuntime();
      if (!runtime.updateBlocked) throw error;
    }
  });
}
// How to get the new version where personagent cannot take it by itself.
function byHand() {
  const { update: { command }, updateBlocked, updateKind } = runtime;
  const how = { container: "state.update_container", uvx: "state.update_opens" }[updateKind] || "state.update_download";
  return [h("p.note", updateBlocked === "update_by_hand" ? t(how) : why(updateBlocked)), command && h("pre.command", h("code", command)), command && button(t("common.copy"), { class: "under", onclick: () => copy(command) })];
}
function version() {
  const { update: next, updateBlocked, checked, checkFailed, version: now } = runtime;
  const known = next ? "there" : checkFailed ? "unknown" : checked ? "none" : "never";
  return line(t("settings.version"),
    deeds(known === "never" ? now : t(`settings.update_${known}`, { version: now, next: next?.version }),
      next && !updateBlocked && button(t("settings.update"), { id: "update", onclick: update }),
      next && link(t("state.update_notes"), next.url),
      !next && button(t("settings.check_now"), { id: "check-updates", run: () => setRuntime("runtime/check") })),
    next && updateBlocked && byHand(),
    !next && checked && h("p.note", t("settings.checked_at", { when: moment(checked, true) })));
}
const daily = () => toggle({ id: "updates", label: t("settings.updates"), on: setting("app.updates") !== busy("updates"),
  onpick: (on) => run("updates", async () => {
    await post("settings", { app: { updates: on } });
    await loadSettings();
  }) });
function lastUpdate() {
  const { lastUpdate: last, version: now } = runtime;
  if (!last) return null;
  return line(t("settings.last_update"),
    deeds(last.ok ? t("settings.updated", { from: last.from, version: now }) : { text: t("settings.update_failed"), bad: true },
      !last.ok && button(t("settings.show_log"), { onclick: () => showLog("update") }),
      button(t("settings.dismiss"), { id: "seen", run: async () => { await post("runtime/update/seen"); await loadRuntime(); } })));
}

/* ---- The section ---- */

const guide = () => `${REPOSITORY}/blob/main/docs/guide${language() === "en" ? "" : `.${document.documentElement.lang}`}.md`;
async function load() {
  await Promise.all([loadHealth(), loadRuntime(), loadHome(), !app.state.remote && loadShortcuts()]);
  await loadLog();
}

export const general = {
  load,
  poll: watchHealth,
  items: () => [hides() && { text: t("settings.hide_now"), run: () => run("hide", () => post("runtime/hide")) }],
  draw: () => [
    health && problems(),
    runtime && lastUpdate(),
    select({ id: "page-language", label: t("settings.language"), value: language(), options: Object.entries(LANGUAGES), onpick: pickLanguage }),
    hides() && toggle({ id: "background", label: t("settings.background"), on: runtime.background !== busy("background"), note: t("settings.background_note"),
      onpick: (on) => run("background", () => setRuntime("runtime/background", { on })) }),
    computer(),
    runtime && version(),
    daily(),
    health && services(),
    home && !app.state.remote && line(t("settings.folder"), deeds(home, openFolder(t("settings.open"), "open-home", "home"))),
    line(t("settings.help"), h("div.deeds", link(t("settings.guide"), guide()), link(t("settings.report"), `${REPOSITORY}/issues/new/choose`), link(t("settings.discussions"), `${REPOSITORY}/discussions`))),
    health?.logs.length > 0 && logs(),
  ],
};
