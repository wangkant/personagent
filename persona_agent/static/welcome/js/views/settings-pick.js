// A dialog to choose one of many. items: {id, name, note}. `only` names a switch that leaves those with a note; `own` is
// the {label, note, fits, wrong} of a field for what is not among them.
import { button, field, finder, panel, redrawDialog, roam, search, toggle } from "../controls.js";
import { h } from "../dom.js";
import { t } from "../i18n.js";

export function pickOne({ title, items, current, only, own }) {
  let sought = "";
  let marked = false;
  let typed = "";
  let wrong = false;
  return panel((close) => {
    const matches = finder(sought);
    const found = items.filter((one) => matches(one.name, one.id) && (!marked || one.note));
    const stop = Math.max(0, found.findIndex((one) => one.id === current));
    const enter = (event) => {
      event.preventDefault();
      if (own.fits(typed.trim())) return close(typed.trim());
      wrong = true;
      redrawDialog();
    };
    return [
      h("h2", title),
      h("div.find", { key: "find" },
        search({ id: "pick-search", label: t("settings.search"), value: sought, among: items.length, onfind: (text) => { sought = text; redrawDialog(); } }),
        only && items.some((one) => one.note) && toggle({ id: "pick-only", label: only, on: marked, onpick: (on) => { marked = on; redrawDialog(); } })),
      items.length > 0 && h("div.picks", { key: "picks", onkeydown: roam("button") }, found.map((one, i) =>
        h("button", { key: one.id, type: "button", tabindex: i === stop ? "0" : "-1", "aria-current": one.id === current ? "true" : undefined, onclick: () => close(one.id) },
          h("span", one.name), one.note && h("small", one.note)))),
      items.length > 0 && !found.length && h("p", { key: "none" }, t("common.nothing_found")),
      h("form", { key: "own", onsubmit: enter },
        own && field({ id: "pick-own", label: own.label, note: own.note, error: wrong && own.wrong, value: typed,
          oninput: (event) => { typed = event.target.value; wrong = false; redrawDialog(); } }),
        h("div.actions",
          button(t("common.cancel"), { onclick: () => close() }),
          own && button(t("common.add"), { kind: "main", type: "submit" }))),
    ];
  });
}
