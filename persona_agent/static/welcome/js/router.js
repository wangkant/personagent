// Addresses: #/chats/<id>, #/people/<id>, #/character/<section>, #/apps/<id>, #/settings/<section>. Back and Forward
// work by themselves. A view without a rest shows its list on a phone and its first entry where there is room.
import { redraw } from "./store.js";

const views = new Map();
export const at = { view: null, rest: [], hash: "" };
export const register = (list) => list.forEach((view) => views.set(view.id, view));

export const address = (...parts) =>
  `#/${parts.filter(Boolean).map((part) => encodeURIComponent(part).replaceAll("%3A", ":")).join("/")}`;
// On a phone the list and the open entry stand one after the other: false while only the list is seen.
const narrow = matchMedia("(max-width: 820px)");
export const entrySeen = () => !narrow.matches || at.rest.length > 0;
export const go = (...parts) => (location.hash = address(...parts));
// To an address that is not one of the reader's steps: Back does not come by it, and the open view is not asked.
export function jump(...parts) {
  history.replaceState(null, "", address(...parts));
  at.view = null;
  follow();
}

export async function follow() {
  const [id, ...rest] = location.hash.slice(2).split("/").filter(Boolean).map(decodeURIComponent);
  const view = views.get(id) || views.get("chats");
  if (at.view && at.view !== view && (await at.view.leave?.(view)) === false) {
    history.replaceState(null, "", at.hash);
    return;
  }
  Object.assign(at, { view, rest, hash: location.hash });
  view.enter(rest);
  redraw();
}
