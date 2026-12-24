// The parts every view is made of. Each returns a description for draw(); menu, ask, panel and tell open by themselves.
import { $, draw, h } from "./dom.js";
import { t, why } from "./i18n.js";
import { icon } from "./icons.js";
import { entrySeen } from "./router.js";
import { redraw } from "./store.js";

/* ---- Buttons and what they do ---- */

const working = new Set();
export const busy = (id) => working.has(id);
// Runs once at a time under this name; its button says so meanwhile, and a refusal is told.
export async function run(id, work) {
  if (working.has(id)) return;
  // A refusal does not stay over the next attempt.
  if (note?.bad) dismiss();
  working.add(id);
  redraw();
  try {
    return await work();
  } catch (error) {
    if (error.code !== "offline") tell(why(error), { bad: true });
  } finally {
    working.delete(id);
    redraw();
  }
}

// kind: "main" (one of a screen), "text", "danger", "icon" (`label` is then its name). With an `id` it shows when it is busy.
export function button(text, { kind = "text", id, run: work, onclick, label, ...props }, ...inside) {
  const press = work ? () => run(id, work) : onclick;
  return h(`button.b-${kind}`, {
    type: "button", id, "aria-label": label, title: label, "aria-busy": busy(id) ? "true" : undefined, onclick: press, ...props,
  }, text, inside);
}
export const link = (text, href, props = {}) =>
  h("a.b-text", { href, ...(/^https?:/.test(href) ? { target: "_blank", rel: "noopener" } : {}), ...props }, text);

// Three dots with what is rare behind them; `items` as for menu(). Nothing to offer: no button.
export function more(items, { id, label = t("common.more"), dot = false } = {}) {
  if (!items.some(Boolean)) return null;
  return button(icon("more"), { kind: "icon", id, label, class: dot && "dot", "aria-haspopup": "menu", onclick: (event) => menu(event.currentTarget, items) });
}

/* ---- Menu ---- */

let opened = null;
function closeMenu(back = false) {
  if (!opened) return;
  const { from } = opened;
  opened = null;
  from.setAttribute("aria-expanded", "false");
  draw($("#menu"));
  $("#menu").hidden = true;
  if (back && from.isConnected) from.focus();
}
// items: {text, run | href, danger, checked, off}. At the button, or where the pointer is (`at`).
export function menu(from, items, at = null) {
  const again = opened?.from === from && !at;
  closeMenu();
  if (again) return;
  opened = { from };
  from.setAttribute("aria-expanded", "true");
  const box = $("#menu");
  const entry = (item) =>
    h(item.href ? "a" : "button", {
      role: item.checked === undefined ? "menuitem" : "menuitemradio", "aria-checked": item.checked, tabindex: "-1", href: item.href,
      class: item.danger && "danger", ...(/^https?:/.test(item.href) ? { target: "_blank", rel: "noopener" } : {}),
      onclick: () => {
        closeMenu(true);
        item.run?.();
      },
    }, item.text);
  draw(box, items.filter(Boolean).map(entry));
  box.hidden = false;
  // At its last place the edge of the window would narrow it.
  box.style.left = box.style.top = "0";
  const button = from.getBoundingClientRect();
  const [x, y] = at || [button.right - box.offsetWidth, button.bottom + 4];
  box.style.left = `${Math.max(8, Math.min(x, innerWidth - box.offsetWidth - 8))}px`;
  box.style.top = `${y + box.offsetHeight > innerHeight - 8 ? Math.max(8, (at ? y : button.top - 4) - box.offsetHeight) : y}px`;
  box.firstElementChild.focus({ preventScroll: true });
}
// The same actions on a right click anywhere on the row.
export const onRightClick = (items) => (event) => {
  // Selected text keeps the menu of the system, with its Copy.
  if (getSelection().toString() || !items().some(Boolean)) return;
  event.preventDefault();
  menu(event.currentTarget, items(), [event.clientX, event.clientY]);
};

