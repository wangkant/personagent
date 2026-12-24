// The chat on this page. What is written stays here until the server has it, so a failure, a reload or the end of the
// sign-in loses nothing. The answer appears message by message, as somebody types.
import { post, upload } from "../api.js";
import { ask, button, chooseFiles, grow, run, tell } from "../controls.js";
import { $, h } from "../dom.js";
import { t, why } from "../i18n.js";
import { icon } from "../icons.js";
import { app, redraw, setState } from "../store.js";
import { lineCame, openLog, thread, threadState, toEnd } from "../thread.js";

const DRAFT = "personagent-draft";
const TEXT_LIMIT = 8000;
const PICTURE_LIMIT = 8 * 1024 * 1024;
const PICTURES = ["image/png", "image/jpeg", "image/gif", "image/webp"];
const touch = matchMedia("(pointer: coarse)");

const log = openLog("page");
export const ownLog = log;
let draft = sessionStorage.getItem(DRAFT) || "";
let attached = [];
let outbox = [];
let sending = null;
// Answers the server has given but that are still being "typed", and those just shown.
const held = new Set();
const fresh = new Set();
let count = 0;

const listed = () => app.chats?.chats[0];
export const typing = () => Boolean(sending || held.size || listed()?.answering);
export const writing = () => Boolean(draft) && document.activeElement?.id === "write";
export const pace = () => (typing() && !sending ? 1000 : 3000);
export const firstDay = () => log.state === "ready" && !log.rows.length && !outbox.length;

/* ---- Sending ---- */

function setDraft(text) {
  draft = text;
  sessionStorage.setItem(DRAFT, text);
  redraw();
}

function send(text = draft.trim()) {
  if (!text && !attached.length) return $("#write").focus();
  if (text.length > TEXT_LIMIT) return tell(why("invalid_message"), { bad: true });
  showAll();
  outbox.push({ key: `out-${++count}`, at: Date.now() / 1000, text, pictures: attached });
  attached = [];
  setDraft("");
  toEnd();
  deliver();
}

// One after the other: the next message goes once this one is answered.
async function deliver() {
  const item = outbox.find((one) => !one.error);
  if (sending || !item) return;
  sending = item;
  const started = Date.now();
  item.after = log.last;
  redraw();
  const after = Math.min(log.last, item.retry ?? log.last);
  try {
    for (const one of item.pictures) one.name ||= (await upload("chat/picture", one.blob)).name;
    const pictures = item.pictures.length ? item.pictures.map((one) => one.name) : undefined;
    const answer = await post("chat", { text: item.text, pictures, after, retry: item.retry });
    outbox = outbox.filter((one) => one !== item);
    reveal(answer.rows.filter((row) => row.kind === "self" && row.seq > item.after && !row.command), Date.now() - started);
    await log.take(answer, after);
  } catch (error) {
    // The model failed: the server has kept the message and says so in its row.
    if (error.status === 502) {
      outbox = outbox.filter((one) => one !== item);
      await log.poll().catch(() => {});
    } else item.error = error;
  } finally {
    sending = null;
    if (listed()) listed().answering = false;
    redraw();
    deliver();
  }
}
function again(row) {
  if (row.item) {
    row.item.error = null;
    row.item.at = Date.now() / 1000;
  } else outbox.push({ key: `out-${++count}`, at: Date.now() / 1000, text: row.text || "", pictures: [], retry: row.seq });
  deliver();
}
const drop = (item) => {
  outbox = outbox.filter((one) => one !== item);
  redraw();
};

/* ---- The answer, one message after the other ---- */

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const pause = (row) =>
  row.picture ? 600 + Math.random() * 600 : Math.min(2600, 350 + 130 * [...row.text].length + Math.random() * 450);

async function reveal(rows, waited) {
  if (document.hidden) return;
  rows.forEach((row) => held.add(row.seq));
  let left = 9000;
  for (const row of rows) {
    const wait = Math.max(0, Math.min(pause(row), left) - waited);
    waited = 0;
    left -= wait;
    await sleep(wait);
    if (!held.delete(row.seq)) return;
    fresh.add(row.seq);
    lineCame();
    redraw();
  }
}
function showAll() {
  held.clear();
  redraw();
}
document.addEventListener("visibilitychange", () => document.hidden && showAll());

/* ---- Pictures to send ---- */

function attach(files) {
  for (const blob of files) {
    if (!PICTURES.includes(blob.type)) tell(t("chats.picture_kind"), { bad: true });
    else if (blob.size > PICTURE_LIMIT) tell(t("chats.picture_size"), { bad: true });
    else if (attached.length === 4) tell(t("chats.picture_count"), { bad: true });
    else attached.push({ key: ++count, blob, url: URL.createObjectURL(blob) });
  }
  redraw();
  $("#write").focus();
}
function detach(one) {
  URL.revokeObjectURL(one.url);
  attached = attached.filter((other) => other !== one);
  redraw();
}
const picturesOf = (transfer) => [...transfer.files].filter((one) => one.type.startsWith("image/"));

