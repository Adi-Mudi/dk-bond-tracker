"""Nine faults of the old web app: each was there before its repair, and not after it.

The old web app is gone. These tests prove the old repairs only; they protect no page of today's app. Each test reads the
old files with "git show" in the state before the repair (the first parent of its merge) and after it, and asks both
the same question. A colour is looked up as a browser does it, through the theme, and its contrast is calculated by
WCAG 2.x; the limit is 4.5:1, level AA for small text, as the tasks name it.

Task 1 was a finished build that was older than the source. That build was never in Git (product/ is ignored), and its
repair, pull request 13, changed only the build script. So its test makes such an old build again, from files of Git in a
temporary folder, and asks the script of both states about it: the old one says nothing, the new one names the file.

Not repaired: the On-going colours that a comment of task 5 names. They stayed below the limit until the old app was taken
away; a test of its own shows it.
"""

import html
import io
import json
import re
import subprocess
import tarfile
import tempfile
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
BROWSER = {"link": "#0000ee", "visited link": "#551a8b", "link under the mouse": "#0000ee", "placeholder": "#757575"}
FIREFOX_PLACEHOLDER = 0.54  # its opacity, when a page names a colour only
DARK_REPAIRED = "83eb54eb38"  # the source got its dark --white here; the build of task 1 is older
OLD_APP_GONE = "34df2c60a2"  # pull request 341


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


def unpack(commit, folder, *paths):
    """Puts files of an old commit into a folder."""
    done = subprocess.run(["git", "archive", commit, *paths], cwd=ROOT, capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as packed:
        packed.extractall(folder, filter="data")


def stale_build(read):
    """Task 1: the finished build is older than the source, its dark pages cannot be read, and the script says nothing.

    The script before the repair does not know the word --check: it builds again and never says that the build was old.
    """
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        script = home / "scripts/build_product.sh"

        def run(*words):
            return subprocess.run(["bash", script, *words], cwd=home, capture_output=True, text=True, check=False)

        unpack(f"{DARK_REPAIRED}^1", home, "src", "tests", "scripts", "requirements.txt")
        script.write_text(state(f"{REPAIRS[stale_build]}^1")("scripts/build_product.sh"), encoding="utf-8")
        built = run()
        assert built.returncode == 0, built.stderr
        unpack(DARK_REPAIRED, home, "src")
        dark = themes(lambda path: (home / "product/dk_bond_tracker_v1.0" / path).read_text(encoding="utf-8"))["dark"]
        weak = too_weak("build", "dark", dark["--text"], dark["--white"])
        assert weak, "the build is not the old one"
        script.write_text(read("scripts/build_product.sh"), encoding="utf-8")
        answer = run("--check")
    if answer.returncode == 1 and f"DRIFT {CSS}" in answer.stdout.splitlines():
        return []
    assert answer.returncode == 0, answer.stderr
    return [f"{fault}, and the script says nothing" for fault in weak]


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
    rule = rules(read(CSS)).get("::placeholder")
    own = rule["color"] if rule else BROWSER["placeholder"]
    opacity = float(rule.get("opacity", FIREFOX_PLACEHOLDER)) if rule else 1
    found = []
    for name, theme in themes(read).items():
        text = mixed(colour(own, theme), theme["--card"], opacity)
        found += too_weak("placeholder", name, text, theme["--card"])
        wanted, drawn = name.split()[-1], theme.get("color-scheme", "light")
        if drawn != wanted:
            found.append(f"lists and date fields, {name}: drawn {drawn}")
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
    return found + ongoing(read)


def ongoing(read):
    """A comment of task 5 asks for these two places too; pull request 20 left them as they were."""
    css = rules(read(CSS))
    return [
        fault
        for name, theme in themes(read).items()
        for place in (".chip-ongoing", ".banner-success")
        for fault in too_weak(
            place, name, colour(css[place]["color"], theme), colour(css[place]["background"], theme)
        )
    ]


def drawer_border(read):
    """Task 6: the lines of the facts table are drawn in another colour than the borders of the theme."""
    css = rules(read(PAGES + "portfolio.html"))
    return [
        f"border of {cell}, {name}: {colour(border, theme)} instead of {theme['--border']}"
        for cell in ("th", "td")
        for border in [css[f".drawer-facts {cell}"]["border-bottom"]]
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
        for kind, selector in (("link", "a"), ("visited link", "a"), ("link under the mouse", "a:hover")):
            own = css.get(selector, {}).get("color")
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
    stale_build: "402be97564",
    share_button: "66e1303e42",
    placeholders: "ff18233ae5",
    chips: "b703a35b31",
    drawer_border: "18d1e514f1",
    checkboxes: "997ae62238",
    payout_grid: "2c61e6377c",
    links: "cfe52df2db",
    about_page: "7cd8e2b38e",
}


STAYED = {chips: [".chip-ongoing, light: 3.15:1", ".banner-success, light: 3.15:1"]}  # not repaired, said openly


def proof(look, before, after):
    """The same question to both states; the answer before the repair goes back to the test."""
    stayed = STAYED.get(look, [])
    found = [fault for fault in look(before) if fault not in stayed]
    assert found, "the fault is not in the state before the repair"
    assert look(after) == stayed, "the fault is still in the state after the repair"
    return found


def both(look):
    return state(REPAIRS[look] + "^1"), state(REPAIRS[look])


def test_task_1_a_build_that_is_older_than_the_source_is_named():
    assert proof(stale_build, *both(stale_build)) == ["build, dark: 1.18:1, and the script says nothing"]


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


def test_task_5_the_on_going_colours_were_never_repaired():
    """Every version of the stylesheet, from the repair of task 5 to the day the old app was taken away."""
    span = f"{REPAIRS[chips]}^1..{OLD_APP_GONE}^1"
    done = subprocess.run(
        ["git", "log", "--format=%H", span, "--", CSS], cwd=ROOT, capture_output=True, text=True, check=True
    )
    versions = [*done.stdout.split(), f"{OLD_APP_GONE}^1"]
    assert len(versions) > 2
    assert {tuple(ongoing(state(version))) for version in versions} == {tuple(STAYED[chips])}
    with pytest.raises(subprocess.CalledProcessError):
        state(OLD_APP_GONE)(CSS)


def test_task_6_the_drawer_table_has_the_border_of_the_theme():
    found = proof(drawer_border, *both(drawer_border))
    assert "border of th, dark: #dee2e6 instead of #30363d" in found
    assert "border of td, dark: #dee2e6 instead of #30363d" in found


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
