import { h } from "./dom.js";

// Lines of one weight on a 20 px ground.
const SHAPES = {
  more: "M4.9 10a.5.5 0 1 1-1 0 .5.5 0 0 1 1 0M10.5 10a.5.5 0 1 1-1 0 .5.5 0 0 1 1 0M16.1 10a.5.5 0 1 1-1 0 .5.5 0 0 1 1 0",
  attach: "M15.6 9.2l-5.9 5.9a3.7 3.7 0 0 1-5.2-5.2l6.2-6.2a2.5 2.5 0 0 1 3.5 3.5l-6.1 6.1a1.2 1.2 0 0 1-1.8-1.7l5.4-5.4",
  back: "M12 4.5L6.5 10l5.5 5.5",
  close: "M5.5 5.5l9 9M14.5 5.5l-9 9",
  down: "M10 4.5v11M5.5 11l4.5 4.5 4.5-4.5",
  details: "M10 9v5M10 6.2v.01M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0",
  search: "M13 13l3.6 3.6M14.4 8.7a5.7 5.7 0 1 1-11.4 0 5.7 5.7 0 0 1 11.4 0",
  check: "M4.5 10.5l3.7 3.7 7.3-8",
  minimize: "M5 10.5h10",
  maximize: "M5.5 5.5h9v9h-9z",
  restore: "M5.5 7.5h7v7h-7zM8 7.5V5h7v7h-2.5",
  plus: "M10 4.5v11M4.5 10h11",
};
export const icon = (name) => h("svg.icon", { viewBox: "0 0 20 20", "aria-hidden": "true" }, h("path", { d: SHAPES[name] }));
