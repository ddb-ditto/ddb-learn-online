#!/usr/bin/env python3
"""Generate the site's icons from the brand artwork.

    pip install pillow
    python3 tools/make_icons.py

Run it when either source in `brand/` changes; the results are committed, so
nothing else needs an image library.

There are six sources and they do different jobs.

`brand/wordmark.png` is the wide mark — "DDB" over "learn online". It is the
site's own logo and appears on the front page, which is the only page that
belongs to the whole site rather than to one subject. A PNG rather than a
JPEG because it arrives with an alpha channel; see `dechroma` for why that
alpha is not to be trusted.

`brand/french.png` is the Year 7 French wordmark, for that section's front
page. Like the site wordmark it arrives with an alpha channel that cannot be
trusted, so it is keyed rather than flooded.

`brand/appicon.jpg` is the square mark, drawn as an app icon and used as one at
512, 192 and 180 pixels.

Neither survives being shrunk to a favicon. At 32px the square mark is three
coloured smudges and at 16px it is a single muddy square, so those two sizes
are drawn here instead: one bold D in the brand's yellow on the brand's navy.
It is the same two colours and the same first letter, which is as much as 16
pixels can carry.

`brand/italian.png` is the Italian mark, for that course's contents page.
It belongs to the course, not the site. Unlike the others it is **not**
keyed: see `MARKS` below.

`brand/science.png` is the Year 7 Science mark, for that section's front
page, and arrives on the same green card again.

`brand/banner.png` is the front door's artwork, which is not a mark at all:
it keeps a ground of its own, so it is neither keyed nor quantised.
"""
import pathlib
import sys

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    sys.exit("This needs Pillow: pip install pillow")

REPO = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = REPO / "public"
# The artwork lives outside public/: it is the source the icons are cut from,
# not something the site serves.
BRAND = REPO / "brand"
# A PNG, not a JPEG: this one arrives with an alpha channel of its own. It is
# not a usable one — see `dechroma` — but JPEG cannot carry it at all, so the
# source has to be a format that can.
WORDMARK = BRAND / "wordmark.png"
APPICON = BRAND / "appicon.jpg"
# The Year 7 French mark, which belongs to that section's front page the way
# the roundel belongs to /italian/. Same treatment as the site wordmark: cut
# out of its white card, because a white rectangle on the dark palette is a
# glaring square.
FRENCH = BRAND / "french.png"
# The GCSE Italian mark, for that course's contents page. It used to be a
# hand-made roundel committed straight to public/ with no source in here at
# all, which meant nothing regenerated it and nothing checked it.
ITALIAN = BRAND / "italian.png"
# The Year 7 Science mark, on the same footing as the other three: a wide
# wordmark on the green card, for that section's front page and nothing below
# it.
SCIENCE = BRAND / "science.png"
# The front door's banner, which is a different animal from the three marks:
# it keeps its own background rather than being cut out of one, so it never
# goes near `dechroma`. It is artwork that fills the top of the page.
BANNER = BRAND / "banner.png"

# Sampled from the artwork rather than guessed, so the drawn favicon and the
# real icon are the same two colours.
NAVY = (0x02, 0x12, 0x29)
YELLOW = (0xFE, 0xD6, 0x02)

FROM_ICON = {"icon-512.png": 512, "icon-192.png": 192, "apple-touch-icon.png": 180}
DRAWN = {"favicon-32.png": 32, "favicon-16.png": 16}

# How wide the wordmark is drawn in the masthead. The file is twice this, for
# the screens that want it.
LOGO_WIDTH = 300

# The banner spans the window, so the widths are screen widths rather than a
# drawn size: a phone and a desktop. WebP because this is the first image
# anybody loads and the format is worth about four fifths of the file —
# measured on this artwork at 1024px: 638 KB as PNG, 116 as JPEG, 78 as WebP.
# A photographic banner is the wrong job for PNG, which is for the flat
# artwork the marks are cut from.
BANNER_WIDTHS = (1024, 2048)
BANNER_QUALITY = 80


