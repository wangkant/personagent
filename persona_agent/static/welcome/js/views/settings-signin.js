// The sign-in with OpenRouter instead of a key. From another device the page of OpenRouter shows a code to enter here.
import { get, post } from "../api.js";
import { button, field, link, panel, redrawDialog, run, tell } from "../controls.js";
import { h } from "../dom.js";
import { language, t, why } from "../i18n.js";

const PACE = 1500;

// Resolves to true once the key is saved. `model`: what else is chosen but not saved yet.
export async function signIn(model) {
  let signin = await post("signin/start", { provider: "openrouter", settings: { model }, pageLang: language() });
  let code = "";
  let wrong = null;
  const goes = () => ["waiting", "verifying"].includes(signin.state);
  const send = async (event) => {
    event.preventDefault();
    wrong = null;
    await run("signin-send", async () => {
      try {
        signin = await post("signin/code", { code });
      } catch (error) {
        wrong = error;
      }
    });
    redrawDialog();
  };
  let finish = null;
  const shown = panel((close) => {
    finish = close;
    return [
      h("h2", t("settings.signin")),
      h("p", { role: "status" }, signin.error ? why(signin.error) : t(signin.state === "verifying" ? "settings.signin_verifying" : signin.byCode ? "settings.signin_by_code" : "settings.signin_waiting")),
      signin.url && goes() && link(t("settings.signin_open"), signin.url, { class: "under" }),
      h("form", { onsubmit: send },
        signin.byCode && goes() && field({ id: "signin-code", label: t("settings.signin_code"), value: code, error: wrong && why(wrong), oninput: (event) => { code = event.target.value; } }),
        h("div.actions",
          button(t(goes() ? "common.cancel" : "common.close"), { onclick: () => close() }),
          signin.byCode && goes() && button(t("common.continue"), { kind: "main", id: "signin-send", type: "submit" }))),
    ];
  });
  let open = true;
  shown.then(() => { open = false; });
  while (open && goes()) {
    await new Promise((done) => setTimeout(done, PACE));
    const now = open && (await get("signin").catch(() => null));
    // Another window began one of its own.
    if (now) signin = now.id === signin.id ? now : { ...signin, state: "failed", error: "signin_link_invalid" };
    redrawDialog();
  }
  if (signin.state === "done") {
    finish();
    tell(t("settings.signin_done"));
    return true;
  }
  await shown;
  if (goes()) await post("signin/cancel");
  return false;
}
