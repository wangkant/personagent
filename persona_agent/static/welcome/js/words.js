// A message as people write it: links, `code`, blocks of code, and a few emoji alone shown large.
import { h } from "./dom.js";

const LINK = /https?:\/\/[^\s<>"'`\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\uff00-\uffef]+/g;
const PICTURED = /[\p{Extended_Pictographic}\p{Regional_Indicator}]/u;
const JOINTS = /[\p{Extended_Pictographic}\p{Emoji_Modifier}\p{Regional_Indicator}\u200d\ufe0f\u20e3\s]/gu;

export function onlyEmoji(text) {
  if (!PICTURED.test(text) || text.replace(JOINTS, "")) return false;
  const drawn = text.replace(/\u200d\p{Extended_Pictographic}/gu, "").match(/\p{Extended_Pictographic}|\p{Regional_Indicator}{2}/gu);
  return drawn?.length <= 3;
}

function links(text) {
  const parts = [];
  let from = 0;
  for (const found of text.matchAll(LINK)) {
    let url = found[0].replace(/[.,!?;:]+$/, "");
    if (url.endsWith(")") && !url.includes("(")) url = url.slice(0, -1);
    parts.push(text.slice(from, found.index), h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, url));
    from = found.index + url.length;
  }
  return [...parts, text.slice(from)];
}

export function words(text) {
  return text.split(/```(?:[\w+-]*\n)?([\s\S]*?)```/).map((part, i) => {
    if (i % 2) return h("pre", h("code", part.replace(/\n$/, "")));
    const plain = i ? part.replace(/^\n/, "") : part;
    return plain.split(/`([^`\n]+)`/).map((piece, k) => (k % 2 ? h("code", piece) : links(piece)));
  });
}
