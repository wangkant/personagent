"""Layout rules and the health check's details that the real-window walk relies on."""
from __future__ import annotations

import json
import re

from fastapi.testclient import TestClient

from persona_agent import welcome

SHEETS = sorted([*welcome.ASSETS.glob("*.css"), *(welcome.ASSETS / "panels").glob("*.css")])
# Pure white and black are no palette's: a mask's opaque part, a mark on a picture.
PLAIN = {"#fff", "#ffffff", "#000", "#000000"}
# The six places to go, and what tools/window_smoke.py and window_driver.py look for.
VIEWS = ("chat", "activity", "platforms", "settings", "practice", "app")
HOOKS = ("setup-view", "chat-view", "activity-view", "platforms-view", "practice-view", "app-view",
         "provider", "base-url", "model", "api-key", "save", "message", "chat-form", "messages", "window-controls")


def test_a_checks_raw_diagnostic_sits_behind_a_technical_details_control():
    js = (welcome.ASSETS / "panels" / "health.js").read_text(encoding="utf-8")
    assert 'main.append(el("p", "health-detail", s.detail))' not in js
    assert 'el("details", "health-tech")' in js and 'el("summary", "", PA.t("health_details"))' in js
    assert js.count("health_details:") == 2
    for code in welcome.PAGE_LANGUAGES:
        strings = json.loads((welcome.ASSETS / "i18n" / f"{code}.json").read_text(encoding="utf-8"))["strings"]
        assert strings.get("health_details", "").strip(), code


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


def _rules(name):
    """Every rule of a sheet as (selectors, {property: value}, condition it stands under), in order."""
    text = re.sub(r"/\*.*?\*/", "", (welcome.ASSETS / name).read_text(encoding="utf-8"), flags=re.S)
    around = []
    for before, mark in re.findall(r"""((?:"[^"]*"|[^{}"])*)([{}])""", text):
        if mark == "{":
            around.append(" ".join(before.rpartition(";")[2].split()) if around else " ".join(before.split()))
            continue
        head = around.pop()
        if ":" in before:
            pairs = (part.partition(":") for part in re.sub(r"url\([^)]*\)", "url()", before).split(";") if ":" in part)
            yield ([one.strip() for one in re.split(r",(?![^(]*\))", head)],
                   {key.strip(): " ".join(value.split()) for key, _, value in pairs},
                   next((one for one in reversed(around) if one.startswith("@")), ""))


def _style(name, selector, under=""):
    """What a sheet sets on exactly this selector, later rules over earlier ones."""
    found = {}
    for selectors, declared, condition in _rules(name):
        if selector in selectors and condition == under:
            found |= declared
    return found


PHONE = "@media (max-width: 480px)"


def test_a_long_label_grows_its_black_button():
    """A fixed height cuts the second line of a label off, at 400px and, in the question box, at any width."""
    for sheet, selector, least in (("welcome.css", ".primary", "36px"), ("welcome.css", ".primary.small", "30px"),
                                   ("welcome.css", ".ask-actions .primary", "36px"),
                                   ("welcome.css", ".ask-actions .secondary", "36px"),
                                   ("panels/signin.css", ".signin-use.primary", "30px")):
        style = _style(sheet, selector)
        assert style["min-height"] == least and style.get("height", "auto") == "auto", selector
    # The rule for Cancel is on the class it has.
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    assert 'class="secondary" id="ask-no"' in html


def test_what_deletes_for_good_is_confirmed_with_a_red_button():
    page = (welcome.ASSETS / "welcome.js").read_text(encoding="utf-8")
    # Set each time, so the next question does not keep it.
    assert "function ask(question, yes, danger = false) {" in page
    assert '$("ask-yes").classList.toggle("danger", danger);' in page
    calls = {"welcome.js": ("activityForgetChat", "ownAvatarRemove", "forgetChat"),
             "panels/desk.js": ("desk_forget", "desk_reset"), "panels/practice.js": ("practice_reset_yes",),
             "panels/agents.js": ("agents_astrbot_remove",)}
    for name, keys in calls.items():
        js = (welcome.ASSETS / name).read_text(encoding="utf-8")
        for key in keys:
            assert re.search(r"\bask\([^\n]*\bt\(\"" + key + r'"\), true\)', js), key
    assert _style("welcome.css", ".ask-actions .primary.danger")["background"] == "var(--pa-error)"
    # .primary:active would turn it black under the finger.
    assert "--pa-error" in _style("welcome.css", ".ask-actions .primary.danger:is(:hover, :active)")["background"]


