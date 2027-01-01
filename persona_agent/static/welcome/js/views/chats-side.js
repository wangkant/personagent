// The right column beside a chat: what has been going on, who is there, what the character remembers from it.
import { h } from "../dom.js";
import { few, isUnfolded, link, unfold } from "../controls.js";
import { date, period, t } from "../i18n.js";
import { memory } from "../memory.js";
import { address } from "../router.js";
import { redraw } from "../store.js";
import { personIn, personName } from "./people-names.js";
import { fact, happened, kept, newest, removed, standing, summary } from "./remembered.js";

// Summaries that do not fit; measured, since it depends on the script and the width.
const long = new Set();
const measure = (id) => (node) => {
  if (long.has(id) || node.scrollHeight <= node.clientHeight + 1) return;
  long.add(id);
  redraw();
};

function story(id, about) {
  const key = `story ${id}`;
  const { story: now, earlier } = about;
  return now && h("section", { key: "story" }, h("h2", t("chats.summary")),
    kept(summary(now), { tag: "div", class: !isUnfolded(key) && "clamp", after: measure(now.id + now.text), title: period(now.since, now.at) }),
    isUnfolded(key) && earlier.map((one) => [h("small", { key: `date ${one.id}` }, date(one.at)), kept(summary(one), { tag: "div" })]),
    (long.has(now.id + now.text) || earlier.length > 0) && unfold(key));
}

const members = (id, about) => about.members.length > 0 && h("section", { key: "members" }, h("h2", t("chats.members")),
  few(`members ${id}`, about.members.map((one) =>
    h("li", { key: one.id }, h("a.plain", { href: address("people", one.id || "you") }, personName(one)))), { count: 5 }));

// What belongs to nobody in particular; the rest stands under the person.
function group(id, about) {
  const items = newest([...about.notes.map(fact), ...about.events.map(happened)]);
  const gone = memory && removed((one) => one.conv === id && one.person === null && one.kind !== "self");
  return [
    items.length > 0 && h("section", { key: "notes" }, h("h2", t("chats.remembered")), few(`notes ${id}`, items.map((item) => kept(item)))),
    about.bond && h("section", { key: "bond" }, h("h2", t("people.bond")), kept(standing(about.bond), { tag: "div" })),
    members(id, about),
    gone && h("section", { key: "removed" }, gone),
  ];
}
function person(id, uid, about) {
  const one = personIn(uid);
  if (!one?.notes.length) return null;
  const more = one.notes.length > 3 || about.events.length > 0;
  return h("section", { key: "notes" }, h("h2", t(uid ? "chats.remembered" : "chats.about_you")),
    h("ul", newest(one.notes.map(fact)).slice(0, 3).map((item) => kept(item))),
    more && link(t("common.show_all"), address("people", uid || "you")));
}

// null until it was read.
export const side = (id, about) => about
  ? [story(id, about), about.kind === "group" ? group(id, about) : person(id, about.person, about)].flat(2).filter(Boolean) : null;
