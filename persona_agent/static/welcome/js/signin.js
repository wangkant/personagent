// The sign-in of another device. The server gives this page instead of the other until the password was right.
import { $, draw, h } from "./dom.js";
import { language, LANGUAGES, t, useLanguage, wantedLanguage } from "./i18n.js";
import { remembered } from "./store.js";

let password = "";
let visible = false;
let working = false;
// A key and its fields, so that the sentence follows a change of the language.
let wrong = null;
// The page was open here before, and the session ran out.
const ended = sessionStorage.getItem("personagent-signin-ended");
sessionStorage.removeItem("personagent-signin-ended");

const COMMAND = "personagent page password";

const refusals = {
  signin_wrong: ({ left }) => [left === 1 ? "signin.wrong_last" : "signin.wrong", { left }],
  signin_locked: ({ seconds = 60 }) => ["signin.locked", { n: Math.max(1, Math.ceil(seconds / 60)) }],
  signin_busy: () => ["signin.busy"],
  signin_origin: () => ["signin.origin"],
};

async function submit(event) {
  event.preventDefault();
  if (working) return;
  if (!password) return refuse(["signin.empty"]);
  working = true;
  wrong = null;
  show();
  const response = await fetch("/auth/signin", {
    method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password }),
  }).catch(() => null);
  if (response?.ok) return location.reload();
  const answer = await response?.json().catch(() => ({}));
  working = false;
  refuse(refusals[answer?.error]?.(answer) || ["signin.failed"]);
}
function refuse(why) {
  wrong = why;
  show();
  $("#password").select();
}
async function pickLanguage(code) {
  remembered.set("page-language", code);
  await useLanguage(code);
  show();
}

function show() {
  const [before, after] = t("signin.forgot").split(COMMAND);
  draw($("#signin"),
    h("img", { src: "/assets/mark.svg", width: 40, height: 40, alt: "" }),
    h("h1", t("signin.title")),
    ended && h("p", { key: "ended" }, t("signin.ended")),
    h("form", { onsubmit: submit },
      h("input", { type: "text", name: "username", value: "personagent", autocomplete: "username", hidden: true, readonly: true }),
      h("div.password",
        h("label", t("signin.password"), h("input.field", {
          id: "password", type: visible ? "text" : "password", value: password, autocomplete: "current-password", autocapitalize: "off", spellcheck: "false",
          "aria-describedby": wrong ? "wrong" : undefined, "aria-invalid": wrong ? "true" : undefined, ref: (node) => requestAnimationFrame(() => node.focus()),
          oninput: (event) => { password = event.target.value; },
        })),
        h("button.b-text", { type: "button", "aria-pressed": visible, onclick: () => { visible = !visible; show(); $("#password").focus(); } }, t(visible ? "signin.hide" : "signin.show"))),
      wrong && h("p.wrong", { id: "wrong", role: "alert" }, t(...wrong)),
      h("button.b-main", { type: "submit", "aria-busy": working ? "true" : undefined }, t("signin.submit")),
      h("p", { key: "forgot" }, before, h("code", COMMAND), after),
      location.protocol === "http:" && h("p", { key: "http" }, t("signin.http"))),
    h("select.field.language", { "aria-label": t("settings.language"), value: language(), onchange: (event) => pickLanguage(event.target.value) },
      Object.entries(LANGUAGES).map(([code, name]) => h("option", { key: code, value: code }, name))));
}

await useLanguage(wantedLanguage());
show();
