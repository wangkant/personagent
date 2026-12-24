// The character's picture: a ready one's portrait, or the one somebody uploaded.
import { file } from "./api.js";
import { h } from "./dom.js";
import { app, redraw } from "./store.js";

export const character = (id) => app.catalog.characters.find((one) => one.id === id);
// h("img", ...), or null where there is none.
export function portrait(id) {
  const sizes = character(id)?.figure;
  if (!sizes) return null;
  const pose = sizes.peek ? "peek" : "rest";
  const [width, height] = sizes[pose];
  return h("img", { key: id, src: `/assets/figures/${id}/${pose}.webp`, width, height, alt: "" });
}

// The picture somebody uploaded, behind the token: fetched again when its version changes.
let own = { version: "", url: "" };
function ownPicture() {
  const version = app.state.ownAvatar;
  if (version && own.version !== version) {
    URL.revokeObjectURL(own.url);
    own = { version, url: "" };
    file(`avatar?v=${version}`).then((url) => { own.url = url; redraw(); }, () => {});
  }
  return own.url;
}
export const face = () =>
  app.state.avatar === "own" ? ownPicture() && h("img.own", { src: ownPicture(), alt: "" }) : portrait(app.state.avatar);
