// Files that are opened and saved under Character.
import { address } from "../router.js";
import { app, frameKey } from "../store.js";

export const here = () => location.hash.startsWith(address("character", "more"));

// null when it is none.
export async function readJson(file) {
  try {
    return JSON.parse(await file.text());
  } catch {
    return null;
  }
}

// The app window saves a file only when it says so; a browser always does.
export const canSave = () => !frameKey || Boolean(app.frame.downloads);
export function saveFile(url, name) {
  Object.assign(document.createElement("a"), { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
