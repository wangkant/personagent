// Model: the service that answers and whether it does; folded, what few need besides.
import { get, post } from "../api.js";
import { button, busy, copy, field, fold, line, link, run, secret, select, tell, toggle } from "../controls.js";
import { h } from "../dom.js";
import { comma, language, number, pick, t } from "../i18n.js";
import { bind, bindChoice, change, edited, loadSettings, place, setting, stored } from "../settings.js";
import { app, setState } from "../store.js";
import { pickOne } from "./settings-pick.js";
import { signIn } from "./settings-signin.js";
import { check, deeds, health, loadHealth, loadRuntime, runtime, verdict, watchHealth } from "./settings-state.js";

place("#/settings/model", "model.provider", "model.baseUrl", "model.model", "model.key", "judge.model", "backup.model", "backup.baseUrl", "backup.key",
  "vision.enabled", "vision.model", "vision.baseUrl", "vision.key", "search.key");

const service = () => app.catalog.providers.find((one) => one.id === setting("model.provider"));
const touched = () => ["provider", "baseUrl", "model", "key"].some((name) => edited(`model.${name}`));

function pickService(id) {
  change("model.provider", id);
  const { baseUrl, model } = edited("model.provider") ? service() : stored("model");
  change("model.baseUrl", baseUrl);
  change("model.model", model);
  // A key that was typed is one of the service before.
  change("model.key", stored("model.key"));
}

// Another service or address needs a key of its own.
const moved = () => edited("model.provider") || edited("model.baseUrl");
const mainKey = () => {
  const { id, keyUrl } = service();
  const saved = setting("model.key") && !moved();
  return key("model.key", t("settings.key"), {
    ...(moved() && { hint: "" }),
    note: keyUrl && [id === "openrouter" && !saved && button(t("settings.signin"), { id: "signin", onclick: enterOpenRouter }), link(t("settings.get_key"), keyUrl)],
  });
};
// The server shows the beginning too; the end is enough to tell one from another.
const key = (name, label, rest) =>
  secret({
    ...bind(name), label, value: edited(name) ? setting(name) ?? "" : undefined, hint: setting(name) === null ? "" : stored(name).slice(-4),
    oninput: (event) => change(name, event.target.value || stored(name)), ...rest,
  });

async function enterOpenRouter() {
  const model = Object.fromEntries(["provider", "baseUrl", "model"].map((name) => [name, setting(`model.${name}`)]));
  if (!(await run("signin", () => signIn(model)))) return;
  await loadSettings();
  // What was chosen before is saved with it.
  for (const name of ["provider", "baseUrl", "model", "key"]) change(`model.${name}`, setting(`model.${name}`));
  setState(await get("state"));
}

// Only the saved service is asked for its models.
const listed = () => !moved() && !edited("model.key");
const choose = (name) => async () => {
  const { models } = await get("models");
  if (!models?.length) return tell(t("settings.models_none"));
  const items = models.map(({ id, free }) => ({ id, name: id, note: free && t("settings.free") }));
  pickOne({ title: t("settings.choose_model"), items, current: setting(name), only: t("settings.free_only") }).then((id) => id && change(name, id));
};
const modelName = (name, label, { from = true, ...rest } = {}) =>
  field({ ...bind(name), label, ...rest, beside: from && listed() && button(t("settings.choose"), { id: `choose-${name}`, "aria-label": `${t("settings.choose")}: ${label}`, run: choose(name) }) });

function connection() {
  const found = health?.last && verdict(health.last);
  const state = touched() ? { text: t("settings.test_on_save") }
    : busy("check") ? { text: t("settings.testing") }
    : found?.model ? found
    : app.state.modelUnreachable ? { text: t("settings.verdict_silent"), bad: true }
    : found && { text: t("settings.model_ok") };
  return line(t("settings.connection"), deeds(state, !touched() && button(t("settings.test"), { id: "check", onclick: check })));
}

