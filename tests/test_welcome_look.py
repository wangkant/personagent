"""Rules for the sheets and scripts of the page."""
from __future__ import annotations

import re

from fastapi.testclient import TestClient

from persona_agent import welcome

SHEETS = sorted((welcome.ASSETS / "css").glob("*.css"))
SCRIPTS = sorted((welcome.ASSETS / "js").rglob("*.js"))
PAGES = ("index.html", "signin.html")
# No palette's: pure white and black (a mask's opaque part, a mark on a picture), and the red of Close on Windows.
PLAIN = {"#fff", "#ffffff", "#000", "#000000", "#c42b1c"}


def _blanked(pattern, text):
    """`text` without what `pattern` matches, every line keeping its number."""
    return re.sub(pattern, lambda found: "\n" * found.group().count("\n"), text, flags=re.S)


def _declarations(path):
    """Each declaration of a sheet as (line, name, value); comments and url(...) contents are left out."""
    text = _blanked(r"/\*.*?\*/", path.read_text(encoding="utf-8"))
    text = _blanked(r"""url\(\s*(?:"[^"]*"|'[^']*'|[^)"']*)\s*\)""", text)
    # What runs up to a "{" is a selector or a condition, and "#add" there is an id.
    for part in re.finditer(r"([^;{}]*)([;}])", text):
        name, colon, value = part[1].partition(":")
        if colon:
            line = text.count("\n", 0, part.start() + len(name) - len(name.lstrip())) + 1
            yield line, name.strip(), value.strip()


def _tags(html):
    """Each opening tag of a page as (name, attributes)."""
    for name, inside in re.findall(r"""<([a-z][\w-]*)((?:"[^"]*"|'[^']*'|[^>"'])*)>""",
                                   re.sub(r"<!--.*?-->", "", html, flags=re.S), flags=re.I):
        yield name.lower(), {key.lower(): value.strip("\"'") for key, value in
                             re.findall(r"""([\w:-]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'>]+))?""", inside)}


def test_no_script_glides_past_reduced_motion():
    """A behavior named in the call is not stopped by the sheet's scroll-behavior."""
    for path in SCRIPTS:
        assert not re.search(r"""behavior:\s*["']smooth""", path.read_text(encoding="utf-8")), path.name


def test_every_custom_property_a_sheet_uses_is_declared():
    """A misspelt token fails without a word: the browser treats the property as unset. base.css is on every page;
    any other sheet may only add names for itself. Scripts set the rest on the element."""
    by_script = {name for path in SCRIPTS
                 for name in re.findall(r"""["'`{ ](--[\w-]+)["'`]?[,:]""", path.read_text(encoding="utf-8"))}
    declared = {path: {name for _, name, _ in _declarations(path) if name.startswith("--")} for path in SHEETS}
    shared = declared[welcome.ASSETS / "css" / "base.css"] | by_script
    unknown = [f"{path.name}:{line}: {used}" for path in SHEETS for line, _, value in _declarations(path)
               for used in re.findall(r"var\(\s*(--[\w-]+)", value) if used not in shared | declared[path]]
    assert unknown == []


def test_no_sheet_writes_a_hex_colour_outside_a_custom_property():
    """A colour is named once, as a custom property; every other declaration takes it by name."""
    written = [f"{path.name}:{line}: {name}: {value}"
               for path in SHEETS for line, name, value in _declarations(path) if not name.startswith("--")
               for colour in re.findall(r"#[0-9a-fA-F]{3,8}\b", value) if colour.lower() not in PLAIN]
    assert written == []


def test_what_a_page_loads_is_served_and_nothing_stands_inline(tmp_path):
    tags = [tag for name in PAGES for tag in _tags((welcome.ASSETS / name).read_text(encoding="utf-8"))]
    # The page's Content-Security-Policy refuses all three.
    assert [has for name, has in tags if "style" in has or name == "style" or name == "script" and "src" not in has] == []
    asked = {has.get("href") or has.get("src") for name, has in tags if name in ("link", "script")}
    assert {f"/assets/css/{path.name}" for path in SHEETS} <= asked
    for path in SCRIPTS:
        for module in re.findall(r'(?:from|import) "(\.[^"]+)"', path.read_text(encoding="utf-8")):
            asked.add("/assets/" + (path.parent / module).resolve().relative_to(welcome.ASSETS.resolve()).as_posix())
    assert {f"/assets/{path.relative_to(welcome.ASSETS).as_posix()}" for path in SCRIPTS} <= asked
    with TestClient(welcome.create_app(tmp_path, "test-local-capability"), base_url="http://127.0.0.1") as client:
        assert [path for path in sorted(asked) if client.get(path).status_code != 200] == []


def test_every_class_a_sheet_names_is_on_the_page_or_made_by_a_script():
    """A rule for a class nobody gives any element is left over from something that went."""
    # The page a sign-in with OpenRouter returns to is written by its panel.
    sources = [*SCRIPTS, *(welcome.ASSETS / name for name in PAGES), welcome.ASSETS.parents[1] / "panels" / "signin.py"]
    code = "\n".join(path.read_text(encoding="utf-8") for path in sources)
    known = set(re.findall(r"[\w-]+", re.sub(r"(?m)^\s*//.*", "", code)))
    unused = set()
    for path in SHEETS:
        text = _blanked(r"/\*.*?\*/", path.read_text(encoding="utf-8"))
        text = _blanked(r"""url\(\s*(?:"[^"]*"|'[^']*'|[^)"']*)\s*\)""", text)
        for selector in re.findall(r"([^;{}]+)\{", text):
            if not selector.strip().startswith("@"):
                unused |= {f"{path.name}: .{name}" for name in re.findall(r"(?<!\\)\.(-?[A-Za-z_][\w-]*)", selector)
                           # A button's kind makes its class.
                           if name.removeprefix("b-") not in known}
    assert unused == set()