def quantise(im: Image.Image, colors: int = 128, dither: bool = True) -> Image.Image:
    """Down to a fixed palette, keeping any transparency.

    Spray texture is all gradient, so a full-colour PNG of it is enormous and
    looks identical to a quantised one at the sizes anybody sees.
    """
    # Quantise the alpha along with the colour rather than splitting it off
    # and putting a full eight-bit channel back afterwards.
    #
    # That split is what the first version did, and on flat artwork it costs
    # nothing. On the comic wordmark it cost five times the file: every
    # halftone dot is its own island of alpha, so the channel is as detailed
    # as the picture and compresses about as well. Same artwork, 256 KB split
    # and 49 KB palletised, and composited over either theme the two differ by
    # a mean of three parts in 255 — which is to say not at all, on the page
    # everybody loads first.
    return im.quantize(colors=colors, method=Image.FASTOCTREE,
                       dither=Image.FLOYDSTEINBERG if dither else Image.NONE)


def transparent(im: Image.Image) -> Image.Image:
    """Cut the flat white from around the mark.

    Nothing calls this at the moment. All three marks now arrive on a green
    card with an alpha channel of their own, badly set, and go through
    `dechroma` instead. It is kept because artwork on a white card is the
    normal case and the next piece may well be one — but it is not in the
    path, so a change here changes nothing until something calls it again.

    Fills inward from the border and stops where the artwork starts. The
    wordmark's own white — the lettering, the crown — is enclosed by dark
    strokes, so the fill never reaches it, which is why this is done by
    flooding rather than by colour alone.
    """
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    seen = [[False] * w for _ in range(h)]
    stack = [(x, y) for x in range(w) for y in (0, h - 1)]
    stack += [(x, y) for y in range(h) for x in (0, w - 1)]

    while stack:
        x, y = stack.pop()
        if not (0 <= x < w and 0 <= y < h) or seen[y][x]:
            continue
        r, g, b, _ = px[x, y]
        if min(r, g, b) < 225:              # reached the artwork
            continue
        seen[y][x] = True
        px[x, y] = (r, g, b, 0)
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return im


# The flat green the site wordmark was drawn on, sampled from the file. The
# nearest colour the artwork itself uses is its blue, 138 away in RGB, so a
# radius of 100 keys the card and nothing that was painted on it.
CHROMA = (4, 164, 74)
CHROMA_RADIUS = 100


def key_is_solid(im: Image.Image) -> float:
    """How much of what `dechroma` would cut is a solid shape, not a rim.

    The question this answers is whether a mark can be keyed at all, and it
    is the question the Italian mark got wrong. Its artwork *is* green in
    places — lime drips, the outline round DDB, the swoosh under the
    lettering, the olive branch, both Italian flags — and keying it deleted
    every one of them, leaving something that still looked like a finished
    piece of artwork. Its own greens sit 30 and 51 away in RGB from the
    card's, so no radius separates them and no cleverer key will.

    Two obvious measures do not work, both tried: "does it contain green"
    and "does it contain green far from the card's" both count the card
    itself, because a card left opaque is a large green region and so is
    green artwork.

    What does separate them is the *shape* of what would be cut. Card spill
    is a rim one or two pixels wide around everything, and card left opaque
    is a few blobs; green artwork is lettering and drips. So erode the mask
    twice and see how much is left: measured, 6% for the science mark, 11%
    for the French, 30% for the site wordmark — whose opaque card patches
    are the blobs — and 52% for this one.

    Calibrated on four files, so it is a prompt to go and look rather than a
    law. Looking means rendering the mask: an outline is spill, lettering is
    artwork.
    """
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    cut = [[False] * w for _ in range(h)]
    n = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            near = ((r - CHROMA[0]) ** 2 + (g - CHROMA[1]) ** 2
                    + (b - CHROMA[2]) ** 2) ** 0.5 < CHROMA_RADIUS
            if g - max(r, b) > 14 or near:
                cut[y][x] = True
                n += 1
    if not n:
        return 0.0
    for _ in range(2):
        keep = [[cut[y][x] and y > 0 and y < h - 1 and x > 0 and x < w - 1
                 and cut[y - 1][x] and cut[y + 1][x]
                 and cut[y][x - 1] and cut[y][x + 1]
                 for x in range(w)] for y in range(h)]
        cut = keep
    return sum(map(sum, cut)) / n