def test_controls_on_a_phone_are_at_least_40px_high():
    for selector in (".side-icon", ".side-menu-item", ".ask-actions .primary", ".practice-scenes .practice-scene"):
        assert _style("welcome.css", selector, PHONE)["min-height"] == "40px", selector
    assert _style("welcome.css", ".side-icon", PHONE)["min-width"] == "40px"


def test_a_low_chat_page_scrolls_to_the_end_of_an_open_list():
    assert _style("chat.css", "#chat-view")["overflow"] == "hidden auto"
    assert _style("chat.css", ".chat-scroll")["min-height"] == "48px"
    # What hangs below the message box would have an ordinary phone-sized page scroll for its second line.
    hint = _style("chat.css", ".chat-dock .chat-hint")
    assert (hint["white-space"], hint["overflow"]) == ("nowrap", "hidden")


def test_two_columns_of_apps_fit_beside_the_rail():
    """Only the room decides the number of columns, and a tile is never wider than its page."""
    found = [(declared["grid-template-columns"], condition) for selectors, declared, condition in _rules("welcome.css")
             if ".tiles" in selectors and "grid-template-columns" in declared]
    assert found == [("repeat(auto-fill, minmax(min(250px, 100%), 1fr))", "")]


def test_the_character_card_panel_keeps_its_controls_apart():
    for selector in (".cards-target ~ .cards-tools", ".cards-card .cards-tools + .field-note"):
        assert _style("panels/cards.css", selector)["margin-top"] == "8px"
    assert _style("panels/cards.css", ".cards-draft > label")["margin"] == "4px 0 6px"


def test_small_marks_stand_with_the_words_they_belong_to():
    # The line between two steps is no dash after the step's name.
    assert _style("onboard.css", ".onboard-dot + .onboard-dot::before",
                  "@media (max-width: 560px)")["margin"] == "0 6px 0 8px"
    assert _style("onboard.css", ".onboard-lang")["line-height"] == "1.3"
    # 28px of badge and the row's 12px gap.
    assert _style("welcome.css", "#connected-list li.connected-note")["padding"] == "0 0 12px 40px"
    assert _style("welcome.css", ".feature-head:has(> label.check)")["align-items"] == "center"
    assert _style("welcome.css", ".chips span:not(:last-child)::after")["content"] == '"·"'
    assert not _style("welcome.css", ".chips span + span::before")
    assert _style("welcome.css", ".titlebar-actions select")["field-sizing"] == "content"
    assert _style("panels/practice.css", ".practice-box textarea::placeholder")["white-space"] == "nowrap"


def test_no_script_glides_past_reduced_motion():
    """A behavior named in the call is not stopped by the sheet's scroll-behavior."""
    for path in [*welcome.ASSETS.glob("*.js"), *(welcome.ASSETS / "panels").glob("*.js")]:
        assert not re.search(r"""behavior:\s*["']smooth""", path.read_text(encoding="utf-8")), path.name


def test_the_connect_panels_draw_their_words_again_before_their_data_comes():
    """Otherwise the first visit shows the start-up drawing: English words and no character's name."""
    for name in ("agents.js", "chatapi.js"):
        js = (welcome.ASSETS / "panels" / name).read_text(encoding="utf-8")
        shown = js[js.index('PA.onShow("platforms"'):]
        assert shown.index("if (!data) render();") < shown.index("return load();"), name
        assert "PA.onLanguage(render);" in js, name


