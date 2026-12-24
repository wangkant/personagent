// An app while it is being connected: the first download, a code to scan, a link to confirm, the check.
import { post } from "../api.js";
import { button, field, link, run } from "../controls.js";
import { h } from "../dom.js";
import { pick, t, time, why } from "../i18n.js";
import { loadState } from "../live.js";
import { app, redraw, setState } from "../store.js";
import { confirming } from "./apps-form.js";
import { appName } from "./shared.js";

// From here on the app has accepted or refuses by itself.
const LATE = ["start", "check"];
// What is typed for one job, and why it was refused.
let digits = { job: 0, text: "", refused: "" };
// The job somebody cancelled: the server ends it after the step it is at.
let cancelled = 0;

const cancel = (job) => !LATE.includes(job.stage) && job.id !== cancelled && button(t("common.cancel"), {
  id: "cancel-connect",
  run: async () => {
    setState(await post("platforms/cancel"));
    cancelled = job.id;
  },
});
const wait = (title, note, job) => [
  h("p", { key: "title" }, h("b", title)),
  h("div.progress", { key: "bar", role: "progressbar", "aria-label": title }, h("i")),
  note && h("p.dim.close", { key: "note" }, note),
  h("div.do", { key: "do" }, cancel(job)),
];

// Only an address of the app's own sign-in is opened from here.
const signInLink = (job) => /^https:\/\//.test(job.qrUrl) && h("p", { key: "link" }, link(t("apps.open_link"), job.qrUrl, { class: "b-main" }));
const code = (spec, job) => [
  h("p", { key: "help" }, spec.signIn === "link" ? confirming(spec) : pick(spec.note)),
  spec.signIn === "link" && signInLink(job),
  h("img.code", { key: "code", src: job.qrImage, width: 224, height: 224, alt: t("apps.code_alt", { app: appName(spec.id) }) }),
  h("p.dim.close", { key: "renewed" }, t(spec.signIn === "link" ? "apps.code_link" : job.expires ? "apps.code_until" : "apps.code_renewed", { time: time(job.expires) })),
  !spec.signIn && h("p.dim.close.on-phone", { key: "phone" }, t("apps.code_phone")),
  h("div.do", { key: "do" }, cancel(job)),
];

const sendDigits = (job, text) => run("send-digits", async () => {
  try {
    await post("platforms/digits", { digits: text });
    digits = { job: job.id, text: "", refused: "" };
    await loadState();
  } catch (error) {
    if (error.code !== "invalid_digits") throw error;
    digits = { job: job.id, text, refused: why(error) };
  }
});
function askDigits(job) {
  const { text, refused } = digits.job === job.id ? digits : { text: "", refused: "" };
  return h("form.form", { key: "digits", novalidate: true, onsubmit: (event) => { event.preventDefault(); sendDigits(job, text); } },
    field({
      id: "digits", label: t("apps.digits"), note: t("apps.digits_note"), error: refused || (job.again && !text && t("apps.digits_again")), value: text, inputmode: "numeric", autocomplete: "one-time-code",
      oninput: (event) => { digits = { job: job.id, text: event.target.value, refused: "" }; redraw(); },
      ref: (node) => document.activeElement === document.body && node.focus(),
    }),
    h("div.do", button(t("apps.digits_send"), { kind: "main", id: "send-digits", type: "submit" }), cancel(job)));
}

const stages = {
  install: (spec, job) => wait(t(`apps.install_${job.installStep || "prepare"}`), t("apps.install_note", { app: appName(spec.id) }), job),
  prepare: (spec, job) => wait(t(spec.signIn === "link" ? "apps.prepare_link" : "apps.prepare_code"), "", job),
  scan: code,
  digits: (spec, job) => askDigits(job),
  confirm: (spec, job) => wait(t("apps.confirm"), "", job),
  start: (spec, job) => wait(t("apps.starting"), "", job),
  check: (spec, job) => wait(t("apps.checking", { app: appName(spec.id) }), "", job),
};
export const stageBody = (spec) => {
  const { job } = app.state;
  return h("div.form.over", { key: "stage", role: "status" }, job.id === cancelled ? wait(t("apps.cancelling"), "", job) : (stages[job.stage] || stages.check)(spec, job));
};
