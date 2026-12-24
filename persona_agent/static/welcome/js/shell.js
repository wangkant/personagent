// The frame around every view: top bar, list, the open entry, details, the figure; on a phone one after the other.
//
// A view is {id, enter(rest), draw(), leave?(next), poll?(), pace?(), saves?}. draw() answers
//   key      names what is open; another key starts at the top
//   title, line, actions, items    head: name, one line, buttons, entries of the "More" menu
//   list, body, foot, side         what stands in the columns
//   mood, stand                    what the figure does, and whether it stands in full height
// or, without columns, {full, steps, foot}.
import { post, signOut, windowDo } from "./api.js";
import { ask, button, closeAll, copy, dismiss, link, more, panel, redrawDialog, run, tell } from "./controls.js";
import { $, clear, draw, h } from "./dom.js";
import { character, figure } from "./figure.js";
import { names, t } from "./i18n.js";
import { icon } from "./icons.js";
import { address, at, entrySeen, jump } from "./router.js";
import { saveBar } from "./settings.js";
import { app, characterName, redraw, remembered, setState, token } from "./store.js";
import { settle } from "./thread.js";
import { appName } from "./views/shared.js";

const PLACES = ["chats", "people", "character", "apps", "settings"];
let asideOpen = false;
let asideFrom = null;
const shown = { view: null, key: "", hash: "" };
const scrolls = {};

/* ---- State and what is rare ---- */

const start = () => run("start", async () => setState(await post("start")));
const pause = () => run("pause", async () => setState(await post("stop")));

const offline = () => (app.state?.remote ? "state.offline_remote" : "state.offline");
const said = (text) => h("span", { title: text }, text);
function stateLine() {
  const { status, modelUnreachable } = app.state;
  if (!app.online) return said(t(offline()));
  if (status === "paused" || status === "stopped") return [said(t(`state.${status}`)), button(t("common.start"), { id: "start", onclick: start })];
  if (status === "starting") return said(t("state.starting"));
  if (status === "running" && modelUnreachable) return [said(t("state.no_model")), link(t("common.check"), address("settings", "model"))];
  return null;
}

async function quit() {
  const connected = app.state.apps.map((one) => appName(one.id));
  if (connected.length && !(await ask({ title: t("state.quit_ask"), text: t("state.quit_text", { apps: names(connected) }), yes: t("state.quit"), danger: false }))) return;
  await run("quit", () => post("exit"));
  app.ended = "closed";
  redraw();
}
async function leaveDevice() {
  await run("sign-out", signOut);
  location.reload();
}
const showUpdate = () => {
  const { version, command, opens, url, container } = app.state.update;
  remembered.set("update-closed", version);
  redraw();
  return panel((close) => [
    h("h2", t("state.update_title", { version })),
    h("p", t(container ? "state.update_container" : !command ? "state.update_download" : opens ? "state.update_opens" : "state.update_run")),
    command && h("pre.command", h("code", command)),
    h("div.actions",
      link(t("state.update_notes"), url),
      button(t("common.close"), { kind: command ? "text" : "main", onclick: () => close() }),
      command && button(t("common.copy"), { kind: "main", onclick: () => { close(); copy(command); } })),
  ]);
};
function moreItems() {
  const { status, update, remote, headless, container } = app.state;
  return [
    ["running", "starting"].includes(status) && { text: t("state.pause"), run: pause },
    update && { text: t("state.update_to", { version: update.version }), run: showUpdate },
    remote ? { text: t("state.sign_out"), run: leaveDevice } : token && !headless && !container && { text: t("state.quit"), run: quit },
  ];
}

/* ---- The parts ---- */

const fresh = () => (app.chats?.requests.length || 0) + (app.chats?.chats[0]?.new || 0);
const place = (id) => {
  const count = id === at.view.id ? 0 : id === "chats" ? fresh() : id === "settings" ? app.state.attention : 0;
  return h("a.place", { key: id, href: address(id), "aria-current": at.view.id === id ? "page" : undefined }, t(`${id}.title`), count > 0 && h("i", { "aria-label": t(id === "chats" ? "common.new_lines" : "state.attention", { n: count }) }, count));
};

function top(view, content) {
  const { update } = app.state;
  return [
    content.full ? content.steps : [h("nav", { "aria-label": t("common.navigation") }, PLACES.map(place)), h("strong.where", t(`${view.id}.title`))],
    h("div.end", { key: "end" }, h("div.state", { role: "status" }, !content.full && stateLine()),
      more(moreItems(), { id: "more", dot: update && remembered.get("update-closed") !== update.version })),
  ];
}

// On a phone the top bar makes room for the open entry; there its head says so.
const lost = () => !app.online && h("p.lost", t(offline()));
function head(content, side) {
  if (!content.title || content.full) return null;
  return [
    h("a.b-icon.back", { href: address(at.view.id, ...at.rest.slice(0, -1)), "aria-label": t("common.back"), title: t("common.back") }, icon("back")),
    h("div.what", h("h1", content.title), lost(), content.line && h("p", content.line)),
    content.actions,
    side.length > 0 && button(icon("details"), { kind: "icon", id: "details-open", label: t("common.details"), "aria-expanded": asideOpen, onclick: (event) => toggleAside(event.currentTarget) }),
    more(content.items || [], { id: "head-more" }),
  ];
}

function toggleAside(from) {
  asideOpen = !asideOpen;
  asideFrom = asideOpen ? from : null;
  redraw();
  if (asideOpen) requestAnimationFrame(() => $("#details").focus());
}
function closeAside() {
  const from = asideFrom;
  asideOpen = false;
  redraw();
  from?.focus();
}

