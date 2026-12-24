import { get, windowState } from "./api.js";
import { closeAll, drawNote, listenForMenus, listenForNotes } from "./controls.js";
import { useLanguage, wantedLanguage } from "./i18n.js";
import { live, loadChats, loadState } from "./live.js";
import { address, follow, register } from "./router.js";
import { unsaved } from "./settings.js";
import { drawShell, listenForKeys } from "./shell.js";
import { app, frameKey, onDraw, redraw } from "./store.js";
import { listenForScroll } from "./thread.js";
import { apps } from "./views/apps.js";
import { character } from "./views/character.js";
import { listenForDrops } from "./views/chat-own.js";
import { chats } from "./views/chats.js";
import { people } from "./views/people.js";
import { settings } from "./views/settings.js";
import { setup } from "./views/setup.js";

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

async function askWindow() {
  app.frame = await windowState().catch(() => app.frame);
  redraw();
}
// Maximizing, restoring and snapping all change the size: ask how the window stands.
let resized = 0;
function watchWindow() {
  askWindow();
  addEventListener("resize", () => {
    clearTimeout(resized);
    resized = setTimeout(askWindow, 150);
  });
}

// A file dropped where none is taken would open in place of the page.
function refuseDrops() {
  for (const name of ["dragover", "drop"])
    addEventListener(name, (event) => {
      if (event.defaultPrevented || !event.dataTransfer.types.includes("Files")) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "none";
    });
}

async function start() {
  register([chats, people, character, apps, settings, setup]);
  // The program may still be starting behind the window.
  while (!(app.state && app.catalog) && !app.ended) {
    try {
      await useLanguage(wantedLanguage());
      onDraw(drawShell);
      redraw();
      [app.catalog] = await Promise.all([app.catalog || get("catalog"), loadState()]);
    } catch (error) {
      if (error.code !== "offline") console.error(error);
      await sleep(1000);
    }
  }
  if (app.ended) return drawShell();
  if (app.state.status !== "setup") await loadChats().catch(() => {});
  await useLanguage(wantedLanguage());
  addEventListener("hashchange", () => {
    closeAll();
    follow();
  });
  if (!location.hash.startsWith("#/")) history.replaceState(null, "", address(app.state.status === "setup" ? "setup" : "chats"));
  await follow();
  live();
}

listenForMenus();
listenForNotes();
listenForScroll();
listenForKeys();
listenForDrops();
refuseDrops();
addEventListener("beforeunload", (event) => unsaved() && !app.ended && event.preventDefault());
if (frameKey) watchWindow();
start().then(drawNote);
