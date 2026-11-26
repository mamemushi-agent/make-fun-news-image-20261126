#!/usr/bin/env python3
"""Sum up 26 November 2026 world news in one image.

A newspaper front page, drawn with the Python standard library only.
No network, no timestamps, no randomness: two runs produce
byte-identical PNG output.

Output: the program writes entry.png ONLY to the directory given by
MAKEFUN_OUTPUT_DIR, else /output if that is a directory, else the
current directory. It never writes next to this script, because the
grading container runs the script directory read-only.
"""

import os
import struct
import zlib

W = 1024
H = 1024

BLACK = (20, 20, 20)
WHITE = (255, 255, 255)
PAPER = (252, 250, 244)
INK = (18, 18, 18)
GREY = (90, 90, 90)
LIGHT_GREY = (200, 200, 195)
DARK_RED = (140, 25, 25)
NAVY = (25, 45, 90)
TEAL = (15, 95, 85)


def _crc(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", _crc(kind + data))
    return out


def write_png(path, width, height, pixels):
    """Write raw RGB pixels (bytearray, row-major) as a PNG file.

    Fixed compression level and no ancillary chunks, so the bytes are
    fully deterministic for identical pixel input.
    """
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    compressed = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += _chunk(b"IHDR", ihdr)
    data += _chunk(b"IDAT", compressed)
    data += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


class Canvas:
    """A plain RGB canvas with rectangle / line / circle drawing."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        r, g, b = colour
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def hline(self, x, y, w, colour, thick=1):
        self.fill_rect(x, y, w, thick, colour)

    def vline(self, x, y, h, colour, thick=1):
        self.fill_rect(x, y, thick, h, colour)

    def rect(self, x, y, w, h, colour, thick=1):
        self.hline(x, y, w, colour, thick)
        self.hline(x, y + h - thick, w, colour, thick)
        self.vline(x, y, h, colour, thick)
        self.vline(x + w - thick, y, h, colour, thick)

    def line(self, x0, y0, x1, y1, colour):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, colour, filled=False):
        # Midpoint circle; filled by horizontal spans.
        x = 0
        y = r
        d = 1 - r
        pts = []
        while x <= y:
            pts.append((x, y))
            if d < 0:
                d += 2 * x + 3
            else:
                d += 2 * (x - y) + 5
                y -= 1
            x += 1
        if filled:
            for (px_, py_) in pts:
                for (sx_, sy_) in ((px_, py_), (py_, px_)):
                    self.hline(cx - sx_, cy - sy_, 2 * sx_ + 1, colour)
                    self.hline(cx - sx_, cy + sy_, 2 * sx_ + 1, colour)
        else:
            for (px_, py_) in pts:
                for (sx_, sy_) in ((px_, py_), (py_, px_)):
                    self.set(cx + sx_, cy + sy_, colour)
                    self.set(cx - sx_, cy + sy_, colour)
                    self.set(cx + sx_, cy - sy_, colour)
                    self.set(cx - sx_, cy - sy_, colour)
                    self.set(cx + sy_, cy + sx_, colour)
                    self.set(cx - sy_, cy + sx_, colour)
                    self.set(cx + sy_, cy - sx_, colour)
                    self.set(cx - sy_, cy - sx_, colour)


# ---------------------------------------------------------------------------
# Bitmap font: 5x7 glyphs, written out by hand for this page.
# Each glyph is 7 rows of 5 bits ("1" = ink). Lowercase letters use
# their own smaller shapes so headlines and body text read differently.
# ---------------------------------------------------------------------------

FONT_UPPER = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}

FONT_DIGITS = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
}

FONT_LOWER = {
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "11110", "10000", "10000"),
    "q": ("00000", "00000", "01111", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
}

FONT_PUNCT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ":": ("00000", "01100", "00000", "00000", "01100", "00000", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "01000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
}

FONT = {}
FONT.update(FONT_UPPER)
FONT.update(FONT_LOWER)
FONT.update(FONT_DIGITS)
FONT.update(FONT_PUNCT)

# Fallback glyph for anything unexpected: a hollow box.
UNKNOWN = ("11111", "10001", "10001", "10001", "10001", "10001", "11111")


def glyph_for(ch):
    return FONT.get(ch, UNKNOWN)


def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(canvas, x, y, text, scale=1, colour=INK, bold=False):
    """Draw text at (x, y); returns the x position just past the text."""
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    canvas.fill_rect(
                        cx + col * scale, y + row * scale,
                        scale, scale, colour)
                    if bold and scale == 1:
                        canvas.fill_rect(
                            cx + col * scale + 1, y + row * scale,
                            1, scale, colour)
        cx += 6 * scale
    return cx


def draw_text_centred(canvas, cx, y, text, scale=1, colour=INK, bold=False):
    w = text_width(text, scale)
    draw_text(canvas, cx - w // 2, y, text, scale, colour, bold)
    return w


def wrap_text(text, max_width, scale=1):
    """Greedy word wrap; returns a list of lines fitting max_width px."""
    char_w = 6 * scale
    max_chars = max(1, max_width // char_w)
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        if not cur:
            cur = word
            continue
        trial = cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(canvas, x, y, text, max_width, scale=1, colour=INK,
                 bold=False, line_h=None):
    """Draw wrapped text; returns the y just below the last line."""
    if line_h is None:
        line_h = 7 * scale + 2
    for line in wrap_text(text, max_width, scale):
        draw_text(canvas, x, y, line, scale, colour, bold)
        y += line_h
    return y


# ---------------------------------------------------------------------------
# The day's news: 38 stories, all first reported 26 November 2026.
# Headlines under ~90 chars, summaries under ~140 chars.
# (headline, summary, section)
# ---------------------------------------------------------------------------

LEAD = (
    "Euro states pick de Cos as next ECB chief",
    "Spain's Pablo Hernandez de Cos will succeed Christine Lagarde as "
    "ECB president, EU Council chief Costa confirms.",
)

# section, headline, summary
STORIES = [
    ("Politics",
     "EU leaders seek budget deal and new Ukraine loan",
     "Leaders meet in Brussels to bridge differences on the EU budget "
     "and fresh financing for Kyiv."),
    ("Politics",
     "New UK-EU treaty has 10-year termination clause",
     "The draft treaty can be ended after a decade, the BBC understands, "
     "as the UK government prepares a parliament vote."),
    ("Politics",
     "Serbia sets presidential election for 27 December",
     "Vote called after a student-led protest movement won October's "
     "parliamentary polls."),
    ("Politics",
     "Romania charges hard-right leader Simion",
     "Prosecutors charge eurosceptic George Simion with inciting "
     "violence against election officials."),
    ("Politics",
     "Guinea-Bissau delays elections by two years",
     "Military-led transition extended a year after the coup, with polls "
     "now set for November 2028."),
    ("Politics",
     "Vance defends Nvidia chief Huang",
     "Vice-president says Huang will not need a pardon as Washington "
     "scrutiny of the chip boss grows."),
    ("Conflicts",
     "North Korea expels Swiss diplomat in sanctions row",
     "Pyongyang orders out the head of the Swiss diplomatic office, "
     "escalating a sanctions dispute."),
    ("Conflicts",
     "Kim calls for wider use of tactical nuclear arms",
     "North Korea's leader urges diversified deployment of tactical "
     "nuclear weapons."),
    ("Conflicts",
     "Two Italians killed in Kuwait drone strike",
     "Technicians for Rheinmetall's Italian unit die in an Iranian drone "
     "attack; Tehran denies responsibility."),
    ("Conflicts",
     "Russia hits two grain ships near Odesa",
     "Moscow strikes foreign cargo vessels carrying over 100,000 tonnes "
     "of grain, Kyiv says."),
    ("Conflicts",
     "Israeli strikes kill eight in Gaza",
     "A senior Hamas security official, his wife and two daughters are "
     "among the dead in Gaza City."),
    ("Conflicts",
     "Iraq shuts two Kurdistan border crossings",
     "Baghdad closes the al-Waleed and Bashta crossings with Syria and "
     "Iran to assert federal control."),
    ("Conflicts",
     "US approves F-16 maintenance sale to Ukraine",
     "Washington clears the sale of F-16 upkeep equipment to Kyiv."),
    ("Conflicts",
     "Myanmar refuses parts of ICJ genocide ruling",
     "The junta says it will not comply with parts of the court's ruling "
     "on the Rohingya case."),
    ("Economy",
     "Trump calls pre-election GDP figures 'fake'",
     "President demands a Commerce Department investigation into the "
     "growth data."),
    ("Economy",
     "Oil jumps as Houthis claim Saudi refinery hit",
     "Brent nears $95 after the Houthis say they struck Saudi Arabia's "
     "largest refinery."),
    ("Economy",
     "Asian shares bounce as AI trade steadies",
     "Tokyo and Seoul rally after Wall Street recovers from deep lows; "
     "Nasdaq futures rise."),
    ("Economy",
     "South Korea hikes interest rates to 3.25%",
     "Bank of Korea raises rates 25bp and lifts its 2027 growth "
     "forecast."),
    ("Economy",
     "US, Qatar to help Venezuela clear bank arrears",
     "Bridge loans could unlock fresh multilateral financing for the "
     "cash-strapped country."),
    ("Economy",
     "US to hike tariffs on 14 trading partners",
     "New duties target China, the EU, Japan and others over alleged "
     "excess industrial capacity."),
    ("Economy",
     "Bangladesh garment workers protest wage hike",
     "A 36% minimum-wage rise falls short of demands, sparking fresh "
     "street protests."),
    ("Technology",
     "FCC clears SpaceX to launch 1m data satellites",
     "Regulator approves Musk's orbital data-centre constellation; "
     "scientists voice scepticism."),
    ("Technology",
     "CrowdStrike to buy Zscaler for $43.9bn",
     "The cybersecurity giants agree one of the year's biggest tech "
     "deals."),
    ("Technology",
     "Nvidia halts server shipments to SE Asia",
     "Chipmaker pauses deliveries to four countries as US export "
     "controls tighten."),
    ("Technology",
     "Webb studies tiny metal-poor galaxy",
     "JWST finds one of the most oxygen-poor galaxies known, seen as it "
     "was 12.2bn years ago."),
    ("Health",
     "Earth above 2C for six days in a row",
     "Copernicus data show a record first: daily temperatures stayed "
     "over 2C above pre-industrial levels, 18-23 Nov."),
    ("Health",
     "Congo Ebola outbreak reaches 12,000 cases",
     "Violence forces some responders to evacuate, threatening the "
     "outbreak response."),
    ("Health",
     "Cheaper HIV prevention jab reaches Africa",
     "A lower-cost long-acting injection offers hope to millions at "
     "risk of HIV."),
    ("Disasters",
     "Cairo tanker fire kills 31",
     "A fuel tanker crash ignites a huge blaze on the capital's Ring "
     "Road, injuring 21."),
    ("Disasters",
     "Indonesia mine rescuers resume search",
     "Thirteen workers remain trapped in an illegal West Java gold mine; "
     "13 are confirmed dead."),
    ("Disasters",
     "Bangkok refinery blast injures nine",
     "An explosion at an oil refinery leaves three people critically "
     "hurt."),
    ("Disasters",
     "Storms disrupt US Thanksgiving travel",
     "Heavy rain, wind and flooding hit the holiday, with 1,000+ flights "
     "cancelled or delayed."),
    ("Culture & Sport",
     "Depardieu to stand trial on rape charge",
     "A Paris court orders the French actor to face trial over an "
     "alleged 2018 assault."),
    ("Culture & Sport",
     "Macy's parade postponed by storm",
     "New York delays its 100th Thanksgiving Day Parade to Saturday, a "
     "first in its history."),
    ("Culture & Sport",
     "NBA unveils $11bn Europe arena plan",
     "League announces a major arena-development initiative as a new "
     "European league is planned."),
    ("Culture & Sport",
     "Sri Lanka A stun India A to reach final",
     "Twin centuries from Croospulle (116) and Jayawardene (105) seal an "
     "eight-wicket semi-final win in Doha."),
    ("Culture & Sport",
     "Hong Kong marks deadly fire anniversary",
     "Flowers and prayers mark a year since the blaze, amid a government "
     "warning over commemorations."),
]


# ---------------------------------------------------------------------------
# Page layout: masthead, one lead story with a globe, then three columns
# of grouped stories, then a footer. Column contents are balanced so
# each column holds 12-13 stories.
# ---------------------------------------------------------------------------

COLUMNS = [STORIES[0:12], STORIES[12:25], STORIES[25:37]]
COL_X = [24, 352, 680]
COL_W = 320
COL_TOP = 244
COL_BOTTOM = 972


def story_height(headline, summary, width):
    head_lines = wrap_text(headline, width, 1)
    sum_lines = wrap_text(summary, width, 1)
    return len(head_lines) * 10 + len(sum_lines) * 10


def section_header(canvas, x, y, width, title):
    canvas.fill_rect(x, y, width, 20, NAVY)
    tw = text_width(title, 1)
    # Section titles are set in capitals at scale 1, centred in the bar.
    draw_text(canvas, x + (width - tw) // 2, y + 6, title, 1, WHITE, True)
    return y + 20


def draw_story(canvas, x, y, width, headline, summary):
    y = draw_wrapped(canvas, x, y, headline, width, 1, INK, True, 10)
    y = draw_wrapped(canvas, x, y, summary, width, 1, (70, 70, 70),
                     False, 10)
    return y


def draw_globe(canvas, cx, cy, r):
    canvas.circle(cx, cy, r, NAVY)
    canvas.circle(cx, cy, r - 2, NAVY)
    # Meridians and parallels, drawn as straight chords.
    canvas.hline(cx - r, cy, 2 * r + 1, NAVY)
    canvas.hline(cx - r + 8, cy - r // 2, 2 * r - 15, NAVY)
    canvas.hline(cx - r + 8, cy + r // 2, 2 * r - 15, NAVY)
    canvas.vline(cx, cy - r, 2 * r + 1, NAVY)
    canvas.line(cx - r // 2, cy - r + 6, cx - r // 2, cy + r - 6, NAVY)
    canvas.line(cx + r // 2, cy - r + 6, cx + r // 2, cy + r - 6, NAVY)
    # A small marker for Frankfurt, and a star for the story.
    canvas.fill_rect(cx + 14, cy - 22, 5, 5, DARK_RED)
    canvas.fill_rect(cx - 30, cy + 12, 4, 4, TEAL)


# Every figure below is taken from one of the 38 stories above.
NUMBERS = [
    ("$95", "Brent nears $95 on refinery claim"),
    ("3.25%", "Bank of Korea policy rate"),
    ("12,000", "Congo Ebola cases"),
    ("1m", "SpaceX data satellites cleared"),
    ("$43.9bn", "CrowdStrike buys Zscaler"),
    ("100,000t", "Grain on ships hit near Odesa"),
    ("1,000+", "US flights hit by storms"),
    ("116 & 105", "Sri Lanka A centuries in Doha"),
]


def draw_numbers(canvas, y):
    canvas.fill_rect(24, y, W - 48, 22, NAVY)
    draw_text_centred(canvas, W // 2, y + 7, "THE DAY IN NUMBERS", 1,
                      WHITE, True)
    for row in range(2):
        for k in range(4):
            num, label = NUMBERS[row * 4 + k]
            bx = 24 + k * 244
            by = y + 22 + row * 48
            canvas.rect(bx, by, 244, 48, LIGHT_GREY, 1)
            draw_text_centred(canvas, bx + 122, by + 6, num, 2, DARK_RED,
                              True)
            draw_text_centred(canvas, bx + 122, by + 28, label, 1, GREY)
    return y + 22 + 96


def build_page():
    c = Canvas(W, H, PAPER)
    # Outer frame.
    c.rect(6, 6, W - 12, H - 12, INK, 2)

    # --- Masthead -------------------------------------------------------
    draw_text_centred(c, W // 2, 22, "THE WORLD TODAY", 6, INK)
    c.hline(24, 78, W - 48, INK, 3)
    draw_text_centred(c, W // 2, 88, "THURSDAY  26 NOVEMBER 2026", 2, INK)
    draw_text_centred(
        c, W // 2, 106,
        "38 STORIES FROM AROUND THE GLOBE  -  ONE PAGE, ONE DAY", 1, GREY)
    c.hline(24, 124, W - 48, INK, 1)

    # --- Lead story -----------------------------------------------------
    lead_x, lead_w = 24, 648
    ly = 138
    c.fill_rect(lead_x, ly, 118, 20, DARK_RED)
    draw_text(c, lead_x + 8, ly + 6, "LEAD STORY", 1, WHITE, True)
    ly += 28
    ly = draw_wrapped(c, lead_x, ly, LEAD[0], lead_w, 2, INK, True, 18)
    ly += 4
    ly = draw_wrapped(c, lead_x, ly, LEAD[1], lead_w, 1, (70, 70, 70),
                      False, 10)
    ly += 6
    c.hline(lead_x, ly, lead_w, LIGHT_GREY, 1)
    ly += 8
    draw_text(c, lead_x, ly,
              "Costa confirms the appointment; de Cos takes over", 1, GREY)
    ly += 10
    draw_text(c, lead_x, ly,
              "from Lagarde at the European Central Bank.", 1, GREY)

    # Globe illustration beside the lead.
    draw_globe(c, 838, 178, 46)
    draw_text_centred(c, 838, 232, "FRANKFURT", 1, NAVY, True)

    c.hline(24, 238, W - 48, INK, 2)

    # --- Three columns --------------------------------------------------
    for col_idx, stories in enumerate(COLUMNS):
        x = COL_X[col_idx]
        # Measure the column so the gap shrinks if needed to fit.
        total = 0
        sections = []
        for (section, head, summ) in stories:
            if section not in sections:
                sections.append(section)
                total += 26
            total += story_height(head, summ, COL_W)
        budget = COL_BOTTOM - COL_TOP
        gap = 9
        if total + gap * len(stories) > budget:
            gap = max(4, (budget - total) // len(stories))
        y = COL_TOP
        current = None
        for (section, head, summ) in stories:
            if section != current:
                if current is not None:
                    y += 4
                y = section_header(c, x, y, COL_W, section.upper())
                y += 6
                current = section
            y = draw_story(c, x, y, COL_W, head, summ)
            y += gap
            if section != current:
                pass
            c.hline(x, y - gap + 3, COL_W, LIGHT_GREY, 1)

    # --- The day in numbers ---------------------------------------------
    # Columns end near y 830; the band below fills the rest of the page.
    draw_numbers(c, 848)

    # --- Footer ---------------------------------------------------------
    c.hline(24, 984, W - 48, INK, 1)
    draw_text_centred(
        c, W // 2, 994,
        "THE WORLD TODAY  |  26 NOVEMBER 2026  |  38 STORIES", 1, GREY)
    return c


def output_dir():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        return env
    if os.path.isdir("/output"):
        return "/output"
    return "."


def main():
    out = output_dir()
    os.makedirs(out, exist_ok=True)
    page = build_page()
    path = os.path.join(out, "entry.png")
    write_png(path, W, H, page.px)
    print("wrote " + path)


if __name__ == "__main__":
    main()