export function listenForMenus() {
  const box = $("#menu");
  box.addEventListener("keydown", (event) => {
    const all = [...box.children];
    const at = all.indexOf(document.activeElement);
    const to = { ArrowDown: (at + 1) % all.length, ArrowUp: (at - 1 + all.length) % all.length, Home: 0, End: all.length - 1 }[event.key];
    if (to !== undefined) {
      event.preventDefault();
      all[to].focus();
    } else if (event.key === "Tab") closeMenu();
    else if (event.key === "Escape") {
      event.stopPropagation();
      closeMenu(true);
    }
  });
  addEventListener("pointerdown", (event) => opened && !box.contains(event.target) && !opened.from.contains(event.target) && closeMenu(), true);
  addEventListener("resize", () => closeMenu());
  addEventListener("blur", () => closeMenu());
  document.addEventListener("scroll", () => closeMenu(), true);
}

/* ---- Dialogs ---- */

let dialog = null;
export const redrawDialog = () => dialog && draw($("#dialog"), dialog());
// Another address, by Back or a link, or the end of the page: what was open goes.
export function closeAll() {
  closeMenu();
  $("#dialog").close();
  // What was told at another address; what can be undone still can.
  if (note && !note.action && note.from !== location.hash) dismiss();
}
// `inside(close)` gives the content; the answer is what close() is given, undefined after Esc.
export function panel(inside) {
  const box = $("#dialog");
  // One at a time. The event of the last one comes when the next is open already.
  if (dialog) {
    box.close();
    box.onclose();
  }
  return new Promise((resolve) => {
    let answer;
    const close = (value) => {
      answer = value;
      box.close();
    };
    dialog = () => inside(close);
    draw(box, dialog());
    box.onclose = () => {
      if (box.open) return;
      dialog = null;
      document.body.append($("#window"));
      draw(box);
      resolve(answer);
    };
    // Everything outside of a dialog is dead: the window can still be moved away and closed.
    box.append($("#window"));
    box.showModal();
  });
}
// A question before something that cannot be undone. `yes` is the verb.
export const ask = ({ title, text, yes, danger = true }) =>
  panel((close) => [
    h("h2", title),
    text && h("p", text),
    h("div.actions",
      button(t("common.cancel"), { onclick: () => close(false) }),
      button(yes, { kind: "main", class: danger && "danger", onclick: () => close(true) })),
  ]);

/* ---- A note at the top of the window ---- */

let note = null;
let noteTimer = 0;
const hush = () => clearTimeout(noteTimer);
export function dismiss(action) {
  hush();
  // Its button goes, and the focus with it.
  if ($("#note").contains(document.activeElement)) $("#body").focus({ preventScroll: true });
  note = null;
  drawNote();
  action?.run();
}
export const drawNote = () =>
  draw($("#note"), note && h("div", { key: note.count, class: note.bad && "bad" },
    h("span", note.text),
    note.action && button(note.action.text, { onclick: () => dismiss(note.action) }),
    button(icon("close"), { kind: "icon", label: t("common.close"), onclick: () => dismiss() })));
function fade() {
  hush();
  noteTimer = setTimeout(dismiss, note?.action ? 10000 : 5000);
}
let count = 0;
// tell(t("common.removed"), { undo: () => restore(id) }); `action` is {text, run} for anything but Undo.
export function tell(text, { undo, action = undo && { text: t("common.undo"), run: undo }, bad = false } = {}) {
  note = { text, action, bad, count: ++count, from: location.hash };
  drawNote();
  fade();
}
export function listenForNotes() {
  const box = $("#note");
  // Read in peace: it stays while the pointer or the focus is on it.
  for (const event of ["pointerenter", "focusin"]) box.addEventListener(event, hush);
  for (const event of ["pointerleave", "focusout"]) box.addEventListener(event, fade);
}

