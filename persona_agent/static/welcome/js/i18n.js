// The words of the page. i18n/<code>.json holds {"strings", "catalog"}; a key is <view>.<name>. What a language lacks
// shows in English.
import { asset } from "./api.js";
import { app, characterName, remembered } from "./store.js";

export const LANGUAGES = {
  en: "English", zh: "简体中文", "zh-TW": "繁體中文", ja: "日本語", ko: "한국어",
  es: "Español", fr: "Français", de: "Deutsch", "pt-BR": "Português (Brasil)", ru: "Русский",
};
const tables = {};
let lang = "en";
let locale = "en";

export const language = () => lang;

// Among the languages of the browser the first one the page speaks.
function browsers() {
  for (const tag of navigator.languages) {
    if (/^zh-(tw|hk|mo|hant)/i.test(tag)) return "zh-TW";
    if (/^pt/i.test(tag)) return "pt-BR";
    const base = tag.split("-")[0].toLowerCase();
    if (LANGUAGES[base]) return base;
  }
  return "en";
}
export const wantedLanguage = () => (LANGUAGES[remembered.get("page-language")] ? remembered.get("page-language") : browsers());

export async function useLanguage(code) {
  for (const one of ["en", code]) tables[one] ||= await asset(`i18n/${one}.json`);
  lang = code;
  // Dates and times as in the reader's own country, where the browser names it.
  const base = code.split("-")[0];
  locale = code.includes("-") ? code : navigator.languages.find((tag) => tag.startsWith(`${base}-`) && !/hant|tw|hk/i.test(tag)) || code;
  document.documentElement.lang = code === "zh" ? "zh-CN" : code;
}

// Chinese sets a space around "Telegram", none around "个人微信".
const joins = (sign) => lang.startsWith("zh") && /\p{Script=Han}/u.test(sign);
// A name written from right to left, or with signs that turn the direction, leaves the sentence around it as it is.
const apart = (text) => (/[\u0590-\u08ff\u202a-\u202e\u2066-\u2069\ufb1d-\ufefc]/.test(text) ? `\u2068${text}\u2069` : text);
// t("common.new_lines", { n: 3 }). `{name}` is the character unless given; a text with forms takes the one for `n`.
export function t(key, fields = {}) {
  const found = tables[lang].strings[key] ?? tables.en.strings[key];
  if (found === undefined) {
    console.warn(`No text for ${key}`);
    return key;
  }
  const text = typeof found === "string" ? found : found[new Intl.PluralRules(lang).select(fields.n)] ?? found.other;
  const all = { name: characterName(), ...fields };
  return text.replace(/( ?)\{(\w+)\}( ?)/g, (_, before, name, after) => {
    const value = typeof all[name] === "number" ? number(all[name]) : String(all[name] ?? "");
    return (joins(value[0]) ? "" : before) + apart(value) + (joins(value.at(-1)) ? "" : after);
  });
}
export const has = (key) => tables.en.strings[key] !== undefined;

// A pair [en, zh] of the server's catalogue.
export const pick = (pair) => (lang === "zh" ? pair[1] : tables[lang].catalog[pair[0]] || pair[0]);

// The sentence for a refusal: the app's or service's own (error.token_rejected_zulip) where there is one.
export function why(error, kind = "") {
  const code = String(error.code || error).split(":")[0];
  if (code === "offline" && app.state?.remote) return t("error.offline_remote");
  return t([`error.${code}_${kind}`, `error.${code}`].find(has) || "error.generic", { time: newDay() });
}
// OpenRouter counts by the days of UTC.
const newDay = () => time(new Date().setUTCHours(24, 0, 0, 0) / 1000);

export const number = (value) => new Intl.NumberFormat(locale).format(value);
export const names = (list) => {
  const text = new Intl.ListFormat(lang, { type: "conjunction" }).format(list);
  return lang.startsWith("zh") ? text.replace(/(?<=[\w)])和/, " 和").replace(/和(?=\w)/, "和 ") : text;
};
// Parts of one line, with the comma of the language.
export const comma = (...parts) => parts.filter(Boolean).join(lang.startsWith("zh") ? "，" : lang === "ja" ? "、" : ", ");
export const brackets = (text, inside) => (/^(zh|ja)/.test(lang) ? `${text}（${inside}）` : `${text} (${inside})`);
export const sentences = (...parts) => parts.filter(Boolean).join(/^(zh|ja)/.test(lang) ? "" : " ");

export const upper = (text) => text.charAt(0).toLocaleUpperCase(locale) + text.slice(1);
function format(at, options) {
  const text = new Intl.DateTimeFormat(locale, options).format(at * 1000);
  return lang === "fr" && /long|short/.test(options.month) ? text.replace(/^1(?=\s)/, "1er") : text;
}
const midnight = (at) => new Date(at * 1000).setHours(0, 0, 0, 0);
const daysAgo = (at) => Math.round((midnight(Date.now() / 1000) - midnight(at)) / 86400000);
const thisYear = (at) => new Date(at * 1000).getFullYear() === new Date().getFullYear();

const HOURS = { hour: "numeric", minute: "2-digit" };
export const time = (at) => format(at, HOURS);
export const hours = (from, to) => new Intl.DateTimeFormat(locale, HOURS).formatRange(from * 1000, to * 1000);
// "Today", "Yesterday", "17 December". `inside`: after other words, "today".
export function day(at, inside = false) {
  const ago = daysAgo(at);
  if (ago === 0 || ago === 1) {
    const text = new Intl.RelativeTimeFormat(lang, { numeric: "auto" }).format(-ago, "day");
    return inside ? text : upper(text);
  }
  return format(at, { day: "numeric", month: "long", ...(thisYear(at) ? {} : { year: "numeric" }) });
}
// For a list: the time today, then "Yesterday", the day of the week, the date.
export function short(at) {
  const ago = daysAgo(at);
  if (ago <= 0) return time(at);
  if (ago === 1) return day(at);
  // One sign alone is no name of a day.
  if (ago < 7) return upper(format(at, { weekday: /^(ja|ko)/.test(lang) ? "long" : "short" }));
  return format(at, thisYear(at) ? { day: "numeric", month: "short" } : { day: "numeric", month: "numeric", year: "2-digit" });
}
export const date = (at) => format(at, { day: "numeric", month: "short", ...(thisYear(at) ? {} : { year: "numeric" }) });
export const period = (from, to) => new Intl.DateTimeFormat(locale, { day: "numeric", month: "short" }).formatRange(from * 1000, to * 1000);
// On one line.
export const moment = (at, inside) => `${day(at, inside)} ${time(at)}`.replaceAll(" ", "\u00a0");
