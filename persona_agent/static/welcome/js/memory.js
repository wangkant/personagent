// What the character remembers: GET /api/memory for all views that show some of it, and what can be done to one item.
import { get, post } from "./api.js";
import { run, tell } from "./controls.js";
import { t } from "./i18n.js";
import { redraw } from "./store.js";

// {you, people, said, removed, limits}; null until it was read.
export let memory = null;
// Told after every change, for views that read more than this one answer.
const listeners = [];
export const onMemory = (fn) => listeners.push(fn);

export async function loadMemory() {
  const answer = await get("memory", { stamp: memory?.stamp });
  if (answer.same) return;
  memory = answer;
  redraw();
  await Promise.all(listeners.map((fn) => fn()));
}

const put = async (path, item) => {
  const { tid } = await post(`memory/${path}`, item);
  await loadMemory();
  return tid;
};
const undo = (tid) => tid && (() => run("undo", () => restore(tid, t("common.undone"))));
// `kind` is note, episode (event), thread (story), core (bond) or self (said about itself).
export async function forget({ conv, kind, id }) {
  tell(t("common.removed"), { undo: undo(await put("forget", { conv, kind, id })) });
}
export async function correct({ conv, kind, id }, text) {
  tell(t("people.corrected"), { undo: undo(await put("correct", { conv, kind, id, text })) });
}
export async function restore(tid, words = t("people.restored")) {
  await put("restore", { tid });
  tell(words);
}
