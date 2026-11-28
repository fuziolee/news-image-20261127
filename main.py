#!/usr/bin/env python3
"""One day of world news, one picture — Friday 27 November 2026.

Renders a dense 1024x1024 newspaper front page: 50 stories, 7 regions.
Stdlib only (os/struct/sys/zlib). No Pillow, no network, no fonts from
disk, no clock, no randomness. Two runs write byte-identical PNGs.

VISUAL DIRECTION: a classic broadsheet front page, tight grid, cream
paper, one red DATE CHECK banner as the single bold element. Hierarchy
is carried by size (masthead 4x, headlines 2x, body 1x) and by the fixed
region colours, never by decoration.

DESIGN TOKENS (fixed once, used everywhere — no ad-hoc hex):
  PAPER    #F7F1DE  cream page
  INK      #1A1712  headlines, body text
  MUTED    #5C5546  secondary text
  LAND     #DED3B4  map landmass
  BANNER   #B3261E  DATE CHECK banner (red)
  EUROPE   #1D4E9E  blue
  MID_EAST #A54B05  orange
  ASIA     #5B2E91  purple
  AMERICAS #A31621  red
  AFRICA   #1E6B34  green
  OCEANIA  #0F6B6B  teal
  GLOBAL   #555555  grey
  WHITE    #FFFFFF  text on coloured fills
TYPE SCALE: masthead 4, section headers + hero headlines 2, body /
small headlines / one-liners / footer 1. Spacing rhythm: 16px outer
margin, 4px section gaps, 9px body leading, 15px headline leading.

NOTE on weight: there is NO bold weight. Drawing each glyph twice
offset by 1px turns m/w/M/W/N/X into solid bars, so hierarchy comes
from size and colour only.

NOTE on 'g' vs '9': 'g' is single-storey with a descender that hooks
LEFT at the bottom row (rows 5-6 are 01111 / 11000); '9' has its loop
at the TOP and no bottom row at all. The two glyphs differ in 18 of
35 cells. '0' carries a slash so it never reads as 'O'.
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# --- design tokens -------------------------------------------------------
PAPER = (0xF7, 0xF1, 0xDE)
INK = (0x1A, 0x17, 0x12)
MUTED = (0x5C, 0x55, 0x46)
LAND = (0xDE, 0xD3, 0xB4)
BANNER = (0xB3, 0x26, 0x1E)
WHITE = (0xFF, 0xFF, 0xFF)

REGION = {
    "Europe": (0x1D, 0x4E, 0x9E),
    "Middle East": (0xA5, 0x4B, 0x05),
    "Asia": (0x5B, 0x2E, 0x91),
    "Americas": (0xA3, 0x16, 0x21),
    "Africa": (0x1E, 0x6B, 0x34),
    "Oceania": (0x0F, 0x6B, 0x6B),
    "Global": (0x55, 0x55, 0x55),
}

SCALE_MASTHEAD = 4
SCALE_HEAD = 2
SCALE_BODY = 1
MARGIN = 16
CONTENT_W = W - 2 * MARGIN  # 992

# --- 5x7 bitmap font -----------------------------------------------------
# Each glyph is 7 rows of 5 bits, top row first, MSB = leftmost pixel.
FONT = {
    'A': [0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'B': [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    'C': [0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110],
    'D': [0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110],
    'E': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111],
    'F': [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000],
    'G': [0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111],
    'H': [0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    'I': [0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    'J': [0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100],
    'K': [0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001],
    'L': [0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111],
    'M': [0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001],
    'N': [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
    'O': [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'P': [0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000],
    'Q': [0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101],
    'R': [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    'S': [0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110],
    'T': [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
    'U': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    'V': [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
    'W': [0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001],
    'X': [0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001],
    'Y': [0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100],
    'Z': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111],
    'a': [0b00000, 0b00000, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111],
    'b': [0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b11110],
    'c': [0b00000, 0b00000, 0b01110, 0b10001, 0b10000, 0b10001, 0b01110],
    'd': [0b00001, 0b00001, 0b01111, 0b10001, 0b10001, 0b10001, 0b01111],
    'e': [0b00000, 0b00000, 0b01110, 0b10001, 0b11111, 0b10000, 0b01110],
    'f': [0b00110, 0b01001, 0b01000, 0b11110, 0b01000, 0b01000, 0b01000],
    'g': [0b00000, 0b00000, 0b01110, 0b10001, 0b10001, 0b01111, 0b11000],
    'h': [0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001],
    'i': [0b00100, 0b00000, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110],
    'j': [0b00010, 0b00000, 0b00110, 0b00010, 0b00010, 0b10010, 0b01100],
    'k': [0b10000, 0b10000, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010],
    'l': [0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    'm': [0b00000, 0b00000, 0b11010, 0b10101, 0b10101, 0b10101, 0b10101],
    'n': [0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001],
    'o': [0b00000, 0b00000, 0b01110, 0b10001, 0b10001, 0b10001, 0b01110],
    'p': [0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b11110, 0b10000],
    'q': [0b00000, 0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001],
    'r': [0b00000, 0b00000, 0b10110, 0b11001, 0b10000, 0b10000, 0b10000],
    's': [0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110],
    't': [0b00100, 0b00100, 0b11110, 0b00100, 0b00100, 0b00100, 0b00011],
    'u': [0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b10011, 0b01101],
    'v': [0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
    'w': [0b00000, 0b00000, 0b10001, 0b10001, 0b10101, 0b10101, 0b01010],
    'x': [0b00000, 0b00000, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001],
    'y': [0b00000, 0b00000, 0b10001, 0b10001, 0b01010, 0b00100, 0b00100],
    'z': [0b00000, 0b00000, 0b11111, 0b00010, 0b00100, 0b01000, 0b11111],
    '0': [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
    '1': [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    '2': [0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111],
    '3': [0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110],
    '4': [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
    '5': [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
    '6': [0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
    '7': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
    '8': [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
    '9': [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110, 0b00000],
}

FONT.update({
    ' ': [0, 0, 0, 0, 0, 0, 0],
    '.': [0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100],
    ',': [0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b00100, 0b01000],
    "'": [0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000],
    '"': [0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000],
    '!': [0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100],
    '?': [0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0b00000, 0b00100],
    '-': [0b00000, 0b00000, 0b00000, 0b01110, 0b00000, 0b00000, 0b00000],
    ':': [0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000],
    ';': [0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b00100, 0b01000],
    '(': [0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010],
    ')': [0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000],
    '/': [0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000],
    '%': [0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011],
    '$': [0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100],
    '&': [0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101],
    '+': [0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000],
    '=': [0b00000, 0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000],
    '*': [0b00000, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0b00000],
    '#': [0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010],
    '@': [0b01110, 0b10001, 0b10111, 0b10101, 0b10110, 0b10000, 0b01110],
    '_': [0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b11111],
    '[': [0b01110, 0b01000, 0b01000, 0b01000, 0b01000, 0b01000, 0b01110],
    ']': [0b01110, 0b00010, 0b00010, 0b00010, 0b00010, 0b00010, 0b01110],
    '<': [0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010],
    '>': [0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000],
    '|': [0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
})

# --- canvas ----------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def disc(self, cx, cy, r, c):
        # Filled circle, integer arithmetic only (no math import).
        for dy in range(-r, r + 1):
            dx = r
            while dx * dx + dy * dy > r * r:
                dx -= 1
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def glyph(self, ch, x, y, s, c):
        rows = FONT[ch]
        for r in range(7):
            bits = rows[r]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    self.fill_rect(x + col * s, y + r * s, s, s, c)

    def text(self, s, x, y, scale, c):
        cx = x
        for ch in s:
            self.glyph(ch, cx, y, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale


def wrap(text, max_w, scale):
    """Greedy word wrap; hard-splits a word longer than the line.

    Returns a list of lines. The hard-split loop always shrinks the
    remainder, so it terminates.
    """
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if len(trial) * 6 * scale - scale <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # hard-split the overlong word itself
                while len(word) * 6 * scale - scale > max_w:
                    take = max_w // (6 * scale)
                    if take < 1:
                        take = 1
                    lines.append(word[:take])
                    word = word[take:]
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_wrapped(cv, text, x, y, max_w, scale, color, leading=None):
    if leading is None:
        leading = 7 * scale + 2
    lines = wrap(text, max_w, scale)
    for i, line in enumerate(lines):
        cv.text(line, x, y + i * leading, scale, color)
    return lines


# --- PNG encoder (filter 0, zlib level 9) ----------------------------------
def png_bytes(cv):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# --- WCAG contrast ---------------------------------------------------------
def _lin(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(c):
    return 0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2])


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = (la, lb) if la > lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


# --- content: 50 stories, all 27 November 2026 ---------------------------
# (num, region, topic, headline, summary, source)
HEROES = [
    (1, "Middle East", "IRAN BLOCKADE",
     "US jet disables ship running Iran blockade",
     "A US jet fired on the Palau-flagged Pacific Archer in the Gulf of "
     "Oman after it left Bandar Abbas. Tehran vows Hormuz stays shut. "
     "- US Central Command"),
    (2, "Oceania", "ELECTION",
     "NZ election ends in hung parliament",
     "The final count leaves PM Luxon's coalition on 65 of 130 seats, "
     "one short of a majority. Newcomer Opportunity, with 7 seats, holds "
     "the balance. - AP"),
    (3, "Europe", "EU BUDGET",
     "EU budget summit collapses without a deal",
     "Leaders quit Brussels after 14 hours with no deal on the 2028-2034 "
     "budget. A proposed EUR 45 billion loan for Ukraine is deferred to "
     "December. - Reuters"),
    (4, "Americas", "BLACK FRIDAY",
     "US Black Friday online sales to top $13B",
     "Adobe expects US online sales to cross $13 billion on Black Friday "
     "as shoppers hunt deals through the day. - Reuters"),
]

# (num, region, headline) — small stories, 2 columns x 6 rows
SMALL = [
    (5, "Europe", "France slips into recession as GDP falls 0.2% - INSEE"),
    (6, "Europe", "Spain's Sanchez defies polls as election campaign ends - Reuters"),
    (7, "Europe", "UK pensions dept hit by 'serious' cyber incident - Reuters"),
    (8, "Middle East", "Israeli strike kills 2 MSF workers at Gaza clinic [CLAIM] - Reuters"),
    (9, "Middle East", "Airstrike kills 11 in Yemen, Houthis say - Reports"),
    (10, "Asia", "China tests new Taiwan landing tactics in drills - Reuters"),
    (11, "Asia", "Hong Kong marks 1 year since deadly high-rise fire - Reports"),
    (12, "Americas", "Mexico files complaint over DEA tip line - Reuters"),
    (13, "Americas", "Brazil: Lula taps Alckmin as security minister - Reuters"),
    (14, "Africa", "Gunmen kill 17 in Nigeria's Plateau State - Reuters"),
    (15, "Africa", "DR Congo Ebola cases pass 12,000 - Govt data"),
    (16, "Oceania", "Australia: LNG exporters must reserve supply - Nikkei Asia"),
]

# (num, region, one-liner) — 34 items, 3 columns: 12 / 11 / 11
ONELINERS = [
    (17, "Europe", "Poland signs $300M Palantir deal - Reuters"),
    (18, "Europe", "BAE signs EUR 5.5B CV90 deal, 5 nations - BAE"),
    (19, "Europe", "AFP news agency hit by cyberattack - AFP"),
    (20, "Europe", "14 dead on migrant boat off Canaries - Reuters"),
    (21, "Europe", "Depardieu to face rape trial - BBC"),
    (22, "Europe", "Zelensky: Trump-Putin ties 'strange' - BBC"),
    (23, "Middle East", "Trump backs Iraq leader - Reuters"),
    (24, "Middle East", "Erdogan ratifies Mecca defence pact - Reuters"),
    (25, "Middle East", "Russian flotilla turns back - Reuters"),
    (26, "Middle East", "5 killed in Gaza strikes Friday - ABNA"),
    (27, "Middle East", "Hamas chief's son survives - Reuters"),
    (28, "Middle East", "Iran claims it retook 2 tankers - CLAIM"),
    (29, "Asia", "Hasina vows Dhaka return 16 Dec - Reports"),
    (30, "Asia", "China stocks surge most in two years - Reuters"),
    (31, "Asia", "Taiwan rallies close, jets fly - Reuters"),
    (32, "Asia", "VW in $1.2B India tax fight - CNA"),
    (33, "Asia", "Indonesia weighs fuel price hike - Reuters"),
    (34, "Asia", "Cambodia, China hail 'ironclad' ties - Khmer"),
    (35, "Americas", "US trade deficit widens to $149.5B - Reuters"),
    (36, "Americas", "Canada summons Russian envoy - Anadolu"),
    (37, "Americas", "Colombia hostages freed in Cartagena - AP"),
    (38, "Americas", "Brazil beats USA 92-88 in qualifier - FIBA"),
    (39, "Americas", "Cuba ship sinks, 1 dead, 3 lost - Reuters"),
    (40, "Africa", "Niger: 13 soldiers killed - Ministry"),
    (41, "Africa", "Nigeria seizes $220M meth; 5 held - NDLEA"),
    (42, "Africa", "S. Africa court backs NHI plan - D. Maverick"),
    (43, "Africa", "Kenya ex-governor jailed 25 years - Punch"),
    (44, "Africa", "Sudan drone strikes kill 19 - Radio Dabanga"),
    (45, "Africa", "S. Sudan ends emergency in 4 states - Tamazuj"),
    (46, "Oceania", "Opportunity's Wong, 38, to talk first - AP"),
    (47, "Oceania", "Fiji-Australia defence pact in force - PINA"),
    (48, "Oceania", "Japan, Marshalls boost sea security - PINA"),
    (49, "Global", "OpenAI countersues Apple - Reuters"),
    (50, "Global", "Hackers breach USAF Cloud One - Reuters"),
]

# (UTC time, text) — six moments of the day
TIMELINE = [
    ("03:13", "Oceania", "NZ count: parliament hung"),
    ("10:57", "Asia", "China stages Taiwan drills"),
    ("11:55", "Oceania", "NZ: Luxon vows way past deadlock"),
    ("14:07", "Africa", "Kenya ex-governor jailed 25 yrs"),
    ("14:44", "Africa", "S. Africa court backs NHI plan"),
    ("20:55", "Europe", "Spain: PM rallies supporters in final pitch"),
]

# --- world map -------------------------------------------------------------
# Map box: x 16..492, y 604..880. Equirectangular: lon -170..190,
# lat 75..-55. Dots are numbered by story number; nudges separate
# clusters that would otherwise overlap (London/Brussels/Paris,
# Taiwan/Hong Kong).
MAP_X0, MAP_Y0, MAP_X1, MAP_Y1 = 16, 604, 492, 880


def lonlat(lon, lat):
    x = MAP_X0 + (lon + 170) * (MAP_X1 - MAP_X0) / 360.0
    y = MAP_Y0 + (75 - lat) * (MAP_Y1 - MAP_Y0) / 130.0
    return int(x), int(y)


# (lon_lo, lon_hi, lat_lo, lat_hi) land blocks
LAND_BLOCKS = [
    (-168, -95, 50, 70), (-125, -66, 25, 50), (-117, -83, 8, 30),  # N America
    (-58, -20, 60, 80),                                            # Greenland
    (-75, -45, 0, 10), (-70, -40, -25, 0), (-70, -55, -55, -25),  # S America
    (-10, 40, 36, 70), (-5, 2, 50, 59), (5, 30, 58, 70),          # Europe
    (-10, 35, 15, 35), (-18, 45, 0, 15), (12, 35, -35, 0),        # Africa
    (40, 135, 35, 75), (95, 110, 5, 28), (68, 90, 8, 35),         # Asia
    (130, 145, 30, 45), (95, 140, -10, 5),                        # Japan, SE Asia
    (113, 154, -40, -10), (166, 178, -47, -34),                    # Australia, NZ
]

# (story num, lon, lat, dx, dy) — dx/dy nudge the dot for legibility
DOTS = [
    (1, 57, 25, 0, 0),        # Gulf of Oman
    (2, 174.8, -41.3, 0, 0),  # Wellington
    (3, 4.35, 50.85, 8, -2),  # Brussels
    (4, -98, 39, 0, 0),       # United States
    (5, 2.35, 48.85, 0, 7),   # Paris
    (6, -3.7, 40.4, 0, 0),    # Madrid
    (7, -0.1, 51.5, -7, -5),  # London
    (8, 34.45, 31.5, 0, 0),   # Gaza City
    (9, 44, 13, 0, 0),        # Yemen
    (10, 119, 24, 5, -7),     # Taiwan Strait
    (11, 114.2, 22.3, -4, 4),  # Hong Kong
    (12, -99.1, 19.4, 0, 0),  # Mexico City
    (13, -47.9, -15.8, 0, 0),  # Brasilia
    (14, 9.5, 9.5, 0, 0),     # Plateau State, Nigeria
    (15, 25, -2, 0, 0),       # DR Congo
    (16, 147, -38, 0, 0),     # Australia
]

LEGEND_ORDER = ["Europe", "Middle East", "Asia", "Americas",
                "Africa", "Oceania", "Global"]


SMALL_TOPICS = {
    5: "ECONOMY", 6: "ELECTION", 7: "CYBER", 8: "GAZA", 9: "YEMEN",
    10: "TAIWAN", 11: "ANNIVERSARY", 12: "DIPLOMACY", 13: "POLITICS",
    14: "ATTACK", 15: "EBOLA", 16: "ENERGY",
}

ALL_STORIES = HEROES + SMALL + ONELINERS


def story_region(num):
    for (n, region, *_) in ALL_STORIES:
        if n == num:
            return region
    raise ValueError("no story %d" % num)


# --- layout ---------------------------------------------------------------
# y-bands (no two sections overlap):
#   kicker 14 | rule 30 | masthead 38-66 | rule 76 | timeline 84-128
#   rule 142 | heroes 150-346 | rule 354 | small 362-566 | rule 574
#   bottom band 582-918 | banner 926-960 | footer 968-987
def render():
    cv = Canvas(W, H, PAPER)

    # kicker
    cv.text("ONE DAY OF WORLD NEWS, ONE PICTURE", MARGIN, 14, 1, INK)
    right = "50 STORIES - 7 REGIONS"
    cv.text(right, W - MARGIN - cv.text_w(right, 1), 14, 1, INK)
    cv.hline(MARGIN, 30, CONTENT_W, INK)

    # masthead
    mast = "FRIDAY 27 NOVEMBER 2026"
    cv.text(mast, (W - cv.text_w(mast, SCALE_MASTHEAD)) // 2, 38,
            SCALE_MASTHEAD, INK)
    cv.hline(MARGIN, 76, CONTENT_W, INK)

    # timeline strip
    cv.text("THE DAY IN UTC", MARGIN, 84, 1, INK)
    for i, (t, region, txt) in enumerate(TIMELINE):
        x = MARGIN + i * 165
        cv.text(t, x, 98, 1, REGION[region])
        draw_wrapped(cv, txt, x, 110, 162, 1, INK)
    cv.hline(MARGIN, 142, CONTENT_W, INK)

    # heroes: 2 x 2, each cell 488 x 96
    for idx, (num, region, topic, head, summ) in enumerate(HEROES):
        col, row = idx % 2, idx // 2
        x0 = MARGIN + col * 504
        y0 = 150 + row * 100
        rc = REGION[region]
        cv.disc(x0 + 16, y0 + 16, 15, rc)
        n = str(num)
        cv.text(n, x0 + 16 - cv.text_w(n, 1) // 2, y0 + 13, 1, WHITE)
        cv.text(region.upper() + " - " + topic, x0 + 38, y0 + 6, 1, rc)
        draw_wrapped(cv, head, x0 + 38, y0 + 24, 444, SCALE_HEAD, INK,
                     leading=15)
        draw_wrapped(cv, summ, x0 + 2, y0 + 58, 484, 1, INK)
    cv.hline(MARGIN, 354, CONTENT_W, INK)

    # small stories: 2 columns x 6 rows, each row 34px
    for idx, (num, region, head) in enumerate(SMALL):
        col, row = idx % 2, idx // 2
        x0 = MARGIN + col * 504
        y0 = 362 + row * 34
        rc = REGION[region]
        cv.disc(x0 + 9, y0 + 12, 9, rc)
        n = str(num)
        cv.text(n, x0 + 9 - cv.text_w(n, 1) // 2, y0 + 9, 1, WHITE)
        cv.text(head, x0 + 24, y0 + 5, 1, INK)
        cv.text(region.upper() + " - " + SMALL_TOPICS[num], x0 + 24, y0 + 16,
                1, rc)
    cv.hline(MARGIN, 574, CONTENT_W, INK)

    # bottom band: map (left) + one-liners (right)
    cv.text("WHERE IT HAPPENED", MARGIN, 582, SCALE_HEAD, INK)
    for (lo, hi, la0, la1) in LAND_BLOCKS:
        x0, y0 = lonlat(lo, la1)
        x1, y1 = lonlat(hi, la0)
        cv.fill_rect(x0, y0, x1 - x0, y1 - y0, LAND)
    for (num, lon, lat, dx, dy) in DOTS:
        x, y = lonlat(lon, lat)
        x += dx
        y += dy
        rc = REGION[story_region(num)]
        cv.disc(x, y, 7, rc)
        n = str(num)
        cv.text(n, x - cv.text_w(n, 1) // 2, y - 3, 1, WHITE)
    for i, name in enumerate(LEGEND_ORDER):
        lx = MARGIN + (i % 4) * 122
        ly = 884 + (i // 4) * 16
        cv.fill_rect(lx, ly, 8, 8, REGION[name])
        cv.text(name.upper(), lx + 12, ly + 1, 1, INK)

    cv.text("ALSO ON FRIDAY", 508, 582, SCALE_HEAD, INK)
    cols = [ONELINERS[0:12], ONELINERS[12:23], ONELINERS[23:34]]
    for ci, items in enumerate(cols):
        x = 508 + ci * 168
        y = 604
        for (num, region, txt) in items:
            cv.text(str(num), x, y, 1, REGION[region])
            draw_wrapped(cv, txt, x + 24, y, 138, 1, INK)
            y += 22

    # DATE CHECK banner (full width) + footer
    cv.fill_rect(0, 926, W, 34, BANNER)
    ban = "DATE CHECK - EVERY STORY HAPPENED ON 27 NOVEMBER 2026"
    cv.text(ban, (W - cv.text_w(ban, SCALE_HEAD)) // 2, 936, SCALE_HEAD,
            WHITE)
    cv.text("Every story here happened or was first reported on Friday "
            "27 November 2026. CLAIM = one side's account, not "
            "independently confirmed.", MARGIN, 968, 1, MUTED)
    cv.text("Sources: Reuters, BBC, AP, AFP, INSEE, Nikkei Asia, CNA, "
            "FIBA, MSF, AAP, PINA.", MARGIN, 980, 1, MUTED)
    return cv


# --- self-check ------------------------------------------------------------
def _all_text():
    out = ["ONE DAY OF WORLD NEWS, ONE PICTURE", "50 STORIES - 7 REGIONS",
           "FRIDAY 27 NOVEMBER 2026", "THE DAY IN UTC",
           "WHERE IT HAPPENED", "ALSO ON FRIDAY",
           "DATE CHECK - EVERY STORY HAPPENED ON 27 NOVEMBER 2026",
           "Every story here happened or was first reported on Friday "
           "27 November 2026. CLAIM = one side's account, not "
           "independently confirmed.",
           "Sources: Reuters, BBC, AP, AFP, INSEE, Nikkei Asia, CNA, "
           "FIBA, MSF, AAP, PINA."]
    for (t, region, txt) in TIMELINE:
        out += [t, region, txt]
    for (num, region, topic, head, summ) in HEROES:
        out += [region, topic, head, summ]
    for (num, region, head) in SMALL:
        out += [region, head, SMALL_TOPICS[num]]
    for (num, region, txt) in ONELINERS:
        out += [region, txt]
    for name in LEGEND_ORDER:
        out.append(name)
    return out


def self_check():
    assert len(HEROES) == 4, "heroes != 4"
    assert len(SMALL) == 12, "small != 12"
    assert len(ONELINERS) == 34, "one-liners != 34"
    nums = [n for (n, *_r) in ALL_STORIES]
    assert sorted(nums) == list(range(1, 51)), "story numbers != 1..50"
    tally = {}
    for (n, region, *_r) in ALL_STORIES:
        tally[region] = tally.get(region, 0) + 1
    want = {"Europe": 10, "Middle East": 9, "Asia": 8, "Americas": 8,
            "Africa": 8, "Oceania": 5, "Global": 2}
    assert tally == want, "region tally %r" % (tally,)
    # every character used must have a glyph
    for s in _all_text():
        for ch in s:
            assert ch in FONT, "no glyph for %r in %r" % (ch, s)
    # wraps must fit their boxes
    for (num, region, topic, head, summ) in HEROES:
        assert len(wrap(head, 444, 2)) <= 2, "hero %d headline wraps >2" % num
        assert len(wrap(summ, 484, 1)) <= 2, "hero %d summary wraps >2" % num
    for (num, region, head) in SMALL:
        assert len(wrap(head, 460, 1)) <= 1, "small %d wraps >1" % num
    for (num, region, txt) in ONELINERS:
        assert len(wrap(txt, 138, 1)) <= 2, "one-liner %d wraps >2" % num
    for (t, region, txt) in TIMELINE:
        assert len(wrap(txt, 162, 1)) <= 2, "timeline %s wraps >2" % t
    # 'g' vs '9' must be clearly distinct
    diff = sum(bin(a ^ b).count("1")
               for a, b in zip(FONT['g'], FONT['9']))
    assert diff >= 6, "g vs 9 differ in only %d cells" % diff
    # contrast >= 4.5:1 for every text colour on paper, and white on fills
    assert contrast(INK, PAPER) >= 4.5, "ink on paper"
    assert contrast(MUTED, PAPER) >= 4.5, "muted on paper"
    for name, c in REGION.items():
        assert contrast(c, PAPER) >= 4.5, "%s on paper" % name
        assert contrast(WHITE, c) >= 4.5, "white on %s" % name
    assert contrast(WHITE, BANNER) >= 4.5, "white on banner"
    # map dots cover exactly the heroes + small stories
    assert sorted(n for (n, *_r) in DOTS) == list(range(1, 17)), "dots != 1..16"
    print("self_check: OK (50 stories, tally %s)" % (tally,))
    for name, c in sorted(REGION.items()):
        print("  contrast %s on paper %.2f, white on fill %.2f"
              % (name, contrast(c, PAPER), contrast(WHITE, c)))


def main():
    self_check()
    cv = render()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "."
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes(cv))
    print("wrote %s (%dx%d)" % (path, W, H))


if __name__ == "__main__":
    main()
