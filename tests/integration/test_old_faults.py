"""Eight faults of the old web app: each was in the files before its repair, and not in them after it.

The old web app is gone. These tests prove the old repairs only; they protect no page of today's app. Each test reads the
old files with "git show" in the state before the repair (the first parent of its merge) and after it, and asks both
the same question. A colour is looked up as a browser does it, through the theme, and its contrast is calculated by
WCAG 2.x; the limit is 4.5:1, level AA for small text, as the tasks name it.

Task 1 has no test. Its fault was a finished build that was older than the source. That build was never in Git
(product/ is ignored), and its repair, pull request 13, only added a comparison to the build script. The script before it
would build the product afresh, so the state before the repair cannot show the fault.
"""

import html
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CSS = "src/static/theme.css"
PAGES = "src/templates/"
AA = 4.5
THEMES = {
    "light": ':root, html[data-theme="light"]',
    "dark": 'html[data-theme="dark"]',
    "system, dark": 'html[data-theme="system"]',
}
# What the browser takes when a page names no colour: links by the HTML standard (15.3.4), the grey of a placeholder in
# Chromium, as task 3 measured it.
BROWSER = {"link": "#0000ee", "visited link": "#551a8b", "placeholder": "#757575"}


def state(commit):
    """Reads one file of an old commit."""

    def read(path):
        done = subprocess.run(
            ["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8"
        )
        return done.stdout

    return read


def rules(css):
    """Selector -> its settings, of a stylesheet or of the <style> part of a page."""
    css = "\n".join(re.findall(r"<style>(.*?)</style>", css, re.DOTALL)) or css
    found = {}
    for names, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)):
        settings = dict(part.split(":", 1) for part in body.split(";") if ":" in part)
        settings = {key.strip(): value.strip() for key, value in settings.items()}
        whole = " ".join(names.split())
        for name in {whole, *(one.strip() for one in whole.split(","))}:
            found.setdefault(name, {}).update(settings)
    return found


def themes(read):
    """Theme -> its settings; each of the three must be there, or the test reads nothing."""
    every = rules(read(CSS))
    return {theme: every[selector] for theme, selector in THEMES.items()}


def colour(value, theme):
    """The real colour: a token is looked up in the theme."""
    while token := re.search(r"var\((--[\w-]+)\)", value):
        value = value.replace(token[0], theme[token[1]])
    return re.search(r"#[0-9a-f]{6}\b", value.lower())[0]


def channels(value):
    return [int(value[place : place + 2], 16) for place in (1, 3, 5)]


def mixed(value, ground, opacity):
    """What the eye sees of a half transparent colour on its ground."""
    pairs = zip(channels(value), channels(ground), strict=True)
    return "#" + "".join(f"{round(top * opacity + below * (1 - opacity)):02x}" for top, below in pairs)


def contrast(one, other):
    """The contrast ratio of WCAG 2.x."""

    def light(value):
        parts = [part / 255 for part in channels(value)]
        parts = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

    low, high = sorted((light(one), light(other)))
    return (high + 0.05) / (low + 0.05)


def too_weak(what, theme, text, ground):
    ratio = contrast(text, ground)
    return [f"{what}, {theme}: {ratio:.2f}:1"] if ratio < AA else []


def share_button(read):
    """Task 2: the text of the button Generate under the mouse."""
    hover = rules(read(PAGES + "share.html"))[".generate-btn:hover"]
    return [
        fault
        for name, theme in themes(read).items()
        for fault in too_weak("button", name, colour(hover["color"], theme), colour(hover["background"], theme))
    ]


def placeholders(read):
    """Task 3: the grey example in an empty field, and lists and date fields that stay light in a dark theme."""
    own = rules(read(CSS)).get("::placeholder", {}).get("color", BROWSER["placeholder"])
    found = []
    for name, theme in themes(read).items():
        found += too_weak("placeholder", name, colour(own, theme), theme["--card"])
        if "dark" in name and theme.get("color-scheme") != "dark":
            found.append(f"lists and date fields, {name}: drawn light")
    return found


def chips(read):
    """Task 5: the small words on coloured ground.

    Opacity lets the card shine through the whole chip, its text and its ground: 3.26:1 and 4.39:1. The task mixed the text
    only and says 3.27:1 and 4.42:1; both are below the limit.
    """
    css, watch, found = rules(read(CSS)), rules(read(PAGES + "watch.html")), []
    for name, theme in themes(read).items():
        ground = colour(watch[".details-row td"]["background"], theme)
        found += too_weak("fact label", name, colour(watch[".fact-label"]["color"], theme), ground)
        for chip in ("matured", "completed", "danger", "invalid"):
            look = css[f".chip-{chip}"]
            opacity = float(look.get("opacity", 1))
            text, ground = (mixed(colour(look[part], theme), theme["--card"], opacity) for part in ("color", "background"))
            found += too_weak(f"chip {chip}", name, text, ground)
    return found


def drawer_border(read):
    """Task 6: the lines of the facts table are drawn in another colour than the borders of the theme."""
    border = rules(read(PAGES + "portfolio.html"))[".drawer-facts td"]["border-bottom"]
    return [
        f"border, {name}: {colour(border, theme)} instead of {theme['--border']}"
        for name, theme in themes(read).items()
        if colour(border, theme) != theme["--border"]
    ]


