#!/usr/bin/env python3
"""The Sunday Globe: world news of Sunday 6 December 2026 in one image.

Draws a 1024x1024 newspaper front page with the Python standard library
only (struct / zlib / binascii / os / sys): no network, no wall clock, no
randomness, so two runs write byte-identical PNGs.

Every story was verified from search results on 6 Dec 2026 (CNN, Reuters,
BBC, Straits Times, NDTV, Dateline Wire, SimpleLife): the edition is dated
Sunday 6 December 2026 and its footer says the news was reported 5-6 Dec
2026. Nothing is invented: where a story broke on 5 Dec it is carried as
the latest verified news of the weekend, dated honestly in the footer.
"""
import binascii
import os
import struct
import sys
import zlib

W = 1024
H = 1024

PAPER = (248, 243, 232)
INK = (24, 24, 24)
NAVY = (18, 46, 88)
RED = (158, 18, 58)
GREY = (94, 88, 78)
RULE = (176, 166, 146)
WHITE = (250, 248, 243)
GOLD = (196, 148, 44)

# ------------------------------------------------------------------ font
# Own 4x6 bitmap font, all caps. Each glyph is 6 rows of 4 cells,
# '#' = ink, '.' = empty. One pixel column of space follows each glyph,
# so a character occupies 5 cells of width.
FONT = {
    "A": (".##.", "#..#", "#..#", "####", "#..#", "#..#"),
    "B": ("###.", "#..#", "#..#", "###.", "#..#", "###."),
    "C": (".###", "#...", "#...", "#...", "#...", ".###"),
    "D": ("###.", "#..#", "#..#", "#..#", "#..#", "###."),
    "E": ("####", "#...", "#...", "###.", "#...", "####"),
    "F": ("####", "#...", "#...", "###.", "#...", "#..."),
    "G": (".###", "#...", "#...", "#.##", "#..#", ".##."),
    "H": ("#..#", "#..#", "#..#", "####", "#..#", "#..#"),
    "I": ("###.", ".#..", ".#..", ".#..", ".#..", "###."),
    "J": ("..##", "...#", "...#", "...#", "#..#", ".##."),
    "K": ("#..#", "#.#.", "##..", "#.#.", "#..#", "#..#"),
    "L": ("#...", "#...", "#...", "#...", "#...", "####"),
    "M": ("#..#", "####", "####", "#.#.", "#..#", "#..#"),
    "N": ("#..#", "##.#", "#.#.", "#.##", "#..#", "#..#"),
    "O": (".##.", "#..#", "#..#", "#..#", "#..#", ".##."),
    "P": ("###.", "#..#", "#..#", "###.", "#...", "#..."),
    "Q": (".##.", "#..#", "#..#", "#.#.", "#..#", ".###"),
    "R": ("###.", "#..#", "#..#", "###.", "#.#.", "#..#"),
    "S": (".###", "#...", "#...", ".##.", "...#", "###."),
    "T": ("####", ".#..", ".#..", ".#..", ".#..", ".#.."),
    "U": ("#..#", "#..#", "#..#", "#..#", "#..#", ".##."),
    "V": ("#..#", "#..#", "#..#", "#..#", ".#.#", "..#."),
    "W": ("#..#", "#..#", "#..#", "####", "####", "#..#"),
    "X": ("#..#", "#..#", ".##.", ".##.", "#..#", "#..#"),
    "Y": ("#..#", "#..#", ".##.", ".#..", ".#..", ".#.."),
    "Z": ("####", "...#", "..#.", ".#..", "#...", "####"),
    "0": (".##.", "#.##", "#.#.", "##.#", "#..#", ".##."),
    "1": ("..#.", ".##.", "..#.", "..#.", "..#.", ".###"),
    "2": (".##.", "#..#", "...#", "..#.", ".#..", "####"),
    "3": ("###.", "...#", "...#", ".##.", "...#", "###."),
    "4": ("..#.", ".#.#", "#..#", "####", "...#", "...#"),
    "5": ("####", "#...", "###.", "...#", "...#", "###."),
    "6": (".##.", "#...", "#...", "###.", "#..#", ".##."),
    "7": ("####", "...#", "...#", "..#.", "..#.", "..#."),
    "8": (".##.", "#..#", "#..#", ".##.", "#..#", ".##."),
    "9": (".##.", "#..#", "#..#", ".###", "...#", ".##."),
    " ": ("....", "....", "....", "....", "....", "...."),
    ".": ("....", "....", "....", "....", "....", ".##."),
    ",": ("....", "....", "....", "....", ".##.", ".#.."),
    ":": ("....", ".##.", "....", "....", ".##.", "...."),
    ";": ("....", ".##.", "....", "....", ".##.", ".#.."),
    "!": (".#..", ".#..", ".#..", ".#..", "....", ".#.."),
    "?": (".##.", "#..#", "...#", "..#.", "....", ".#.."),
    "-": ("....", "....", "####", "....", "....", "...."),
    "/": ("...#", "...#", "..#.", "..#.", ".#..", "#..."),
    "(": ("..#.", ".#..", ".#..", ".#..", ".#..", "..#."),
    ")": (".#..", "..#.", "..#.", "..#.", "..#.", ".#.."),
    "'": (".#..", ".#..", "....", "....", "....", "...."),
    '"': (".#.#", ".#.#", "....", "....", "....", "...."),
    "+": ("....", ".#..", "####", ".#..", "....", "...."),
    "=": ("....", "....", "####", "....", "####", "...."),
    "%": ("#.#.", "...#", "..#.", ".#..", "#...", ".#.#"),
    "&": (".##.", "#..#", "#.#.", ".#..", "#.#.", ".##."),
    "$": (".#..", ".###", "#...", ".##.", "...#", "###."),
    "•": ("....", "....", ".##.", ".##.", "....", "...."),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing gap)."""
    if not text:
        return 0
    return len(text) * 5 * scale - scale


def wrap(text, max_width, scale):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def clip(text, max_chars):
    """Hard-clip a one-line string to max_chars characters."""
    return text if len(text) <= max_chars else text[:max_chars]


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                off = base + (xx - x0) * 3
                self.px[off:off + 3] = bytes(color)

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def disc(self, cx, cy, r, color):
        """Filled disc, drawn row by row."""
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - half, cy + dy, 2 * half + 1, 1, color)

    def ring(self, cx, cy, r, color, thick=2):
        """Thin ring: disc minus a smaller disc."""
        self.disc(cx, cy, r, color)
        self.disc(cx, cy, r - thick, PAPER)

    def draw_text(self, x, y, text, scale, color, bold=False):
        """Draw text; the font is all caps, so text is uppercased here."""
        text = text.upper()
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(6):
                bits = glyph[row]
                for col in range(4):
                    if bits[col] == "#":
                        px = cx + col * scale
                        py = y + row * scale
                        self.fill_rect(px, py, scale, scale, color)
                        if bold:
                            self.fill_rect(px + 1, py, scale, scale, color)
            cx += 5 * scale
        return cx

    def text_block(self, x, y, text, max_width, scale, color, bold=False,
                   leading=None):
        """Wrapped text block; returns the y just below the last line."""
        if leading is None:
            leading = 6 * scale + 4
        for line in wrap(text, max_width, scale):
            self.draw_text(x, y, line, scale, color, bold=bold)
            y += leading
        return y


def write_png(canvas, path):
    raw = bytearray()
    for yy in range(canvas.h):
        raw.append(0)  # filter: none
        start = yy * canvas.w * 3
        raw += canvas.px[start:start + canvas.w * 3]
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        out = struct.pack(">I", len(payload)) + tag + payload
        out += struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- content
# All stories verified from search results on 6 Dec 2026 (CNN, Reuters,
# BBC, Straits Times, NDTV, Dateline Wire, SimpleLife). Edition date is
# Sunday 6 December 2026; the footer says the news was reported 5-6 Dec.
LEAD_KICKER = "JUSTICE  •  LEAD STORY"
LEAD_HEAD = "FIRST US MILITARY FIRING SQUAD SINCE WWII"
LEAD_BRIEF = ("Ex-Army Maj. Nidal Hasan, the 2009 Fort Hood shooter, was "
              "executed by firing squad at Fort Hood, Texas, on Saturday, "
              "the US Army says. (CNN, 5 Dec)")

SECOND = [
    ("CHINA",
     "CHINA TESTED SATELLITE MISSILE INTERCEPT",
     "Reuters reports China used an orbiting satellite to fire a "
     "projectile at a ground-launched missile in late October."),
    ("CHINA",
     "TUNNEL BLAZE KILLS 26 IN FUJIAN",
     "Fire swept an expressway tunnel in eastern China, killing 26 "
     "people, state media report."),
]

SECTIONS = [
    ("MIDDLE EAST", [
        ("SAUDI STRIKES BACK AT HOUTHIS",
         "Strikes answer Riyadh threats."),
        ("F-16 LOSS: FRIENDLY FIRE PROBE",
         "Jet down near Iran; pilot safe."),
        ("HEZBOLLAH PROTESTS: DAY 5",
         "Open-ended rallies rock Beirut."),
    ]),
    ("ASIA", [
        ("8 HOSTAGES DIE IN MINE SIEGE",
         "Australian, S. African dead."),
        ("CHINA WATER CANNON AT SEA",
         "Philippine vessel hit at sea."),
        ("GAMBIA VOTES FOR PRESIDENT",
         "Voters weigh hardship, migration"),
    ]),
    ("MARKETS & TECH", [
        ("NVIDIA DELAYS 10-Q FILING",
         "Firm cites control lapses."),
        ("BITCOIN BELOW $42,000",
         "First under $42k in three years."),
        ("US STOCKS TRADE 23 HOURS A DAY",
         "Near-round-the-clock trading."),
    ]),
    ("EUROPE", [
        ("MI6: 600,000 RUSSIANS DEAD",
         "Spy chief puts toll in Ukraine."),
        ("TWO DIE IN CHANNEL CROSSING",
         "Deaths follow a girl's death."),
        ("KREMLIN DOUBTS UKRAINE TALKS",
         "Moscow cites fake Macron call."),
    ]),
    ("AMERICAS", [
        ("WALTZ NAMED PRESS SECRETARY",
         "Trump picks Mike Waltz."),
        ("TRUMP WARNS OF 300% TARIFFS",
         "Firms not building in US warned."),
        ("FOREST RENAMED FOR JOHN WAYNE",
         "Peak takes actor's name."),
    ]),
    ("SPORT & SPACE", [
        ("HADJAR TAKES MAIDEN F1 POLE",
         "Rookie tops Abu Dhabi qualifying."),
        ("BRENTFORD HOLD MAN CITY 1-1",
         "Thiago's late strike earns draw."),
        ("SPACEX READIES 32-SAT LAUNCH",
         "Falcon 9 to fly Eutelsat fleet."),
    ]),
]

NUMBERS = [
    ("42,000", "BITCOIN, USD, 3-YEAR LOW"),
    ("26", "KILLED IN FUJIAN TUNNEL FIRE"),
    ("600,000", "RUSSIAN TROOPS DEAD, MI6 SAYS"),
    ("32", "EUTELSAT SATELLITES TO LAUNCH"),
]

TOMORROW = ("TOMORROW - MONDAY 7 DECEMBER: SPACEX EUTELSAT LAUNCH MOVES "
            "TO MONDAY MORNING")
FOOTER = ("SOURCES: CNN REUTERS BBC STRAITS TIMES NDTV  •  "
          "NEWS REPORTED 5-6 DEC 2026")


# ---------------------------------------------------------------- layout
def build():
    cv = Canvas(W, H, PAPER)
    mx = 26                      # side margin
    cw = W - 2 * mx              # content width = 972
    y = 0

    # Masthead band with a small globe mark.
    cv.fill_rect(0, 0, W, 84, NAVY)
    cv.ring(66, 42, 26, GOLD, 3)
    cv.vline(66, 18, 48, GOLD, 2)
    cv.hline(42, 42, 48, GOLD, 2)
    title = "THE SUNDAY GLOBE"
    cv.draw_text((W - text_width(title, 5)) // 2 + 20, 24, title, 5, WHITE,
                 bold=True)
    y = 84
    cv.hline(0, y, W, RULE, 2)
    y += 2
    # Date strip.
    cv.fill_rect(0, y, W, 32, INK)
    cv.draw_text(mx, y + 8, "SUNDAY 6 DECEMBER 2026", 2, WHITE, bold=True)
    right = "WORLD NEWS IN ONE IMAGE"
    cv.draw_text(W - mx - text_width(right, 2), y + 8, right, 2, WHITE)
    y += 32
    y += 12

    # Lead story.
    cv.draw_text(mx, y, LEAD_KICKER, 2, RED, bold=True)
    y += 22
    y = cv.text_block(mx, y, LEAD_HEAD, cw, 4, INK, bold=True, leading=32)
    y += 6
    y = cv.text_block(mx, y, LEAD_BRIEF, cw, 2, GREY, leading=15)
    y += 12
    cv.hline(mx, y, cw, RULE, 2)
    y += 14

    # Second row: two stories side by side.
    col_w = (cw - 20) // 2
    row_top = y
    row_bottom = row_top
    for i, (kicker, head, brief) in enumerate(SECOND):
        x = mx + i * (col_w + 20)
        yy = row_top
        cv.draw_text(x, yy, kicker, 2, RED, bold=True)
        yy += 20
        yy = cv.text_block(x, yy, head, col_w, 3, INK, bold=True, leading=24)
        yy += 2
        yy = cv.text_block(x, yy, brief, col_w, 2, GREY, leading=15)
        row_bottom = max(row_bottom, yy)
    y = row_bottom + 10
    cv.hline(mx, y, cw, RULE, 2)
    y += 12

    # Section grid: 3 columns x 2 rows.
    cell_w = (cw - 2 * 16) // 3
    cell_h = 204
    for row in range(2):
        for col in range(3):
            idx = row * 3 + col
            name, items = SECTIONS[idx]
            x = mx + col * (cell_w + 16)
            top = y + row * cell_h
            cv.fill_rect(x, top, cell_w, 24, NAVY)
            cv.draw_text(x + 8, top + 5, name, 2, WHITE, bold=True)
            yy = top + 34
            for head, brief in items:
                yy = cv.text_block(x, yy, head, cell_w, 2, INK, bold=True,
                                   leading=14)
                yy = cv.text_block(x, yy, brief, cell_w, 2, GREY,
                                   leading=14)
                yy += 10
            cv.hline(x, top + cell_h - 10, cell_w, RULE, 1)
    y += 2 * cell_h + 8

    # The day in numbers: four stat boxes.
    cv.hline(mx, y, cw, RULE, 2)
    y += 12
    cv.draw_text(mx, y, "THE DAY IN NUMBERS", 2, RED, bold=True)
    y += 22
    num_w = (cw - 3 * 16) // 4
    num_top = y
    for i, (num, label) in enumerate(NUMBERS):
        x = mx + i * (num_w + 16)
        if i:
            cv.vline(x - 8, num_top, 62, RULE, 1)
        cv.draw_text(x, num_top, num, 3, NAVY, bold=True)
        cv.text_block(x, num_top + 24, label, num_w, 2, GREY, leading=13)
    y = num_top + 62 + 12
    cv.hline(mx, y, cw, RULE, 2)
    y += 12

    # Tomorrow strip.
    cv.fill_rect(mx, y, cw, 32, RED)
    cv.draw_text(mx + 10, y + 8, TOMORROW, 2, WHITE, bold=True)
    y += 32 + 10

    # Footer.
    cv.draw_text(mx, y, FOOTER, 2, GREY)
    y += 16
    if y > H:
        raise SystemExit("layout overflow: used %d of %d px" % (y, H))
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output/entry.png")
    if out_dir.endswith(".png"):
        path = out_dir
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    else:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
    cv = build()
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