const backup = () => {
  const own = setting("backup.baseUrl");
  return [
    modelName("backup.model", t("settings.backup_model"), { from: !own, placeholder: t("settings.none"), note: t("settings.backup_model_note") }),
    setting("backup.model") && field({ ...bind("backup.baseUrl"), label: t("settings.backup_address"), type: "url", placeholder: t("settings.same") }),
    setting("backup.model") && own && key("backup.key", t("settings.backup_key")),
  ];
};
const pictures = () => {
  const on = setting("vision.enabled");
  const same = setting("vision.sameAsChat");
  return [
    toggle({ id: "vision.enabled", label: t("settings.pictures"), on, onpick: (now) => change("vision.enabled", now) }),
    on && modelName("vision.model", t("settings.picture_model"), { from: same, placeholder: setting("model.provider") === "bailian" ? "qwen-vl-max" : "" }),
    on && toggle({ id: "vision.sameAsChat", label: t("settings.picture_same"), on: same, onpick: (now) => change("vision.sameAsChat", now) }),
    on && !same && field({ ...bind("vision.baseUrl"), label: t("settings.picture_address"), type: "url" }),
    on && !same && key("vision.key", t("settings.picture_key")),
  ];
};

const money = (cost) =>
  cost === null ? t("settings.usage_unknown") : new Intl.NumberFormat(language(), { style: "currency", currency: "USD", ...(cost < 1 && { maximumSignificantDigits: 2 }) }).format(cost);
function usage() {
  const { today, week, todayPurposes } = runtime.usage;
  if (!week.calls) return h("p.note", t("settings.usage_none"));
  const row = (label, { calls, tokens, cost }) => h("tr", h("th", { scope: "row" }, label), h("td", number(calls)), h("td", number(tokens)), h("td", money(cost)));
  return [
    h("table.usage",
      h("thead", h("tr", h("td"), ["calls", "tokens", "cost"].map((name) => h("th", { scope: "col" }, t(`settings.usage_${name}`))))),
      h("tbody", row(t("settings.usage_today"), today), row(t("settings.usage_week"), week))),
    today.calls > 0 && h("p.note", t("settings.usage_by", { list: comma(...Object.entries(todayPurposes).map(([what, calls]) => `${t(`settings.use_${what}`)} ${number(calls)}`)) })),
  ];
}

export const model = {
  load: () => Promise.all([loadHealth(), loadRuntime()]),
  poll: watchHealth,
  items() {
    const saved = setting("model.key") && !edited("model.key") && !moved();
    return [
      saved && setting("model.provider") === "openrouter" && { text: t("settings.signin"), run: enterOpenRouter },
      saved && !app.state.remote && setting("model.provider") !== "ollama" && { text: t("settings.copy_key"), run: () => run("copy-key", async () => copy((await post("key")).apiKey)) },
    ];
  },
  draw() {
    const { id, baseUrl, model: usual, note } = service();
    const address = field({ ...bind("model.baseUrl"), label: t("settings.address"), type: "url" });
    return [
      // What OpenRouter says of itself is about its free models only.
      select({ ...bindChoice("model.provider"), label: t("settings.service"), options: app.catalog.providers.map((one) => [one.id, pick(one.name)]), onpick: pickService,
        note: (id !== "openrouter" || setting("model.model") === usual) && pick(note) }),
      !baseUrl && address,
      id !== "ollama" && mainKey(),
      modelName("model.model", t("settings.model")),
      connection(),
      fold("model-more", t("common.more_options"),
        baseUrl && address,
        modelName("judge.model", t("settings.quick_model"), { placeholder: t("settings.same"), note: t("settings.quick_model_note") }),
        backup(), pictures(),
        key("search.key", t("settings.search_key"), { note: t("settings.search_key_note"), onremove: () => change("search.key", null) })),
      runtime && fold("model-usage", t("settings.usage"), h("div", usage())),
    ];
  },
};