/* ---- Drawing ---- */

// The server may already have a message whose answer is still on its way, or whose call broke off.
const arrived = (item) =>
  item.after !== undefined && log.rows.some((row) => row.kind === "said" && row.seq > item.after && (row.text || "") === item.text);

function rows() {
  const retried = new Set(outbox.map((item) => item.retry));
  return [
    ...log.rows.filter((row) => !held.has(row.seq) && !retried.has(row.seq))
      .map((row) => (fresh.has(row.seq) ? { ...row, fresh: true } : row)),
    ...outbox.filter((item) => !arrived(item)).flatMap((item) => {
      const row = { kind: "said", seq: null, at: item.at, person: "", fresh: true };
      return [
        ...item.pictures.map((one) => ({ ...row, key: `${item.key}-${one.key}`, picture: one.name || "new", url: one.url })),
        { ...row, key: item.key, text: item.text, item },
      ];
    }),
  ];
}

function failure(row) {
  const error = row.failed || row.item?.error;
  return error && h("p.failed", { key: "failed" },
    h("span", t(row.failed ? "chats.not_answered" : "chats.not_sent", { reason: why(error) })),
    button(t("common.retry"), { onclick: () => again(row) }),
    row.item && button(t("common.remove"), { onclick: () => drop(row.item) }));
}

const first = () =>
  h("div.empty", { key: "first" }, h("h2", t("chats.first")),
    ["sample_1", "sample_2", "sample_3"].map((key) => button(t(`chats.${key}`), { key, class: "sample", onclick: () => send(t(`chats.${key}`)) })));

export const body = () => (firstDay() ? first() : threadState(log) || (log.state === "ready" || outbox.length) && thread({ log, rows: rows(), typing: typing(), extra: failure }));

function keys(event) {
  // An input method takes Enter for itself while it composes.
  if (event.key !== "Enter" || event.shiftKey || event.isComposing || event.keyCode === 229 || touch.matches) return;
  event.preventDefault();
  send();
}

export function foot() {
  const { status, job } = app.state;
  if (status === "paused" || status === "stopped")
    return h("div.instead", { key: "off" },
      h("span", status === "stopped" && job.error ? t("chats.stopped_why", { reason: why(job.error) }) : t(`chats.${status}`)),
      button(t("common.start"), { kind: "main", id: "start-here", run: async () => setState(await post("start")) }));
  const pictures = Boolean(app.state.pictures);
  return h("form.compose", {
    key: "write",
    onsubmit: (event) => { event.preventDefault(); send(); },
  },
    attached.length > 0 && h("div.attached", attached.map((one) =>
      h("span", { key: one.key }, h("img", { src: one.url, alt: one.blob.name }), button(icon("close"), { kind: "icon", label: t("common.remove"), onclick: () => detach(one) })))),
    h("div.writing", { key: "writing" },
      pictures && button(icon("attach"), { kind: "icon", label: t("chats.attach"), onclick: () => chooseFiles(PICTURES.join(), attach, true) }),
      h("textarea.field", {
        id: "write", rows: 1, value: draft, placeholder: t("chats.write"), "aria-label": t("chats.write"), after: grow, onkeydown: keys,
        oninput: (event) => setDraft(event.target.value), onfocus: redraw, onblur: redraw,
        ref: (node) => !touch.matches && document.activeElement === document.body && node.focus(),
        onpaste: (event) => {
          const found = picturesOf(event.clipboardData);
          if (!pictures || !found.length) return;
          event.preventDefault();
          attach(found);
        },
      }),
      button(t("chats.send"), { kind: "main", type: "submit" })));
}
export function listenForDrops() {
  const middle = $("#middle");
  const wanted = (event) => app.state?.pictures && $("#write") && event.dataTransfer.types.includes("Files");
  middle.addEventListener("dragover", (event) => {
    if (!wanted(event)) return;
    event.preventDefault();
    middle.classList.add("drop");
  });
  for (const name of ["dragleave", "drop"]) middle.addEventListener(name, () => middle.classList.remove("drop"));
  middle.addEventListener("drop", (event) => {
    if (!wanted(event)) return;
    event.preventDefault();
    attach(event.dataTransfer.files);
  });
}

export const items = () => [
  log.rows.length > 0 && log.rows.at(-1).kind !== "break" && { text: t("chats.new_chat"), run: () => run("new-chat", async () => log.take(await post("chat/reset"))) },
  log.rows.length > 0 && { text: t("chats.forget"), danger: true, run: forgetAll },
];
async function forgetAll() {
  if (!(await ask({ title: t("chats.forget_ask"), text: t("chats.forget_own"), yes: t("common.forget") }))) return;
  await run("head-more", async () => {
    await post("chats/forget", { id: "page" });
    await log.read();
    tell(t("chats.forgotten"));
  });
}