def checkboxes(read):
    """Task 7: a ticked box has another blue than the buttons of the theme."""
    places = {"payment_edit.html": '.field input[type="checkbox"]', "share.html": ".share-checks input"}
    return [
        f"{page}, {name}: {colour(box, theme)} instead of {theme['--accent']}"
        for page, selector in places.items()
        for box in [rules(read(PAGES + page))[selector]["accent-color"]]
        for name, theme in themes(read).items()
        if colour(box, theme) != theme["--accent"]
    ]


def payout_grid(read):
    """Task 8: the text of a future month, and a legend that names another colour than it shows."""
    page = read(PAGES + "grid.html")
    css, found = rules(page), []
    legend = re.findall(r'class="swatch (swatch-\w+)"></span>([^<]*)</span>', page)
    assert [name for name, _ in legend] == ["swatch-paid", "swatch-due", "swatch-future"]
    for name, theme in themes(read).items():
        cell = css[".grid-table td.cell-future"]
        found += too_weak("future month", name, colour(cell["color"], theme), colour(cell["background"], theme))
        for swatch, words in legend:
            shown = colour(css[f".{swatch}"]["background"], theme)
            found += [
                f"legend, {name}: says {said}, shows {shown}"
                for said in re.findall(r"#[0-9a-f]{6}", words)
                if said != shown
            ]
    return found


def links(read):
    """Task 9: no rule of the theme names the colour of a link, so the browser chooses it.

    That is the fault in every browser. The contrast of the task, 1.84:1 and 1.57:1, is the one of the blue and the violet of the
    HTML standard. Pull request 17, merged just before this repair, had already told the browser that the page is dark. Chromium
    then takes a lighter blue (#9e9eff, measured 2027-01-01), which can be read, so there the fault was the wrong colour only.
    """
    css, found = rules(read(CSS)), []
    for name, theme in themes(read).items():
        for kind in ("link", "visited link"):
            own = css.get("a", {}).get("color")
            if not own:
                own = BROWSER[kind]
                found.append(f"{kind}, {name}: the browser chooses the colour")
            found += too_weak(kind, name, colour(own, theme), theme["--card"])
    return found


def about_page(read):
    """Task 209: the same name twice, side by side, on the page About and in the record of its design."""
    line = re.search(r'id="developer-line">(.*?)</p>', read(PAGES + "about.html"))[1]
    record = json.loads(read("src/design/ui_layout_redesign_research_20261109.json"))
    texts = [html.unescape(re.sub(r"<[^>]+>", "", line)), *re.findall(r"owner: [^.]*", json.dumps(record))]
    assert len(texts) > 1
    return [text for text in texts if re.search(r"([\w-]+) [·/] \1(?![\w-])", text)]


REPAIRS = {
    share_button: "66e1303e42",
    placeholders: "ff18233ae5",
    chips: "b703a35b31",
    drawer_border: "18d1e514f1",
    checkboxes: "997ae62238",
    payout_grid: "2c61e6377c",
    links: "cfe52df2db",
    about_page: "7cd8e2b38e",
}


def proof(look, before, after):
    """The same question to both states; the answer before the repair goes back to the test."""
    found = look(before)
    assert found, "the fault is not in the state before the repair"
    assert look(after) == [], "the fault is still in the state after the repair"
    return found


def both(look):
    return state(REPAIRS[look] + "^1"), state(REPAIRS[look])


def test_task_2_the_button_on_the_share_page_can_be_read():
    assert proof(share_button, *both(share_button)) == ["button, light: 2.48:1"]


def test_task_3_placeholders_and_native_fields_follow_the_dark_theme():
    found = proof(placeholders, *both(placeholders))
    assert "placeholder, dark: 3.75:1" in found
    assert "lists and date fields, dark: drawn light" in found


def test_task_5_the_words_on_chips_and_labels_can_be_read():
    found = proof(chips, *both(chips))
    assert {
        "fact label, light: 4.08:1",
        "chip matured, light: 4.39:1",
        "chip completed, light: 4.39:1",
        "chip danger, light: 4.41:1",
        "chip invalid, light: 3.26:1",
        "chip invalid, dark: 4.39:1",
    } <= set(found)


def test_task_6_the_drawer_table_has_the_border_of_the_theme():
    assert "border, dark: #dee2e6 instead of #30363d" in proof(drawer_border, *both(drawer_border))


def test_task_7_a_ticked_box_has_the_accent_of_the_theme():
    found = proof(checkboxes, *both(checkboxes))
    assert "payment_edit.html, light: #4dabf7 instead of #2563eb" in found
    assert "share.html, light: #4dabf7 instead of #2563eb" in found


def test_task_8_the_payout_grid_can_be_read_and_its_legend_is_true():
    found = proof(payout_grid, *both(payout_grid))
    assert "future month, light: 1.87:1" in found
    assert "legend, dark: says #d3f9d8, shows #10251a" in found


def test_task_9_links_have_a_colour_of_the_theme():
    found = proof(links, *both(links))
    assert {"link, light: the browser chooses the colour", "link, dark: the browser chooses the colour"} <= set(found)
    assert {"link, dark: 1.84:1", "visited link, dark: 1.57:1"} <= set(found)


def test_task_209_the_about_page_names_the_developer_once():
    assert proof(about_page, *both(about_page)) == ["Adi-Mudi · Adi-Mudi", "owner: Adi-Mudi / Adi-Mudi"]


@pytest.mark.parametrize("look", REPAIRS, ids=lambda look: look.__name__)
def test_with_the_two_states_swapped_the_proof_fails(look):
    before, after = both(look)
    with pytest.raises(AssertionError, match="not in the state before"):
        proof(look, after, before)
