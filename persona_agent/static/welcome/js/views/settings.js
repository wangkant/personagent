// Settings: five sections, each in a file of its own. The bar below saves what was changed, together with what was
// changed under Character; what acts at once is a button with a verb or a switch that answers by itself.
import { row } from "../controls.js";
import { t } from "../i18n.js";
import { address } from "../router.js";
import { loaded, loadSettings, mayLeave, settingsForm } from "../settings.js";
import { app } from "../store.js";
import { access } from "./settings-access.js";
import { data } from "./settings-data.js";
import { general } from "./settings-general.js";
import { model } from "./settings-model.js";
import { replies } from "./settings-replies.js";

// A section is {draw(), load?, poll?, items?}.
const SECTIONS = { model, replies, access, general, data };
let shown = "model";
// The section whose first answer has not come yet: it is asked again with every poll.
let due = "";
async function load() {
  const section = due = shown;
  await Promise.all([loadSettings(), SECTIONS[section].load?.()]);
  if (due === section) due = "";
}

export const settings = {
  id: "settings",
  saves: true,
  enter([id]) {
    shown = SECTIONS[id] ? id : "model";
    load().catch(() => {});
  },
  poll: () => (due ? load() : SECTIONS[shown].poll?.()),
  leave: (next) => next.saves || mayLeave(),
  draw: () => ({
    key: shown, title: t(`settings.${shown}`), items: loaded() ? SECTIONS[shown].items?.() : [],
    list: Object.keys(SECTIONS).map((id) => row({
      key: id, href: address("settings", id), name: t(`settings.${id}`), current: id === shown,
      count: id === "general" ? app.state.attention : 0, counted: "state.attention" })),
    body: settingsForm(SECTIONS[shown].draw),
  }),
};
