// Replies: how they look, and the clock the character lives by.
import { field, fold, select, toggle } from "../controls.js";
import { h } from "../dom.js";
import { t, why } from "../i18n.js";
import { bind, change, place, refused, setting } from "../settings.js";

place("#/settings/replies", "style", "style.emoji", "style.maxChars", "style.charsets", "speaks.tz");

// Whole hours, and the places that keep others.
const ZONES = [...Array.from({ length: 27 }, (_, i) => i - 12), -9.5, -3.5, 3.5, 4.5, 5.5, 5.75, 6.5, 9.5, 10.5, 12.75].sort((a, b) => a - b);
const utc = (hours) => {
  const minutes = Math.round(Math.abs(hours) * 60);
  return `UTC${hours < 0 ? "−" : "+"}${Math.floor(minutes / 60)}${minutes % 60 ? `:${minutes % 60}` : ""}`;
};
function timeZone() {
  const now = setting("speaks.tz");
  const known = now === "" || ZONES.includes(Number(now));
  return select({
    id: "speaks.tz", label: t("settings.time_zone"), value: known && now !== "" ? Number(now) : now, error: refused("speaks.tz"), note: t("settings.time_zone_note"),
    options: [["", t("settings.time_zone_auto", { zone: utc(setting("speaks.tzAuto")) })], !known && [now, now], ...ZONES.map((hours) => [hours, utc(hours)])].filter(Boolean),
    onpick: (value) => change("speaks.tz", value),
  });
}

const CHARSETS = ["ellipsis", "music", "arrows"];
function sign(name) {
  const now = setting("style.charsets");
  return toggle({ id: `style.${name}`, label: t(`settings.${name}`), on: now.includes(name),
    onpick: (on) => change("style.charsets", CHARSETS.filter((one) => (one === name ? on : now.includes(one)))) });
}

export const replies = {
  draw() {
    const [min, max] = [setting("style.min"), setting("style.max")];
    const broken = refused("style") || (setting("style.broken") && why(setting("style.broken")));
    return [
      broken && h("p.wrong", { key: "style", id: "style", tabindex: "-1" }, broken),
      toggle({ id: "style.emoji", label: t("settings.emoji"), on: setting("style.emoji"), onpick: (on) => change("style.emoji", on) }),
      field({ ...bind("style.maxChars"), value: String(setting("style.maxChars") ?? ""), label: t("settings.length"), type: "number", inputmode: "numeric", min, max, placeholder: max, class: "short",
        note: t("settings.length_note", { min, max }), error: refused("style.maxChars") && t("settings.length_wrong", { min, max }),
        oninput: (event) => change("style.maxChars", event.target.value === "" ? null : Number(event.target.value)) }),
      timeZone(),
      fold("replies-more", t("settings.symbols"), CHARSETS.map(sign)),
    ];
  },
};
