// A connected app: what is wrong and the one thing to do, whom the character answers there, its chats.
import { post } from "../api.js";
import { approvals, approvedRow, declinedRow, policy } from "../approvals.js";
import { ask, button, few, fold, line, link, run } from "../controls.js";
import { h } from "../dom.js";
import { sentences, t, why } from "../i18n.js";
import { address } from "../router.js";
import { app, catalogApp, setState } from "../store.js";
import { connect, forgetForm, form, loadForm, stepList, stepsAfter } from "./apps-form.js";
import { chatName } from "./chats.js";
import { appName } from "./shared.js";

export const connected = (id) => app.state.apps.find((one) => one.id === id);

/* ---- How it stands ---- */

const resting = () => ["paused", "stopped", "starting"].includes(app.state.status);
// A refusal, or something to know of an app that runs. While everything rests, the top bar says so.
const troubled = (one) => one.status === "failed" || (one.status === "running" ? Boolean(one.detail) : one.status !== "connecting" && !resting());
export function standing(one) {
  const { job } = app.state;
  if (job.state === "working" && job.platform === one.id && job.action === "disconnect") return t("apps.disconnecting");
  if (troubled(one)) return t(`apps.status_${one.status === "running" ? "failed" : one.status}`);
  return one.status === "connecting" && !resting() ? t("apps.status_connecting") : "";
}
// On its page the reason stands instead.
export const oneLine = (one) => (troubled(one) ? "" : standing(one));

// Refusals after which the same login would be refused again.
const OTHER_KEYS = new Set([
  "access_denied", "account_deactivated", "app_rejected", "channel_not_found", "channel_refused", "homeserver_invalid", "insecure_address", "invite_declined", "login_rejected", "login_unsupported",
  "nick_in_use", "nick_invalid", "not_a_bot", "not_zulip_site", "owner_invalid", "password_rejected", "sasl_required", "sign_in_expired", "sign_in_missing", "token_rejected", "token_rights_missing",
  "token_short_lived", "wrong_bot_type"]);

// The same login once more; what the server misses is asked for in the form.
async function again(spec) {
  forgetForm(spec.id);
  if (spec.group === "scan") return connect(spec.id);
  await loadForm(spec);
  await connect(spec.id, form(spec.id).values);
}
function remedy(one, spec) {
  const kind = one.status === "running" ? "text" : "main";
  const does = (words, work) => button(words, { kind, id: "remedy", class: kind === "text" && "under", run: work });
  if (one.status === "paused") return does(t("common.start"), async () => setState(await post("start")));
  // Twitch refuses a sign-in without the rights, not the entered values.
  if (OTHER_KEYS.has(one.detail) && !(spec.signIn && one.detail === "token_rejected"))
    return link(t("apps.keys"), address("apps", one.id, "edit"), { class: kind === "main" ? "b-main" : "under" });
  if (one.status !== "failed") return null;
  return does(t(spec.group === "scan" ? "apps.show_code" : spec.signIn ? "apps.sign_in_again" : "common.retry"), () => again(spec));
}
function trouble(one, spec) {
  if (!troubled(one)) return null;
  const reason = one.status === "paused" ? t("apps.stopped", { app: appName(one.id) }) : why(one.detail || (one.status === "failed" ? "platform_rejected" : "unreachable"), one.id);
  return h("div.trouble", { key: "trouble", role: "status" }, h("p", { class: one.status === "failed" && "bad" }, sentences(reason, one.where && t("apps.where", { where: one.where }))), remedy(one, spec));
}

// Until the owner's own account is known there: the first message, at once where the bot has an address, else after
// what is left to do in the app.
function greeting(one, next) {
  if (!one.hello) return null;
  if (!one.bot?.link && next.length) return stepList([...next, t("apps.hello")]);
  return h("div.hello", { key: "hello" }, h("p", t("apps.hello")), one.bot?.link && link(t("apps.write_now"), one.bot.link, { class: "b-main" }));
}

/* ---- Whom it answers ---- */

// `inSettings`: the allow list is on the same page there.
export function reach(one, inSettings = false) {
  const words = t(`apps.reach_${one.reach}`);
  return one.reach.endsWith("listed") && !inSettings ? [words, " ", link(t("apps.allow_list"), address("settings", "access"), { class: "flat" })] : words;
}
// Null where the app knows no requests, only the channels that were entered.
const answers = (one) =>
  (one.approval === null ? line(t("apps.answers"), h("p.value", t("apps.reach_channels"))) : policy(one, t("apps.approval"), reach(one)));

function chatsOf(one) {
  const chats = app.chats?.chats.filter((chat) => chat.app === one.id) || [];
  // People stand in the decisions without the "private:" of their chat. What has a chat is withdrawn there.
  const known = new Set(chats.map((chat) => chat.id.replace(/^private:/, "")));
  const silent = approvals?.approved.filter((entry) => entry.platform === one.id && !entry.admin && !known.has(entry.id)) || [];
  const rows = [
    ...chats.map((chat) => h("li", { key: chat.id }, h("a.plain", { href: address("chats", chat.id) }, chatName(chat)))),
    ...silent.map(approvedRow),
  ];
  return line(t("chats.title"), rows.length ? few(`chats on ${one.id}`, rows, { count: 6, list: "ul.things" }) : h("p.value", t("apps.no_chats")));
}
function declined(one) {
  const those = approvals?.declined.filter((entry) => entry.platform === one.id) || [];
  return those.length > 0 && fold("declined", t("apps.declined", { n: those.length }), h("ul.things", those.map(declinedRow)));
}

/* ---- The page of it ---- */

export function oneBody(one) {
  const spec = catalogApp(one.id);
  const next = stepsAfter(spec);
  const request = one.waiting > 0 && app.chats?.requests.find((other) => other.app === one.id);
  return h("div.form", { key: "one" },
    trouble(one, spec),
    greeting(one, next),
    one.bot && line(t("apps.account"), h("p.value", one.bot.link ? link(one.bot.name, one.bot.link, { class: "flat" }) : one.bot.name)),
    answers(one),
    request && line(t("apps.requests"), h("p.value", link(t("apps.waiting", { n: one.waiting }), address("chats", request.id), { class: "flat" }))),
    chatsOf(one),
    declined(one),
    (!one.hello || one.bot?.link) && next.length > 0 && fold("next-steps", t("apps.how"), stepList(next)));
}

async function disconnect(id) {
  if (!(await ask({ title: t("apps.disconnect_ask", { app: appName(id) }), text: t("apps.disconnect_text"), yes: t("apps.disconnect") }))) return;
  await run("disconnect", async () => setState(await post("platforms/disconnect", { platform: id })));
  forgetForm(id);
}
export function oneItems(one) {
  const spec = catalogApp(one.id);
  return [
    // What an app behind AstrBot was given, the server does not tell.
    spec.direct && { text: t(spec.group === "scan" || spec.signIn ? "apps.sign_in_again" : "apps.reconnect"), run: () => run("again", () => again(spec)) },
    spec.fields.length > 0 && { text: t("apps.keys"), href: address("apps", one.id, "edit") },
    { text: t("apps.disconnect"), danger: true, run: () => disconnect(one.id) },
  ];
}
