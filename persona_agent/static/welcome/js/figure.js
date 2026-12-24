// The character's figure at the foot of the right column. The view says what it does: "look", "talk", "wave", or
// nothing; paused or stopped it sleeps.
import { file } from "./api.js";
import { h } from "./dom.js";
import { app, redraw } from "./store.js";

const POSES = {
  lean: { rest: "peek", blink: "peek_blink", look: "peek_look", talk: "peek_talk" },
  stand: { rest: "rest", blink: "blink", look: "rest", talk: "talk", wave: "wave1", wave2: "wave2" },
};
const calm = matchMedia("(prefers-reduced-motion: reduce)");

export const character = (id) => app.catalog.characters.find((one) => one.id === id);
const poseUrl = (id, pose) => `/assets/figures/${id}/${character(id).figure[pose] ? pose : "rest"}.webp`;
// The picture for a list or a row of characters: h("img", ...), or null where there is none.
export function portrait(id, pose = "rest") {
  const figure = character(id)?.figure;
  if (!figure) return null;
  const [width, height] = figure[pose] || figure.rest;
  return h("img", { key: `${id}-${pose}`, src: poseUrl(id, pose), width, height, alt: "" });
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
  app.state.avatar === "own" ? ownPicture() && h("img.own", { src: ownPicture(), alt: "" }) : portrait(app.state.avatar, "peek");

let eyes = false;
setInterval(() => {
  if (calm.matches || document.hidden || !app.state) return;
  eyes = true;
  redraw();
  setTimeout(() => { eyes = false; redraw(); }, 160);
}, 6400);
let hand = false;
setInterval(() => {
  if (calm.matches || document.hidden || waving !== true) return;
  hand = !hand;
  redraw();
}, 520);
let waving = false;

export function figure(standing, mood) {
  const id = app.state.avatar;
  if (id === "own") return ownPicture() && h("img.own", { src: ownPicture(), alt: "" });
  const sizes = character(id)?.figure;
  if (!sizes) return null;
  const asleep = ["paused", "stopped"].includes(app.state.status);
  waving = !asleep && mood === "wave" && Boolean(sizes.wave1);
  if (asleep) return h("div.lean", { key: `${id}-asleep`, "aria-hidden": "true" }, h("img.on", { src: poseUrl(id, "asleep"), width: sizes.asleep[0], height: sizes.asleep[1], alt: "" }));
  const poses = POSES[standing || waving ? "stand" : "lean"];
  const now = waving ? (hand && sizes.wave2 ? "wave2" : "wave") : mood || (eyes ? "blink" : "rest");
  const wanted = poses[now] || poses.rest;
  const used = [...new Set([...Object.values(poses).filter((pose) => !pose.startsWith("wave") || waving)])].filter((pose) => sizes[pose]);
  const shown = used.includes(wanted) ? wanted : used[0];
  return h(standing || waving ? "div.stand" : "div.lean", { key: id, "aria-hidden": "true" },
    used.map((pose) => h("img", { key: pose, class: pose === shown && "on", src: poseUrl(id, pose), width: sizes[pose][0], height: sizes[pose][1], alt: "" })));
}
