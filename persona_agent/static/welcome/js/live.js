// What is asked for again and again: the state, the chats, and whatever the open view wants.
import { get } from "./api.js";
import { tell } from "./controls.js";
import { t, why } from "./i18n.js";
import { at } from "./router.js";
import { app, redraw, setState } from "./store.js";
import { appName } from "./views/shared.js";

const TOLD = "personagent-told";
// The end of a start or a connection is told once, in whatever view, also after a reload.
function tellEnd(job) {
  if (!at.view || !["ready", "error"].includes(job.state) || job.id <= Number(sessionStorage.getItem(TOLD))) return;
  sessionStorage.setItem(TOLD, job.id);
  if (Date.now() / 1000 - job.ended > 600 || at.view?.tells?.(job)) return;
  const fields = { app: job.platform && appName(job.platform), reason: job.error && why(job.error, job.platform) };
  if (job.state === "error") tell(t(`state.failed_${job.action === "start" ? "start" : "app"}`, fields), { bad: true });
  else if (job.action === "disconnect") tell(t("state.disconnected", fields));
  else if (job.action !== "start") tell(t("state.connected", fields));
}

export async function loadState() {
  setState(await get("state"));
  if (app.state.job.id) tellEnd(app.state.job);
}
export async function loadChats() {
  const answer = await get("chats", { stamp: app.chats?.stamp });
  if (answer.same) return;
  app.chats = answer;
  redraw();
}

// Again after each answer; seldom while nobody looks, at once when somebody does.
const loops = [];
function every(pace, work) {
  let timer = 0;
  const round = async () => {
    clearTimeout(timer);
    if (app.ended) return;
    await work().catch((error) => error.code || console.error(error));
    clearTimeout(timer);
    timer = setTimeout(round, document.hidden ? 15000 : pace());
  };
  loops.push(round);
  timer = setTimeout(round, pace());
}
export function live() {
  every(() => (app.state.status === "starting" || app.state.job.state === "working" || !app.online ? 1000 : 4000), loadState);
  every(() => 3000, async () => app.state.status !== "setup" && loadChats());
  every(() => at.view?.pace?.() || 3000, async () => app.state.status !== "setup" && at.view?.poll?.());
  document.addEventListener("visibilitychange", () => document.hidden || loops.forEach((round) => round()));
}
