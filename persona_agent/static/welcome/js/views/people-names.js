// How a person is called wherever they are named.
import { brackets, t } from "../i18n.js";
import { memory } from "../memory.js";
import { idOf, nameOf } from "./shared.js";

export const everybody = () => (memory ? [memory.you, ...memory.people] : []);
export const personIn = (id) => everybody().find((one) => one.id === id);

const bare = (one) => (one.id === "" ? t("common.you") : nameOf(one));
export const hasTwin = (one) => memory.people.some((other) => other.id !== one.id && one.id && other.name && other.name === one.name);
// Two people of one name are told apart by their number on the app.
export const personName = (one) => (memory && hasTwin(one) ? brackets(one.name, idOf(one.id)) : bare(one));