// The rows of a list are one stop of the Tab key; the arrow keys go from one to the next.
function rove(list) {
  const rows = list.flat(Infinity).filter((one) => one?.tag === "a.row");
  const stop = rows.find((one) => one.props["aria-current"]) || rows[0];
  for (const one of rows) one.props.tabindex = one === stop ? "0" : "-1";
  return list;
}

function windowButtons() {
  if (!app.frame.frameless) return null;
  const act = async (action) => {
    app.frame = await windowDo(action);
    redraw();
  };
  const one = (action, name) => button(icon(name), { kind: "window", label: t(`state.window_${action}`), onclick: () => act(action).catch(() => tell(t("state.window_failed"), { bad: true })) });
  return [one("minimize", "minimize"), app.frame.maximized ? one("restore", "restore") : one("maximize", "maximize"), one("close", "close")];
}

/* ---- Colour, title, classes ---- */

function wear(classes) {
  const { frameless, maximized } = app.frame;
  for (const [name, on] of Object.entries({ framed: frameless, maximized: frameless && maximized, ...classes })) document.body.classList.toggle(name, Boolean(on));
}
function dress(content) {
  const { state, catalog } = app;
  const root = document.documentElement;
  const whose = state.avatar === "own" ? character(state.character) : character(state.avatar);
  const colour = (content.colourOf ? character(content.colourOf) : whose)?.ink || catalog.look.ink;
  if (root.style.getPropertyValue("--voice") !== colour) root.style.setProperty("--voice", colour);
  const count = fresh();
  document.title = `${count ? `(${count}) ` : ""}${characterName() ? `${characterName()} - ` : ""}personagent`;
  wear({ deep: at.rest.length > 0, full: content.full, lined: content.line, aside: asideOpen, stands: content.stand || content.mood === "wave" });
}

// Before the first view and after the end: one sentence, in a window that can be moved and closed.
function drawBare(...inside) {
  document.title = "personagent";
  for (const id of ["#top", "#tabs", "#list", "#head", "#foot", "#save", "#details", "#figure"]) draw($(id));
  document.body.className = "full";
  wear();
  draw($("#window"), windowButtons());
  draw($("#body"), h("div.empty", inside));
}
function drawEnd() {
  closeAll();
  dismiss();
  drawBare(h("h2", { role: "alert" }, t(`state.ended_${app.ended}`)), h("p", t(`state.ended_${app.ended}_text`)));
}
const drawStart = () => drawBare(h("p.late", { role: "status" }, t(app.online ? "state.starting" : offline())));

// What had the focus is gone with the last address: it goes to what is read now.
function keepFocus() {
  const now = document.activeElement;
  if (now !== document.body && now.checkVisibility({ visibilityProperty: true })) return;
  (entrySeen() ? $("#body") : $("#list a.row[tabindex='0']"))?.focus({ preventScroll: true });
}

export function drawShell() {
  if (app.ended) return drawEnd();
  // Also after "Start over", in whatever view it was asked for.
  if (app.state?.status === "setup" && at.view && at.view.id !== "setup") return jump("setup");
  if (!at.view) return drawStart();
  const { view } = at;
  const content = view.draw();
  const side = content.side || [];
  const list = $("#list");
  const body = $("#body");
  const moved = view !== shown.view || (content.key || "") !== shown.key;
  if (view !== shown.view) {
    if (shown.view) scrolls[shown.view.id] = list.scrollTop;
    clear(list);
  }
  if (moved) {
    asideOpen = false;
    for (const id of ["#head", "#body", "#foot", "#details"]) clear($(id));
  }
  const held = document.activeElement !== document.body && (document.activeElement.closest("#details") || body);
  dress(content);
  draw($("#top"), top(view, content));
  draw($("#tabs"), PLACES.map(place));
  draw($("#window"), windowButtons());
  draw(list, rove([content.list || []]));
  draw($("#head"), head(content, side));
  draw(body, content.full || content.body);
  draw($("#foot"), content.foot);
  draw($("#save"), view.saves && saveBar());
  settle();
  draw($("#details"), asideOpen && h("div.close", { key: "close" }, button(icon("close"), { kind: "icon", label: t("common.close"), onclick: closeAside })), side);
  draw($("#figure"), figure(content.stand, content.mood));
  redrawDialog();
  if (view !== shown.view) list.scrollTop = scrolls[view.id] || 0;
  if (moved) {
    if (!$(".thread", body)) body.scrollTop = 0;
    Object.assign(shown, { view, key: content.key || "" });
  }
  if (shown.hash !== at.hash) {
    if (shown.hash) keepFocus();
    shown.hash = at.hash;
  } else if (held && document.activeElement === document.body) held.focus({ preventScroll: true });
}

export function listenForKeys() {
  addEventListener("keydown", (event) => {
    if (event.key === "Escape" && asideOpen && !$("#dialog").open) closeAside();
    // Ctrl+F finds in the list, where it can be searched; elsewhere it is the browser's.
    if (event.key.toLowerCase() === "f" && (event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey && $("#search")) {
      event.preventDefault();
      $("#search").focus();
      $("#search").select();
    }
  });
  $("#list").addEventListener("keydown", (event) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    const rows = [...$("#list").querySelectorAll("a.row")];
    const from = rows.indexOf(document.activeElement);
    if (!step || (from < 0 && event.target.id !== "search")) return;
    event.preventDefault();
    const next = rows[from + (from < 0 ? 1 : step)];
    if (next) next.focus();
    else if (from === 0) $("#search")?.focus();
  });
  // The space beside the open details closes them.
  $("#middle").addEventListener("pointerdown", (event) => asideOpen && !event.target.closest("#details-open") && closeAside());
  $("#body").addEventListener("scroll", () => $("#head").classList.toggle("lifted", $("#body").scrollTop > 0), { passive: true });
}
