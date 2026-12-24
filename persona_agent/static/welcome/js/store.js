// What every part of the page shares: the state of the server, the list of chats, the catalogue, and what the page
// keeps for itself.
import { post } from "./api.js";

const fragment = new URLSearchParams(location.hash.slice(1));
// Its own names, so that they can stand in the address before the first view does.
function handed(name, key) {
  const value = fragment.get(name) || sessionStorage.getItem(key) || "";
  if (fragment.has(name)) sessionStorage.setItem(key, value);
  return value;
}
export const token = handed("token", "personagent-setup-token");
// Only the page inside the app window is given this one: with it the page draws the window's buttons.
export const frameKey = handed("frame", "personagent-frame");
if (fragment.has("token") || fragment.has("frame")) history.replaceState(null, "", location.pathname);

export const app = {
  // GET /api/state, GET /api/catalog, GET /api/chats; null until the first answer.
  state: null,
  catalog: null,
  chats: null,
  // False while the server gives no answer.
  online: true,
  // "closed" after Quit, "refused" when the address of this page is no longer valid.
  ended: "",
  // {frameless, maximized} of the app window.
  frame: { frameless: false, maximized: false },
};

// The answer of every call that changes settings, apps or start and stop.
export function setState(state) {
  app.state = state;
  redraw();
}
export const characterName = () => app.state?.name || "";
export const catalogApp = (kind) => app.catalog.platforms.find((one) => one.id === kind);

// Nothing is drawn before the words are there.
let drawing = () => {};
let waiting = false;
export const onDraw = (fn) => (drawing = fn);
export const drawNow = () => drawing();
// As often as anything asks: the page is drawn once.
export function redraw() {
  if (waiting) return;
  waiting = true;
  queueMicrotask(() => {
    waiting = false;
    drawing();
  });
}

// What the page remembers: with the home on this computer, where the address of the page and with it the storage of
// the browser change at every start; in the browser alone on another device.
export const remembered = {
  get(name) {
    if (token && app.state?.page?.[name]) return app.state.page[name];
    return localStorage.getItem(`personagent-${name}`) || "";
  },
  set(name, value) {
    localStorage.setItem(`personagent-${name}`, value);
    if (!token || !app.state || (app.state.page[name] || "") === value) return;
    app.state.page[name] = value;
    post("page", { [name]: value }).catch(() => {});
  },
};
