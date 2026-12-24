// What more than one view says in the same way.
import { brackets, pick, t } from "../i18n.js";
import { catalogApp } from "../store.js";

export const appName = (kind) => (catalogApp(kind) ? pick(catalogApp(kind).name) : kind);
// "private:telegram:9001" -> "9001", "matrix:!kitchen:example.org" -> "!kitchen:example.org".
export const idOf = (id) => id.replace(/^private:/, "").replace(/^[^:]*:/, "");
// A number alone is one of QQ.
export const appOf = (id) => id.replace(/^private:/, "").match(/^([^:]+):/)?.[1] || "QQ";
// Who or what has no name: the app and the end of the ID.
export const nameOf = ({ id, name }) => name.trim() || brackets(appName(appOf(id)), idOf(id).slice(-6));
// "Private chat on Telegram", "Discord group, 5 people".
export const whereabouts = (kindOfApp, { kind, members }) =>
  t(kind === "dm" ? "chats.dm_in" : members ? "chats.group_in" : "chats.group_of", { app: appName(kindOfApp), n: members });