export async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Over plain HTTP from another device there is no clipboard; the old way still works there.
    const held = document.activeElement;
    const box = h("textarea.sr", { value: text, ref: (node) => { node.select(); document.execCommand("copy"); held?.focus(); } });
    draw($("#copying"), box);
    draw($("#copying"));
  }
  tell(t("common.copied"));
}
// The computer's own dialog for files; `take` gets those that were chosen.
export function chooseFiles(accept, take, multiple = false) {
  const input = Object.assign(document.createElement("input"), { type: "file", accept, multiple });
  input.onchange = () => take(input.files);
  input.click();
}

/* ---- Lists ---- */

// One line of the left column. `line` is what stands under the name (`tone`: alert or bad), `at` and `count` at its right.
export function row({ key, href, icon: face, name, at, line, count, counted = "common.new_lines", current, tone, items }) {
  return h("a.row", {
    key, href, "aria-current": current && entrySeen() ? "page" : undefined, class: [!face && "plain", line === undefined && "single"],
    oncontextmenu: items && onRightClick(items),
  },
    face && h("span.face", face),
    h("span.name", name),
    at && h("span.at", at),
    line !== undefined && h("span.last", { class: tone }, line),
    count > 0 && h("span.count", { "aria-label": t(counted, { n: count }) }, count > 98 ? "99+" : count));
}
// One of the things in a ul.things that can be taken away: a name, what is said of it in small, a cross.
export const thing = ({ key, name, about, remove, ...props }) =>
  h("li", { key }, h("span", name, about && h("small", about)), button(icon("close"), { kind: "icon", label: `${remove}: ${name}`, ...props }));

// The first few, and the rest on demand.
const unfolded = new Set();
export const isUnfolded = (key) => unfolded.has(key);
export const unfold = (key) => button(t(unfolded.has(key) ? "common.show_less" : "common.show_all"), {
  key: `all ${key}`, class: "under", "aria-expanded": unfolded.has(key), onclick: () => { if (!unfolded.delete(key)) unfolded.add(key); redraw(); },
});
export const few = (key, items, { count = 3, list = "ul" } = {}) => [
  h(list, { key }, unfolded.has(key) ? items : items.slice(0, count)),
  items.length > count && unfold(key),
];

const SEARCH_FROM = 10;
// Only where there is something to search: `among` is how many there are. `onfind` stores what is sought.
export const search = ({ id, label, value, among = Infinity, onfind }) => (among > SEARCH_FROM || value) &&
  h("div.search", { key: id }, icon("search"), h("input.field", {
    id, type: "search", value, placeholder: label, "aria-label": label, autocomplete: "off", oninput: (event) => { onfind(event.target.value); redraw(); },
  }));
// Whether some words hold what is sought, in capitals or not.
export function finder(sought) {
  const wanted = sought.trim().toLocaleLowerCase();
  return (...words) => words.join(" ").toLocaleLowerCase().includes(wanted);
}

export const initial = (name) => h("b", (name.match(/[\p{L}\p{N}\p{Extended_Pictographic}]/u)?.[0] || "?").toLocaleUpperCase());

/* ---- Fields. `error` is a sentence and wins over `note`. ---- */

const under = (id, note, error) =>
  (error || note) && h("p", { key: "under", id: `${id}-note`, class: error ? "wrong" : "note", role: error ? "alert" : undefined }, error || note);
const told = (id, note, error) => ({ id, "aria-describedby": note || error ? `${id}-note` : undefined, "aria-invalid": error ? "true" : undefined });

// A label at the left and anything at the right.
export const line = (label, ...inside) => h("div.line", { key: label }, h("span.label", label), h("div", inside));
const labelled = (id, label, inside) => h("div.line", { key: id }, h("label.label", { for: id }, label), h("div", inside));

export const field = ({ id, label, note, error, class: extra, beside, ...props }) =>
  labelled(id, label, [
    h("div.beside", h("input.field", { type: "text", autocomplete: "off", spellcheck: "false", class: extra, ...told(id, note, error), ...props }), beside),
    under(id, note, error)]);