def dechroma(im: Image.Image, keyed: int = 14) -> Image.Image:
    """Take the green background out of artwork that was cut out badly.

    The site wordmark arrived as a PNG whose alpha was already set — and
    whose alpha was wrong. It is strictly binary, 0 or 255 and nothing
    between, and large patches of the green it was drawn on were left opaque:
    a circle bottom left, another bottom right, a patch above the second D.
    They look like olive smudges on the cream theme and worse on the navy one.

    Keying on green is safe here because the palette has none. Red, blue,
    yellow, black and white: yellow's green channel sits just below its red,
    blue's below its blue, so "green above both of the others" is only ever
    the background. Anything over the threshold goes transparent.

    Then the despill. Where green met artwork the render blended the two, so
    cutting the flat colour leaves a rim of green-tinted pixels — the halo
    that makes a keyed image look keyed. Clamping the green channel to the
    larger of the other two removes the tint and touches nothing else, for
    the same reason the key is safe: in every colour this artwork uses, green
    is already the middle or the smallest channel.

    Nearly. The science mark's yellow has green a hair above red — measured
    at 6 parts in 255 on average and 14 at worst — so the despill touches a
    seventh of that file rather than a fiftieth. It is below anything an eye
    can see and the alternative is a per-file threshold, which is how the
    four marks would start drifting apart. Worth knowing when the number in
    the line below looks large for a file with no green in it.
    """
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    cut = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                # Clear pixels keep the green underneath them, which bleeds
                # back in the moment anything resamples. Blank it.
                px[x, y] = (0, 0, 0, 0)
                continue
            near = ((r - CHROMA[0]) ** 2 + (g - CHROMA[1]) ** 2
                    + (b - CHROMA[2]) ** 2) ** 0.5 < CHROMA_RADIUS
            if g - max(r, b) > keyed or near:
                # Two tests, because neither catches the other's case. The
                # first finds any green; the second finds the card's own
                # colour where it has been blended dark enough with the
                # artwork that its green no longer dominates. Without it 779
                # pixels of the card survived, and only survived harmlessly
                # because the resize happened to average them away.
                px[x, y] = (0, 0, 0, 0)
                cut += 1
            elif g > max(r, b):
                px[x, y] = (r, max(r, b), b, a)      # despill
    print(f"  {'':22} {cut} green pixels keyed out of the artwork")
    return im


def letter_d(size: int) -> Image.Image:
    """A bold D filling the frame, yellow on navy.

    Drawn rather than typeset, so it does not depend on a font being
    installed, and built out of two masks rather than painted in layers — the
    first attempt drew the bowl over the stem and then squared off the left
    edge, which erased the stem and left something that read as a C.

    A D is a shape with a straight left edge and a round right one: an ellipse
    with its left half squared off. The counter inside is the same shape,
    inset, and subtracted.
    """
    scale = 8                              # draw large, shrink for clean edges
    s = size * scale
    pad = s * 0.16
    top, bottom = pad, s - pad
    left, right = s * 0.22, s - pad * 0.85
    stroke = (bottom - top) * 0.27         # how thick the letter is

    def d_shape(l: float, t: float, r: float, b: float) -> Image.Image:
        """A filled D: an ellipse with its left half squared off."""
        m = Image.new("L", (s, s), 0)
        draw = ImageDraw.Draw(m)
        draw.ellipse([l, t, r, b], fill=255)
        draw.rectangle([l, t, (l + r) / 2, b], fill=255)
        return m

    outer = d_shape(left, top, right, bottom)
    counter = d_shape(left + stroke, top + stroke, right - stroke, bottom - stroke)
    # The counter is a hole, so take it out of the outer shape.
    mask = ImageChops.subtract(outer, counter)

    im = Image.new("RGB", (s, s), NAVY)
    im.paste(Image.new("RGB", (s, s), YELLOW), (0, 0), mask)
    return im.resize((size, size), Image.LANCZOS)


