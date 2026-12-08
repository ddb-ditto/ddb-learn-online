#!/usr/bin/env python3
"""Open the built site in a browser and use it.

    npm run build
    pip install playwright && playwright install chromium
    python3 tools/check_site.py

A page that throws a JavaScript error is a broken deck, and the failure is
silent until a child hits it. So this drives the real thing at phone width: the
contents page, a lesson, the record sheets, and the flashcard app — that it
opens on card one unshuffled, flips, wraps at both ends, switches decks, and
builds its print sheets.

It serves `dist/` over HTTP under the same base path Pages uses, because that
base path is part of what can break.
"""
import datetime
import functools
import http.server
import os
import pathlib
import statistics
import re
import json
import socketserver
import sys
import threading
import traceback
import unicodedata

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    # Exit 2, the same as "no browser on this machine", because it is the same
    # situation: nothing was checked. check_all.py reads 2 as SKIPPED and
    # anything else as FAILED, and a FAILED here is a lie that costs ten
    # minutes — it says the site is broken when the truth is that this
    # interpreter cannot drive a browser. README says `python3`, and on a
    # machine where playwright lives under a different one that is exactly
    # the command that produces the lie.
    print(f"Playwright is not installed for this interpreter "
          f"({sys.executable}).")
    print("Install it, or run this with the interpreter that has it. "
          "Nothing was checked.")
    sys.exit(2)

REPO = pathlib.Path(__file__).resolve().parent.parent
DIST = REPO / "dist"

if not (DIST / "index.html").exists():
    sys.exit("dist/ is not built — run `npm run build` first")

# The base path is whatever the build used, read back out of the build rather
# than written down twice. It follows the repository's name, so a rename moves
# it — and a checker that insisted on the old one would fail everything and
# say nothing useful about why.
_asset = re.search(r'href="(/[^"]*?)/_astro/', (DIST / "index.html").read_text(encoding="utf-8"))
BASE = _asset.group(1) if _asset else ""

# The spot-the-mistake drill, whichever the pack is using: its own, built from
# its own misspellings, or the shared file for the packs that have none.
EVAL_WANTED = """() => {
  const sec = document.querySelector('#ex-own-mistake') ||
              document.querySelector('#ex-w-e');
  if (!sec) return null;
  const d = JSON.parse(sec.querySelector('.ex-data').textContent);
  const p = sec.querySelector('.exprompt').textContent;
  const hit = d.items.find((i) => i.prompt === p);
  return hit ? hit.answer : null;
}"""