export const area = ({ id, label, note, error, ...props }) =>
  labelled(id, label, [h("textarea.field", { rows: 3, after: grow, ...told(id, note, error), ...props }), under(id, note, error)]);
// options: [[value, words], ...]
export const select = ({ id, label, options, value, note, error, onpick }) =>
  labelled(id, label, [
    h("select.field", { value: String(value), onchange: (event) => onpick(event.target.value), ...told(id, note, error) },
      options.map(([key, words]) => h("option", { key, value: key }, words))),
    under(id, note, error)]);
// A key or password: once saved only its end is known, and it is replaced as a whole.
const replacing = new Set();
export function secret({ id, label, hint, value, note, error, oninput, onremove, placeholder }) {
  if (hint && value === undefined && !replacing.has(id))
    return line(label, h("div.beside", h("span.value", t("common.key_saved", { hint })),
      button(t("common.replace"), { id, onclick: () => { replacing.add(id); redraw(); } }),
      onremove && button(t("common.remove"), { onclick: onremove })), under(id, note, error));
  // What is saved stays until another one is typed.
  return field({ id, label, note, error, type: "password", value: value ?? "", placeholder: hint ? t("common.key_saved", { hint }) : placeholder, oninput, ref: (node) => replacing.has(id) && node.focus() });
}
export const forgetSecrets = () => replacing.clear();

export const toggle = ({ id, label, on, note, onpick }) =>
  labelled(id, label, [
    h("button.switch", { type: "button", role: "switch", "aria-checked": Boolean(on), onclick: () => onpick(!on), ...told(id, note) }, h("i")),
    under(id, note)]);

// One of a few. `stacked`: under each other, with a sentence beside each.
export function choice({ id, label, options, value, onpick, note, error, stacked = false }) {
  const buttons = options.map(([key, words, about]) =>
    h("button", {
      key, type: "button", role: "radio", "aria-checked": key === value, tabindex: key === value ? "0" : "-1", onclick: () => onpick(key),
    }, h("span", words), about && h("small", about)));
  return h("div.line", { key: id },
    h("span.label", { id: `${id}-label` }, label),
    h("div", h(stacked ? "div.options" : "div.segments", { id, role: "radiogroup", "aria-labelledby": `${id}-label`, onkeydown: roam("button", true) }, buttons),
      under(id, note, error)));
}

// Arrow keys among the children that match; `press` also chooses, as radio buttons do.
export const roam = (selector, press = false) => (event) => {
  const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[event.key];
  const all = [...event.currentTarget.querySelectorAll(selector)];
  const at = all.indexOf(event.target.closest(selector));
  if (!step || at < 0 || event.target.closest("input, textarea, select")) return;
  event.preventDefault();
  const next = all[press ? (at + step + all.length) % all.length : Math.max(0, Math.min(all.length - 1, at + step))];
  next.focus();
  if (press) next.click();
};

// What only few people need, folded.
export const fold = (id, title, ...inside) => h("details.fold", { id, key: id }, h("summary", title), h("div", inside));

// A text box as high as what is in it, for `after`.
const grown = new WeakMap();
export function grow(node) {
  const now = `${node.clientWidth} ${node.value}`;
  if (grown.get(node) === now) return;
  grown.set(node, now);
  const top = node.scrollTop;
  node.style.height = "auto";
  node.style.height = `${node.scrollHeight + node.offsetHeight - node.clientHeight}px`;
  node.scrollTop = top;
}

// What stands where there is nothing yet, or no answer came.
export const empty = (text, ...inside) => h("div.empty", { key: "empty" }, h("p", { role: "status" }, text), inside);
export const unread = (error, again) => h("div.empty", { key: "unread", role: "alert" }, h("p", why(error)), button(t("common.retry"), { id: "read-again", run: again }));
