// Who may write to the character: GET /api/approvals for all views that show some of it, and what is decided there.
// People stand in it without the "private:" of their chat.
import { get, post } from "./api.js";
import { ask, busy, run, tell, thing, toggle } from "./controls.js";
import { comma, date, t } from "./i18n.js";
import { loadChats, loadState } from "./live.js";
import { at, go } from "./router.js";
import { app, redraw } from "./store.js";
import { appName, nameOf, whereabouts } from "./views/shared.js";

// {approved, declined, policy, policyLocked}; null until it was read.
export let approvals = null;
export async function loadApprovals() {
  approvals = await get("approvals");
  redraw();
}
export async function decide(path, payload) {
  approvals = await post(`approvals/${path}`, payload);
  await Promise.all([loadChats(), loadState()]);
}
export const approvalOf = (chat) => approvals?.approved.find((one) => one.id === chat.id.replace(/^private:/, ""));
// Accounts of the owner that were proved by a code.
export const proved = () => approvals?.approved.filter((one) => one.admin) || [];

/* ---- Taking a decision back ---- */

export async function takeBack(id) {
  await decide("undo", { id });
  if (at.rest[0] === id && !app.chats.chats.some((chat) => chat.id === id)) go("chats");
  tell(t("chats.withdrawn"));
}
// `button` is the one that is busy meanwhile.
export async function withdraw(one, id = one.id, button = `undo-${id}`) {
  const [title, text, yes] = one.admin
    ? ["chats.unlink_ask", "chats.unlink_text", "people.unlink"] : ["chats.withdraw_ask", "chats.withdraw_text", "chats.withdraw"];
  if (await ask({ title: t(title, { who: nameOf(one) }), text: t(text), yes: t(yes), danger: false })) await run(button, () => takeBack(id));
}
const about = (one) => comma(whereabouts(one.platform, one), date(one.at));
export const approvedRow = (one) =>
  thing({ key: one.id, name: nameOf(one), about: about(one), remove: t("chats.withdraw"), id: `undo-${one.id}`, onclick: () => withdraw(one) });
export const declinedRow = (one) =>
  thing({ key: one.id, name: nameOf(one), about: about(one), remove: t("common.remove"), id: `undo-${one.id}`, run: () => takeBack(one.id) });

/* ---- Whether new chats have to ask, per app ---- */

async function setPolicy(platform, approve) {
  if (approvals?.policyLocked) return tell(t("error.approvals_env_locked"), { bad: true });
  if (!approve && !(await ask({ title: t("apps.approval_off_ask", { app: appName(platform) }), text: t("apps.approval_off_text"), yes: t("apps.approval_off"), danger: false }))) return;
  await run(`policy-${platform}`, () => decide("policy", { platform, approve }));
}
export const policy = (one, label, note) =>
  toggle({ id: `policy-${one.id}`, label, note, on: one.approval !== busy(`policy-${one.id}`), onpick: (on) => setPolicy(one.id, on) });
