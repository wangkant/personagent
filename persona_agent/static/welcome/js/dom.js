// Elements are described with h() and brought up to date with draw(). What is there stays the same node,
// so a poll takes neither focus nor selection, scroll or half-typed text.
const SVG = "http://www.w3.org/2000/svg";
const kept = new WeakMap();

const isProps = (value) => value !== null && typeof value === "object" && !Array.isArray(value) && !value.tag;
const listed = (kids) => kids.flat(Infinity).filter((kid) => kid || kid === 0);

// h("button.text", { onclick: run }, "Undo"), h("p", "Words"), h("ul", rows.map(row)). `key` names a node among its siblings.
export function h(tag, ...rest) {
  const props = isProps(rest[0]) ? rest.shift() : {};
  if (rest[0] === null) rest.shift();
  return { tag, props, kids: listed(rest) };
}

export function draw(parent, ...kids) {
  const held = document.activeElement;
  patch(parent, listed(kids));
  // A node that changed its place loses the focus on the way.
  if (held !== document.activeElement && held?.isConnected && parent.contains(held)) held.focus({ preventScroll: true });
}

function patch(parent, kids) {
  const old = kept.get(parent)?.kids || new Map();
  const next = new Map();
  const count = {};
  for (const kid of kids) {
    const tag = kid.tag || "#text";
    const name = kid.props?.key === undefined ? `${tag} ${(count[tag] = (count[tag] || 0) + 1)}` : `${tag}=${kid.props.key}`;
    if (next.has(name)) throw new Error(`Two siblings are ${name}`);
    next.set(name, kid);
  }
  for (const [name, node] of old) if (!next.has(name)) node.remove();
  let at = parent.firstChild;
  for (const [name, kid] of next) {
    const node = old.get(name) || make(kid, parent);
    if (node === at) at = at.nextSibling;
    else parent.insertBefore(node, at);
    update(node, kid);
    next.set(name, node);
  }
  kept.set(parent, { ...kept.get(parent), kids: next });
}

function make(kid, parent) {
  if (!kid.tag) return document.createTextNode("");
  const [tag] = kid.tag.split(".");
  return tag === "svg" || parent.namespaceURI === SVG ? document.createElementNS(SVG, tag) : document.createElement(tag);
}

function update(node, kid) {
  if (!kid.tag) {
    if (node.data !== String(kid)) node.data = kid;
    return;
  }
  const was = kept.get(node)?.props;
  const props = { ...kid.props, class: [kid.tag.split(".").slice(1), kid.props.class].flat(2).filter(Boolean).join(" ") };
  for (const name in { ...was, ...props })
    if (props[name] !== was?.[name] && name !== "value" && name !== "checked") set(node, name, props[name]);
  patch(node, kid.kids);
  // After the children: a <select> takes a value only once its options are there. The page holds what a field
  // shows: whoever gives `value` also stores what is typed.
  for (const name of ["value", "checked"])
    if (props[name] !== undefined && node[name] !== props[name]) node[name] = props[name];
  kept.set(node, { ...kept.get(node), props });
  if (!was) props.ref?.(node);
  props.after?.(node);
}

// `ref` gets the node once, when it is made; `after` each time it is drawn.
function set(node, name, value) {
  if (name === "key" || name === "ref" || name === "after") return;
  if (name.startsWith("on")) node[name] = value || null;
  else if (name === "style") for (const [property, text] of Object.entries(value || {})) node.style.setProperty(property, text);
  else if (value === undefined || value === null || value === "" && name === "class" || value === false && !name.startsWith("aria-"))
    node.removeAttribute(name);
  else node.setAttribute(name, value === true && !name.startsWith("aria-") ? "" : value);
}

// Empties a column, so that the next view does not take over the nodes of the last.
export const clear = (parent) => patch(parent, []);

export const $ = (selector, root = document) => root.querySelector(selector);
