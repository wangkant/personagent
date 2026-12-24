// What was chosen in the first run and what was refused. The choices outlive a reload; what is `held` does not.
import { redraw } from "../store.js";

const KEPT = "personagent-setup";
const START = {
  step: "language", character: "deepseek", name: null, you: "", idea: "", card: null,
  way: "", provider: "", models: {}, addresses: {}, local: "",
  // The address of a sign-in under way; true once the server has the settings but not yet the character of one's own.
  signing: "", saved: false,
};
export const chosen = { ...START, ...JSON.parse(sessionStorage.getItem(KEPT) || "{}") };
// Typed keys by service, the code of a sign-in, the character card as a file and its picture.
const nothing = () => ({ keys: {}, visible: false, code: "", file: null, picture: "" });
export const held = nothing();
// Sentences by field; "" is for what belongs to no field.
export const wrong = {};
export const pardon = () => Object.keys(wrong).forEach((field) => delete wrong[field]);

// `field` is the one that was typed in: its refusal goes.
export function choose(fields, field = "") {
  Object.assign(chosen, fields);
  delete wrong[field];
  delete wrong[""];
  sessionStorage.setItem(KEPT, JSON.stringify(chosen));
  redraw();
}
export function forget() {
  sessionStorage.removeItem(KEPT);
  Object.assign(chosen, START);
  Object.assign(held, nothing());
  pardon();
}
