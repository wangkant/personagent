// Every call to the server. A refusal is thrown as Refusal {code, field, status, data}; no answer at all has the code
// "offline" and shows in the top bar by itself.
import { app, frameKey, redraw, token } from "./store.js";

export class Refusal extends Error {
  constructor(code, field = "", status = 0, data = {}) {
    super(code);
    Object.assign(this, { code, field, status, data });
  }
}

// A page without a token asks as a signed-in device; a request from another site cannot add this header.
const proof = () => (token ? { "X-Personagent-Setup-Token": token } : { "X-Personagent-Session": "1" });

function connected(yes) {
  if (app.online === yes) return;
  app.online = yes;
  redraw();
}

async function call(path, options = {}) {
  let response;
  try {
    response = await fetch(path, { credentials: "same-origin", ...options, headers: { ...proof(), ...options.headers } });
  } catch {
    connected(false);
    throw new Refusal("offline");
  }
  connected(true);
  if (response.ok) return response;
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && !token) {
    // The server now gives the sign-in page here, which says why. What was being written waits in the session storage.
    sessionStorage.setItem("personagent-signin-ended", "yes");
    location.reload();
    await new Promise(() => {});
  }
  if (data.error === "forbidden") {
    app.ended = "refused";
    redraw();
  }
  throw new Refusal(data.error || "generic", data.field, response.status, data);
}

const JSON_TYPE = { "Content-Type": "application/json" };
const query = (fields) => {
  const text = new URLSearchParams(Object.entries(fields).filter(([, value]) => value !== undefined && value !== "" && value !== null));
  return text.size ? `?${text}` : "";
};

// get("chats/messages", { id, after }), post("chats/seen", { id, seq }).
export const get = async (path, fields = {}) =>
  (await call(`/api/${path}${query(fields)}`, { signal: AbortSignal.timeout(30000) })).json();
export const post = async (path, payload = {}) =>
  (await call(`/api/${path}`, { method: "POST", headers: JSON_TYPE, body: JSON.stringify(payload) })).json();
// A file's bytes as they are.
export const upload = async (path, blob) =>
  (await call(`/api/${path}`, { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: blob })).json();
// A picture or file behind the token, as an address for <img> or a download. Whoever asked gives it back with URL.revokeObjectURL.
export const file = async (path) => URL.createObjectURL(await (await call(`/api/${path}`)).blob());

const framed = () => ({ "X-Personagent-Window": frameKey });
export const windowState = async () => (await call("/api/window", { headers: framed() })).json();
export const windowDo = async (action) =>
  (await call("/api/window", { method: "POST", headers: { ...JSON_TYPE, ...framed() }, body: JSON.stringify({ action }) })).json();
export const signOut = () => call("/auth/signout", { method: "POST", headers: JSON_TYPE, body: "{}" });
export const asset = async (path) => (await call(`/assets/${path}`)).json();
