// This page on other devices: whether it may be opened there, its password and address, and who is signed in. Shown on
// this computer, and only once the server says `remoteAccess`.
import { get, post } from "../api.js";
import { ask, button, busy, copy, field, line, panel, redrawDialog, run, tell, toggle } from "../controls.js";
import { h } from "../dom.js";
import { has, moment, t, why } from "../i18n.js";
import { redraw } from "../store.js";
import { deeds } from "./settings-state.js";

// GET /api/remote; null where it cannot be set.
let remote = null;

export async function loadDevices() {
  remote = await get("remote");
  redraw();
}
const save = async (path, payload) => {
  remote = await post(path, payload);
  redraw();
};

// Readable while it is typed, so that once is enough.
function askPassword(turnOn) {
  let password = "";
  let error = null;
  return panel((close) => {
    const send = async (event) => {
      event.preventDefault();
      await run("password", async () => {
        try {
          await save("remote", { ...(turnOn && { on: true }), password });
          close(true);
        } catch (refusal) {
          error = refusal;
          redrawDialog();
        }
      });
    };
    return [
      h("h2", t("settings.password_title")),
      h("form", { onsubmit: send },
        field({ id: "new-password", label: t("settings.password"), value: password, autocomplete: "new-password", note: t("settings.password_note"),
          error: error && (has(`settings.${error.code}`) ? t(`settings.${error.code}`) : why(error)),
          oninput: (event) => { password = event.target.value; error = null; redrawDialog(); } }),
        h("div.actions",
          button(t("common.cancel"), { onclick: () => close() }),
          button(t(turnOn ? "settings.turn_on" : "common.save"), { kind: "main", type: "submit", "aria-busy": busy("password") ? "true" : undefined }))),
    ];
  });
}
async function turn(on) {
  if (on && !remote.password) return askPassword(true);
  await run("remote", () => save("remote", { on }));
}
async function changePassword() {
  if (await askPassword(false)) tell(t("settings.password_changed"));
}
async function signOutAll() {
  if (await ask({ title: t("settings.sign_out_all_ask"), yes: t("settings.sign_out_all"), danger: false })) await run("sign-out-all", () => save("remote/signout", { id: "" }));
}

const device = (one) => h("li", { key: one.id }, h("span", one.name, h("small", t("settings.last_seen", { when: moment(one.last, true) }))),
  button(t("state.sign_out"), { id: `sign-out-${one.id}`, run: () => save("remote/signout", { id: one.id }) }));

export const devices = () => remote && [
  h("h2", { key: "devices" }, t("settings.devices")),
  toggle({ id: "remote", label: t("settings.remote"), on: remote.on !== busy("remote"), onpick: turn, note: remote.locked && t("settings.remote_locked") }),
  remote.on && line(t("settings.remote_address"),
    remote.addresses.map((url) => h("div.deeds", { key: url }, h("span.value", url), button(t("common.copy"), { onclick: () => copy(url) }))),
    h("p.note", t("settings.remote_note"))),
  remote.on && line(t("settings.password"), deeds(t("settings.password_set"), button(t("settings.password_change"), { onclick: changePassword }))),
  remote.on && line(t("settings.signed_in"),
    remote.devices.length ? h("ul.things", remote.devices.map(device)) : h("p.value", t("settings.signed_in_none")),
    remote.devices.length > 1 && button(t("settings.sign_out_all"), { class: "under", onclick: signOutAll })),
];
