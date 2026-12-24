// Character, More: what few people need. #/character/more is the page, #/character/more/card the preview of an open card.
import { $, h } from "../dom.js";
import { cardOpen, cardPage, cards, openCard } from "./character-cards.js";
import { here, readJson } from "./character-files.js";
import { importNotes, loadNotes, notes, notesReady } from "./character-notes.js";

let shown = "";

// A list of entries is a file of notes, everything else is read as a card.
async function open(file) {
  const data = /\.json$/i.test(file.name) && (await readJson(file));
  if (data && (Array.isArray(data) || data.entries) && notesReady()) importNotes(file);
  else openCard(file);
}

/* ---- A file dropped anywhere on the page ---- */

const taken = (event) => here() && event.dataTransfer.types.includes("Files");
const light = (on) => document.body.classList.toggle("dropping", on);
addEventListener("dragover", (event) => {
  if (!taken(event)) return;
  event.preventDefault();
  light(!$("#dialog").open);
});
// Without a target the pointer has left the window.
addEventListener("dragleave", (event) => event.relatedTarget || light(false));
addEventListener("drop", (event) => {
  if (!taken(event)) return;
  event.preventDefault();
  light(false);
  // What is being asked or written goes first.
  if (!$("#dialog").open) open(event.dataTransfer.files[0]);
});

export const more = {
  enter([id = ""]) {
    shown = id;
    loadNotes();
  },
  draw: () => (shown === "card" && cardOpen() ? cardPage() : { key: "more", body: h("div.files", { key: "files" }, cards(), notes()) }),
};