def test_every_custom_property_a_sheet_uses_is_declared():
    """A misspelt token fails without a word: the browser treats the property as unset. app.css and welcome.css are
    on every page; any other sheet may only add names for itself. Scripts set the rest on the element."""
    scripts = [*welcome.ASSETS.glob("*.js"), *(welcome.ASSETS / "panels").glob("*.js")]
    by_script = {name for path in scripts
                 for name in re.findall(r"""setProperty\(\s*["'`](--[\w-]+)""", path.read_text(encoding="utf-8"))}
    declared = {path: {name for _, name, _ in _declarations(path) if name.startswith("--")} for path in SHEETS}
    shared = declared[welcome.ASSETS / "app.css"] | declared[welcome.ASSETS / "welcome.css"] | by_script
    assert "--pa-ink" in shared
    unknown = [f"{path.relative_to(welcome.ASSETS).as_posix()}:{line}: {used}"
               for path in SHEETS for line, _, value in _declarations(path)
               for used in re.findall(r"var\(\s*(--[\w-]+)", value) if used not in shared | declared[path]]
    assert unknown == []


def test_no_sheet_writes_a_hex_colour_outside_a_custom_property():
    """A colour is named once, as a custom property; every other declaration takes it by name."""
    written = [f"{path.relative_to(welcome.ASSETS).as_posix()}:{line}: {name}: {value}"
               for path in SHEETS for line, name, value in _declarations(path) if not name.startswith("--")
               for colour in re.findall(r"#[0-9a-fA-F]{3,8}\b", value) if colour.lower() not in PLAIN]
    assert written == []


def test_the_page_keeps_the_places_and_fields_the_window_walks_look_for(tmp_path):
    html = (welcome.ASSETS / "index.html").read_text(encoding="utf-8")
    tags = list(_tags(html))
    places = [has.get("data-view") for _, has in tags if "nav" in has.get("class", "").split()]
    assert sorted(places) == sorted(VIEWS)
    ids = [has["id"] for _, has in tags if "id" in has]
    assert {name: ids.count(name) for name in HOOKS} == dict.fromkeys(HOOKS, 1)
    # The page's Content-Security-Policy refuses both.
    assert [has for _, has in tags if "style" in has] == [] and "style" not in {name for name, _ in tags}
    assets = [path for name, has in tags if name in ("link", "script")
              for path in (has.get("href", ""), has.get("src", "")) if path.startswith("/assets/")]
    assert "/assets/app.css" in assets and "/assets/welcome.js" in assets
    with TestClient(welcome.create_app(tmp_path, "test-local-capability"), base_url="http://127.0.0.1") as client:
        assert [path for path in assets if client.get(path).status_code != 200] == []


def test_every_class_a_sheet_names_is_on_the_page_or_made_by_a_script():
    """A rule for a class nobody gives any element is left over from something that went."""
    scripts = [*welcome.ASSETS.glob("*.js"), *(welcome.ASSETS / "panels").glob("*.js")]
    # The string tables are words for people, not classes.
    code = "\n".join(re.sub(r"(?ms)^  (?:en|zh): \{\n.*?^  \},\n", "", path.read_text(encoding="utf-8"))
                     for path in scripts)
    pages = "".join(path.read_text(encoding="utf-8") for path in welcome.ASSETS.glob("*.html"))
    # The page a sign-in with OpenRouter returns to is written by its panel.
    pages += (welcome.ASSETS.parents[1] / "panels" / "signin.py").read_text(encoding="utf-8")
    # A class may stand in a string inside another, `row${on ? " active" : ""}`: each quote is read by itself.
    quoted = [words for quote in "\"`" for words in re.findall(f"{quote}([^{quote}\n]*){quote}", code + pages)]
    known = set(re.findall(r"[\w-]+", " ".join(quoted)))
    # tools.js writes a server's state after "is-".
    known |= {"is-running", "is-failed"}
    unused = set()
    for path in SHEETS:
        text = _blanked(r"/\*.*?\*/", path.read_text(encoding="utf-8"))
        text = _blanked(r"""url\(\s*(?:"[^"]*"|'[^']*'|[^)"']*)\s*\)""", text)
        for selector in re.findall(r"([^;{}]+)\{", text):
            if not selector.strip().startswith("@"):
                unused |= {f"{path.name}: .{name}" for name in re.findall(r"\.(-?[A-Za-z_][\w-]*)", selector)
                           if name not in known}
    assert unused == set()
