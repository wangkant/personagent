// An AstrBot somebody runs already: the character answers there through its plugin.
import { get, post } from "../api.js";
import { ask, busy, button, field, line, run, tell, toggle } from "../controls.js";
import { h } from "../dom.js";
import { t, why } from "../i18n.js";
import { app, redraw } from "../store.js";

// GET /api/astrbot, and what is typed: {folder, url, elsewhere, groups, people}.
let its = null;
let typed = {};
let touched = false;
let refused = null;

const text = (ids) => ids.join(", ");
const take = (answer) => {
  its = answer;
  typed = { folder: its.folder, url: its.url, elsewhere: its.docker, groups: text(its.groups), people: text(its.dmUsers) };
  touched = false;
};
// `anew`: look again, but never over what is being typed.
export async function loadOwn(anew) {
  if (its && !anew) return;
  const answer = await get("astrbot");
  if (!touched) take(answer);
  redraw();
}
export const ownConnected = () => Boolean(its?.connected);

const FIELD = { astrbot_bad_url: "url", astrbot_bad_ids: "groups", astrbot_not_found: "folder", astrbot_managed: "folder", astrbot_write_failed: "folder" };
const send = (id, path, body, done) => run(id, async () => {
  refused = null;
  try {
    const answer = await post(`astrbot/${path}`, body);
    // An update of the plugin keeps what is typed in the lists.
    if (its.connected && path === "connect") its = answer;
    else take(answer);
    tell(t(done));
  } catch (error) {
    if (!FIELD[error.code]) throw error;
    refused = error;
  }
});
const install = (id) => send(id, "connect", { dataDir: typed.folder, url: typed.elsewhere ? typed.url : "" }, "apps.own_done");
const allow = () => send("own-allow", "allow", { dataDir: its.folder, groups: typed.groups, dmUsers: typed.people }, "apps.own_saved");
async function remove() {
  if (await ask({ title: t("apps.disconnect_ask", { app: "AstrBot" }), text: t("apps.own_disconnect_text"), yes: t("apps.disconnect") })) send("own-remove", "remove", { dataDir: its.folder }, "apps.own_removed");
}

const type = (name, value) => {
  typed[name] = value;
  touched = true;
  if (refused && FIELD[refused.code] === name) refused = null;
  redraw();
};
const bind = (name) => ({
  id: `own-${name}`, value: typed[name], error: refused && FIELD[refused.code] === name && why(refused),
  oninput: (event) => type(name, event.target.value),
});
const page = (submit, ...inside) => h("form.form.over", { key: its.connected ? "lists" : "folder", novalidate: true, onsubmit: (event) => { event.preventDefault(); submit(); } }, inside);

const lists = () => page(allow,
  line(t("apps.own_folder"), h("p.value", its.folder)),
  field({ ...bind("groups"), label: t("apps.own_groups") }),
  field({ ...bind("people"), label: t("apps.own_people"), note: t("apps.own_ids") }),
  h("div.do", button(t("common.save"), { kind: "main", id: "own-allow", type: "submit" })));
const folder = () => page(() => install("own-connect"),
  h("p", t("apps.own_about")),
  field({ ...bind("folder"), label: t("apps.own_folder"), note: t(its.folder && typed.folder === its.folder ? "apps.own_found" : "apps.own_none") }),
  toggle({ id: "own-elsewhere", label: t("apps.own_elsewhere"), on: typed.elsewhere, onpick: (on) => type("elsewhere", on) }),
  typed.elsewhere && field({ ...bind("url"), label: t("apps.own_url"), note: t("apps.own_url_note"), inputmode: "url" }),
  h("div.do", button(t("apps.connect"), { kind: "main", id: "own-connect", type: "submit" })));

export const ownView = () => ({
  line: busy("own-update") ? t("apps.status_connecting") : busy("own-remove") ? t("apps.disconnecting") : "",
  body: its && (its.connected ? lists() : app.state.remote ? h("div.form", { key: "elsewhere" }, h("p", t("apps.own_about")), h("p", t("error.local_only"))) : folder()),
  items: its?.connected && !app.state.remote ? [
    { text: t("apps.own_update"), run: () => install("own-update") },
    { text: t("apps.disconnect"), danger: true, run: remove },
  ] : [],
});