fails: list[str] = []
notes: list[str] = []


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serve dist/ as though it were at BASE, the way Pages does."""

    def translate_path(self, path: str) -> str:
        if path.startswith(BASE):
            path = path[len(BASE):] or "/"
        return super().translate_path(path)

    def log_message(self, *args) -> None:
        pass


# Threaded: the browser holds connections open, and a single-threaded server
# blocks on one of them as soon as the checks navigate more than a few times.
class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


httpd = Server(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
ROOT = f"http://127.0.0.1:{httpd.server_address[1]}{BASE}"

def find_chromium() -> dict:
    """Where the browser is, if it is anywhere.

    Playwright lays its downloads out differently depending on the version and
    the platform, and a machine that has a browser but not at the path this
    guessed reports "no browser" — which the runner then counts as skipped
    rather than failed, so the site goes unchecked and nothing says so. Hence
    the list: `chrome-linux64` and `chrome-linux` have both been the layout,
    and some images put a plain executable at the root.
    """
    if os.environ.get("CHROMIUM"):
        return {"executable_path": os.environ["CHROMIUM"]}
    root = pathlib.Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers"))
    patterns = (
        "chromium*/chrome-linux64/chrome",
        "chromium*/chrome-linux/chrome",
        "chromium*/chrome-mac/Chromium.app/Contents/MacOS/Chromium",
    )
    for pattern in patterns:
        for found in sorted(root.glob(pattern), reverse=True):
            if found.is_file():
                return {"executable_path": str(found)}
    direct = root / "chromium"
    if direct.is_file() and os.access(direct, os.X_OK):
        return {"executable_path": str(direct)}
    return {}        # let Playwright try its own default, and say so if it cannot


with sync_playwright() as pw:
    try:
        b = pw.chromium.launch(**find_chromium())
    except Exception as why:                       # no browser on this machine
        print(f"No browser to drive: {str(why).splitlines()[0]}")
        print("Install one with `playwright install chromium`. Nothing was checked.")
        httpd.shutdown()
        sys.exit(2)
    page = b.new_page(viewport={"width": 390, "height": 844})
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    # A step that throws — a selector that times out because the thing it
    # drives is gone — used to end the run on a stack trace, losing every
    # finding made before it and saying nothing useful about the one that
    # mattered. A crash is a finding too, so it is caught and reported with
    # the rest.
    try:

        def wide() -> int:
            return page.evaluate("document.body.scrollWidth")

        # Every mark, in one place. Each entry is the page it belongs to, the
        # class that identifies it, the file it serves and how to describe it.
        #
        # One list rather than a list per check, because that is how the last
        # two were missed: the reserved-size check lived inside the site
        # logo's block and skipped the French mark entirely, and the green
        # check named two files by hand and skipped the Italian one when it
        # stopped being a hand-drawn roundel. Add a fourth mark here and every
        # check below picks it up.
        # The front door is not here any more: it carries a banner rather than
        # the site wordmark — artwork with a ground of its own, which is never
        # keyed, never quantised and never on a dark band, so every check
        # below would be asking it the wrong questions. It has its own block.
        # `logo-site.png` is still generated and is now on no page; it is kept
        # against the banner being a trial rather than a decision.
        # The fourth field says whether the mark was cut out by keying the
        # green card. Three were; the Italian one was not, because its
        # artwork is green in places and keying it deleted the lot — see
        # `key_is_solid` in make_icons.py. Only a keyed mark can be asked
        # whether any of the card survived, because on the unkeyed one the
        # card's colour and the artwork's are the same colour.
        MARKS = (
            ("/italian/", "is-italian", "logo.png", "the Italian mark", False),
            ("/french/year-7/", "is-french", "logo-french.png",
             "the Year 7 French mark", True),
            ("/science/year-7/", "is-science", "logo-science.png",
             "the Year 7 Science mark", True),
        )

        def strings_in(o):
            """Every string in a pack, however deeply it is nested."""
            if isinstance(o, dict):
                for v in o.values():
                    yield from strings_in(v)
            elif isinstance(o, list):
                for v in o:
                    yield from strings_in(v)
            elif isinstance(o, str):
                yield o
            elif isinstance(o, (int, float)):
                yield str(o)

        def bare_form(t: str) -> str:
            """What `packexercises.ts` strips a sentence down to."""
            flat_t = unicodedata.normalize("NFD", t.replace("\u00a0", " ").lower())
            flat_t = "".join(c for c in flat_t if unicodedata.category(c) != "Mn")
            flat_t = flat_t.replace("'", "").replace("\u2019", "")
            return " ".join(re.sub(r"[^a-z0-9 ]", " ", flat_t).split())

        def words_of(t: str) -> list[str]:
            """The tiles `packexercises.ts` cuts a sentence into."""
            return [w for w in (x.strip(".,").strip()
                                for x in t.replace("\u00a0", " ").split()) if w]

        def mark_reserves_right_space(img, what: str) -> None:
            """The width and height attributes against the file's own shape.

            Comparing the *rendered* box proves nothing: the stylesheet sets
            height:auto, so once the image has loaded the box takes the file's
            ratio whatever the attributes say. What the attributes decide is
            the space held before it loads, so a stale pair makes the page
            jump — and only on the first, uncached visit, which is the one
            visit nobody tests.

            Every mark needs this, not just the one it was first written for.
            It lived inside the site logo's block, so replacing the French
            artwork with one of a different shape sailed through.
            """
            nat = img.evaluate("e => [e.naturalWidth, e.naturalHeight, e.complete]")
            if not nat[2] or nat[0] == 0:
                fails.append(f"{what} did not load — the box is its width and height "
                             f"attributes, not the image")
                return
            attr = img.evaluate("e => [+e.getAttribute('width'), +e.getAttribute('height')]")
            if attr[0] and attr[1] and abs(attr[0] / attr[1] - nat[0] / nat[1]) > 0.02:
                fails.append(f"{what} reserves {attr[0]}x{attr[1]} for a file that is "
                             f"{nat[0]}x{nat[1]} — the page will jump as it loads")

        # --- the front door ----------------------------------------------------
        # Three choices and nothing else: Italian, Year 7 French, Year 7 Science.
        # Every one has to be here and every one has to go somewhere — a door
        # that 404s is worse than no door.
        #
        # An exact count rather than "at least one", so a door that disappears
        # is a failure and not a quiet absence. It is a number to update when a
        # subject is added, which is the cost of catching one that vanishes.
        WANT_DOORS = 3
        page.goto(f"{ROOT}/")

        doors = page.locator(".doors .door")
        notes.append(f"doors: {doors.count()} — {doors.all_inner_texts()!r}"[:120])
        if doors.count() != WANT_DOORS:
            fails.append(f"the front page offers {doors.count()} doors, "
                         f"expected {WANT_DOORS}")
        for n in range(doors.count()):
            href = doors.nth(n).get_attribute("href")
            got = page.request.get(f"http://127.0.0.1:{httpd.server_address[1]}{href}")
            if got.status != 200:
                fails.append(f"door {n + 1} goes to {href}, which is {got.status}")
        if wide() > 390:
            fails.append(f"front page scrolls sideways at 390px ({wide()}px)")
        if page.locator("a[href*='.pdf']").count():
            fails.append("PDF link on the front page")

        # --- the Italian contents, where the front page used to be -------------
        page.goto(f"{ROOT}/italian/")
        notes.append(f"italian contents cards: {page.locator('.cardlink').count()}")
        if page.locator(".cardlink").count() < 15:
            fails.append("the Italian contents page lost its cards")
        if not page.locator("a[href$='/progress/']").count():
            fails.append("no link to the progress page from the Italian contents")
        if wide() > 390:
            fails.append(f"the Italian contents scroll sideways at 390px ({wide()}px)")

        # Size, alt text and reserved space are measured for all three marks
        # together, further down. The one thing that is the site mark's alone:
        # its alt text must not name a subject, because it stands for a site
        # that teaches two.
        page.goto(f"{ROOT}/")
        site_mark = page.locator(".logomark.is-site")
        if site_mark.count() == 1 and "italian" in (
                site_mark.get_attribute("alt") or "").lower():
            fails.append("the site logo's alt text still names one subject")

        # No green anywhere in either wordmark.
        #
        # The DDB artwork arrived as a PNG that had already been cut out, and
        # cut out badly: binary alpha, and whole patches of the green card it
        # was drawn on left opaque — a circle bottom left, another bottom
        # right, a patch above the second D. On the cream theme they read as
        # olive smudges and on the navy one as holes. Corners alone would
        # never have caught it, because the corners were already clear.
        #
        # The test is proximity to that specific green, not greenness.
        # "Any pixel where green beats the other two" was the first version
        # and it is unsound: yellow blended with blue makes green, this
        # artwork has yellow shapes against blue ones, and every downscale
        # averages the boundary. It reported 424 failures on a correct file,
        # all of them muted olive 90-100 away in RGB from the card's colour.
        # What matters is whether the card itself is still there.
        #
        # Proximity alone is not enough either, and the science mark is what
        # showed it. Every mark picks up a rim of near-transparent pixels at
        # the resize, because averaging artwork against the blanked
        # (0, 0, 0, 0) behind it drags it toward black — and this artwork's
        # cyan, dragged toward black, lands at about (45, 102, 111), which is
        # 83 away in RGB and inside the radius. It is teal, not the card.
        #
        # So the pixel also has to be shaped like the card: green above blue,
        # which it is by 90 in the card and by -6 to -17 in the rim. That is
        # physical rather than a widened tolerance, and it is needed because
        # at these alphas nothing else can be trusted — a browser canvas is
        # premultiplied, so round-tripping a pixel at alpha 18 through
        # getImageData loses most of its colour. That rounding is the only
        # reason three of the four marks were passing this: the same rim is
        # on all of them, and the quantiser and the round-trip happened to
        # move some of it out of the radius. A check passing by luck looks
        # exactly like a check passing.
        checked_green = 0
        for _, _, name, _, keyed in MARKS:
            if not keyed:
                continue
            checked_green += 1
            got = page.request.get(
                f"http://127.0.0.1:{httpd.server_address[1]}{BASE}/{name}")
            if got.status != 200:
                fails.append(f"{name} is {got.status}")
                continue
            seen = page.evaluate("""async (bytes) => {
                const blob = new Blob([new Uint8Array(bytes)], {type: 'image/png'});
                const bmp = await createImageBitmap(blob);
                const c = new OffscreenCanvas(bmp.width, bmp.height);
                const g = c.getContext('2d');
                g.drawImage(bmp, 0, 0);
                const d = g.getImageData(0, 0, bmp.width, bmp.height).data;
                const BG = [4, 164, 74], R = 100;
                let solid = 0, edge = 0, opaque = 0;
                for (let i = 0; i < d.length; i += 4) {
                  const [r, gg, b, a] = [d[i], d[i+1], d[i+2], d[i+3]];
                  if (a < 16) continue;
                  opaque++;
                  const far = Math.hypot(r - BG[0], gg - BG[1], b - BG[2]);
                  // ...and shaped like it: the card's green sits 90 above
                  // its blue. The dark teal rim sits below its own blue.
                  if (far < R && gg - b > 20) { a > 200 ? solid++ : edge++; }
                }
                return {w: bmp.width, h: bmp.height, solid, edge, opaque};
            }""", list(got.body()))
            notes.append(f"{name}: {seen['solid']} background-green pixels in the "
                         f"artwork, {seen['edge']} in its edges")
            if seen["solid"]:
                fails.append(f"{name} has {seen['solid']} opaque pixel(s) of the green "
                             f"card it was drawn on — it was not fully keyed out")
            # A rim of it on the edges is the other way this goes wrong: a
            # resize that averages the colour behind transparent pixels into
            # the ones beside them. One or two is rounding; a hundred is a halo.
            if seen["edge"] > 50:
                fails.append(f"{name} has {seen['edge']} edge pixels of the background "
                             f"green — the resize bled it in from behind the "
                             f"transparency")
        # "No card survived" passes for free if nothing was looked at, and
        # the keyed flag is exactly the kind of field that gets turned off
        # one mark at a time until this is checking nothing.
        notes.append(f"keyed marks checked for surviving card: {checked_green}")
        if checked_green < 2:
            fails.append(f"only {checked_green} mark(s) were checked for the green "
                         f"card — the rest are flagged unkeyed, so this check is "
                         f"passing on almost nothing")

        # The manifest used to be a static file carrying the old repository
        # name, so a rename broke the installed app and nothing said a word.
        manifest = page.request.get(
            f"http://127.0.0.1:{httpd.server_address[1]}{BASE}/manifest.webmanifest")
        if manifest.status != 200:
            fails.append(f"the manifest is {manifest.status}")
        else:
            data = json.loads(manifest.text())
            notes.append(f"manifest start_url: {data['start_url']!r}")
            for field in ("start_url", "scope"):
                if not data[field].startswith(BASE):
                    fails.append(f"the manifest's {field} is {data[field]!r}, "
                                 f"not under {BASE}")
            for ico in data["icons"]:
                got = page.request.get(
                    f"http://127.0.0.1:{httpd.server_address[1]}{ico['src']}")
                if got.status != 200:
                    fails.append(f"the manifest names {ico['src']}, which is {got.status}")

        # --- the record sheets -------------------------------------------------
        page.goto(f"{ROOT}/progress/")
        sheets = page.locator(".sheet").count()
        boxes = page.locator(".sheet .box").count()
        notes.append(f"record sheets: {sheets}, tick boxes: {boxes}")
        if sheets < 1:
            fails.append("no record sheet on the progress page")
        if boxes < 10:
            fails.append(f"only {boxes} tick boxes across the sheets")
        if page.locator(".sheet input").count():
            fails.append("the sheets have form controls — they are paper, nothing is stored")
        if wide() > 390:
            fails.append("progress page scrolls sideways at 390px")

        # every session and every can-do of unit 1 has its own box
        unit1 = page.locator("#unit-1")
        if unit1.count() and unit1.locator(".box").count() != 10:
            fails.append(f"unit 1 sheet has {unit1.locator('.box').count()} boxes, expected 10")

        # --- the reference pages -----------------------------------------------
        for slug in ("teaching-plan", "stage-1-units-1-14", "grammar-checklist"):
            page.goto(f"{ROOT}/reference/{slug}/")
            h1 = page.locator("h1").first.inner_text()
            notes.append(f"reference/{slug}: {h1!r}")
            if not h1.strip():
                fails.append(f"reference/{slug} has no heading")
            if page.locator("main").inner_text().count("<") > 2:
                fails.append(f"reference/{slug} is showing raw markup")
            if wide() > 390:
                fails.append(f"reference/{slug} scrolls sideways at 390px")

        # --- the trail, on every page below the contents ------------------------
        # The pages are long, so a link that only exists in the footer is not
        # navigation: the trail has to still be on screen once you have scrolled.
        for path, expected in (
            ("/italian/", "Home › Italian"),
            ("/units/1/", "Home › Italian › Unit 01"),
            ("/units/1/sessions/2/", "Home › Italian › Unit 01 › Session 2"),
            ("/units/1/sessions/2/cards/", "Home › Italian › Unit 01 › Session 2 › Flashcards"),
            ("/progress/", "Home › Italian › Progress"),
            ("/reference/teaching-plan/", "Home › Italian › Teaching plan"),
            ("/french/year-7/", "Home › Year 7 French"),
            ("/french/year-7/packs/countries/", "Home › Year 7 French › Pack 5"),
            ("/french/year-7/packs/countries/cards/",
             "Home › Year 7 French › Pack 5 › Flashcards"),
            ("/french/year-7/tests/writing/", "Home › Year 7 French › Writing"),
        ):
            page.goto(f"{ROOT}{path}")
            crumbs = page.locator(".crumbs li")
            got = " › ".join(crumbs.all_inner_texts())
            if got != expected:
                fails.append(f"{path} trail is {got!r}, expected {expected!r}")
        notes.append(f"breadcrumb trails checked on 10 pages, last: {got!r}")
        # The site's mark in the breadcrumb bar — the one piece of branding on a
        # page that is not the front door. It lives inside the centred row: put it
        # before the row and it pins itself to the window's edge and drags the
        # crumbs out of line, which is what the first attempt did.
        for width in (1100, 390):
            page.set_viewport_size({"width": width, "height": 700})
            page.goto(f"{ROOT}/french/year-7/packs/greetings/")
            row = page.locator(".crumbrow")
            mark = page.locator(".crumbmark")
            if mark.count() == 0:
                fails.append("no site mark in the breadcrumb bar")
                break
            rb, mb = row.bounding_box(), mark.bounding_box()
            off_centre = abs(rb["x"] - (width - rb["width"] - rb["x"]))
            notes.append(f"crumb row at {width}px: x={round(rb['x'])} "
                         f"w={round(rb['width'])}, off-centre by {round(off_centre)}px")
            if off_centre > 1:
                fails.append(f"the breadcrumb row is off-centre at {width}px by "
                             f"{round(off_centre)}px — the mark is outside it")
            if mb["x"] < rb["x"] - 1:
                fails.append(f"the mark sits left of the crumb row at {width}px")
            if page.evaluate("document.body.scrollWidth") > width:
                fails.append(f"the breadcrumb bar scrolls sideways at {width}px")
        page.set_viewport_size({"width": 390, "height": 844})


        page.goto(f"{ROOT}/units/1/sessions/2/")
        page.evaluate("window.scrollTo(0, 1400)")
        page.wait_for_timeout(200)
        stuck = page.locator(".crumbs").bounding_box()
        if not stuck or round(stuck["y"]) != 0:
            fails.append("the breadcrumb does not stay on screen when the page scrolls")
        page.locator(".crumbs a:has-text('Unit 01')").click()
        page.wait_for_load_state()
        if "sound of it" not in page.locator("h1").first.inner_text():
            fails.append("the breadcrumb's unit link does not go to the unit")

        # --- a unit, then a lesson ---------------------------------------------
        page.goto(f"{ROOT}/units/1/")
        rows = page.locator(".sessionrow").count()
        notes.append(f"unit 1 session rows: {rows}")
        if rows != 5:
            fails.append(f"unit 1 has {rows} session rows, expected 5")

        # The unit file and the template both used to render the can-do list, its
        # heading and the insist note, so the page carried each of them twice.
        headings = page.locator("main h2").all_inner_texts()
        duplicated = {h for h in headings if headings.count(h) > 1}
        notes.append(f"unit 1 sections: {len(headings)}")
        if duplicated:
            fails.append(f"unit page renders a section twice: {sorted(duplicated)}")
        candos = page.locator("main .plain li").all_inner_texts()
        repeated = {c for c in candos if candos.count(c) > 1}
        if repeated:
            fails.append(f"unit page lists the same item twice: {sorted(repeated)[:2]}")

        # The can-do heading counts to the next unit. It used to count past the end.
        units = len(json.loads((REPO / "src/data/stage1.json").read_text(encoding="utf-8")))
        for h in headings:
            m = re.search(r"BEFORE UNIT (\d+)", h.upper())
            if m and int(m.group(1)) > units:
                fails.append(f"unit page points at Unit {m.group(1)}, past the last "
                             f"unit of Stage 1 ({units})")

        page.goto(f"{ROOT}/units/1/sessions/2/")
        if "hard and soft" not in page.title():
            fails.append(f"session 2 title wrong: {page.title()!r}")
        if wide() > 390:
            fails.append("session page scrolls sideways at 390px")

        # The deck is the point of the session, so its link is above the content
        # and opens beside it rather than navigating away from the lesson.
        cue = page.locator(".deckcue")
        if not cue.count():
            fails.append("no flashcards link at the top of the session page")
        else:
            top = page.evaluate("document.querySelector('.deckcue').getBoundingClientRect().top")
            notes.append(f"deck link at y={round(top)}: {cue.inner_text()!r}")
            if top > 400:
                fails.append(f"flashcards link is not immediately visible (y={round(top)})")
            if cue.get_attribute("target") != "_blank":
                fails.append("flashcards link does not open in a new tab")

        # --- the flashcard app -------------------------------------------------
        page.goto(f"{ROOT}/units/1/sessions/1/cards/")
        page.wait_for_selector("#decks .chip")
        decks = page.locator("#decks .chip").all_inner_texts()
        notes.append(f"decks: {decks}")

        # The chips are built by the script, so they do not carry the scope
        # attribute and their styles have to be written to reach them. When that
        # breaks nothing throws — the chips just render as bare buttons reading
        # "Vowels5" — so it is asserted rather than eyeballed.
        chip = page.evaluate('''() => {
          const c = document.querySelector(".chip");
          const n = document.querySelector(".chip .n");
          const on = document.querySelector('.chip[aria-pressed="true"]');
          return {
            radius: parseFloat(getComputedStyle(c).borderRadius),
            gap: parseFloat(getComputedStyle(n).marginLeft),
            selected: getComputedStyle(on).backgroundColor,
          };
        }''')
        notes.append(f"chip: radius {chip['radius']}px, count gap {chip['gap']}px")
        if chip["radius"] < 20:
            fails.append("deck chips are not styled — scoped CSS is not reaching them")
        if chip["gap"] < 2:
            fails.append("no gap between a deck name and its count (renders as 'Vowels5')")
        if chip["selected"] in ("rgba(0, 0, 0, 0)", "transparent"):
            fails.append("the selected deck chip is not highlighted")
        first_face = page.locator("#face").inner_text()
        pos = page.locator("#position").inner_text()
        notes.append(f"opens on: {first_face!r} at {pos!r}")
        if not pos.startswith("1"):
            fails.append(f"deck does not open on card 1 ({pos})")

        page.locator("#card").click()                      # flip
        back = page.locator("#face").inner_text()
        if back == first_face:
            fails.append("card does not flip")
        notes.append(f"back of card 1: {back.splitlines()[0]!r}")

        page.locator("#next").click()
        if page.locator("#face").inner_text() == first_face:
            fails.append("forward arrow does not advance")
        page.locator("#prev").click(); page.locator("#prev").click()
        wrapped = page.locator("#position").inner_text()
        notes.append(f"wraps backwards to: {wrapped!r}")
        if not wrapped.startswith("5"):
            fails.append(f"arrows do not wrap ({wrapped})")

        page.locator("#decks .chip").nth(1).click()        # switch deck
        notes.append(f"after deck switch: {page.locator('#position').inner_text()!r}")
        if not page.locator("#position").inner_text().startswith("1"):
            fails.append("deck switch does not reset to card 1")

        total = sum(int(re.search(r"(\d+)$", d).group(1)) for d in decks)
        notes.append(f"cards in this deck page: {total}")
        if total != 15:
            fails.append(f"expected 15 cards, found {total}")

        # --- English first, where it means anything -----------------------------
        # It reverses a word card so the English is the prompt. A rule deck has no
        # such side, and a deck that answers five words with one sentence reverses
        # into five identical prompts, so the control is only offered where it
        # does something. Offering it everywhere is what made it look broken.
        page.goto(f"{ROOT}/units/2/sessions/1/cards/")
        page.wait_for_selector("#decks .chip")
        page.locator("#decks .chip").first.click()          # the rule deck
        if page.locator("#reversewrap").is_visible():
            fails.append("English first is offered on a deck of rule cards")

        page.locator("#decks .chip").nth(1).click()         # a word deck
        if not page.locator("#reversewrap").is_visible():
            fails.append("English first is not offered on a deck of word cards")
        else:
            forward = page.locator("#face").inner_text().strip()
            page.locator("#reverse").check()
            reversed_front = page.locator("#face").inner_text().strip()
            page.locator("#card").click()
            reversed_back = page.locator("#face").inner_text().splitlines()[0].strip()
            notes.append(f"English first: {forward!r} becomes {reversed_front!r}")
            if reversed_front == forward:
                fails.append("English first does not change the prompt")
            if reversed_back != forward:
                fails.append(f"English first shows {reversed_back!r} on the back, "
                             f"expected {forward!r}")
            page.locator("#decks .chip").first.click()      # back to the rule deck
            if page.locator("#reverse").is_checked():
                fails.append("English first stays ticked on a deck it cannot apply to")

        # The stress deck answers every card with the same sentence.
        page.goto(f"{ROOT}/units/1/sessions/4/cards/")
        page.wait_for_selector("#decks .chip")
        page.locator("#decks .chip:has-text('Stress')").click()
        if page.locator("#reversewrap").is_visible():
            fails.append("English first is offered on a deck whose answers are all the same")

        page.goto(f"{ROOT}/units/1/sessions/1/cards/")
        page.wait_for_selector("#decks .chip")

        # --- print view --------------------------------------------------------
        page.emulate_media(media="print")
        printed = page.locator(".printsheets .sheet").count()
        notes.append(f"print sheets: {printed}")
        if printed < 2:
            fails.append("print sheets not built")
        page.emulate_media(media="screen")

        # --- every icon and the manifest resolve under the base path ------------
        for sel in ("link[rel=manifest]", "link[rel=icon][sizes='32x32']",
                    "link[rel=icon][sizes='16x16']", "link[rel=apple-touch-icon]"):
            href = page.get_attribute(sel, "href")
            if not href:
                fails.append(f"no {sel} on the page")
                continue
            got = page.request.get(f"http://127.0.0.1:{httpd.server_address[1]}{href}")
            notes.append(f"{sel.split('[')[0]} {href.rsplit('/',1)[-1]} → {got.status}")
            if got.status != 200:
                fails.append(f"{sel} does not resolve ({href})")

        # ----------------------------------------------------------------------
        # Year 7 French
        # ----------------------------------------------------------------------

        page.goto(f"{ROOT}/french/year-7/")
        tests = page.locator(".testcard").count()
        # The pack grid, not every link on the page — the hub also offers the
        # mixed deck, and counting all of them made that look like an 11th pack.
        packs = page.locator("#packs .cardlink").count()
        notes.append(f"french hub: {tests} test card(s), {packs} pack card(s)")
        if tests != 2:
            fails.append(f"the French hub shows {tests} tests, expected 2")
        if packs != 10:
            fails.append(f"the French hub shows {packs} packs, expected 10")
        if page.locator("a[href$='/mix/']").count() == 0:
            fails.append("the French hub does not offer the mixed deck")
        if wide() > 390:
            fails.append(f"the French hub scrolls sideways at 390px ({wide()}px)")
        stamps = page.locator(".countdown time").count()
        if stamps < 2:
            fails.append("a test card has no date on it")

        page.goto(f"{ROOT}/french/year-7/packs/tricky-spellings/")
        ready = page.locator(".exercise.ready").count()
        written = page.locator(".exercise").count()
        notes.append(f"tricky spellings: {ready} of {written} exercise(s) booted")
        if written == 0:
            fails.append("the tricky spellings pack has no exercises")
        if ready != written:
            fails.append(f"{written - ready} exercise(s) did not start")

        # The exercises are built by script, so their styling hangs off .exercise
        # rather than reaching them directly — the same trap the deck chips fell
        # into. An unstyled button is not invisible, it is the browser's own grey
        # one, so this compares the paint with the site's accent rather than only
        # asking whether anything was painted. Checked both ways against the bug:
        # with the rule written as `.exercise :global(.exbtn)` — which is Astro
        # <style> syntax and not valid in a plain stylesheet — the button comes
        # back rgb(239,239,239) and this fails, as it should.
        painted = page.evaluate("""() => {
          const b = document.querySelector('.exercise .exbtn');
          if (!b) return null;
          const accent = getComputedStyle(document.documentElement)
              .getPropertyValue('--accent').trim();
          const probe = document.createElement('div');
          probe.style.color = accent;
          document.body.appendChild(probe);
          const want = getComputedStyle(probe).color;
          probe.remove();
          return { got: getComputedStyle(b).backgroundColor, want };
        }""")
        if painted is None:
            fails.append("no exercise button to check the styling of")
        else:
            notes.append(f"exercise button: {painted['got']} (accent {painted['want']})")
            if painted["got"] != painted["want"]:
                fails.append(f"exercise buttons are unstyled — {painted['got']}, "
                             f"expected the accent {painted['want']}")

        # Strict marking, driven the way he would drive it.
        #
        # The punctuation drill is the one used rather than the spelling drill,
        # because it is not shuffled: its second item is always `ca va` → `Ça va ?`
        # So the near miss below is always a real near miss. Driving the shuffled
        # drill instead meant the accent was only tested when the random pick
        # happened to produce an accented word, and a check that sometimes does
        # nothing reads exactly like one that passed.
        page.goto(f"{ROOT}/french/year-7/packs/greetings/")
        # The greetings pack derives its own punctuation drill from its own
        # sentences now, so the id is the derived one.
        wd = page.locator("#ex-own-punctuation")
        if wd.count() == 0:
            fails.append("the greetings pack has no punctuation drill")
        else:
            items = page.evaluate("""() => JSON.parse(
                document.querySelector('#ex-own-punctuation .ex-data').textContent).items""")

            def drill(answer: str) -> str:
                wd.locator(".exinput").fill(answer)
                wd.get_by_text("Check").click()
                return wd.locator(".exresult").inner_text()

            def wanted() -> str:
                """The answer to the question actually on screen.

                The drill is shuffled and derived from the pack, so the item
                at index 0 of the data is not the one being asked. Reading the
                prompt off the page and looking it up is the only way this
                stays true to what somebody is looking at.
                """
                shown = wd.locator(".exprompt").inner_text().strip()
                for it in items:
                    if it["prompt"].strip() == shown:
                        return it["answer"]
                return ""

            first = wanted()
            if not first:
                fails.append("could not find the answer to the question on screen")
                first = items[0]["answer"]
            said = drill(first)
            notes.append(f"punctuation drill: {first!r} → {said.splitlines()[0]!r}")
            if "Correct" not in said:
                fails.append(f"the right answer {first!r} was marked wrong: {said!r}")

            # Step on until the question on screen is one with an accent in its
            # answer, so the near-miss test has something to drop.
            want = ""
            for _ in range(len(items)):
                wd.get_by_text("Next").click()
                page.wait_for_timeout(60)
                cand = wanted()
                if cand and (unicodedata.normalize("NFD", cand)
                             .encode("ascii", "ignore").decode("ascii")) != cand:
                    want = cand
                    break
                if cand:
                    drill(cand)               # answer it so Next appears again
            flat = (unicodedata.normalize("NFD", want)
                    .encode("ascii", "ignore").decode("ascii"))
            if flat == want:
                fails.append(f"the near-miss item {want!r} has no accent to drop — "
                             "this check is no longer checking anything")
            else:
                said = drill(flat)
                notes.append(f"near miss: {flat!r} → {said.splitlines()[0]!r}")
                if "Correct" in said:
                    fails.append(f"{flat!r} was accepted — the writing test marks accents")
                marks = wd.locator("mark").all_inner_texts()
                notes.append(f"marked as missing: {marks}")
                if not marks:
                    fails.append("a wrong answer does not show what was missing")

            # And the two things that are forgiven, because they are the keyboard
            # rather than the French.
            page.reload()
            wd = page.locator("#ex-own-punctuation")
            on_screen = wanted() or items[0]["answer"]
            forgiving = on_screen.replace("'", "\u2019").replace(" !", "!")
            if forgiving != on_screen:
                wd.locator(".exinput").fill(forgiving)
                wd.get_by_text("Check").click()
                said = wd.locator(".exresult").inner_text()
                notes.append(f"curly apostrophe: {forgiving!r} → {said.splitlines()[0]!r}")
                if "Correct" not in said:
                    fails.append(f"{forgiving!r} was rejected — a curly apostrophe and "
                                 "a missing space before ! are keyboard differences")

        # Every exercise that shows one item at a time can go back as well as
        # forward. All four shipped with a Next and no Back, which on the speaking
        # practice — where nothing is marked and the point is repeating a question
        # until it comes out cleanly — left no way to hear it again.
        #
        # The unmarked kind wraps; the marked ones do not, and a question already
        # answered comes back read-only so the count at the end stays honest.
        page.goto(f"{ROOT}/french/year-7/packs/speaking-answers/")
        sp = page.locator("#ex-speaking-practice")
        back = sp.get_by_text("← Back")
        if back.count() == 0:
            fails.append("the speaking practice has no Back button")
        elif not back.is_visible():
            fails.append("the speaking practice offers no Back on its first "
                         "question — nothing here is marked, so it should wrap "
                         "round to the last")
        else:
            start = sp.locator(".expos").inner_text()
            back.click()
            wrapped = sp.locator(".expos").inner_text()
            notes.append(f"speaking practice: Back from {start!r} goes to {wrapped!r}")
            if wrapped == start:
                fails.append("Back on the speaking practice does nothing")
            if not wrapped.startswith("5 of"):
                fails.append(f"Back from the first question should wrap to the last, got {wrapped!r}")
            sp.get_by_text("Show the model answer").click()
            sp.get_by_text("Next →").click()
            if sp.locator(".exanswer").is_visible():
                fails.append("the model answer stays uncovered when the question changes")

        # Revealing shows both halves: what was asked and what to say, each in
        # French and in English. The French question sits alone at the top of the
        # card, so somebody unsure what it means gets nothing from the answer.
        page.goto(f"{ROOT}/french/year-7/packs/speaking-answers/")
        sp = page.locator("#ex-speaking-practice")
        sp.get_by_text("Show the model answer").click()
        halves = sp.locator(".exblock")
        notes.append(f"revealed halves: {halves.count()}")
        if halves.count() != 2:
            fails.append(f"the reveal shows {halves.count()} block(s), expected the "
                         f"question and the answer")
        else:
            asked = sp.locator(".exblock.asked")
            said = sp.locator(".exblock.said")
            for part, what in ((asked, "question"), (said, "answer")):
                if part.locator(".fr").count() == 0:
                    fails.append(f"the revealed {what} has no French")
                if part.locator(".en").count() == 0:
                    fails.append(f"the revealed {what} has no English")
            # The question block must actually repeat the question, not the answer.
            shown = asked.locator(".fr").inner_text()
            onCard = sp.locator(".exq").inner_text()
            if shown.replace("\u00a0", " ").strip() != onCard.replace("\u00a0", " ").strip():
                fails.append(f"the revealed question is {shown!r}, not the one asked, {onCard!r}")
            # And the two must be told apart by more than their order.
            tints = [part.evaluate("e => getComputedStyle(e).backgroundColor")
                     for part in (asked, said)]
            notes.append(f"question/answer tints: {tints}")
            if tints[0] == tints[1]:
                fails.append("the question and the answer are tinted the same")

        # --- the voice that reads the French ------------------------------------
        #
        # The ♪ Hear it button is only honest if the device has a French voice.
        # Before this was checked, the code asked `"speechSynthesis" in window`
        # — true in every modern browser whatever voices are installed — so two
        # things both happened: a machine with no voices showed a button that
        # did nothing when pressed, and a machine with English voices and no
        # French one read *Comment tu t'appelles ?* in an English accent, which
        # is worse than silence in a pronunciation drill.
        #
        # Neither is visible by reading the page: the DOM is identical either
        # way. So the voice list is replaced before the page's own scripts run
        # and the button is driven against each shape of device. `localService`
        # false marks a voice that has to be fetched, which is silent offline.
        #
        # Every case runs in its own context, because the chosen voice is
        # remembered and would otherwise leak into the next one.
        VOICE_STUB = """
        (voices, late) => {
          window.__spoken = [];
          const all = voices.map(v => ({ name: v[0], lang: v[1],
                                         localService: v[2] !== false, default: false }));
          let listeners = [];
          let ready = !late;
          const stub = {
            getVoices: () => (ready ? all : []),
            cancel: () => {},
            speak: u => window.__spoken.push({ text: u.text, voice: u.voice && u.voice.name,
                                               lang: u.lang, rate: u.rate }),
            addEventListener: (t, f) => {
              if (t !== 'voiceschanged') return;
              listeners.push(f);
              setTimeout(() => { ready = true; listeners.forEach(g => g()); }, 50);
            },
            removeEventListener: (t, f) => { listeners = listeners.filter(g => g !== f); },
          };
          // A plain assignment to window.speechSynthesis fails silently: it is a
          // read-only accessor on Window.prototype. This cost a run of eight
          // false failures before it was spotted.
          Object.defineProperty(window, 'speechSynthesis',
                                { value: stub, configurable: true });
          Object.defineProperty(window, 'SpeechSynthesisUtterance',
                                { value: function (text) { this.text = text; },
                                  configurable: true });
          window.__stubbed = window.speechSynthesis === stub;
        }
        """
        VOICE_CASES = [
            # label,                   voices,                                      late
            ("no voices at all",       [],                                          False),
            ("English voices only",    [["Daniel", "en-GB"], ["Samantha", "en-US"]], False),
            ("one French voice",       [["Marie", "fr-FR"]],                        False),
            ("French, best last",      [["Microsoft Hortense", "fr-FR"],
                                        ["Thomas", "fr-FR"]],                       False),
            ("French arriving late",   [["Thomas", "fr-FR"]],                       True),
            ("French and English",     [["Daniel", "en-GB"], ["Amélie", "fr-CA"]],  False),
            ("underscore locale",      [["Julie", "fr_FR"]],                        False),
            ("network voice alone",    [["Google français", "fr-FR", False]],       False),
            # Two voices, one of them network-only, so there is a picker for the
            # wi-fi warning to appear on. With a single voice no picker renders,
            # which made the first version of that assertion dead code — it
            # passed against a build with the warning deliberately removed.
            ("network voice listed",   [["Thomas", "fr-FR"],
                                        ["Google français", "fr-FR", False]],       False),
        ]
        is_fr = lambda lang: lang.lower().replace("_", "-").startswith("fr")
        # French puts a no-break space before "!" and "?" on screen; what is
        # spoken normalises it, so every comparison flattens both sides.
        flat = lambda t: t.replace(" ", " ").replace(" ", " ").strip()

        for label, voices, late in VOICE_CASES:
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            vp = ctx.new_page()
            try:
                vp.add_init_script(f"({VOICE_STUB})({json.dumps(voices)}, "
                                   f"{json.dumps(late)})")
                vp.goto(f"{ROOT}/french/year-7/packs/speaking-answers/")
                vp.wait_for_timeout(2200)
                if not vp.evaluate("window.__stubbed === true"):
                    fails.append(f"voices [{label}]: the stub did not install, so this "
                                 f"case proved nothing")
                    continue

                french = [v[0] for v in voices if is_fr(v[1])]
                # The speaker on the question of the speaking practice. It is
                # a glyph now, not a button reading "Hear it" — see the
                # speaker rules in CLAUDE.md.
                btn = vp.locator("#ex-speaking-practice .exq .sayit")
                shown = btn.count() > 0 and btn.first.is_visible()

                if not french:
                    # The whole point. `hidden` alone is not enough to assert:
                    # any class setting `display` beats [hidden], so measure it.
                    if shown:
                        disp = btn.first.evaluate("e => getComputedStyle(e).display")
                        fails.append(f"voices [{label}]: a speaker is offered with no French "
                                     f"voice (display: {disp}) — it reads English or nothing")
                    # And none of the others on the page either: a pack marks
                    # every French word, so a leak here is fifty speakers.
                    everywhere = vp.evaluate(
                        """() => Array.from(document.querySelectorAll('.sayit'))
                             .filter(b => getComputedStyle(b).display !== 'none').length""")
                    if everywhere:
                        fails.append(f"voices [{label}]: {everywhere} speaker(s) shown on the "
                                     f"page with no French voice installed")
                    picker = vp.locator("#fr-voice")
                    if picker.count() and picker.first.is_visible():
                        fails.append(f"voices [{label}]: a voice picker with no French voice")
                    # And not the speed control either: it would set the pace
                    # of audio that cannot play.
                    row = vp.locator("#fraudio")
                    if row.count() and row.first.is_visible():
                        fails.append(f"voices [{label}]: the audio controls are shown with "
                                     f"no French voice to use them on")
                    continue

                if not shown:
                    fails.append(f"voices [{label}]: no speaker on the question though the "
                                 f"device has {french}")
                    continue                       # a finding, not an exception

                btn.first.click()
                vp.wait_for_timeout(150)
                spoken = vp.evaluate("window.__spoken || []")
                if not spoken:
                    fails.append(f"voices [{label}]: the speaker was pressed and said nothing")
                    continue
                u = spoken[-1]
                want = "Thomas" if "Thomas" in french else french[0]
                if u["voice"] != want:
                    fails.append(f"voices [{label}]: spoke with {u['voice']!r}, "
                                 f"expected {want!r}")
                if not is_fr(str(u["lang"])):
                    fails.append(f"voices [{label}]: utterance lang is {u['lang']!r}")
                # Not a fixed number any more: the speed is a setting, and
                # which number is correct is the speed checks' business. What
                # matters here is that it is deliberately below a
                # conversational pace, which is the bug this caught before —
                # the rate left at 1.
                if not (0.5 <= u["rate"] < 1.0):
                    fails.append(f"voices [{label}]: rate is {u['rate']!r} — the audio is "
                                 f"not slowed below a conversational pace")
                on_card = vp.locator("#ex-speaking-practice .exq").inner_text()
                if flat(u["text"]) != flat(on_card):
                    fails.append(f"voices [{label}]: spoke {flat(u['text'])!r} while the "
                                 f"card showed {flat(on_card)!r}")

                # The picker exists only where there is a choice. On a phone with
                # one French voice it must not be rendered at all. It lives in
                # the section's audio controls now, not inside one exercise.
                picker = vp.locator("#fr-voice")
                has_picker = picker.count() > 0 and picker.first.is_visible()
                if len(french) > 1:
                    if not has_picker:
                        fails.append(f"voices [{label}]: {len(french)} French voices and "
                                     f"no way to choose between them")
                    else:
                        if picker.first.input_value() != want:
                            fails.append(f"voices [{label}]: the picker starts on "
                                         f"{picker.first.input_value()!r}, not {want!r}")
                        other = [v for v in french if v != want][0]
                        picker.first.select_option(other)
                        vp.wait_for_timeout(150)
                        after = vp.evaluate("window.__spoken || []")[-1]
                        if after["voice"] != other:
                            fails.append(f"voices [{label}]: choosing {other!r} still "
                                         f"spoke with {after['voice']!r}")
                        kept = vp.evaluate("localStorage.getItem('fr7:voice')")
                        if kept != other:
                            fails.append(f"voices [{label}]: the chosen voice was not "
                                         f"remembered (stored {kept!r})")
                elif has_picker:
                    fails.append(f"voices [{label}]: a picker offering one voice")

                # A voice that is fetched rather than installed goes quiet on a
                # train, so it has to say so where it is chosen.
                if has_picker and any(len(v) > 2 and v[2] is False for v in voices):
                    labels = picker.first.evaluate(
                        "e => Array.from(e.options).map(o => o.textContent)")
                    if not any("wi-fi" in t for t in labels):
                        fails.append(f"voices [{label}]: a network-only voice is offered "
                                     f"without saying it needs one")
            except Exception as why:               # a crash here is a finding
                fails.append(f"voices [{label}] crashed: {str(why).splitlines()[0]}")
            finally:
                ctx.close()
        notes.append(f"voice cases driven: {len(VOICE_CASES)}")

        # --- a pack's own practice -------------------------------------------
        #
        # *Spell it* was one file of 59 items shared by seven packs and *What
        # does it mean?* one of 15 shared by six, so a pack's practice asked
        # about every word in the course and asked the identical questions on
        # each pack. They are built from the pack now — see `packexercises.ts`.
        #
        # The rule that matters more than the duplication: **this invents no
        # French**. The source is the class's own notebook, and a drill that
        # needed a word the pack does not have would be a drill that must not
        # exist. So every string in a derived exercise has to be findable in
        # that pack's own data, verbatim.
        packs_dir = REPO / "src" / "data" / "french" / "packs"
        derived_seen = 0
        sets_seen: dict[tuple, list[str]] = {}
        for pack_file in sorted(packs_dir.glob("*.json")):
            pack = json.loads(pack_file.read_text(encoding="utf-8"))
            slug = pack["slug"]
            # Walk the parsed data rather than scanning the JSON text. A regex
            # over the text loses its quote pairing on any string longer than
            # it allows for, and silently stops finding the later ones.
            own = list(strings_in(pack))
            own_flat = {t.replace("\u00a0", " ") for t in own}
            own_bare = {bare_form(t) for t in own}
            own_words = {w for t in own for w in words_of(t)}
            page.goto(f"{ROOT}/french/year-7/packs/{slug}/")
            page.wait_for_timeout(400)
            found = page.evaluate("""() => {
                const out = [];
                document.querySelectorAll('[data-exercise]').forEach(sec => {
                  const d = sec.querySelector('script.ex-data');
                  if (d) out.push(JSON.parse(d.textContent));
                });
                return out;
            }""")
            for ex in found:
                items = ex.get("items") or []
                # Key on whatever the exercise actually asks, not on prompts
                # alone: an `order` exercise has tiles and no prompt, and a
                # `reveal` may have questions, so keying on prompts made every
                # one of them look identical to every other.
                key = tuple(
                    str(i.get("prompt") or i.get("question") or i.get("statement")
                        or " ".join(i.get("tiles") or []) or i.get("answer") or "")
                    for i in items)
                if key and any(k for k in key):
                    sets_seen.setdefault(key, []).append(f"{slug}/{ex['id']}")
                if not str(ex["id"]).startswith("own-"):
                    continue
                derived_seen += 1
                for it in items:
                    vals = [str(it.get("prompt", "")), str(it.get("answer", ""))]
                    vals += [str(t) for t in (it.get("tiles") or [])]
                    for v in vals:
                        if not v:
                            continue
                        w = v.replace("\u00a0", " ")
                        # Three ways a derived string is the pack's own: as it
                        # stands; stripped of its accents, marks and capitals,
                        # which is what the punctuation drill prompts with; or
                        # as one word of a sentence, which is what the ordering
                        # tiles are. Anything else was invented.
                        if w in own_flat or w in own_bare or w in own_words:
                            continue
                        fails.append(f"{slug}/{ex['id']}: {v!r} is not in that "
                                     f"pack's own data, nor a stripped or split "
                                     f"form of it — a derived exercise invented "
                                     f"French")
        notes.append(f"derived exercises built from their own pack: {derived_seen}")
        if derived_seen < 6:
            fails.append(f"only {derived_seen} derived exercises found — the packs "
                         f"are not building their own practice")
        # And no two packs set an identical question set, except where the
        # pack has nothing of its own to build one from.
        #
        # These four are shared on purpose, for now, and each for the same
        # reason: the drill needs material the pack does not hold. *Spot the
        # mistake* needs misspellings, and only the tricky-spellings pack has
        # any — generating them would mean inventing French that is wrong on
        # purpose, which is further from the notebook than inventing French
        # that is right. The other three need whole sentences split or
        # stripped, which is derivable and simply is not done yet.
        #
        # Named rather than waved through, so a *new* duplication fails.
        SHARED_ON_PURPOSE = {
            "w-e": "needs misspellings; only pack 10 has any",
            "w-b": "needs sentences to shuffle; derivable, not yet done",
            "w-c": "needs sentences to translate; derivable, not yet done",
            "w-d": "needs sentences to strip; derivable, not yet done",
        }
        for key, where in sets_seen.items():
            packs_with = {w.split("/")[0] for w in where}
            if len(packs_with) < 2:
                continue
            ids = {w.split("/")[1] for w in where}
            if ids <= set(SHARED_ON_PURPOSE):
                notes.append(f"shared on purpose: {sorted(ids)} on "
                             f"{len(packs_with)} packs")
                continue
            fails.append(f"the same question set appears on {sorted(packs_with)} "
                         f"— {where[0]}")

        # --- one at a time (/french/year-7/run/) ----------------------------
        #
        # The run composes its questions in the browser, so nothing it asks
        # exists in the HTML to be read. The only way to check it is to play
        # it: answer every card, learn the right answer when one comes back
        # wrong, and keep going until the run is cleared.
        #
        # It is played twice, on two devices, because the listening cards
        # exist only on one of them. **The voiceless run is the one that
        # matters.** A card asking him to type what he hears is unanswerable
        # with no voice to hear, and a question answered wrongly goes to the
        # back of the queue — so one unanswerable card never leaves it and the
        # run cannot be finished. `showHear` therefore checks for a voice at
        # the moment it draws, and asks the same item another way when there
        # is none. That fallback is invisible: the card looks perfectly
        # ordinary either way.
        #
        # Everything else it is here to catch, each of which also looks fine
        # in the markup: invented French (same rule, same three ways as the
        # per-pack practice, against every pack at once); a speaker on French
        # that is wrong on purpose, which spoken is the right answer; the
        # out-loud card quietly scoring itself, when nothing in a browser can
        # hear him; a listening card showing the French it is about to say;
        # and the marking being dimmed by the `[disabled]` rule that stops an
        # answered option taking more clicks.

        # Every string in every pack, the three ways a derived one counts.
        packs_dir = REPO / "src" / "data" / "french" / "packs"
        all_own, all_bare, all_words = set(), set(), set()
        for pack_file in sorted(packs_dir.glob("*.json")):
            for t in strings_in(json.loads(pack_file.read_text(encoding="utf-8"))):
                all_own.add(t.replace("\u00a0", " "))
                all_bare.add(bare_form(t))
                all_words.update(words_of(t))

        def traceable(v: str) -> bool:
            w = v.replace("\u00a0", " ").strip()
            return (not w) or w in all_own or w in all_bare or w in all_words

        def play_a_run(voices: list, label: str) -> None:
            """Play one run to the end on a device with these voices."""
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            page_r = ctx.new_page()
            try:
                page_r.add_init_script(
                    f"({VOICE_STUB})({json.dumps(voices)}, false)")
                page_r.goto(f"{ROOT}/french/year-7/run/")
                page_r.wait_for_selector(".runcard", timeout=8000)
                if not page_r.evaluate("window.__stubbed === true"):
                    fails.append(f"the run [{label}]: the voice stub did not "
                                 f"install, so nothing in this pass proved "
                                 f"anything")
                    return

                typed: dict[str, str] = {}
                chose: dict[str, str] = {}
                kinds: dict[str, int] = {}
                wrong_on_purpose = 0      # cards whose prompt must stay silent
                invented: list[str] = []
                glyphs: list[float] = []
                dimmed: list[str] = []
                green_said = False
                steps = 0

                while steps < 250 and not page_r.query_selector("#run-again"):
                    steps += 1
                    card = page_r.query_selector(".runcard")
                    kind = card.query_selector(".runkind").inner_text().strip().lower()
                    kinds[kind] = kinds.get(kind, 0) + 1
                    how = card.query_selector(".exintro").inner_text().strip()
                    pe = card.query_selector(".exprompt")
                    prompt = pe.inner_text().strip() if pe else ""
                    # What tells two cards apart, so that one coming round a
                    # second time can be answered with what it revealed the
                    # first. A typed listening card deliberately shows nothing
                    # — no French, no English — so there is nothing on the page
                    # to key it by, and keying it by its heading made every one
                    # of them look like the same card. Its audio *is* its
                    # question, so that is the key; it is filled in below, once
                    # the card has been made to speak.
                    key = kind + "||" + how + "||" + prompt

                    # Everything on the card claiming to be the packs' own.
                    for sel in (".exprompt", ".runoptions .exbtn", ".extile",
                                ".rungloss"):
                        for el in card.query_selector_all(sel):
                            t = el.inner_text().strip()
                            if t and not traceable(t):
                                invented.append(f"{kind}: {t!r}")

                    # ---- the out-loud card ---------------------------------
                    if card.query_selector(".runappraise"):
                        said = card.query_selector(".runappraise").inner_text().lower()
                        if "teacher" not in said and "parent" not in said:
                            fails.append("the out-loud card does not say who "
                                         "has to judge it — nothing here can "
                                         "mark speaking")
                        before = page_r.inner_text("#run-tally")
                        card.query_selector(".runcheck").click()
                        page_r.wait_for_selector(".exanswer")
                        after = page_r.inner_text("#run-tally")
                        if before != after:
                            fails.append(f"the out-loud card moved the score "
                                         f"({before} → {after}) — nothing on "
                                         f"this page can hear him, so it must "
                                         f"not mark him")
                        ans = page_r.query_selector(".exanswer .fr")
                        if ans and not traceable(ans.inner_text()):
                            invented.append(f"out-loud answer: {ans.inner_text()!r}")
                        page_r.click(".runnext")
                        continue

                    # ---- the listening card --------------------------------
                    if kind == "listening":
                        if not voices:
                            fails.append("a listening card on a device with no "
                                         "French voice — there is nothing to "
                                         "hear, so it can never be answered and "
                                         "never leaves the queue")
                        play = card.query_selector(".runplay")
                        if play is None:
                            fails.append("a listening card with no play button")
                        else:
                            box = play.bounding_box() or {"width": 0, "height": 0}
                            if box["height"] < 24:
                                fails.append(f"the play button is "
                                             f"{box['height']:.0f}px tall — it is "
                                             f"the question, not a footnote")
                        # It must say something, and say the right thing.
                        page_r.evaluate("window.__spoken = []")
                        if play:
                            play.click()
                        spoke = page_r.evaluate("window.__spoken.map(s => s.text)")
                        if not spoke:
                            fails.append("the play button on a listening card "
                                         "said nothing")
                        elif not traceable(spoke[0]):
                            invented.append(f"listening audio: {spoke[0]!r}")
                        if spoke:
                            key = kind + "||" + spoke[0]

                    picking = card.query_selector(".runoptions") is not None

                    # The typed listening card must show no French at all
                    # before it is answered: the audio is the question, and
                    # the written form on screen would make it copying.
                    if kind == "listening" and not picking:
                        showing = page_r.evaluate("""() => [...document
                            .querySelectorAll('.runcard [lang=\"fr\"]')]
                            .map(e => e.textContent.trim()).filter(Boolean)""")
                        if showing:
                            fails.append(f"a listening card shows the French "
                                         f"before it is answered ({showing!r}) "
                                         f"— it is a copying exercise, not a "
                                         f"listening one")

                    # ---- multiple choice -----------------------------------
                    if picking:
                        opts = card.query_selector_all(".runoptions .exbtn")
                        want = chose.get(key)
                        target = next((o for o in opts
                                       if o.inner_text().strip() == want), opts[0])
                        target.click()
                        page_r.wait_for_selector(".runnext")
                        right = card.query_selector(".runoptions .exbtn.right")
                        if right is None:
                            fails.append("a multiple-choice card marked nothing "
                                         "right")
                            return
                        # An answered option is disabled so it takes no more
                        # clicks, and `.exbtn[disabled]` dims to 0.4 — which was
                        # taking sixty per cent off the marking it had just
                        # been given. Both rules applied, because they set
                        # different properties, so the green was there all
                        # along and simply could not be seen.
                        dim = right.evaluate("e => getComputedStyle(e).opacity")
                        if float(dim) < 0.99:
                            dimmed.append(dim)
                        chose[key] = right.inner_text().strip()
                        page_r.click(".runnext")
                        continue

                    # ---- tiles ---------------------------------------------
                    if card.query_selector(".expool"):
                        known = typed.get(key)
                        if known:
                            for word in known.replace("\u00a0", " ").split():
                                for tile in card.query_selector_all(
                                        ".extile:not(.placed)"):
                                    if (tile.inner_text().strip().strip(".,")
                                            == word.strip(".,")):
                                        tile.click()
                                        break
                        else:
                            for tile in card.query_selector_all(".extile"):
                                tile.click()
                        page_r.click(".runcheck")
                    else:
                        # ---- typed -----------------------------------------
                        # The two prompts that are French with something
                        # deliberately wrong with it. Counted, so "none of them
                        # has a speaker" cannot pass on a run holding none.
                        if "marks back" in how or "wrong with this" in how:
                            wrong_on_purpose += 1
                            if pe and pe.query_selector(".sayit"):
                                fails.append(f"a speaker on French that is "
                                             f"wrong on purpose ({how}: "
                                             f"{prompt!r}) — spoken, it is the "
                                             f"right answer")
                        page_r.fill(".exinput", typed.get(key, "zzz"))
                        page_r.click(".runcheck")

                    page_r.wait_for_selector(".exanswer")
                    shown = page_r.query_selector(".exanswer .fr")
                    typed[key] = shown.inner_text().strip()
                    if not traceable(typed[key]):
                        invented.append(f"{kind} answer: {typed[key]!r}")
                    # The answer's speaker is a glyph, and a glyph that lays
                    # out at 0x0 is an empty grey button beside the word —
                    # which is exactly what shipped once with every check
                    # green.
                    say = shown.query_selector(".sayit svg")
                    if say is None:
                        fails.append(f"no speaker on the answer shown for "
                                     f"{kind!r}")
                    elif voices:
                        gbox = say.bounding_box() or {"width": 0, "height": 0}
                        glyphs.append(min(gbox["width"], gbox["height"]))
                    elif shown.query_selector(".sayit").is_visible():
                        # Silence beats an English accent: with no French
                        # voice the speaker is built and stays hidden. Its
                        # box is then nothing, which is why the glyph is
                        # measured only on the device that has one.
                        fails.append("a speaker is offered beside the answer "
                                     "on a device with no French voice — it "
                                     "would read the French in English, or "
                                     "do nothing at all")
                    # An answer block here is never green: green in this
                    # section means "this is the right one" and belongs to
                    # the reveals that mark nothing. This block carries a
                    # failed attempt as often as a correct one.
                    paint = page_r.evaluate("""() => {
                      const a = document.querySelector('.runcard .exanswer');
                      const green = getComputedStyle(document.documentElement)
                                      .getPropertyValue('--answer-bg').trim();
                      const probe = document.createElement('div');
                      probe.style.background = green;
                      document.body.appendChild(probe);
                      const want = getComputedStyle(probe).backgroundColor;
                      probe.remove();
                      return { got: getComputedStyle(a).backgroundColor, want };
                    }""")
                    if paint["got"] == paint["want"] and not green_said:
                        green_said = True
                        fails.append(f"the run's answer block is the green "
                                     f"'you were right' colour ({paint['got']}) "
                                     f"on a card that marks — it shows wrong "
                                     f"answers too")
                    page_r.click(".runnext")

                notes.append(f"one at a time [{label}]: cleared in {steps} cards "
                             f"{dict(sorted(kinds.items()))}")
                if not page_r.query_selector("#run-again"):
                    fails.append(f"the run [{label}] did not finish in {steps} "
                                 f"cards ({page_r.inner_text('#run-tally')}) — a "
                                 f"question answered correctly is not being "
                                 f"taken out of the queue, or a card cannot be "
                                 f"answered at all")
                else:
                    # The bar fills on correct answers, so a cleared run is a
                    # full bar. It animates, so wait the transition out.
                    page_r.wait_for_timeout(500)
                    width = page_r.evaluate("""() => {
                      const f = document.getElementById('run-fill');
                      return f.getBoundingClientRect().width /
                             f.parentElement.getBoundingClientRect().width;
                    }""")
                    notes.append(f"one at a time [{label}]: bar at {width:.0%} "
                                 f"when cleared")
                    if width < 0.95:
                        fails.append(f"the run [{label}] finished with the bar "
                                     f"at {width:.0%} — it is asking something "
                                     f"it never counts")
                    # And the other end. A card that scores itself when it
                    # should not pushes the bar past full, which the lower
                    # bound would never see. Measured at 113% against exactly
                    # that bug.
                    if width > 1.001:
                        fails.append(f"the run [{label}] finished with the bar "
                                     f"at {width:.0%} — it is counting "
                                     f"something it never asked, so something "
                                     f"is marking itself")

                # The listening cards exist on one device and must not on the
                # other, and both facts need asserting or each passes for free.
                heard = kinds.get("listening", 0)
                if voices and not heard:
                    fails.append("no listening card in a whole run on a device "
                                 "with a French voice — the drill is dead")
                if not voices and heard:
                    fails.append(f"{heard} listening card(s) on a device with "
                                 f"no French voice")
                # Only the out-loud cards are guaranteed: two are placed in
                # every run by construction. Every other kind is drawn at
                # random from the ways each item can be asked, so a fourteen
                # card run can honestly contain none of a given one — this
                # failed a correct build when a voiced run happened to draw
                # no meaning card, while the other run drew eight. So the
                # guaranteed kind is required per run, and the rest only have
                # to appear across the two.
                if not kinds.get("out loud"):
                    fails.append(f"the run [{label}] showed no out-loud card, "
                                 f"and two are placed in every run")
                kinds_across.update(k for k, n in kinds.items() if n)
                if dimmed:
                    fails.append(f"the right answer is marked at opacity "
                                 f"{dimmed[0]} — disabling an answered option "
                                 f"is dimming the feedback it was just given")
                if not wrong_on_purpose:
                    notes.append(f"one at a time [{label}]: no punctuation or "
                                 f"misspelling card came up, so the "
                                 f"silent-prompt check proved nothing")
                else:
                    notes.append(f"one at a time [{label}]: {wrong_on_purpose} "
                                 f"silent prompt(s) checked for a speaker")
                if glyphs and min(glyphs) < 8:
                    fails.append(f"an answer's speaker glyph lays out at "
                                 f"{min(glyphs):.0f}px — an empty button")
                for bad in invented[:6]:
                    fails.append(f"the run invented French — {bad} is in no "
                                 f"pack, nor a stripped or split form of "
                                 f"anything in one")
            except Exception as why:
                fails.append(f"the run [{label}] crashed the check: {why}")
            finally:
                ctx.close()

        kinds_across: set = set()
        play_a_run([["Thomas", "fr-FR"]], "a French voice")
        play_a_run([], "no French voice")
        notes.append(f"card kinds seen across both runs: {sorted(kinds_across)}")
        for want in ("meaning", "spelling", "mistake", "accents", "out loud"):
            if want not in kinds_across:
                fails.append(f"no {want!r} card in either run — that kind is "
                             f"never being built")

        # --- a learner who cannot do any of it -----------------------------
        #
        # He may not know much of this yet, and the run has a Next and no
        # Back: Next appears only once a card has been answered. So a card he
        # cannot submit is a card he cannot get past, and the page is over for
        # him. Every card must therefore take an empty answer — show him what
        # it was, and move on.
        #
        # Driven by pressing the button and typing nothing at all, on every
        # card, for a whole run's worth of cards. It cannot *clear* the run
        # that way, which is correct: nothing is ever right, so the bar never
        # moves. What it must do is keep going.
        blank_ctx = b.new_context(viewport={"width": 390, "height": 844})
        blank = blank_ctx.new_page()
        try:
            blank.add_init_script(
                f"({VOICE_STUB})({json.dumps([['Thomas', 'fr-FR']])}, false)")
            blank.goto(f"{ROOT}/french/year-7/run/")
            blank.wait_for_selector(".runcard", timeout=8000)
            stuck_on = None
            seen = 0
            for _ in range(20):
                card = blank.query_selector(".runcard")
                kind = card.query_selector(".runkind").inner_text().strip().lower()
                seen += 1
                if card.query_selector(".runappraise"):
                    card.query_selector(".runcheck").click()
                elif card.query_selector(".runoptions"):
                    # Four buttons; one of them is always pressable.
                    card.query_selector(".runoptions .exbtn").click()
                else:
                    btn = card.query_selector(".runcheck")
                    if btn is None:
                        stuck_on = f"{kind}: no button to press"
                        break
                    # The label is the only thing telling him an empty answer
                    # is allowed, so it has to say so before he writes.
                    label = btn.inner_text().strip().lower()
                    if "show" not in label:
                        stuck_on = (f"{kind}: with nothing written the button "
                                    f"says {btn.inner_text()!r}, so nothing "
                                    f"says he may press it")
                        break
                    if btn.is_disabled():
                        stuck_on = (f"{kind}: the button is disabled with "
                                    f"nothing written — he cannot get past "
                                    f"this card")
                        break
                    btn.click()
                try:
                    blank.wait_for_selector(".runnext", timeout=3000)
                except Exception:
                    stuck_on = (f"{kind}: pressing it with nothing written "
                                f"offered no way on")
                    break
                # And it must say what the answer was, or the card taught
                # nothing at all.
                if not card.query_selector(".exanswer") and \
                        not card.query_selector(".runoptions .exbtn.right"):
                    stuck_on = f"{kind}: moved on without showing the answer"
                    break
                blank.click(".runnext")
            if stuck_on:
                fails.append(f"a learner who writes nothing gets stuck — "
                             f"{stuck_on}")
            else:
                notes.append(f"nothing written: got through {seen} card(s), "
                             f"each shown its answer")
        except Exception as why:
            fails.append(f"the blank-answer run crashed the check: {why}")
        finally:
            blank_ctx.close()

        # The five card hues have to be five *different* colours, and each has
        # to reach the page. A token that was never defined resolves to the
        # empty string, the rule is dropped, and the label falls back to the
        # paragraph colour — which looks like a design choice.
        hues = page.evaluate("""() => {
          const s = getComputedStyle(document.documentElement);
          return ['--k-mean','--k-spell','--k-order','--k-hear','--k-say']
            .map((n) => s.getPropertyValue(n).trim());
        }""")
        notes.append(f"run card hues: {hues}")
        if len([h for h in hues if h]) < 5:
            fails.append(f"a run card hue is not defined: {hues}")
        elif len(set(hues)) < 5:
            fails.append(f"two run card kinds share a colour: {hues}")

        # --- voices that arrive late ----------------------------------------
        #
        # The bug this exists for was reported as "the icons show on my phone
        # but not on my laptop", and that is exactly what it was. iOS has
        # `getVoices()` populated by the time the first script runs; Chrome and
        # Firefox on a desktop fill it after the page has loaded, and sometimes
        # fill it without announcing it at all. The gate answered once — first
        # `voiceschanged`, or a 1.5s timeout, whichever came first — and then
        # held that answer for the life of the page, so a laptop with French
        # voices all along showed none of the 35 speakers on a pack.
        #
        # Nothing threw and nothing looked broken: a page with no speakers is
        # exactly what a device with no French voice is supposed to look like.
        LATE_STUB = """
        (voices, delay, announce) => {
          let ready = false, ls = [];
          const all = voices.map(v => ({name: v[0], lang: v[1],
                                        localService: true, default: false}));
          const stub = {
            getVoices: () => (ready ? all : []),
            cancel: () => {},
            speak: u => (window.__spoken = window.__spoken || []).push({rate: u.rate}),
            addEventListener: (t, f) => { if (t === 'voiceschanged') ls.push(f); },
            removeEventListener: (t, f) => { ls = ls.filter(g => g !== f); },
          };
          Object.defineProperty(window, 'speechSynthesis',
                                { value: stub, configurable: true });
          Object.defineProperty(window, 'SpeechSynthesisUtterance',
                                { value: function (t) { this.text = t; },
                                  configurable: true });
          setTimeout(() => { ready = true; if (announce) ls.forEach(f => f()); }, delay);
        }
        """
        for label, delay, announce in (
            ("straight away, as on iOS", 0, True),
            ("after 2.5s, announced", 2500, True),
            ("after 2.5s, never announced", 2500, False),
        ):
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            vp = ctx.new_page()
            try:
                vp.add_init_script(
                    f"({LATE_STUB})({json.dumps([['Thomas', 'fr-FR']])}, {delay}, "
                    f"{json.dumps(announce)})")
                vp.goto(f"{ROOT}/french/year-7/packs/greetings/")
                vp.wait_for_timeout(delay + 2600)
                total = vp.locator(".sayit").count()
                shown = vp.evaluate(
                    """() => Array.from(document.querySelectorAll('.sayit'))
                         .filter(x => getComputedStyle(x).display !== 'none').length""")
                notes.append(f"voices {label}: {shown}/{total} speakers shown")
                if total == 0:
                    fails.append(f"voices [{label}]: no speakers on the page at all — "
                                 f"this case is checking nothing")
                elif shown != total:
                    fails.append(f"voices [{label}]: {shown} of {total} speakers shown — "
                                 f"the voice list was read once and never again")
                row = vp.locator("#fraudio")
                if not (row.count() and row.first.is_visible()):
                    fails.append(f"voices [{label}]: the audio controls never appeared")
                elif vp.locator("#fr-speed option").count() != 3:
                    fails.append(f"voices [{label}]: the speed menu has "
                                 f"{vp.locator('#fr-speed option').count()} options — "
                                 f"being told twice built it twice")
            except Exception as why:
                fails.append(f"the late-voice checks crashed on [{label}]: "
                             f"{str(why).splitlines()[0]}")
            finally:
                ctx.close()

        # --- how fast it reads ---------------------------------------------
        #
        # The speed is a setting rather than a constant because the right one
        # cannot be chosen from here: it depends on the voice the device
        # happens to have and on how much French the listener already knows,
        # and this machine has no voices to listen to at all. An earlier
        # version picked 0.9 and justified it in a comment that had never been
        # tested.
        #
        # The control appears wherever there is French and nowhere else. On a
        # page with none — the section hub, which only lists the packs — it
        # would set the pace of audio that cannot play, which is the dead
        # button all over again.
        for path, want in (("/french/year-7/packs/greetings/", True),
                           ("/french/year-7/tests/writing/", True),
                           ("/french/year-7/mix/", True),
                           ("/french/year-7/", False),
                           ("/units/1/", False)):
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            vp = ctx.new_page()
            try:
                vp.add_init_script(
                    f"({VOICE_STUB})({json.dumps([['Thomas', 'fr-FR']])}, false)")
                vp.goto(f"{ROOT}{path}")
                vp.wait_for_timeout(1700)
                row = vp.locator("#fraudio")
                shown = row.count() > 0 and row.first.is_visible()
                french = vp.locator('[lang="fr"]').count()
                if shown != want:
                    fails.append(f"the audio controls are {'shown' if shown else 'absent'} "
                                 f"on {path}, which has {french} French element(s)")
                if not shown:
                    continue
                opts = vp.locator("#fr-speed option").all_inner_texts()
                notes.append(f"audio controls on {path}: speeds {opts}")
                if len(opts) < 2:
                    fails.append(f"{path}: the speed control offers {len(opts)} step(s)")
                if vp.locator("#fr-speed").input_value() != "slow":
                    fails.append(f"{path}: the speed does not start on the slower setting")
                # It has to actually reach the utterance, not just be stored.
                sayit = vp.locator(".sayit").first
                if sayit.count() == 0 or not sayit.is_visible():
                    fails.append(f"{path}: no speaker to test the speed against")
                    continue
                sayit.click()
                vp.wait_for_timeout(150)
                said = vp.evaluate("window.__spoken || []")
                if not said:
                    fails.append(f"{path}: pressing a speaker said nothing")
                elif said[-1]["rate"] != 0.75:
                    fails.append(f"{path}: spoke at {said[-1]['rate']}, not the 0.75 the "
                                 f"control is set to")
                vp.locator("#fr-speed").select_option("slowest")
                vp.wait_for_timeout(150)
                sayit.click()
                vp.wait_for_timeout(150)
                said = vp.evaluate("window.__spoken || []")
                if said and said[-1]["rate"] != 0.6:
                    fails.append(f"{path}: choosing the slowest speed still spoke at "
                                 f"{said[-1]['rate']}")
                kept = vp.evaluate("localStorage.getItem('fr7:rate')")
                if kept != "slowest":
                    fails.append(f"{path}: the speed was not remembered (stored {kept!r})")
            except Exception as why:
                fails.append(f"the speed checks crashed on {path}: "
                             f"{str(why).splitlines()[0]}")
            finally:
                ctx.close()

        # --- a speaker beside every bit of French, and beside nothing else ----
        #
        # `lang="fr"` in the markup is what puts a speaker on something, so
        # these check the two directions of that: every French thing has one,
        # and nothing that is not French has one. The second half is the one
        # that matters. A speaker on the pronunciation column would read "koo
        # koo" as though it were a French word, and a speaker on the prompts of
        # *Spot the mistake* or *Put the punctuation back* would read a
        # misspelling aloud — where the misspelling is silent, so it would
        # read the correct sentence and teach nothing while looking helpful.
        ctx = b.new_context(viewport={"width": 390, "height": 900})
        sp_page = ctx.new_page()
        try:
            sp_page.add_init_script(
                f"({VOICE_STUB})({json.dumps([['Thomas', 'fr-FR']])}, false)")

            def spoke(p):
                return p.evaluate("window.__spoken || []")

            # A pack's word table: French terms speak, the respelling and the
            # English gloss do not.
            sp_page.goto(f"{ROOT}/french/year-7/packs/greetings/")
            sp_page.wait_for_timeout(1800)
            # A speaker has to be *visible*, which is not the same as not being
            # display:none.
            #
            # The styles for `.sayit` were deleted by accident — a slice that
            # meant to remove the old voice picker took the whole block with it
            # — and every check still passed. The button was in the DOM, its
            # `display` was `inline-block`, it was not `hidden`, and it had a
            # perfectly good `<svg>` inside. But the SVG carries a viewBox and
            # no width or height attributes, so with no CSS to size it, it laid
            # out at 0x0: the page showed an empty grey browser button beside
            # every French word, and that is what shipped.
            #
            # So: measure the glyph, not the element's existence.
            first = sp_page.locator(".sayit").first
            if first.count() == 0:
                fails.append("no speakers to measure on the greetings pack")
            else:
                shape = first.evaluate("""e => {
                    const svg = e.querySelector('svg');
                    const r = e.getBoundingClientRect();
                    const g = svg ? svg.getBoundingClientRect() : {width: 0, height: 0};
                    const c = getComputedStyle(e);
                    return {bw: r.width, bh: r.height, gw: g.width, gh: g.height,
                            bg: c.backgroundColor, border: c.borderTopWidth};
                }""")
                notes.append(f"speaker: button {shape['bw']:.0f}x{shape['bh']:.0f}, "
                             f"glyph {shape['gw']:.0f}x{shape['gh']:.0f}")
                # The floor is the size it is drawn at, less a little. It was
                # raised when the icons were made bigger; a glyph that shrinks
                # back to the old 11px is a regression, not a style choice.
                if shape["gw"] < 13 or shape["gh"] < 13:
                    fails.append(f"the speaker's glyph renders at "
                                 f"{shape['gw']:.0f}x{shape['gh']:.0f} — there is a button "
                                 f"on the page with nothing visible in it")
                # A child presses this on a phone. 20px is already mean.
                if shape["bw"] < 20 or shape["bh"] < 18:
                    fails.append(f"the speaker renders at {shape['bw']:.0f}x"
                                 f"{shape['bh']:.0f}, too small a target to press")
                # And it must not be the browser's default button, which is what
                # it falls back to when its own rules are missing.
                if shape["border"] not in ("0px", "0"):
                    fails.append(f"the speaker has a {shape['border']} border — it is "
                                 f"rendering as an unstyled browser button")

            terms = sp_page.locator("table.words td.term")
            on_terms = sp_page.locator("table.words td.term .sayit")
            notes.append(f"word-table speakers: {on_terms.count()} on {terms.count()} terms")
            if terms.count() == 0:
                fails.append("no French terms found on the greetings pack")
            elif on_terms.count() != terms.count():
                fails.append(f"{on_terms.count()} speakers on {terms.count()} French terms")
            # The English meaning, on this same page.
            n = sp_page.locator("table.words td.gloss .sayit").count()
            if n:
                fails.append(f"{n} speaker(s) on the English meaning, which is not French")
            if on_terms.count():
                on_terms.first.click()
                sp_page.wait_for_timeout(120)
                said = spoke(sp_page)
                want = flat(terms.first.inner_text())
                if not said:
                    fails.append("a word-table speaker was pressed and said nothing")
                elif flat(said[-1]["text"]) != want:
                    fails.append(f"the word table spoke {flat(said[-1]['text'])!r}, "
                                 f"not the term {want!r}")

            # The pronunciation column — "ko-koo", "ah", "bay". That is English
            # spelling describing a French sound; read as French it is noise.
            # It lives on one pack only, so the count of cells is asserted
            # first: checking "no speakers on .say" against a page that has no
            # .say cells passes for the wrong reason, and the first version of
            # this check did exactly that on the greetings pack.
            sp_page.goto(f"{ROOT}/french/year-7/packs/speaking-answers/")
            sp_page.wait_for_timeout(1800)
            says = sp_page.locator("table.words td.say")
            notes.append(f"pronunciation cells to check: {says.count()}")
            if says.count() == 0:
                fails.append("no pronunciation column found to check — this check has "
                             "nothing to assert against and is passing vacuously")
            else:
                n = sp_page.locator("table.words td.say .sayit").count()
                if n:
                    fails.append(f"{n} speaker(s) on the pronunciation respelling, which "
                                 f"is English describing a French sound")

            # Nothing in the Italian course speaks: it carries no lang="fr",
            # and the teacher is the model there.
            for url in ("/units/1/", "/italian/"):
                sp_page.goto(f"{ROOT}{url}")
                sp_page.wait_for_timeout(900)
                n = sp_page.locator(".sayit").count()
                if n:
                    fails.append(f"{n} speaker(s) on {url}, which is Italian")

            # The misspelling exercises: the prompt is French written wrong on
            # purpose and must stay silent; the marked answer may speak.
            sp_page.goto(f"{ROOT}/french/year-7/packs/tricky-spellings/")
            sp_page.wait_for_timeout(1800)
            # Pack 10 builds its own now, so the id moved. Both are listed
            # because the shared file is still what packs 2-6 get.
            for eid in ("ex-own-mistake", "ex-w-e", "ex-w-d"):
                box = sp_page.locator(f"#{eid}")
                if box.count() == 0:
                    continue                       # that pack does not carry it
                n = box.locator(".exprompt .sayit").count()
                if n:
                    fails.append(f"{eid}: {n} speaker(s) on a prompt that is "
                                 f"deliberately misspelled French")
                items = sp_page.evaluate(
                    f"""() => JSON.parse(
                        document.querySelector('#{eid} .ex-data').textContent).items""")
                box.locator(".exinput").fill("deliberately not the answer")
                box.get_by_text("Check").click()
                sp_page.wait_for_timeout(150)
                on_answer = box.locator(".exresult .fr .sayit")
                if on_answer.count() != 1:
                    fails.append(f"{eid}: the marked answer has {on_answer.count()} "
                                 f"speakers, expected 1")
                else:
                    on_answer.first.click()
                    sp_page.wait_for_timeout(120)
                    said = spoke(sp_page)
                    answers = [flat(i["answer"]) for i in items]
                    if not said:
                        fails.append(f"{eid}: the answer's speaker said nothing")
                    elif flat(said[-1]["text"]) not in answers:
                        fails.append(f"{eid}: spoke {flat(said[-1]['text'])!r}, which is "
                                     f"not one of the correct answers")

            # The reading pack: the French passage has to be on the page at all
            # (it was shipped for months as JSON that nothing rendered, so the
            # exercise asked him to find words in a text he could not see), and
            # the gap-fill must not read the passage aloud before it is filled.
            sp_page.goto(f"{ROOT}/french/year-7/packs/reading-skills/")
            sp_page.wait_for_timeout(1800)
            re_box = sp_page.locator("#ex-r-e")
            if re_box.count() == 0:
                fails.append("the unseen-text exercise is not on the reading pack")
            else:
                shown = re_box.inner_text()
                passage = sp_page.evaluate(
                    """() => JSON.parse(
                        document.querySelector('#ex-r-e .ex-data').textContent).text""")
                opening = " ".join((passage or "").split()[:5])
                if opening and opening not in " ".join(shown.split()):
                    fails.append("the unseen-text exercise does not show its passage — "
                                 "it asks for words from a text that is not on the page")
                if re_box.locator(".extext .sayit").count() != 1:
                    fails.append(f"the passage has "
                                 f"{re_box.locator('.extext .sayit').count()} speakers, "
                                 f"expected 1")

            gap = sp_page.locator("#ex-r-b")
            if gap.count():
                if gap.locator(".expassage .sayit").count():
                    fails.append("the gap-fill offers to read the whole passage before the "
                                 "gaps are filled — that is the answers, read aloud")
                bank = gap.locator(".exbank .extile")
                on_bank = gap.locator(".exbank .extile .sayit")
                if bank.count() and on_bank.count() != bank.count():
                    fails.append(f"{on_bank.count()} speakers on {bank.count()} bank words")
                gap.get_by_text("Check").click()
                sp_page.wait_for_timeout(150)
                if gap.locator(".expassage .sayit").count() != 1:
                    fails.append("after Check the gap-fill still will not read the "
                                 "completed passage")

            # The flashcards. The French side speaks; a side that is a digit,
            # an English meaning or an English respelling of a sound does not.
            sp_page.goto(f"{ROOT}/french/year-7/packs/countries/cards/")
            sp_page.wait_for_timeout(1800)
            cards = sp_page.evaluate(
                """() => JSON.parse(document.getElementById('cards-data').textContent)""")
            notes.append(f"french cards: {len(cards)}, "
                         f"declaring French: {sum(1 for c in cards if c.get('fr'))}")
            if not any(c.get("fr") for c in cards):
                fails.append("no French card declares which side is French")
            if any(c.get("fr", {}).get("m") and " — " in (c["fr"]["m"]) for c in cards):
                fails.append("a card's spoken back still carries the English gloss")
            face = sp_page.locator("#face")
            if face.locator(".sayit").count() != 1:
                fails.append(f"the card front has {face.locator('.sayit').count()} "
                             f"speakers, expected 1")
            else:
                face.locator(".sayit").first.click()
                sp_page.wait_for_timeout(120)
                said = spoke(sp_page)
                shown = flat(face.locator(".term").inner_text())
                if not said:
                    fails.append("the flashcard speaker said nothing")
                elif flat(said[-1]["text"]) != shown:
                    fails.append(f"the card spoke {flat(said[-1]['text'])!r}, "
                                 f"not the face {shown!r}")

            # No card prints markup at its reader.
            #
            # A vocabulary card's back used to be built as
            # `"What's your name? — or <em>Comment t'appelles-tu ?</em>"`, and
            # every face is written through `esc()` — correctly, since escaping
            # by default is right. So the deck showed the tags, literally, on
            # the card. The markup was in the data; it belongs in the renderer.
            #
            # Two halves, because either alone passes: the data must carry no
            # tags, and the drawn face must show none.
            for pack in ("countries", "name-and-age", "where-i-live"):
                sp_page.goto(f"{ROOT}/french/year-7/packs/{pack}/cards/")
                sp_page.wait_for_timeout(700)
                deck = sp_page.evaluate(
                    """() => JSON.parse(document.getElementById('cards-data').textContent)""")
                tagged = [c for c in deck
                          if any("<" in str(c.get(k) or "") for k in ("f", "m", "alt", "s"))]
                if tagged:
                    fails.append(f"{pack}: {len(tagged)} card(s) carry HTML in their data, "
                                 f"e.g. {str(tagged[0])[:70]}")
                shown = sp_page.evaluate("""() => {
                    const f = document.getElementById('face');
                    return f ? f.innerText : '';
                }""")
                if "<" in shown:
                    fails.append(f"{pack}: a card face is showing markup — {shown[:60]!r}")
            # And the face that carries an alternative renders it as emphasis.
            sp_page.goto(f"{ROOT}/french/year-7/packs/name-and-age/cards/")
            sp_page.wait_for_timeout(800)
            withalt = sp_page.evaluate(
                """() => JSON.parse(document.getElementById('cards-data').textContent)
                        .filter(c => c.alt).length""")
            notes.append(f"cards offering a second phrasing: {withalt}")
            if withalt == 0:
                fails.append("no card carries an alternative phrasing — this check has "
                             "nothing to assert against")

            # The Italian decks carry no `fr`, so their cards stay silent.
            sp_page.goto(f"{ROOT}/units/1/sessions/1-1/cards/")
            sp_page.wait_for_timeout(1500)
            if sp_page.locator(".sayit").count():
                fails.append(f"{sp_page.locator('.sayit').count()} speaker(s) on an "
                             f"Italian deck")
        except Exception as why:
            fails.append(f"the speaker checks crashed: {str(why).splitlines()[0]}")
        finally:
            ctx.close()

        page.goto(f"{ROOT}/french/year-7/packs/greetings/")
        # The greetings pack derives its own punctuation drill from its own
        # sentences now, so the id is the derived one.
        wd = page.locator("#ex-own-punctuation")
        answers = page.evaluate("""() => JSON.parse(
            document.querySelector('#ex-own-punctuation .ex-data').textContent).items""")
        if wd.get_by_text("← Back").count() == 0:
            fails.append("the typed drill has no Back button")
            answers = []                       # nothing below can be driven
        elif wd.get_by_text("← Back").is_visible():
            fails.append("the typed drill offers Back on its first question")
        if answers:
            wd.locator(".exinput").fill(answers[0]["answer"])
            wd.get_by_text("Check").click()
            wd.get_by_text("Next →").click()
            wd.locator(".exinput").fill("not the answer")
            wd.get_by_text("Check").click()
            wd.get_by_text("← Back").click()
            was = wd.locator(".exinput").input_value()
            notes.append(f"typed drill: Back shows {was!r}, "
                         f"read-only {wd.locator('.exinput').is_disabled()}")
            if was != answers[0]["answer"]:
                fails.append(f"Back on the typed drill shows {was!r}, not what he typed")
            if not wd.locator(".exinput").is_disabled():
                fails.append("a question already answered can be answered again — "
                             "the score would double-count")
            if wd.get_by_text("Check").is_visible():
                fails.append("an answered question still offers Check")
        # The highlight on a wrong answer points at a small difference. Given an
        # answer nowhere near it there is no small difference, and marking
        # everything-but-the-incidental-letter chops the correct version into
        # blocks with holes in it. Reported from a screenshot: someone typed
        # "jasjsd", the diff found the one `a` in it, and the answer came back as
        # [Je m']a[ppelle Sam.]
        wanted_js = EVAL_WANTED
        for typed, what in (("jasjsd", "gibberish"), ("", "nothing at all")):
            page.goto(f"{ROOT}/french/year-7/packs/tricky-spellings/")
            # That pack builds its own spot-the-mistake from its own
            # misspellings now, so the id moved from the shared file's.
            we = page.locator("#ex-own-mistake")
            if we.count() == 0:
                we = page.locator("#ex-w-e")
            if we.count() == 0:
                fails.append("no spot-the-mistake drill to check the highlighting with")
                break
            wanted = page.evaluate(wanted_js)
            we.locator(".exinput").fill(typed)
            we.get_by_text("Check").click()
            marked = we.locator("mark").all_inner_texts()
            said = " ".join(we.locator(".exresult").inner_text().split())
            notes.append(f"answered with {what}: highlighted {marked or 'nothing'}")
            if marked:
                fails.append(f"typing {what} highlights {marked} — with nothing close "
                             f"to point at, the answer should be shown plain")
            if wanted and wanted not in said:
                fails.append(f"the correct answer is not shown in full after {what}")


        # A pack's cards are worked out from its word list, so they cannot drift
        # from it — but they do have to arrive.
        page.goto(f"{ROOT}/french/year-7/packs/countries/cards/")
        chips = page.locator(".chip").count()
        notes.append(f"countries deck chips: {chips}")
        if chips != 2:
            fails.append(f"the countries pack shows {chips} decks, expected 2")
        face = page.locator("#face").inner_text()
        page.locator("#card").click()
        if page.locator("#face").inner_text() == face:
            fails.append("a French card does not turn over")
        if page.locator("#printsheets .sheet").count() == 0:
            fails.append("the French cards build no print sheets")

        # ----------------------------------------------------------------------
        # Notes, folded
        # ----------------------------------------------------------------------
        #
        # Every note on these pages is a <details> that starts shut: the
        # heading is what tells him whether he wants the rest, and the words
        # and the drills below are what he came for.
        #
        # There used to be a switch — "Just what I need" — that folded them
        # all at once and hid the ones written for a parent. Both have gone:
        # nothing here is addressed to a parent any more, so the switch had
        # half a job left, and folding by default does the other half without
        # asking him to find a control first.
        #
        # Three things to hold. They start shut; they open when he asks; and
        # the fold never reaches the material. The last is the one worth
        # guarding — a fold that quietly took the vocabulary with it would be
        # a disaster that looked like a feature.
        page.goto(f"{ROOT}/french/year-7/packs/culture/")
        if page.locator("#plainmode").count():
            fails.append("the reading-mode switch is back; the notes fold by "
                         "themselves now")
        folded = page.locator("details.note.aside")
        if folded.count() == 0:
            fails.append("no folding note on a pack that has notes — this check "
                         "has nothing to drive")
        else:
            notes.append(f"notes on the culture pack: {folded.count()}")
            for n in range(folded.count()):
                one = folded.nth(n)
                if one.evaluate("e => e.open"):
                    fails.append(f"note {n + 1} starts open")
                if not one.locator("summary").is_visible():
                    fails.append(f"note {n + 1} folds its own heading away, so "
                                 f"there is nothing to say what is inside")
                # Shut means the body is not on screen. `open` is an attribute
                # and a class could override what it does, so measure.
                if one.locator("p").first.is_visible():
                    fails.append(f"note {n + 1} has the open attribute off and "
                                 f"its body on screen anyway")

            # And it opens when asked, or the writing is unreachable.
            first = folded.first
            first.locator("summary").click()
            page.wait_for_timeout(120)
            if not first.evaluate("e => e.open"):
                fails.append("a note does not open when its heading is pressed")
            if not first.locator("p").first.is_visible():
                fails.append("a note opens but its body is still not on screen")

            # The fold takes prose and nothing else.
            for keep, what in ((".words", "a word table"),
                               (".exintro", "an exercise's instructions"),
                               (".qa", "the model answers"),
                               (".exercise", "an exercise")):
                here = page.locator(keep)
                if here.count() and not here.first.is_visible():
                    fails.append(f"{what} is hidden on a pack page — only the "
                                 f"notes fold")

            # On paper a closed <details> prints as its heading alone, so a
            # printed pack would lose every note it has. That became true the
            # day the notes stopped being open by default, and a rule written
            # for the old behaviour — `display: block !important` on the
            # paragraph — printed nothing at all: `display` does not reach
            # inside a closed <details>, because what the browser leaves
            # unrendered is the element's own content slot and not its
            # children.
            #
            # Two things fix it, and each is checked on its own, because
            # either one alone would hold and a dead half looks exactly like
            # a live one. `::details-content` in the print stylesheet, which
            # addresses that slot but is a recent pseudo-element; and a
            # listener in Base.astro that opens the notes for the print and
            # shuts them again after, which every browser has.
            for js_on, how in ((True, "with scripts"), (False, "with scripts off")):
                pc = b.new_context(viewport={"width": 390, "height": 844},
                                   java_script_enabled=js_on)
                pp = pc.new_page()
                try:
                    pp.goto(f"{ROOT}/french/year-7/packs/culture/")
                    pp.wait_for_timeout(250)
                    note = pp.locator("details.note.aside").first
                    if note.locator("p").first.is_visible():
                        fails.append(f"a note is open on screen [{how}], so the "
                                     f"print check below proves nothing")
                        continue
                    pp.emulate_media(media="print")
                    pp.wait_for_timeout(200)
                    if not note.locator("p").first.is_visible():
                        fails.append(f"a folded note prints as its heading "
                                     f"alone [{how}] — the whole note is lost "
                                     f"on paper")
                    else:
                        notes.append(f"print [{how}]: folded notes come back")
                    # And the page he returns to is the one he left.
                    pp.emulate_media(media="screen")
                    pp.wait_for_timeout(200)
                    if js_on and note.locator("p").first.is_visible():
                        fails.append("the notes stay open after printing")
                finally:
                    pc.close()


        # ----------------------------------------------------------------------
        # The Leitner box
        # ----------------------------------------------------------------------
        #
        # Spacing is the point of it, so what matters is that a card can be marked,
        # that the marking survives a reload, and that only box numbers are stored
        # — not a score. And that the Italian decks did not quietly grow buttons.
        page.goto(f"{ROOT}/french/year-7/packs/greetings/cards/")
        if page.locator("#marks").count() == 0:
            fails.append("the French cards have no Leitner box")
        else:
            # `hidden` has to mean hidden. The browser's own [hidden] rule is the
            # weakest there is, so `.marks { display: flex }` beat it and the two
            # buttons sat under a card that had not been turned over — with the
            # element's hidden property true the whole time, so nothing in the DOM
            # looked wrong. Checked with a computed style, not the attribute.
            shown = page.locator("#marks").evaluate("e => getComputedStyle(e).display")
            notes.append(f"marks before the card is turned: display {shown}")
            if shown != "none":
                fails.append(f"the mark buttons show under an unturned card (display {shown})")

            page.locator("#card").click()
            if not page.locator("#marks").is_visible():
                fails.append("the mark buttons do not appear once the card is face up")

            start = page.locator("#stillto").inner_text()
            page.locator("#knew").click()
            moved = page.locator("#stillto").inner_text()
            notes.append(f"box tally: {start!r} → {moved!r}")
            if start == moved:
                fails.append("marking a card right does not move it up a box")
            if page.locator("#marks").is_visible():
                fails.append("the mark buttons stay up after marking")

            page.reload()
            if page.locator("#stillto").inner_text() != moved:
                fails.append("the boxes do not survive a reload")

            stored = page.evaluate("""() => {
              const keys = Object.keys(localStorage).filter((k) => k.startsWith('leitner:'));
              const values = keys.flatMap((k) => Object.values(JSON.parse(localStorage.getItem(k))));
              return { keys, values: [...new Set(values)] };
            }""")
            notes.append(f"stored: {stored['keys']} holding {sorted(stored['values'])}")
            if any(v not in (1, 2, 3) for v in stored["values"]):
                fails.append(f"something other than a box number is stored: {stored['values']}")
            if any("/" in k for k in stored["keys"]):
                fails.append(f"the boxes are keyed on a URL, so moving the site loses them: {stored['keys']}")

            page.locator("#forget").click()
            if page.locator("#stillto").inner_text() == moved:
                fails.append("starting the boxes again does not clear them")

        page.goto(f"{ROOT}/units/2/sessions/1/cards/")
        if page.locator("#marks").count():
            fails.append("an Italian deck has self-marking buttons — the teacher is in the room")

    # A test page lists its packs in its own order, not in number order.
        page.goto(f"{ROOT}/french/year-7/tests/writing/")
        first = page.locator(".cardlink .t").first.inner_text()
        notes.append(f"writing test, first pack: {first!r}")
        if "Tricky" not in first:
            fails.append(f"the writing test opens with {first!r}, not the tricky spellings")

        # ----------------------------------------------------------------------
        # Light, dark, or the device
        # ----------------------------------------------------------------------
        #
        # The dark tokens are written twice — once under the media query, for a
        # browser with no JavaScript, and once under [data-theme="dark"], for
        # the switch — because CSS cannot share one declaration between a media
        # query and a selector. Two copies drift, so they are compared by what
        # the browser actually computes rather than by reading the stylesheet.
        TOKENS = """() => {
          const s = getComputedStyle(document.documentElement);
          const names = ['--accent','--accent-soft','--accent-line','--ink',
            '--ink-soft','--ink-faint','--paper','--card','--rule','--note-bg',
            '--note-line','--answer-bg','--answer-line','--on-accent','--pen',
            '--pen-bg','--pen-line',
            // The run's five card hues. Add a sixth and add it here.
            '--k-mean','--k-spell','--k-order','--k-hear','--k-say'];
          return Object.fromEntries(names.map((n) => [n, s.getPropertyValue(n).trim()]));
        }"""
        THEMED = f"{ROOT}/units/1/sessions/1/"        # uses the notebook tokens too

        dark_device = b.new_page(color_scheme="dark")
        dark_device.goto(THEMED)
        by_device = dark_device.evaluate(TOKENS)
        dark_device.close()

        light_device = b.new_page(color_scheme="light")
        light_device.goto(THEMED)
        if light_device.locator("#theme").count() == 0:
            fails.append("no colour switch on a lesson page")
            light_device.close()
        else:
            light_device.select_option("#theme", "dark")
            by_switch = light_device.evaluate(TOKENS)
            drifted = {k: (by_device[k], by_switch[k])
                       for k in by_device if by_device[k] != by_switch[k]}
            notes.append(f"theme tokens compared: {len(by_device)}, drifted: {len(drifted)}")
            for name, (device, switch) in drifted.items():
                fails.append(f"{name} is {device} on a dark device but {switch} when "
                             f"the switch forces dark — the two dark blocks have drifted")
            light_device.close()

            # Light has to win on a dark device, or the switch is one-way.
            forced = b.new_page(color_scheme="dark")
            forced.goto(THEMED)
            forced.select_option("#theme", "light")
            paper = forced.evaluate(TOKENS)["--paper"].lower()
            notes.append(f"light forced on a dark device: --paper {paper}")
            if paper != "#fbf9f7":
                fails.append(f"forcing light on a dark device leaves --paper {paper}")

            # Remembered, and applied before anything paints: set by the inline
            # script in the head, so the attribute is already there on load.
            forced.reload()
            if forced.evaluate("document.documentElement.getAttribute('data-theme')") != "light":
                fails.append("the colour choice is not applied on the next load")
            if forced.locator("#theme").input_value() != "light":
                fails.append("the colour switch does not show the saved choice")
            if forced.evaluate(TOKENS)["--paper"].lower() != "#fbf9f7":
                fails.append("the saved light choice does not survive a reload")

            # And there is a way back to following the device.
            forced.select_option("#theme", "auto")
            if forced.evaluate("document.documentElement.hasAttribute('data-theme')"):
                fails.append("'Match my device' leaves an override in place")
            if forced.evaluate(TOKENS)["--paper"].lower() != "#171615":
                fails.append("'Match my device' does not hand back to a dark device")
            forced.close()

        # ----------------------------------------------------------------------
        # Text on a solid accent block, in both themes
        # ----------------------------------------------------------------------
        #
        # The light theme's accent is a dark red and the dark theme's is a light
        # salmon, so one colour of text cannot serve both. White on the salmon
        # measured 2.7:1 — readable to someone who already knows what it says, and
        # not to a twelve-year-old glancing at a phone. `--on-accent` flips it, and
        # this is here so nobody flips it back by writing `color: #fff` again.
        CONTRAST = """(sel) => {
          const e = document.querySelector(sel);
          if (!e) return null;
          const s = getComputedStyle(e);
          const lum = (c) => {
            const [r, g, b] = c.match(/\\d+/g).map(Number).map((v) => {
              v /= 255;
              return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
            });
            return 0.2126 * r + 0.7152 * g + 0.0722 * b;
          };
          const a = lum(s.color), b = lum(s.backgroundColor);
          const [hi, lo] = a > b ? [a, b] : [b, a];
          return Math.round(((hi + 0.05) / (lo + 0.05)) * 10) / 10;
        }"""

        # The front door's next-test flag exists only while a French test is
        # still ahead, and both of them are now behind. That is the section
        # working as designed — it was always going to go quiet the day after
        # the second — but it means an accent-contrast subject that simply
        # stops existing, and an entry that would fail every run from here on.
        #
        # So it is two assertions, one per case, the way the voice checks are:
        # with a test ahead the flag has to be there and is measured; with
        # none it has to be absent. Six other subjects carry the contrast
        # check either way, so dropping this one does not hollow it out.
        french_ahead = False
        for tf in sorted((REPO / "src/data/french/tests").glob("*.json")):
            when = json.loads(tf.read_text(encoding="utf-8")).get("date")
            if when and when >= datetime.date.today().isoformat():
                french_ahead = True
        page.goto(f"{ROOT}/")
        flags = page.locator(".door .flag").count()
        where = "a French test is still ahead" if french_ahead else \
                "both French tests are behind"
        notes.append(f"next-test flag: {flags} on the front door, {where}")
        if french_ahead and not flags:
            fails.append("a French test is still ahead and the front door shows "
                         "no countdown flag")
        if not french_ahead and flags:
            fails.append(f"both French tests are behind and the front door still "
                         f"shows {flags} countdown flag(s)")

        ON_ACCENT = (
            *((("/", ".door .flag", "the next-test flag on the front page"),)
              if french_ahead else ()),
            ("/french/year-7/packs/greetings/", ".exercise .exbtn", "an exercise button"),
            ("/french/year-7/packs/countries/cards/", '.chip[aria-pressed="true"]',
             "the selected deck chip"),
            ("/reference/grammar-checklist/", ".badge.f", "a Foundation grammar badge"),
            # The three tests in the three logo colours. White on the logo's
            # own blue measured 3.9:1, so the blue used here is a shade down
            # from it; these are listed so nobody puts the brighter one back.
            ("/french/year-7/packs/countries/", ".badge.part.speaking", "the Speaking badge"),
            ("/french/year-7/packs/countries/", ".badge.part.reading", "the Reading badge"),
            ("/french/year-7/packs/countries/", ".badge.part.writing", "the Writing badge"),
        )
        for scheme in ("light", "dark"):
            themed = b.new_page(viewport={"width": 900, "height": 800}, color_scheme=scheme)
            worst = None
            for path, sel, what in ON_ACCENT:
                themed.goto(f"{ROOT}{path}")
                ratio = themed.evaluate(CONTRAST, sel)
                if ratio is None:
                    fails.append(f"{what} is missing from {path}")
                    continue
                if worst is None or ratio < worst[0]:
                    worst = (ratio, what)
                if ratio < 4.5:
                    fails.append(f"{scheme} theme: {what} is {ratio}:1, below 4.5:1")
            if worst:
                notes.append(f"{scheme} theme, worst accent contrast: {worst[0]}:1 ({worst[1]})")
            themed.close()

        # Each mark belongs to one page: the DDB wordmark to the front door,
        # the GCSE roundel to /italian/, the Year 7 mark to /french/year-7/.
        # Below those, a mark competes with the material rather than
        # introducing it, and the breadcrumb D is the only branding.
        for path, why in (("/units/1/sessions/2/", "a lesson page"),
                          ("/french/year-7/packs/greetings/", "a French pack"),
                          ("/french/year-7/tests/writing/", "a French test page"),
                          ("/french/year-7/packs/greetings/cards/", "a flashcard page")):
            page.goto(f"{ROOT}{path}")
            if page.locator(".logomark").count():
                fails.append(f"a logo is on {why}, where it competes with the material")

        # Each page carries its own mark and nobody else's, and each mark is
        # measured: loaded, wide enough to read, named for a screen reader, and
        # reserving the right space before it arrives.
        for path, want, markfile, why, _keyed in MARKS:
            page.goto(f"{ROOT}{path}")
            marks = page.locator(".logomark")
            if marks.count() != 1:
                fails.append(f"{why}: {path} has {marks.count()} marks, expected 1")
                continue
            img = marks.first
            got = img.get_attribute("class") or ""
            if want not in got:
                fails.append(f"{path} carries {got!r}, not {want}")
                continue
            box = img.bounding_box()
            notes.append(f"{why}: {round(box['width'])}x{round(box['height'])}px, "
                         f"alt {img.get_attribute('alt')!r}")
            if box["width"] < 120:
                fails.append(f"{why} renders at {round(box['width'])}px wide")
            if not (img.get_attribute("alt") or "").strip():
                fails.append(f"{why} has no alt text")
            mark_reserves_right_space(img, why)

            # The cut-out, on the served file rather than on the page: every
            # corner of the PNG has to be transparent, or the card it was
            # drawn on survived and the mark is a bright rectangle on the dark
            # band. This lived in a block of its own that named the French
            # file by hand, which is the same mistake the shared MARKS list
            # was made to end — it would have waved the science mark straight
            # through. Read in the browser because that is where an `<img>`
            # that failed to load still lays the right-sized box out.
            png = page.request.get(
                f"http://127.0.0.1:{httpd.server_address[1]}{BASE}/{markfile}")
            if png.status != 200:
                fails.append(f"{markfile} is {png.status}")
            else:
                edges = page.evaluate("""async (bytes) => {
                    const blob = new Blob([new Uint8Array(bytes)], {type: 'image/png'});
                    const bmp = await createImageBitmap(blob);
                    const c = new OffscreenCanvas(bmp.width, bmp.height);
                    const g = c.getContext('2d');
                    g.drawImage(bmp, 0, 0);
                    const at = (x, y) => Array.from(g.getImageData(x, y, 1, 1).data);
                    return {size: [bmp.width, bmp.height],
                            corners: [at(1, 1), at(bmp.width - 2, 1),
                                      at(1, bmp.height - 2),
                                      at(bmp.width - 2, bmp.height - 2)]};
                }""", list(png.body()))
                notes.append(f"{markfile}: {edges['size'][0]}x{edges['size'][1]}, corner "
                             f"alpha {[c[3] for c in edges['corners']]}")
                opaque = [c for c in edges["corners"] if c[3] > 16]
                if opaque:
                    fails.append(f"{why}: the card it was drawn on was not cut out "
                                 f"({len(opaque)} opaque corner(s)) — a bright "
                                 f"rectangle on the dark band")

            # The masthead on a marked page is a dark band with the mark on it
            # and nothing else — no eyebrow, no heading, no standfirst. The
            # marks are drawn for a dark ground; on the light theme's white
            # card they sat on nothing.
            head = page.locator(".masthead")
            words = (head.inner_text() or "").strip()
            if words:
                fails.append(f"{why}: the masthead still carries words — {words[:60]!r}")
            bg = head.evaluate("e => getComputedStyle(e).backgroundColor")
            rgb = [int(n) for n in re.findall(r"\d+", bg)[:3]]
            if not rgb or max(rgb) > 70:
                fails.append(f"{why}: the masthead is {bg}, which is not a dark band")
            if "on-dark" not in (head.get_attribute("class") or ""):
                fails.append(f"{why}: the masthead is not marked as a dark one")

            # And exactly one h1, named by the mark it contains. A front page
            # with no h1 looks perfectly fine in the markup and gives anybody
            # arriving by search or by screen reader a page with no name.
            h1s = page.locator("h1")
            if h1s.count() != 1:
                fails.append(f"{why}: {h1s.count()} h1 elements on {path}, expected 1")
            else:
                named = page.evaluate("""() => {
                    const h = document.querySelector('h1');
                    const i = h.querySelector('img');
                    return (h.textContent.trim() || (i && i.alt) || '').trim();
                }""")
                notes.append(f"{why}: h1 names the page {named!r}")
                if not named:
                    fails.append(f"{why}: the h1 has no accessible name — no text and no "
                                 f"alt on the mark inside it")

        page.goto(f"{ROOT}/")
        if page.locator(".logomark.is-italian").count():
            fails.append("the Italian mark is on the front door, branding the site one subject")

        # Full width, not inset: a band that stops at the text column reads as a
        # box round the mark rather than as a header.
        #
        # Measured wide, not at phone width. The content column is 60rem, so an
        # inset band is the same width as the window on a phone and the check
        # cannot tell the two apart there — the first version of this ran at
        # 390px and passed against a band deliberately given `max-width`.
        wide_ctx = b.new_context(viewport={"width": 1280, "height": 800})
        wide_page = wide_ctx.new_page()
        try:
            for path, _want, _file, why, _k in MARKS:
                wide_page.goto(f"{ROOT}{path}")
                wide_page.wait_for_timeout(300)
                head = wide_page.locator(".masthead")
                if head.count() == 0:
                    fails.append(f"{why}: no masthead at 1280px")
                    continue
                band = head.bounding_box()["width"]
                full = wide_page.evaluate("document.documentElement.clientWidth")
                notes.append(f"{why}: band {band:.0f}px of {full}px at 1280")
                if abs(band - full) > 1:
                    fails.append(f"{why}: the band is {band:.0f}px of {full}px wide — "
                                 f"inset rather than full width")
        except Exception as why_:
            fails.append(f"the band-width check crashed: {str(why_).splitlines()[0]}")
        finally:
            wide_ctx.close()

        # ----------------------------------------------------------------------
        # The front door's banner
        # ----------------------------------------------------------------------
        #
        # Artwork across the top of the window, in place of the site wordmark.
        # It is not one of the three marks and is checked separately, because
        # almost everything true of them is false of it: it keeps its own
        # ground rather than being cut out of one, it is WebP rather than PNG,
        # and it must *not* sit on the fixed dark band.
        #
        # That last one is the point of it. `--mark-bg` is the same navy in
        # both themes — deliberately, for the marks — so a masthead carrying
        # it is the one strip of the site that ignores the colour switch. The
        # banner brings its own background, so the header goes back to the
        # page's own paper and follows the theme like everything else. Checked
        # by loading the front door on a light device and a dark one and
        # requiring the two to differ: with `.on-dark` back they are the same
        # navy twice and this fires.
        seen = {}
        for scheme in ("light", "dark"):
            bctx = b.new_context(viewport={"width": 1280, "height": 900},
                                 color_scheme=scheme)
            bp = bctx.new_page()
            try:
                bp.goto(f"{ROOT}/")
                bp.wait_for_timeout(300)
                shot = bp.evaluate("""() => {
                  const img = document.querySelector('.masthead .banner');
                  const head = document.querySelector('.masthead');
                  if (!img || !head) return null;
                  const r = img.getBoundingClientRect();
                  const h1 = document.querySelectorAll('h1');
                  return {
                    loaded: img.naturalWidth > 0,
                    width: Math.round(r.width),
                    height: Math.round(r.height),
                    page: document.documentElement.clientWidth,
                    served: img.currentSrc.split('/').pop(),
                    bg: getComputedStyle(head).backgroundColor,
                    markbg: getComputedStyle(document.documentElement)
                              .getPropertyValue('--mark-bg').trim(),
                    onDark: head.classList.contains('on-dark'),
                    h1s: h1.length,
                    h1text: h1.length ? h1[0].innerText.trim() : '',
                    alt: img.alt,
                    scroll: document.body.scrollWidth,
                    srcset: (img.getAttribute('srcset') || '').split(',')
                              .map(p => p.trim().split(/\s+/)[0]).filter(Boolean),
                  };
                }""")
                if shot is None:
                    fails.append(f"the front door has no banner [{scheme}]")
                    continue
                seen[scheme] = shot
                # An <img> that failed to load still lays out at its width and
                # height attributes, so the box measures right and the page is
                # empty where the artwork should be.
                if not shot["loaded"]:
                    fails.append(f"the banner did not load [{scheme}] — the "
                                 f"box is the right size and the page is blank "
                                 f"there")
                if shot["width"] < shot["page"] - 1:
                    fails.append(f"the banner is {shot['width']}px of "
                                 f"{shot['page']}px [{scheme}] — it is meant to "
                                 f"span the window")
                if shot["scroll"] > shot["page"]:
                    fails.append(f"the front door scrolls sideways [{scheme}] "
                                 f"({shot['scroll']}px of {shot['page']}px)")
                if shot["onDark"]:
                    fails.append("the banner sits on the fixed dark band, which "
                                 "is the one strip of the site that ignores the "
                                 "colour switch")
                # A front page with no h1 looks fine in the markup and gives
                # anybody arriving by search or screen reader a page with no
                # name. The banner carries it, so its alt text is that name.
                if shot["h1s"] != 1:
                    fails.append(f"the front door has {shot['h1s']} h1s "
                                 f"[{scheme}], expected 1")
                if not shot["alt"].strip():
                    fails.append("the banner has no alt text, so the front "
                                 "page has no accessible name")
                # The widths are written twice — once in make_icons.py, which
                # emits the files, and once in src/lib/banner.ts, which names
                # them. A browser given a srcset candidate that 404s falls
                # back to `src` without a word, so renaming a width in one
                # place and not the other looks like nothing at all.
                for candidate in shot["srcset"]:
                    got = page.request.get(
                        f"http://127.0.0.1:{httpd.server_address[1]}{candidate}")
                    if got.status != 200:
                        fails.append(f"the banner's srcset names {candidate}, "
                                     f"which is {got.status} — the page and "
                                     f"make_icons.py disagree about the widths")
            finally:
                bctx.close()

        if len(seen) == 2:
            light, dark = seen["light"]["bg"], seen["dark"]["bg"]
            notes.append(f"front door header: {light} light, {dark} dark; "
                         f"banner {seen['light']['width']}x"
                         f"{seen['light']['height']}, "
                         f"{seen['light']['served']}")
            if light == dark:
                fails.append(f"the front door's header is {light} on both "
                             f"themes — it is not following the colour switch")
            # And the served file is the small one at this width, or the
            # first page everybody loads is carrying the 2048 for nothing.
            if not seen["light"]["served"].endswith(".webp"):
                fails.append(f"the banner is served as "
                             f"{seen['light']['served']} — this is the first "
                             f"image anybody loads and PNG costs eight times "
                             f"WebP on this artwork")

        # The dark band belongs to the three front pages. A lesson's masthead
        # is a heading on the page's own paper, and turning every masthead
        # dark would be the easy way to get this wrong.
        for path in ("/units/1/", "/units/1/sessions/2/", "/french/year-7/packs/greetings/",
                     "/french/year-7/tests/writing/", "/progress/"):
            got = page.request.get(f"http://127.0.0.1:{httpd.server_address[1]}{BASE}{path}")
            if got.status != 200:
                # Saying nothing here is how a typo in this list turns into a
                # check that quietly stops checking: a page that does not exist
                # has no masthead, and no masthead passes.
                fails.append(f"{path} is {got.status} — this check is looking at nothing")
                continue
            page.goto(f"{ROOT}{path}")
            head = page.locator(".masthead")
            if head.count() == 0:
                fails.append(f"{path} has no masthead to check")
                continue
            if "on-dark" in (head.first.get_attribute("class") or ""):
                fails.append(f"the dark band is on {path}, which carries no mark")


        # --- no link is the browser's own blue ----------------------------
        #
        # The site had no rule for a link in prose at all, for a year. Every
        # link is styled by the component that owns it — `.crumbs a`,
        # `.pagenav a`, `footer a`, the card grid's `a { color: inherit }` —
        # so each one looked right and nobody noticed that a link written in
        # an ordinary sentence fell through to `rgb(0, 0, 238)`. There were
        # seven, on five pages, and four had been there from the start,
        # including the only route to the run page from *Mix it up*.
        #
        # Reading the stylesheet would never find this: the bug is a rule
        # that does not exist. So it is measured on every built page.
        BROWSER_BLUE = ("rgb(0, 0, 238)", "rgb(85, 26, 139)")
        pages = sorted(
            str(f.parent.relative_to(DIST)).replace("\\", "/")
            for f in DIST.rglob("index.html"))
        pages = ["/" if p_ == "." else f"/{p_}/" for p_ in pages]
        seen_links = 0
        for path in pages:
            page.goto(f"{ROOT}{path}")
            found = page.evaluate("""(blue) => [...document.querySelectorAll('main a')]
                .map(a => ({c: getComputedStyle(a).color,
                            t: a.textContent.trim().slice(0, 40)}))
                .filter(x => blue.includes(x.c))""", list(BROWSER_BLUE))
            seen_links += page.locator("main a").count()
            for f_ in found:
                fails.append(f"{path} has a link the stylesheet never reached — "
                             f"{f_['t']!r} is {f_['c']}, the browser's own blue")
        notes.append(f"links checked for the browser's default blue: "
                     f"{seen_links} on {len(pages)} page(s)")
        if seen_links < 100:
            fails.append(f"only {seen_links} links were looked at — this check is "
                         f"passing on almost nothing")

        # --- the recall drill accepts the spellings it says it accepts ----
        #
        # Both "sulfur" and "sulphur" are right and his own sources use both,
        # so the card teaches the modern one and the drill marks either
        # correct. That is a claim about behaviour in a browser, and the
        # whole feature is one attribute and one `.some()` away from
        # silently doing nothing: an answer still renders, still marks, and
        # simply calls the alternative wrong.
        alts = []
        for tf in sorted((REPO / "src/data/science/topics").glob("*.json")):
            topic = json.loads(tf.read_text(encoding="utf-8"))
            for i, r in enumerate(topic["recall"]):
                if r.get("also"):
                    alts.append((topic["slug"], r["a"], r["also"][0]))
        notes.append(f"recall answers accepting another spelling: {len(alts)}")
        if len(alts) < 3:
            fails.append(f"only {len(alts)} answer(s) declare an alternative "
                         f"spelling — this check is passing on almost nothing")
        for slug, want, alt in alts[:4]:
            page.goto(f"{ROOT}/science/year-7/{slug}/")
            got = page.evaluate("""([want, alt]) => {
                const inputs = [...document.querySelectorAll('[data-recall] input[data-answer]')];
                const i = inputs.find((e) => e.dataset.answer === want);
                if (!i) return 'no input for that answer';
                i.value = alt;
                i.dispatchEvent(new Event('input', {bubbles: true}));
                const li = i.closest('li');
                li.querySelector('.rcheck').click();
                return li.querySelector('.rsaid').textContent.trim();
            }""", [want, alt])
            if not got.lower().startswith("yes"):
                fails.append(f"{slug}: typing {alt!r} where the answer is {want!r} "
                             f"was marked {got[:40]!r} — both spellings are "
                             f"declared correct and only one is accepted")

        # --- flashcard-only cards ----------------------------------------
        #
        # Two kinds of card are on the flashcards and out of the typing
        # drill: an answer that is a symbol, which cannot honestly be typed,
        # and a criterion for laying out a table or a graph, which is what
        # his work is marked against when he draws one rather than something
        # a recall test asks. The teacher's line says "presenting results and
        # graph *reading*", and six of the eight graph cards were drilling
        # graph *drawing*.
        #
        # Both halves have to hold, and the obvious bug breaks only one of
        # them: a filter that drops the card from the drill *and* from the
        # cards takes the material away altogether, which looks like a
        # tidier page and is a loss. So this asserts the card is present
        # above and absent below, by question text, for every topic.
        kept = dropped = 0
        for tf in sorted((REPO / "src/data/science/topics").glob("*.json")):
            topic = json.loads(tf.read_text(encoding="utf-8"))
            out = [r for r in topic["recall"]
                   if r.get("symbol") or r.get("cardonly")]
            if not out:
                continue
            page.goto(f"{ROOT}/science/year-7/{topic['slug']}/")
            seen = page.evaluate("""() => ({
              cards: JSON.parse(document.querySelector('#cards-data').textContent)
                       .map((c) => c.f),
              drill: [...document.querySelectorAll('[data-recall] .rq')]
                       .map((e) => e.textContent.trim()),
            })""")
            for r in out:
                why = "a symbol" if r.get("symbol") else "a presentation criterion"
                if r["q"] not in seen["cards"]:
                    fails.append(f"{topic['slug']}: {r['q'][:50]!r} is {why} and has "
                                 f"gone from the flashcards too — it belongs on a "
                                 f"card, it just does not belong in the drill")
                else:
                    kept += 1
                if r["q"] in seen["drill"]:
                    fails.append(f"{topic['slug']}: {r['q'][:50]!r} is {why} and is "
                                 f"still in the typing drill")
                else:
                    dropped += 1
            # And the drill holds everything else, so the flag cannot quietly
            # swallow a card nobody meant to exclude.
            want_drill = [r["q"] for r in topic["recall"]
                          if not (r.get("symbol") or r.get("cardonly"))]
            if seen["drill"] != want_drill:
                fails.append(f"{topic['slug']}: the typing drill has "
                             f"{len(seen['drill'])} questions, expected "
                             f"{len(want_drill)}")
            notes.append(f"{topic['slug']}: {len(topic['recall'])} cards, "
                         f"{len(seen['drill'])} typed, {len(out)} card-only")
        if kept == 0 or dropped == 0:
            fails.append("no flashcard-only cards were found at all, so this "
                         "check is passing vacuously")

        # --- the groups reach the page, as headings and as decks ---------
        #
        # Word equations and science skills are 31 and 33 cards where the
        # other topics are 5 to 12, and both were one undifferentiated run
        # of text boxes. The group heads a short list in the drill and names
        # a deck on the flashcards, and the second of those is the one that
        # can vanish silently: `flashcards.ts` takes the deck from the
        # card's `d`, so a template that kept passing the topic title would
        # still render perfectly — one chip, every card behind it, exactly
        # as before — and nothing would look wrong.
        grouped = 0
        for tf in sorted((REPO / "src/data/science/topics").glob("*.json")):
            topic = json.loads(tf.read_text(encoding="utf-8"))
            if not any(r.get("group") for r in topic["recall"]):
                continue
            grouped += 1
            missing = [r["q"] for r in topic["recall"] if not r.get("group")]
            if missing:
                fails.append(f"{topic['slug']}: {len(missing)} card(s) declare no "
                             f"group while the rest do, so they would fall into "
                             f"whichever block happens to precede them")
            def order(rows: list) -> list:
                out: list = []
                for r in rows:
                    if not out or out[-1] != r["group"]:
                        out.append(r["group"])
                return out
            want_heads = order([r for r in topic["recall"]
                                if not (r.get("symbol") or r.get("cardonly"))])
            want_decks = order(topic["recall"])
            if len(set(want_heads)) != len(want_heads):
                fails.append(f"{topic['slug']}: a group is split across two "
                             f"blocks — cards sharing a group have to be "
                             f"consecutive in the file")
            page.goto(f"{ROOT}/science/year-7/{topic['slug']}/")
            got = page.evaluate("""() => ({
              heads: [...document.querySelectorAll('.recallgroup')]
                       .map((e) => e.textContent.trim()),
              sizes: [...document.querySelectorAll('[data-recall]')]
                       .map((o) => o.children.length),
              decks: JSON.parse(document.querySelector('#cards-data').textContent)
                       .map((c) => c.d),
              chips: [...document.querySelectorAll('.decks .chip')].length,
            })""")
            notes.append(f"{topic['slug']}: blocks {got['sizes']} under "
                         f"{got['heads']}")
            if got["heads"] != want_heads:
                fails.append(f"{topic['slug']}: the drill is headed "
                             f"{got['heads']}, expected {want_heads}")
            want_sizes = [sum(1 for r in topic["recall"]
                              if r.get("group") == g
                              and not (r.get("symbol") or r.get("cardonly")))
                          for g in want_heads]
            if got["sizes"] != want_sizes:
                fails.append(f"{topic['slug']}: the blocks hold {got['sizes']}, "
                             f"expected {want_sizes}")
            got_decks = []
            for dname in got["decks"]:
                if not got_decks or got_decks[-1] != dname:
                    got_decks.append(dname)
            if got_decks != want_decks:
                fails.append(f"{topic['slug']}: the flashcards are in decks "
                             f"{got_decks}, expected one per group: {want_decks} "
                             f"— he cannot practise a group on its own")
            if got["chips"] != len(set(want_decks)):
                fails.append(f"{topic['slug']}: {got['chips']} deck chip(s) "
                             f"rendered, expected {len(set(want_decks))}")
        if grouped < 2:
            fails.append(f"only {grouped} topic(s) declare groups, so this check "
                         f"is passing on almost nothing")

        # --- the hub's count is what the page actually asks --------------
        #
        # Reported from use: parts 3 and 7 showed the wrong number of items
        # to learn. The tile counted rows in the data file, and two topics
        # hold rows that are deliberately not in the drill — science skills'
        # seven presentation criteria and chemical changes' reaction arrow —
        # so the hub advertised 33 and 10 where the pages ask 26 and 9.
        #
        # It is a disagreement between two pages, which is why neither page
        # looked wrong on its own and why the check has to read both. The
        # number a learner reads before opening a page has to be the number
        # of things that page will ask him.
        page.goto(f"{ROOT}/science/year-7/")
        tiles = page.evaluate("""() => [...document.querySelectorAll('.door')]
          .map((a) => ({href: a.getAttribute('href'),
                        part: a.querySelector('.kicker').textContent.trim(),
                        count: a.querySelector('.count').textContent.trim()}))""")
        if len(tiles) < 7:
            fails.append(f"only {len(tiles)} topic tiles on the science hub")
        for tile in tiles:
            m = re.match(r"(\d+) to learn(?:, in (\d+) sets)?", tile["count"])
            if not m:
                fails.append(f"{tile['part']}: the tile reads {tile['count']!r}, "
                             f"which this check cannot parse")
                continue
            said, said_sets = int(m.group(1)), int(m.group(2) or 0)
            page.goto(f"{ROOT}{tile['href'].replace(BASE, '', 1) if BASE and tile['href'].startswith(BASE) else tile['href']}"
                      if not tile["href"].startswith("http") else tile["href"])
            real = page.evaluate("""() => ({
              asks: document.querySelectorAll('[data-recall] input[data-answer]').length,
              sets: document.querySelectorAll('.recallgroup').length,
            })""")
            if said != real["asks"]:
                fails.append(f"{tile['part']}: the hub says {said} to learn and "
                             f"the page asks {real['asks']} — the tile is "
                             f"counting rows in the data rather than questions")
            if said_sets != (real["sets"] if real["sets"] > 1 else 0):
                fails.append(f"{tile['part']}: the hub says {said_sets or 'no'} "
                             f"sets and the page has {real['sets']} headings")
        notes.append("science hub: " + "; ".join(
            f"{t['part']} {t['count'].split(' ·')[0]}" for t in tiles))

        # --- a reaction says what is being done to it --------------------
        #
        # "Lead carbonate gives lead oxide" was his book's and correctly
        # copied, and still confusing: one substance on the left, two on the
        # right, nothing to say why it fell apart. The answer is that you
        # heat it. The condition goes in brackets immediately after the
        # arrow, which is where a chemist writes it and what the sheet's own
        # "(rusting)" already did — two shapes shipped first, with one card
        # reading "When heated:" at the front instead.
        shapes = 0
        for tf in sorted((REPO / "src/data/science/topics").glob("*.json")):
            topic = json.loads(tf.read_text(encoding="utf-8"))
            for r in topic["recall"]:
                q = r["q"]
                if "\u2192" not in q and "→" not in q:
                    continue
                if "(" not in q:
                    continue
                shapes += 1
                if "→ (" not in q:
                    fails.append(f"{topic['slug']}: {q!r} puts its condition "
                                 f"somewhere other than in brackets after the "
                                 f"arrow — one shape, or they drift")
        notes.append(f"equations carrying a condition: {shapes}")
        if shapes < 15:
            fails.append(f"only {shapes} equation(s) say what is being done to "
                         f"them — the audit found twenty-one, so this is either "
                         f"a regression or a check passing on almost nothing")

        # --- nothing is drilled twice ------------------------------------
        #
        # The hub said 31 to learn and one of the 31 was a repeat: *Carbon +
        # oxygen → (burned)* in "Name the compound" and *Carbon + Oxygen →
        # (burned) ______* in "Fill the gap" are the same reactants, the
        # same condition and the same answer, differing only in a capital
        # and a blank. Both are verbatim from a sheet — the CGP "-ide" list
        # and the worksheet's word box each happen to contain it — so
        # neither looked wrong where it sat, and the grouping is what put
        # them on the same page under different headings.
        #
        # The condition is part of the key, deliberately: *Iron + oxygen →
        # (burned)* and *Iron + oxygen → (in damp air — rusting)* are the
        # same reactants and the same product on purpose, and are the
        # clearest thing on that page about why conditions matter.
        def asked(q: str, a: str) -> tuple:
            cond = re.findall(r"\(([^)]*)\)", q)
            left = re.sub(r"\([^)]*\)", "", q).split("\u2192")[0]
            left = re.sub(r"[^a-z+ ]", "", left.lower()).strip()
            return (left, " ".join(cond).lower().strip(), a.lower().strip())

        for tf in sorted((REPO / "src/data/science/topics").glob("*.json")):
            topic = json.loads(tf.read_text(encoding="utf-8"))
            seen_q: dict = {}
            for r in topic["recall"]:
                if "\u2192" not in r["q"]:
                    continue
                key = asked(r["q"], r["a"])
                if not key[0]:
                    continue
                if key in seen_q:
                    fails.append(f"{topic['slug']}: {r['q']!r} and "
                                 f"{seen_q[key]!r} ask the same reactants under "
                                 f"the same condition for the same answer — he "
                                 f"is drilled on it twice and the count says two")
                seen_q[key] = r["q"]

        # --- the teacher's revision list ---------------------------------
        #
        # It is the one thing in this section that cannot be worked out from
        # the material: it says what the test will ask. So every item has to
        # reach the page, verbatim and in order — a list that silently drops
        # its fifth item is a revision list he would trust and that would be
        # missing a topic.
        rev = json.loads((REPO / "src/data/science/revision.json")
                         .read_text(encoding="utf-8"))
        page.goto(f"{ROOT}/science/year-7/")
        shown = [t.strip() for t in page.locator(".revlist li").all_inner_texts()]
        notes.append(f"revision list: {len(shown)} of {len(rev['items'])} items, "
                     f"{sum(1 for i in rev['items'] if i.get('slug'))} linked")
        if len(rev["items"]) < 3:
            fails.append("the revision list has almost nothing in it — this check "
                         "is passing on nothing")
        want = [i["text"] for i in rev["items"]]
        if shown != want:
            missing = [w for w in want if w not in shown]
            fails.append(f"the revision list on the page is not the data: "
                         f"{len(shown)} item(s) shown, {len(want)} in the file"
                         + (f", missing {missing[0][:50]!r}" if missing else
                            ", or in a different order"))
        # The ones that link have to link somewhere that exists; the rest are
        # plain on purpose and are not a finding.
        for i in rev["items"]:
            if not i.get("slug"):
                continue
            href = f"{BASE}/science/year-7/{i['slug']}/"
            got = page.request.get(
                f"http://127.0.0.1:{httpd.server_address[1]}{href}")
            if got.status != 200:
                fails.append(f"the revision list points at {href}, which is "
                             f"{got.status}")

        # --- the particle model ------------------------------------------
        #
        # Nothing checked this until now, and it is the part of the site that
        # has been wrong most often: three attempts at the liquid, each of
        # which looked perfectly plausible in motion, and then a boiling
        # plateau that was a liquid with a different label. Every one was
        # found by scanning the canvas by hand and none by reading the code,
        # so the scan lives here.
        #
        # The probe is inset past the container's own outline and wants
        # several lit pixels in a row, or the two vertical sides count as a
        # row and even the solid reads as filling the box. A measurement
        # that disagrees with something you can see is the measurement's
        # fault until proved otherwise.
        PROBE = """() => {
          const c = document.querySelector('.states canvas');
          const g = c.getContext('2d');
          const W = c.width, H = c.height, IN = 6, RUN = 4;
          const d = g.getImageData(0, 0, W, H).data;
          let lit = 0, top = -1, upper = 0, lower = 0;
          const hues = new Set();
          for (let y = IN; y < H - IN; y++) {
            let run = 0, ok = false, row = 0;
            for (let x = IN; x < W - IN; x++) {
              const i = (y * W + x) * 4;
              if (d[i + 3] > 40) {
                row++;
                hues.add(`${d[i]},${d[i+1]},${d[i+2]}`);
                if (++run >= RUN) ok = true;
              } else run = 0;
            }
            if (ok) { lit++; if (top < 0) top = y; }
            if (y - IN < (H - 2 * IN) / 2) upper += row; else lower += row;
          }
          // Antialiased rims give every ball a halo of in-between colours,
          // so count only the ones with real area behind them.
          const solid = [...hues].filter(h => {
            let n = 0;
            for (let i = 0; i < d.length; i += 4)
              if (d[i + 3] > 250 && `${d[i]},${d[i+1]},${d[i+2]}` === h) n++;
            return n > 200;
          });
          return {fill: lit / (H - 2 * IN), top: (top - IN) / (H - 2 * IN),
                  upper: upper / Math.max(1, upper + lower),
                  colours: solid.length};
        }"""

        page.goto(f"{ROOT}/science/year-7/states-of-matter/")
        page.wait_for_timeout(500)
        # Driven by data-stop rather than by label, so renaming a stop is not
        # the same event as removing one. The labels are asserted separately,
        # once, which is where a rename should show up.
        STAGES = (("solid", "Solid"), ("melt", "0 °C"), ("liquid", "Liquid"),
                  ("boil", "100 °C"), ("gas", "Gas"))
        stops = page.locator(".states .statestop")
        labels = [t.replace("\u00a0", " ") for t in stops.all_inner_texts()]
        if labels != [w for _, w in STAGES]:
            fails.append(f"the stops read {labels!r} — they are the sequence "
                         f"the sheet draws and the order is the point")
        # The two plateaus say a temperature, because the process they are
        # has two names and which one is true depends on the direction. A
        # button reading Melting under a heading reading FREEZING is what
        # that cost. The accessible name has to carry both processes, or the
        # row says nothing to a screen reader.
        for key, want_a, want_b in (("melt", "melting", "freezing"),
                                    ("boil", "boiling", "condensing")):
            name = (page.locator(f".states [data-stop='{key}']")
                    .get_attribute("aria-label") or "").lower()
            if want_a not in name or want_b not in name:
                fails.append(f"the {key} stop's accessible name is {name!r} — it "
                             f"shows a temperature, so the name has to say both "
                             f"{want_a} and {want_b}")
        # The row is a scale: each stop is as wide as its stage is long, so
        # the two plateaus are the slivers they are. Measured wide, because
        # `min-width: max-content` is a floor and on a phone it swallows most
        # of the difference — which is the compromise, not the failure. The
        # failure is the proportions going away entirely, which is what
        # happens if `--share` stops being set or the stylesheet goes back to
        # `flex: 1`.
        was_vp = page.viewport_size
        page.set_viewport_size({"width": 1280, "height": 900})
        page.wait_for_timeout(200)
        widths = page.evaluate("""() => Object.fromEntries(
            [...document.querySelectorAll('.states .statestop')].map(
                b => [b.dataset.stop, b.getBoundingClientRect().width]))""")
        notes.append("stop widths at 1280: "
                     + ", ".join(f"{k} {v:.0f}px" for k, v in widths.items()))
        for plateau, a_, b_ in (("melt", "solid", "liquid"),
                                ("boil", "liquid", "gas")):
            if not all(k in widths for k in (plateau, a_, b_)):
                fails.append(f"no {plateau} stop to measure")
                continue
            if widths[plateau] > min(widths[a_], widths[b_]) * 0.6:
                fails.append(
                    f"{plateau} is {widths[plateau]:.0f}px beside {a_} at "
                    f"{widths[a_]:.0f}px and {b_} at {widths[b_]:.0f}px — the "
                    f"row is meant to be the scale, and a plateau is eight per "
                    f"cent of it against a state's twenty-six to thirty")

        # And on a phone it still has to be readable: nothing clipped and
        # nothing overlapping, which is what a proportional row does as soon
        # as the floor is removed.
        page.set_viewport_size({"width": 390, "height": 900})
        page.wait_for_timeout(200)
        narrow = page.evaluate("""() => [...document.querySelectorAll('.states .statestop')]
            .map(b => ({t: b.dataset.stop, x: b.getBoundingClientRect().x,
                        w: b.getBoundingClientRect().width,
                        clipped: b.scrollWidth > b.clientWidth + 1}))""")
        notes.append("stops at 390: "
                     + ", ".join(f"{r['t']} {r['w']:.0f}px" for r in narrow))
        for r in narrow:
            if r["clipped"]:
                fails.append(f"the {r['t']} stop clips its own label at 390px")
        for i in range(len(narrow) - 1):
            if narrow[i]["x"] + narrow[i]["w"] > narrow[i + 1]["x"] + 1:
                fails.append(f"the {narrow[i]['t']} and {narrow[i + 1]['t']} stops "
                             f"overlap at 390px")
        if was_vp:
            page.set_viewport_size(was_vp)
            page.wait_for_timeout(200)

        at = {}
        for key, want in STAGES:
            b_ = page.locator(f".states [data-stop='{key}']")
            if not b_.count():
                fails.append(f"no {want} stop to drive")
                continue
            b_.click()
            # The ease is 1.8s and the particles then have to settle into the
            # new state, which the gas is slowest at.
            page.wait_for_timeout(5500)
            here = [t.replace("\u00a0", " ")
                    for t in page.locator(".states .statestop.here").all_inner_texts()]
            if here != [want]:
                fails.append(f"after going to {want} the row marks {here!r} — "
                             f"exactly one stop says where you are")
            # The median of several frames, not one. Particles bounce, so a
            # single frame catches the flying ones wherever they happen to
            # be: boiling measured 0.93 of the container on one run and 0.63
            # on the next, which left a threshold with three points of
            # margin and a check that would have failed for no reason one
            # morning. Five frames over a second and a half is steady.
            shots = []
            for _ in range(5):
                shots.append(page.evaluate(PROBE))
                page.wait_for_timeout(300)
            at[key] = {
                "name": page.locator(".states [data-state]").inner_text().strip(),
                "temp": page.locator(".states [data-temp]").inner_text().strip(),
                **{k: statistics.median(sh[k] for sh in shots) for k in shots[0]},
            }
            r = at[key]
            notes.append(f"states {want}: {r['name']} {r['temp']} "
                         f"fill {r['fill']:.2f} top {r['top']:.2f} "
                         f"upper {r['upper']:.2f} {r['colours']} colour(s)")

        if len(at) == 5:
            # Where the particles are. A solid sits in the bottom half in
            # rows, a liquid pools lower and flatter, a gas is everywhere.
            if at["solid"]["top"] < 0.25 or at["solid"]["fill"] > 0.7:
                fails.append("the solid is not sitting in the bottom of the container")
            if at["liquid"]["top"] <= at["solid"]["top"]:
                fails.append("the liquid does not pool below the solid it came from")
            if at["liquid"]["upper"] > 0.05:
                fails.append(f"the liquid has {at['liquid']['upper']:.0%} of itself in "
                             f"the top half — that is a gas")
            if at["gas"]["fill"] < 0.9 or at["gas"]["upper"] < 0.15:
                fails.append("the gas does not fill the container")

            # Boiling is the one that shipped wrong. At the plateau half of
            # it has flown and half has not, so it must look like neither
            # state: measured, a liquid fills 0.39 of the box and boiling
            # fills 0.80 to 1.00. The bug had boiling at 0.39/0.61 — the
            # liquid's numbers to two decimal places, held for 24 seconds.
            if at["boil"]["fill"] - at["liquid"]["fill"] < 0.25:
                fails.append(
                    f"boiling fills {at['boil']['fill']:.2f} of the container "
                    f"and the liquid fills {at['liquid']['fill']:.2f} — boiling "
                    f"looks exactly like not boiling")

            # And both plateaus carry two colours, because half of each has
            # changed and half has not. This is exact rather than statistical
            # — it depends on the queue, not on where anything drifted — so
            # it is the assertion that says a plateau is a mixture.
            for stage, want_n in (("solid", 1), ("melt", 2), ("liquid", 1),
                                  ("boil", 2), ("gas", 1)):
                if at[stage]["colours"] != want_n:
                    fails.append(f"{stage} draws {at[stage]['colours']} particle "
                                 f"colour(s), expected {want_n}: a plateau is "
                                 f"part one state and part the other, and a "
                                 f"state is not")

        # The thermometer stops while the state changes. A linear one climbs
        # straight through and teaches the single thing students get wrong.
        def temp_at(pct: float) -> float:
            page.evaluate("""(v) => {
                const s = document.querySelector('[data-energy]');
                s.value = String(v);
                s.dispatchEvent(new Event('input', {bubbles: true}));
            }""", pct)
            page.wait_for_timeout(120)
            txt = page.locator(".states [data-temp]").inner_text()
            return float(re.findall(r"-?\d+", txt.replace("\u2212", "-"))[0])

        melt_band = [temp_at(v) for v in (31, 33, 35, 37)]
        boil_band = [temp_at(v) for v in (67, 69, 71, 73)]
        notes.append(f"plateaus: melting {melt_band} °C, boiling {boil_band} °C")
        if len(set(melt_band)) != 1 or melt_band[0] != 0:
            fails.append(f"the thermometer reads {melt_band} across melting — it "
                         f"has to stop, and at the melting point")
        if len(set(boil_band)) != 1 or boil_band[0] != 100:
            fails.append(f"the thermometer reads {boil_band} across boiling — it "
                         f"has to stop, and at the boiling point")

        # All four of the words the sheet assesses, which needs both
        # directions: the same plateau is melting going up and freezing
        # coming down. Naming them for heating alone made the page say
        # BOILING while the particles were pulling together into a liquid.
        def label_at(frm: float, to: float) -> str:
            temp_at(frm)
            temp_at(to)
            return page.locator(".states [data-state]").inner_text().strip()

        words = {
            "heating, lower plateau": (label_at(20, 33), "Melting"),
            "heating, upper plateau": (label_at(55, 69), "Boiling"),
            "cooling, upper plateau": (label_at(85, 69), "Condensing"),
            "cooling, lower plateau": (label_at(50, 33), "Freezing"),
        }
        notes.append("plateau words: "
                     + ", ".join(f"{k} -> {v[0]}" for k, v in words.items()))
        for where, (got_w, want_w) in words.items():
            # The label is uppercased by the stylesheet, so compare the words
            # and not their casing.
            if got_w.casefold() != want_w.casefold():
                fails.append(f"{where} says {got_w!r}, expected {want_w!r} — the "
                             f"sheet assesses melt, freeze, evaporate and "
                             f"condense, and which one is true depends on which "
                             f"way you are going")

        # --- diffusion: the perfume experiment ----------------------------
        #
        # The claim the figure exists to make is that *nothing pushes the
        # particles*. A rightward drift term produces a picture that looks
        # entirely correct — a cloud leaving the bottle and crossing the room
        # — while teaching the exact misconception the topic turns on, that
        # particles travel towards empty space as though they knew it was
        # there. Nothing about it looks wrong, so it has to be measured.
        #
        # It is measured by opening the bottle in the *middle* of the room,
        # where an unbiased walk must grow both ways by the same amount. The
        # statistic is the centroid of the lit pixels rather than the band
        # counts, and that was chosen by measurement, not taste: with the
        # bands, five clean runs gave skews of 2, 0, 0, 2 and 14 out of
        # eighty, which leaves no room between noise and a bug. The centroid
        # averages all eighty particles, and six clean runs held within 0.028
        # of the middle while the *subtlest* drift tried — a sixteenth of the
        # one that first shipped — moved it 0.182. The threshold sits between
        # those with room on both sides, and was proved against three
        # strengths of planted drift.
        CENTROID = """() => {
          const c = document.querySelector('.diffuse canvas');
          if (!c) return null;
          const x = c.getContext('2d');
          const d = x.getImageData(0, 0, c.width, c.height).data;
          const W = c.width, H = c.height, I = 8;
          let sum = 0, n = 0, b = [0, 0, 0];
          for (let yy = I; yy < H - I; yy++) {
            let run = 0;
            for (let xx = I; xx < W - I; xx++) {
              // A run of lit pixels, so the 1px dashed thirds lines and the
              // border are not counted as particles. The probe being wrong
              // before the physics is a thing that has already happened here.
              if (d[(yy * W + xx) * 4 + 3] > 160) {
                run++;
                if (run >= 3) { sum += xx; n++; b[Math.min(2, Math.floor(xx / (W / 3)))]++; }
              } else run = 0;
            }
          }
          return n ? { mid: sum / n / W, bands: b.map((v) => v / n) } : null;
        }"""
        # Record *every* change of the phase label, not a sample of them.
        #
        # The label flickered between "Spread evenly" and "Reached the far
        # side" and it was reported from use, not found here: polling at
        # 160 ms caught one reversal in twenty-four seconds while on screen
        # it was happening per frame. A sampler can always miss a flicker
        # between two samples; a MutationObserver cannot miss one at all.
        WATCH_PHASE = """() => {
          const el = document.querySelector('.diffuse [data-phase]');
          if (!el) return false;
          window.__phases = [el.textContent.trim()];
          new MutationObserver(() => {
            const t = el.textContent.trim();
            if (t !== window.__phases[window.__phases.length - 1]) {
              window.__phases.push(t);
            }
          }).observe(el, {childList: true, characterData: true, subtree: true});
          return true;
        }"""
        PHASES = "() => window.__phases || []"
        # The order they can only ever go in. The far side, once reached,
        # has been reached; a closed room, once mixed, does not un-mix.
        PHASE_ORDER = ["Bottle closed", "Spreading",
                       "Reached the far side", "Spread evenly"]

        def phase_went_backwards(where: str) -> None:
            seq = page.evaluate(PHASES)
            if not seq:
                fails.append(f"diffusion ({where}): the phase watcher recorded "
                             f"nothing, so the flicker check did not run")
                return
            notes.append(f"diffusion ({where}) phases: {' > '.join(seq)}")
            known = [x for x in seq if x in PHASE_ORDER]
            if len(known) != len(seq):
                fails.append(f"diffusion ({where}): unrecognised phase label in "
                             f"{seq} — the check cannot tell forwards from back")
                return
            back = [(a, b_) for a, b_ in zip(known, known[1:])
                    if PHASE_ORDER.index(b_) < PHASE_ORDER.index(a)]
            if back:
                fails.append(f"diffusion ({where}): the label went backwards "
                             f"{len(back)} time(s) — "
                             + ", ".join(f"{a!r} to {b_!r}" for a, b_ in back[:2])
                             + ". It flickers because the phase is read fresh "
                               "each frame off a threshold the spread sits on")

        READOUT = """() => {
          const f = document.querySelector('.diffuse');
          if (!f) return null;
          return {
            phase: f.querySelector('[data-phase]').textContent.trim(),
            secs: Number(f.querySelector('[data-clock]').textContent.split(' ')[0]),
            counts: [...f.querySelectorAll('[data-count]')].map((e) => Number(e.dataset.count)),
            shown: [...f.querySelectorAll('[data-count]')].map((e) => e.textContent.trim()),
            go: f.querySelector('[data-release]').textContent.trim(),
          };
        }"""

        # At the width the room is a room. This block inherits whatever
        # viewport the stop-row check left behind, which is 390 — and at 390
        # the canvas is a third as wide, so the cloud fills it almost at once
        # and the centroid sits near the middle whatever is pushing the
        # particles. The drift check ran there first and passed against a
        # planted drift it had been written to catch: the room was too small
        # for a bias to show. Every number below was measured at 1280.
        diff_vp = page.viewport_size
        page.set_viewport_size({"width": 1280, "height": 900})
        page.goto(f"{ROOT}/science/year-7/diffusion/")
        page.wait_for_timeout(400)
        shut = page.evaluate(READOUT)
        if shut is None:
            fails.append("no diffusion figure on the diffusion page — the "
                         "perfume experiment is the one thing on it a diagram "
                         "cannot show")
        else:
            N_P = sum(shut["counts"])
            # Closed: all of it in one place, which is what "a high
            # concentration" means and what the spreading is measured against.
            if shut["counts"][0] != N_P or N_P == 0:
                fails.append(f"the unopened bottle reads {shut['counts']} — all "
                             f"the perfume has to start in one place or there is "
                             f"no high concentration to spread from")
            notes.append(f"diffusion: closed {shut['counts']} ({shut['phase']})")

            def read_at(secs: float) -> dict:
                """Wait for the figure's own clock, not for wall time."""
                for _ in range(400):
                    r = page.evaluate(READOUT)
                    if r["secs"] >= secs:
                        return r
                    page.wait_for_timeout(150)
                return page.evaluate(READOUT)

            # Hot against cold, which is a card on this page. Same elapsed
            # time on each, so the only difference is the temperature.
            reach = {}
            for temp in ("hot", "cold"):
                page.goto(f"{ROOT}/science/year-7/diffusion/")
                page.wait_for_timeout(300)
                page.click(f".diffuse [data-temp='{temp}']")
                page.click(".diffuse [data-release]")
                at10 = read_at(10)
                reach[temp] = at10["counts"]
            notes.append(f"diffusion at 10 s: hot {reach['hot']}, cold {reach['cold']}")
            if reach["hot"][2] <= reach["cold"][2]:
                fails.append(f"after ten seconds the far side reads {reach['hot'][2]} "
                             f"on hot and {reach['cold'][2]} on cold — hot has to "
                             f"spread faster, which is what the beakers card says")

            # His conclusion, as a measurement: while it is spreading, the far
            # side is the weakest. Sampled rather than taken once, because the
            # ordering has to hold over the window and not at one lucky moment.
            # Warm rather than cold: on cold at this width the far side is
            # still empty when the sampling window closes, and a run with one
            # usable sample is a check that passes because it looked at
            # nothing. Measured — cold gave 1 usable sample, warm gives a
            # dozen.
            page.goto(f"{ROOT}/science/year-7/diffusion/")
            page.wait_for_timeout(300)
            page.click(".diffuse [data-temp='warm']")
            if not page.evaluate(WATCH_PHASE):
                fails.append("could not watch the phase label, so the flicker "
                             "check did not run")
            page.click(".diffuse [data-release]")
            # His conclusion is about the two ends — the further the smell
            # travelled, the weaker it got — and that is what is asserted.
            # The full chain near >= middle >= far was asserted first and is
            # flaky: measured over four runs it held 59 times in 61 while
            # near >= far held 61 in 61, because the middle band crosses the
            # near one as the cloud passes through. A run came back 10 of 15
            # and failed a correct build, which is the defect this file
            # warns about rather than a finding. The chain is still counted
            # and reported, because a drop in it is worth seeing; it is the
            # ends that fail the run.
            #
            # Samples are only taken while the figure says it is still
            # spreading. Once the counts have evened out there is no high and
            # low left and the ordering is noise, so counting there would
            # measure nothing and fail at random.
            ends = chain = seen = 0
            for _ in range(22):
                page.wait_for_timeout(800)
                r = page.evaluate(READOUT)
                near, mid, far = r["counts"]
                if far > 0 and r["phase"] != "Spread evenly":
                    seen += 1
                    ends += near >= far
                    chain += near >= mid >= far
            notes.append(f"diffusion: near>=far on {ends} of {seen} samples "
                         f"while spreading ({chain} held the full chain)")
            phase_went_backwards("warm, bottle at the left")
            if seen < 6:
                fails.append(f"only {seen} samples caught it spreading with "
                             f"anything at the far side, so the check cannot say "
                             f"whether it weakens with distance — it would be "
                             f"passing vacuously")
            elif ends < seen * 0.9:
                fails.append(f"while spreading, the far side was weaker than the "
                             f"near side on only {ends} of {seen} samples — his "
                             f"conclusion is that the further it travelled the "
                             f"weaker it got")

            # The readout has to describe the picture. A figure whose bars and
            # counts were computed from anything but the particles on screen
            # would look perfect and say whatever it liked.
            #
            # Compared a few seconds after a fresh release, while the cloud is
            # still bunched at one end, because that is when the two can
            # disagree loudly. Taken at the end of the spreading run instead,
            # the distribution is nearly even and a readout reporting the
            # bands in *reverse* differed from the picture by 0.12 — which
            # slipped under the threshold and passed. Measure where the
            # signal is.
            page.goto(f"{ROOT}/science/year-7/diffusion/")
            page.wait_for_timeout(300)
            page.click(".diffuse [data-temp='warm']")
            page.click(".diffuse [data-release]")
            page.wait_for_timeout(3000)
            scan = page.evaluate(CENTROID)
            r = page.evaluate(READOUT)
            if scan is None:
                fails.append("nothing is drawn on the diffusion canvas")
            else:
                tot = sum(r["counts"]) or 1
                drift_px = max(abs(scan["bands"][i] - r["counts"][i] / tot)
                               for i in range(3))
                notes.append("diffusion: canvas "
                             + str([round(v, 2) for v in scan["bands"]])
                             + f" vs readout {[round(c / tot, 2) for c in r['counts']]}")
                # 0.10. Clean runs differ by 0.01 to 0.03, because the canvas
                # counts a particle straddling a boundary on both sides while
                # the readout counts its centre once. A reversed readout
                # measured here differs by about 0.8.
                if drift_px > 0.10:
                    fails.append(f"the bars disagree with the picture by "
                                 f"{drift_px:.2f} — the readout is not being "
                                 f"computed from the particles on screen")

            # Put it back: the figure has to be re-runnable, or a reader gets
            # one go at the one thing on the page that moves.
            page.click(".diffuse [data-release]")
            page.wait_for_timeout(300)
            back = page.evaluate(READOUT)
            if back["counts"][0] != sum(back["counts"]):
                fails.append(f"putting the perfume back leaves it at "
                             f"{back['counts']} — it has to return to the bottle")

            # --- the drift test ------------------------------------------
            def middle(route) -> None:
                got = route.fetch()
                route.fulfill(response=got,
                              body=got.text().replace('data-at="0.06"', 'data-at="0.5"'))

            page.route("**/diffusion/", middle)
            try:
                page.goto(f"{ROOT}/science/year-7/diffusion/")
                page.wait_for_timeout(300)
                if page.get_attribute(".diffuse", "data-at") != "0.5":
                    fails.append("could not move the bottle to the middle of the "
                                 "room, so the drift check did not run")
                else:
                    page.click(".diffuse [data-temp='hot']")
                    page.evaluate(WATCH_PHASE)
                    page.click(".diffuse [data-release]")
                    # Measured late and over a long window, both for the same
                    # reason: early on the cloud is still a blob whose own
                    # centre wanders, and the median of thirty samples across
                    # twelve seconds is what pulls the clean case onto the
                    # middle. Sampled on the figure's own clock rather than on
                    # wall time, so a slow machine measures the same instant.
                    def clock() -> float:
                        return page.evaluate(
                            "() => Number(document.querySelector("
                            "'.diffuse [data-clock]').textContent.split(' ')[0])")
                    mids = []
                    for _ in range(200):
                        if clock() >= 14:
                            break
                        page.wait_for_timeout(250)
                    for _ in range(60):
                        if clock() >= 26:
                            break
                        page.wait_for_timeout(400)
                        got = page.evaluate(CENTROID)
                        if got:
                            mids.append(got["mid"])
                    off = abs(statistics.median(mids) - 0.5) if mids else None
                    notes.append(f"diffusion: released in the middle, centroid "
                                 f"{statistics.median(mids):.3f} of the width"
                                 if mids else "diffusion: centroid unreadable")
                    if off is None:
                        fails.append("could not measure the cloud, so the drift "
                                     "check did not run")
                    # 0.10, with the margins measured rather than guessed:
                    # six clean runs of this exact statistic peaked at 0.050,
                    # and the weakest planted drift — a sixteenth of the one
                    # that is obvious by eye — sat at 0.181 or more in every
                    # window from eight seconds on. Two times clear on one
                    # side and nearly two on the other. Eighty particles is
                    # what sets that floor, so a tighter threshold needs more
                    # particles, not a smaller number here.
                    elif off > 0.10:
                        fails.append(f"released in the middle of the room the cloud "
                                     f"sits {off:.3f} off centre — something is "
                                     f"pushing the particles one way, which teaches "
                                     f"that they travel towards empty space")
                    # Free: this run is hot and twenty-six seconds, so it
                    # reaches "Spread evenly" where the warm one may not, and
                    # that is the boundary the label flickered on.
                    phase_went_backwards("hot, run to the end")
            finally:
                page.unroute("**/diffusion/")

            # The release button is the only way into the figure, and it
            # shipped as the browser's default grey one: it carries `.exbtn`,
            # but every rule for `.exbtn` in `house.css` is written under
            # `.exercise` or `.recall`, so it matched nothing. The DOM was
            # perfect and the light theme almost hides it. Assert the computed
            # colour against the token, which is what this file already does
            # for the exercise buttons, rather than asking whether anything is
            # painted — a browser default is something painted.
            paint = page.evaluate("""() => {
              const b = document.querySelector('.diffuse [data-release]');
              if (!b) return null;
              const cs = getComputedStyle(b);
              const want = getComputedStyle(document.documentElement)
                             .getPropertyValue('--accent').trim();
              const probe = document.createElement('span');
              probe.style.color = want;
              document.body.appendChild(probe);
              const accent = getComputedStyle(probe).color;
              probe.remove();
              return {bg: cs.backgroundColor, accent, fs: cs.fontSize,
                      radius: cs.borderRadius};
            }""")
            if paint is None:
                fails.append("no release button on the perfume figure")
            else:
                notes.append(f"diffusion button: {paint['bg']} against accent "
                             f"{paint['accent']}")
                if paint["bg"] != paint["accent"]:
                    fails.append(f"the release button is {paint['bg']}, not the "
                                 f"accent {paint['accent']} — it is falling "
                                 f"through to the browser's default button")

        # The figure belongs to diffusion alone. A particle model that turned
        # up under dissolving would be illustrating the wrong thing entirely.
        stray = []
        for slug in ("dissolving", "chemical-changes", "conservation-of-mass",
                     "word-equations", "science-skills"):
            page.goto(f"{ROOT}/science/year-7/{slug}/")
            if page.locator(".diffuse").count():
                stray.append(slug)
        if stray:
            fails.append(f"the perfume figure is also on {', '.join(stray)} — it "
                         f"illustrates diffusion and nothing else")

        # It has to survive a phone as well, where the room is narrow: the
        # controls on one line, the canvas with a real box, and the figure
        # inside the window rather than spilling out of it.
        page.set_viewport_size({"width": 390, "height": 900})
        page.goto(f"{ROOT}/science/year-7/diffusion/")
        page.wait_for_timeout(400)
        narrow_fig = page.evaluate("""() => {
          const f = document.querySelector('.diffuse');
          if (!f) return null;
          const c = f.querySelector('canvas').getBoundingClientRect();
          const stops = [...f.querySelectorAll('.diffstop')].map(
            (e) => { const r = e.getBoundingClientRect();
                     return {t: Math.round(r.top), w: Math.round(r.width),
                             sw: e.scrollWidth, cw: Math.round(r.width)}; });
          return {cw: Math.round(c.width), ch: Math.round(c.height),
                  right: Math.round(c.right), stops};
        }""")
        if narrow_fig is None:
            fails.append("the perfume figure is missing at 390px")
        else:
            notes.append(f"diffusion at 390: canvas {narrow_fig['cw']}x"
                         f"{narrow_fig['ch']}, stops "
                         f"{[s['w'] for s in narrow_fig['stops']]}")
            if narrow_fig["cw"] < 200 or narrow_fig["ch"] < 100:
                fails.append(f"at 390px the room is {narrow_fig['cw']}x"
                             f"{narrow_fig['ch']} — too small to show anything "
                             f"crossing it")
            if narrow_fig["right"] > 391:
                fails.append(f"at 390px the room runs to {narrow_fig['right']}px, "
                             f"off the side of the window")
            tops = {s["t"] for s in narrow_fig["stops"]}
            if len(tops) != 1:
                fails.append(f"at 390px the three temperature buttons wrap onto "
                             f"{len(tops)} lines — cold, warm and hot are a scale "
                             f"and have to read as one")
            clipped = [s for s in narrow_fig["stops"] if s["sw"] > s["cw"] + 1]
            if clipped:
                fails.append(f"at 390px {len(clipped)} temperature button(s) are "
                             f"clipped")
        page.set_viewport_size(diff_vp)

    except Exception as crash:
        # The deepest frame is inside Playwright and says nothing useful. The
        # deepest frame in *this* file is the step that actually broke.
        here = [f for f in traceback.extract_tb(crash.__traceback__)
                if f.filename == __file__]
        where = here[-1] if here else traceback.extract_tb(crash.__traceback__)[-1]
        first = str(crash).splitlines()[0]
        fails.append(f"a check threw at line {where.lineno}, {where.line!r}: {first}")

    b.close()

httpd.shutdown()

print("\n".join("  " + n for n in notes))
if errors:
    print("\nCONSOLE / PAGE ERRORS:")
    for e in errors:
        print("  " + e)
    fails.append(f"{len(errors)} JavaScript error(s)")
print()
if fails:
    print("FAILED:")
    for f in fails:
        print("  ✗ " + f)
    sys.exit(1)
print("all checks passed")
