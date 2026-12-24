// A request to chat with the character, and its decision.
import { decide, takeBack } from "../approvals.js";
import { ask, button, field, panel, run, tell } from "../controls.js";
import { $, h } from "../dom.js";
import { comma, moment, t, why } from "../i18n.js";
import { loadChats } from "../live.js";
import { at, go } from "../router.js";
import { app, redraw } from "../store.js";
import { appName, idOf, nameOf } from "./shared.js";

export const requestOf = (id) => app.chats?.requests.find((one) => one.id === id);

async function answer(request, action, read, code) {
  try {
    await decide("decide", { id: request.id, action, code });
  } catch (error) {
    if (error.code === "approvals_gone") await loadChats();
    throw error;
  }
  if (action !== "decline") read();
  else if (at.rest[0] === request.id) go("chats");
  const text = { approve: "chats.approved", decline: "chats.declined", admin: "chats.mine_done" }[action];
  tell(t(text, { who: nameOf(request), app: appName(request.app) }), { undo: () => run("undo", () => takeBack(request.id)) });
}
async function approve(request, read) {
  if (request.unverified && !(await ask({ title: t("chats.unverified_ask", { who: nameOf(request) }), text: t("chats.unverified_text"), yes: t("chats.approve"), danger: false }))) return;
  await answer(request, "approve", read);
}

/* ---- "This is my account", proved by the code the character sent there ---- */

let code = "";
let refused = "";
function link(request, read) {
  code = refused = "";
  const send = (close) => run("link", async () => {
    try {
      await answer(request, "admin", read, code.trim());
      close();
      // The button that opened the dialog is gone.
      $("#body").focus({ preventScroll: true });
    } catch (error) {
      // The note lies under the dialog, unless that was closed meanwhile.
      const typed = $("#code");
      if (!typed) throw error;
      refused = why(error);
      typed.focus();
      typed.select();
    }
  });
  return panel((close) => h("form", { onsubmit: (event) => { event.preventDefault(); send(close); } },
    h("h2", t("chats.mine")),
    h("p", t("chats.mine_text", { app: appName(request.app) })),
    field({ id: "code", label: t("chats.code"), value: code, error: refused, maxlength: 12, oninput: (event) => { code = event.target.value; refused = ""; redraw(); } }),
    h("div.actions", button(t("common.cancel"), { onclick: () => close() }), button(t("chats.link"), { kind: "main", type: "submit", id: "link" }))));
}
const mayLink = (request) => request.kind === "dm" && !request.unverified;

/* ---- Drawing ---- */

// `read` opens the chat once it is let in.
export const requestView = (request, read) => ({
  key: request.id, title: nameOf(request), side: [],
  line: t(request.kind === "group" ? "chats.request_group" : "chats.request_line", { app: appName(request.app) }),
  // The sender of a first message is seldom you, once an account of yours is known there.
  items: [mayLink(request) && request.hasAdmin && { text: t("chats.mine"), run: () => link(request, read) }],
  actions: h("div.decide", { key: "decide" },
    button(t("chats.decline"), { id: "decline", run: () => answer(request, "decline") }),
    button(t("chats.approve"), { kind: "main", id: "approve", run: () => approve(request, read) })),
  // Another key than that of the chat it becomes. A borrowed name must not pass for somebody known: the ID stands with it.
  body: h("div.thread", { key: `asks ${request.id}` },
    h("div.time", { key: "at" }, comma(request.kind === "dm" && `ID ${idOf(request.id)}`, moment(request.at, request.kind === "dm"))), h("div.turn.other", h("div.bubble", request.words))),
  foot: request.unverified ? h("div.instead", { key: "unverified" }, h("span", t("chats.unverified")))
    : mayLink(request) && !request.hasAdmin && h("div.instead", { key: "mine" }, h("span", t("chats.mine_ask")), button(t("chats.mine"), { id: "mine", onclick: () => link(request, read) })),
});