def main() -> int:
    for src in (WORDMARK, APPICON, FRENCH, ITALIAN, SCIENCE, BANNER):
        if not src.exists():
            sys.exit(f"No artwork at {src.relative_to(REPO)}")

    # The four marks, and the one thing that differs between them.
    #
    # Three arrive on a green card with an alpha channel already set and
    # already wrong — strictly binary, with patches of the card left opaque —
    # so the card is keyed out rather than flooded; see `dechroma`.
    #
    # The Italian mark is not keyed, because its artwork *is* green in
    # places: lime drips, the outline round DDB, the swoosh under the
    # lettering, the olive branch, both Italian flags. Its own greens sit 30
    # and 51 away in RGB from the card's, so there is no radius that
    # separates them, and keying it quietly deleted every one of them. What
    # makes that safe is that its supplied alpha is a real one — 256 levels,
    # clear corners, no patch of card left behind — which the guards below
    # check rather than assume.
    #
    # `thumbnail` on RGBA does not average the colour behind transparent
    # pixels into the ones beside them, checked because the usual advice is
    # that it does; a hand-rolled premultiply came out byte for byte
    # identical and was taken back out. Quantised afterwards: comic halftone,
    # where a hundred-odd colours is invisible and the difference between
    # half a megabyte and forty kilobytes.
    MARKS = (
        (WORDMARK, "logo-site.png", True, "wordmark, cut out"),
        (FRENCH, "logo-french.png", True, "Year 7 French"),
        (ITALIAN, "logo.png", False, "Learn Italian"),
        (SCIENCE, "logo-science.png", True, "Year 7 Science"),
    )
    # Above this, what would be keyed is solid shapes rather than a rim and
    # a few card blobs — which means artwork. See `key_is_solid`.
    SOLID_MAX = 0.40
    for src, out, keyed, what in MARKS:
        art = Image.open(src)
        if keyed:
            solid = key_is_solid(art)
            if solid > SOLID_MAX:
                sys.exit(
                    f"{src.name}: {solid:.0%} of what the key would cut is "
                    f"solid shape rather than a rim, which means the artwork "
                    f"is green and keying it would delete that green. Render "
                    f"the mask and look at it: an outline is spill, lettering "
                    f"is artwork. Then either mark it unkeyed here or raise "
                    f"SOLID_MAX with a reason.")
        if not keyed:
            # Nothing cuts this one out, so the file has to arrive already
            # cut out properly: a real alpha channel rather than a binary
            # one, and clear corners.
            rgba = art.convert("RGBA")
            levels = len({p[3] for p in rgba.getdata()})
            w, h = rgba.size
            corners = [rgba.getpixel(p)[3] for p in
                       ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2))]
            if levels < 32 or max(corners) > 16:
                sys.exit(f"{src.name} is not keyed, so its own alpha has to be "
                         f"a usable cut-out: {levels} alpha level(s), corners "
                         f"{corners}. A binary channel or an opaque corner "
                         f"means the card is still in there.")
            mark = rgba
        else:
            mark = dechroma(art)
        mark.thumbnail((LOGO_WIDTH * 2, LOGO_WIDTH * 2), Image.LANCZOS)
        mark = quantise(mark, colors=64, dither=False)
        mark.save(PUBLIC / out, optimize=True)
        kb = (PUBLIC / out).stat().st_size / 1024
        print(f"  {out:22} {mark.size[0]}x{mark.size[1]}  {what:19} {kb:.0f} KB"
              f"{'' if keyed else '  (not keyed: its own green)'}")

    icon = Image.open(APPICON).convert("RGB")
    for name, size in FROM_ICON.items():
        # A home-screen icon is masked to a rounded square, so it wants a full
        # bleed rather than transparency.
        flat = quantise(icon.resize((size, size), Image.LANCZOS))
        flat.save(PUBLIC / name, optimize=True)
        kb = (PUBLIC / name).stat().st_size / 1024
        print(f"  {name:22} {size}x{size}  from the app icon   {kb:.0f} KB")

    # The front door's banner. No `dechroma` and no `quantise`: it keeps its
    # own green ground, and a hundred-odd colours of halftone is exactly the
    # case a palette makes worse rather than smaller.
    art = Image.open(BANNER).convert("RGB")
    for width in BANNER_WIDTHS:
        wide = art.resize((width, round(art.height * width / art.width)),
                          Image.LANCZOS)
        out = PUBLIC / f"banner-{width}.webp"
        wide.save(out, "WEBP", quality=BANNER_QUALITY, method=6)
        kb = out.stat().st_size / 1024
        print(f"  {out.name:22} {wide.size[0]}x{wide.size[1]}  the front door      {kb:.0f} KB")

    for name, size in DRAWN.items():
        letter_d(size).save(PUBLIC / name, optimize=True)
        print(f"  {name:22} {size}x{size}  drawn, the mark is illegible here")
    return 0


if __name__ == "__main__":
    sys.exit(main())
