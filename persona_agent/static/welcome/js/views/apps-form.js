// Connecting one app: the steps on its own site, the fields, one button. What to do and what to fill in comes from the
// catalogue of the server.
import { get, post } from "../api.js";
import { button, copy, field, fold, link, run } from "../controls.js";
import { h } from "../dom.js";
import { pick, t, why } from "../i18n.js";
import { address, go } from "../router.js";
import { show } from "../settings.js";
import { app, redraw, setState } from "../store.js";

// By app: what is typed, the secrets the server already has, the refused field.
const forms = {};
export const form = (id) => (forms[id] ||= { values: {}, secrets: [], byHand: false, refused: null, loaded: false });
// The last job whose refusal was read and left.
let left = 0;
export function forgetForm(id) {
  delete forms[id];
  left = app.state.job.id;
}
// What is saved for a connected app; what was typed since stays.
export async function loadForm(spec) {
  if (form(spec.id).loaded) return;
  const { values, secrets } = await get("platforms/values", { platform: spec.id });
  Object.assign(form(spec.id), { values, secrets, byHand: spec.group === "scan", loaded: true });
  redraw();
}

export async function connect(id, values = {}, byHand = false) {
  const own = form(id);
  own.refused = null;
  try {
    setState(await post("platforms/connect", { platform: id, values, ...(byHand && { mode: "paste" }) }));
  } catch (error) {
    if (!error.field) throw error;
    own.refused = error;
    if (app.state.apps.some((one) => one.id === id)) go("apps", id, "edit");
    // The sentence is drawn first.
    setTimeout(() => show(`app-${error.field}`));
  }
}

/* ---- Steps ---- */

// What comes after the button of this page is done once the app is connected; a sign-in by link is confirmed before.
const stepsBefore = (spec) => spec.steps.slice(0, spec.connectAfter).map(pick);
export const confirming = (spec) => pick(spec.steps[spec.connectAfter]);
export const stepsAfter = (spec) => spec.steps.slice(spec.connectAfter + (spec.signIn === "link" ? 1 : 0)).map(pick);

// Addresses become links; what stands in backticks is copied with a click.
const PARTS = /`([^`]+)`|https?:\/\/[^\s，。；、（）()「」\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]*[^\s，。；、（）()「」\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af.,;:]/g;
const EXAMPLE = /example|yourteam/;
// `before` and `comma`: the marks around it, which stay on its line.
const token = (text, before, comma) => h("span.unbroken", before, h("button.token", { type: "button", title: t("common.copy"), onclick: () => copy(text) }, text), comma);
function stepText(text) {
  const parts = [];
  let from = 0;
  for (const found of text.matchAll(PARTS)) {
    const [whole, code] = found;
    const end = found.index + whole.length;
    const comma = code ? text.slice(end).match(/^[，。；、,.;:)）」]*/)[0] : "";
    const before = text.slice(from, found.index);
    const mark = code ? before.match(/[（(「“„«‘]?$/)[0] : "";
    parts.push(before.slice(0, before.length - mark.length),
      code ? token(code, mark, comma) : EXAMPLE.test(whole) ? h("span.unbroken", whole) : h("a", { href: whole, target: "_blank", rel: "noopener" }, whole));
    from = end + comma.length;
  }
  return [...parts, text.slice(from)];
}
// `first`: what belongs under the first step.
export const stepList = (steps, first) => h("ol.numbered", { key: "steps" }, steps.map((text, i) => h("li", { key: i }, h("div", stepText(text), i === 0 && first))));

// The site of the app belongs to the first step, a page of instructions stands after the last.
const MANUAL = /docs|help|guide|getting-started/;
function how(spec, scan) {
  // That of an app with a code to scan is about the code.
  const note = (scan || spec.group !== "scan") && pick(spec.note) && h("p", { key: "note" }, pick(spec.note));
  const steps = scan ? [] : stepsBefore(spec);
  if (!steps.length) return note;
  const guide = spec.guide.replace(/\/$/, "");
  if (!guide || steps.some((text) => text.includes(guide))) return [note, stepList(steps)];
  const { host, pathname } = new URL(guide);
  const manual = MANUAL.test(host + pathname);
  const site = host.replace(/^www\./, "") + (pathname.length < 13 ? pathname.replace(/\/$/, "") : "");
  const there = link(t(manual ? "apps.guide" : "apps.open", { site }), spec.guide, { class: "under" });
  return [note, stepList(steps, !manual && there), manual && there];
}

/* ---- Fields ---- */

// `failed`: what the app itself said, at the field it is about.
function fields(spec, own, failed) {
  return spec.fields.map((one) => {
    const wrong = own.refused?.field === one.key && own.refused.code;
    const kept = own.secrets.includes(one.key);
    const missing = one.oneOf ? "error.sign_in_missing" : kept ? "apps.secret_again" : "apps.missing";
    const error = wrong ? (wrong === "field_required" ? t(missing) : why(wrong, spec.id)) : one.key === app.state.job.field && failed;
    const callback = app.state.container && spec.group === "advanced" && one.kind === "port";
    return field({
      id: `app-${one.key}`, label: pick(one.label), value: String(own.values[one.key] ?? one.default), error, note: callback && t("apps.container_port"),
      type: one.secret ? "password" : "text", autocomplete: one.secret ? "new-password" : "off", inputmode: { port: "numeric", url: "url" }[one.kind],
      placeholder: kept && !wrong ? t("apps.secret_kept") : !one.required && !one.oneOf ? t("common.optional") : undefined,
      oninput: (event) => {
        own.values[one.key] = event.target.value;
        if (wrong) own.refused = null;
        redraw();
      },
    });
  });
}

// `editing`: the app is connected and gets another login.
export function formBody(spec, editing) {
  const own = form(spec.id);
  if (editing && !own.loaded) return null;
  const { job } = app.state;
  const scan = spec.group === "scan" && !own.byHand;
  const failed = job.id !== left && job.platform === spec.id && job.state === "error" && job.action !== "disconnect" && why(job.error, spec.id);
  const other = (byHand, words) => button(words, { id: "other-way", onclick: () => { own.byHand = byHand; redraw(); } });
  const submit = (event) => {
    event.preventDefault();
    run("connect-app", () => connect(spec.id, scan ? {} : own.values, own.byHand));
  };
  const cancel = () => {
    forgetForm(spec.id);
    location.replace(address("apps", spec.id));
  };
  return h("form.form.over", { key: "form", novalidate: true, onsubmit: submit },
    !editing && how(spec, scan),
    !scan && fields(spec, own, failed),
    failed && (scan || !job.field) && h("p.bad", { key: "failed", role: "alert" }, failed),
    h("div.do", { key: "do" },
      button(t(scan ? "apps.show_code" : spec.signIn && editing ? "apps.sign_in_again" : "apps.connect"), { kind: "main", id: "connect-app", type: "submit" }),
      editing && button(t("common.cancel"), { onclick: cancel }),
      scan && spec.fields.length > 0 && other(true, t("apps.by_hand")),
      spec.group === "scan" && own.byHand && other(false, t("apps.by_scan"))),
    editing && fold("how", t("apps.how"), how(spec, scan)));
}
