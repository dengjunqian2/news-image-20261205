#!/usr/bin/env python3
"""news-image-20261205 v2: one image summing up the world news of
Saturday 5 December 2026, as reported by 16:00 UTC (00:00 Beijing,
6 December). Full-day edition: 3 lead stories + 52 grid stories.

Standard library only. No network access. Deterministic: two runs
produce byte-identical output.

Run:  python3 main.py
Writes: $MAKEFUN_OUTPUT_DIR/entry.png  (default: out/entry.png)
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)      # off-white newsprint
PANEL = (255, 253, 247)      # panel paper
INK = (20, 33, 61)           # ink navy
BODY = (64, 62, 58)          # summary grey
ACCENT = (176, 42, 48)       # headline red
BORDER = (201, 194, 178)     # panel border
RULE = (150, 143, 128)       # thin rule grey

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 strings of 5 cells ('#' = on, '.' = off). Uppercase only,
# plus digits and common punctuation. All text in the image is uppercase.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00001", "00010", "00100", "01000", "10000", "10000"),
    '&': ("01100", "10010", "10010", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
}

ADV = 6  # glyph advance in font units (5 px + 1 px gap)


def text_width(text, scale):
    """Rendered width of text in pixels."""
    if not text:
        return 0
    return len(text) * ADV * scale - scale


def wrap_text(text, max_width, scale):
    """Greedy word wrap. Returns list of lines; a word longer than the
    width is reported as OVERFLOW (caller prints it) and hard-split."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        if text_width(word, scale) > max_width:
            print("OVERFLOW word too long for panel: %r" % word)
            # hard-split the word into fitting chunks
            chunk = ""
            for ch in word:
                if text_width(chunk + ch, scale) > max_width and chunk:
                    lines.append(chunk)
                    chunk = ch
                else:
                    chunk += ch
            if cur:
                lines.append(cur)
                cur = ""
            if chunk:
                lines.append(chunk)
            continue
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            if t == 1:
                self.set(x, y, c)
            else:
                self.fill_rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(cy - r, cy + r + 1):
                dx = int((r * r - (yy - cy) ** 2) ** 0.5)
                self.hline(cx - dx, yy, 2 * dx + 1, c)
        else:
            x, y, d = 0, r, 3 - 2 * r
            while x <= y:
                for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                               (cx + x, cy - y), (cx - x, cy - y),
                               (cx + y, cy + x), (cx - y, cy + x),
                               (cx + y, cy - x), (cx - y, cy - x)):
                    self.set(px, py, c)
                if d < 0:
                    d += 4 * x + 6
                else:
                    d += 4 * (x - y) + 10
                    y -= 1
                x += 1

    def poly(self, pts, c):
        """Filled polygon (scanline fill). pts = list of (x, y)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    if y1 != y0:
                        xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(xs[k]), yy, max(1, int(xs[k + 1]) - int(xs[k]) + 1), c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], c)

    # ------------------------------------------------------------ text
    def draw_glyph(self, x, y, ch, scale, c, bold=False):
        g = FONT.get(ch)
        if g is None:
            print("OVERFLOW missing glyph for %r" % ch)
            g = FONT['?']
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == '1':
                    self.fill_rect(x + col * scale, y + row * scale,
                                   scale, scale, c)
                    if bold:
                        self.fill_rect(x + col * scale + 1, y + row * scale,
                                       scale, scale, c)

    def text(self, x, y, s, scale, c, bold=False):
        # The bitmap font covers uppercase only; normalise all text.
        s = s.upper()
        for ch in s:
            self.draw_glyph(x, y, ch, scale, c, bold)
            x += ADV * scale

    def text_centered(self, y, s, scale, c, bold=False, x0=0, x1=None):
        if x1 is None:
            x1 = self.w
        wdt = text_width(s, scale)
        x = x0 + (x1 - x0 - wdt) // 2
        self.text(x, y, s, scale, c, bold)
        return x


# ------------------------------------------------------------- PNG encoder
def write_png(cv, path):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        start = yy * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ------------------------------------------------------------------- icons
# Each icon draws inside a 30x30 box whose top-left is (ox, oy).
# cx, cy = box centre. Colours: ACCENT for the main shape, INK for detail.
def _ic_globe(cv, ox, oy):
    cx, cy = ox + 15, oy + 15
    cv.circle(cx, cy, 13, ACCENT, fill=False)
    cv.hline(cx - 13, cy, 27, ACCENT)
    cv.vline(cx, cy - 13, 27, ACCENT)
    cv.hline(cx - 10, cy - 7, 21, ACCENT)
    cv.hline(cx - 10, cy + 7, 21, ACCENT)


def _ic_chart(cv, ox, oy):
    cv.vline(ox + 5, oy + 4, 22, INK, 2)
    cv.hline(ox + 5, oy + 24, 22, INK, 2)
    cv.line(ox + 6, oy + 21, ox + 12, oy + 15, ACCENT, 2)
    cv.line(ox + 12, oy + 15, ox + 18, oy + 17, ACCENT, 2)
    cv.line(ox + 18, oy + 17, ox + 25, oy + 7, ACCENT, 2)
    cv.line(ox + 25, oy + 7, ox + 21, oy + 7, ACCENT, 2)
    cv.line(ox + 25, oy + 7, ox + 25, oy + 11, ACCENT, 2)


def _ic_trophy(cv, ox, oy):
    cv.poly([(ox + 8, oy + 3), (ox + 22, oy + 3), (ox + 20, oy + 13),
             (ox + 17, oy + 16), (ox + 13, oy + 16), (ox + 10, oy + 13)],
            ACCENT)
    cv.circle(ox + 6, oy + 8, 3, ACCENT, fill=False)
    cv.circle(ox + 24, oy + 8, 3, ACCENT, fill=False)
    cv.vline(ox + 15, oy + 16, 5, INK, 2)
    cv.hline(ox + 10, oy + 21, 11, INK, 2)
    cv.hline(ox + 8, oy + 24, 15, INK, 2)


def _ic_flask(cv, ox, oy):
    cv.vline(ox + 12, oy + 3, 8, INK, 2)
    cv.vline(ox + 18, oy + 3, 8, INK, 2)
    cv.hline(ox + 11, oy + 3, 9, INK, 2)
    cv.poly([(ox + 12, oy + 11), (ox + 18, oy + 11), (ox + 24, oy + 24),
             (ox + 6, oy + 24)], ACCENT)
    cv.hline(ox + 9, oy + 19, 13, PAPER, 2)


def _ic_cloud(cv, ox, oy):
    cv.circle(ox + 10, oy + 13, 6, ACCENT)
    cv.circle(ox + 18, oy + 11, 7, ACCENT)
    cv.circle(ox + 23, oy + 16, 5, ACCENT)
    cv.fill_rect(ox + 5, oy + 14, 20, 8, ACCENT)


def _ic_scale(cv, ox, oy):
    cv.vline(ox + 15, oy + 3, 20, INK, 2)
    cv.hline(ox + 5, oy + 5, 21, INK, 2)
    cv.hline(ox + 11, oy + 24, 9, INK, 2)
    cv.line(ox + 5, oy + 5, ox + 2, oy + 15, INK, 1)
    cv.line(ox + 5, oy + 5, ox + 8, oy + 15, INK, 1)
    cv.line(ox + 25, oy + 5, ox + 22, oy + 15, INK, 1)
    cv.line(ox + 25, oy + 5, ox + 28, oy + 15, INK, 1)
    cv.hline(ox + 1, oy + 15, 8, ACCENT, 2)
    cv.hline(ox + 22, oy + 15, 8, ACCENT, 2)


def _ic_rocket(cv, ox, oy):
    cv.poly([(ox + 15, oy + 2), (ox + 20, oy + 12), (ox + 20, oy + 20),
             (ox + 10, oy + 20), (ox + 10, oy + 12)], ACCENT)
    cv.circle(ox + 15, oy + 11, 3, PAPER)
    cv.poly([(ox + 10, oy + 18), (ox + 6, oy + 24), (ox + 10, oy + 22)],
            INK)
    cv.poly([(ox + 20, oy + 18), (ox + 24, oy + 24), (ox + 20, oy + 22)],
            INK)
    cv.triangle(ox + 13, oy + 21, ox + 17, oy + 21, ox + 15, oy + 28, ACCENT)


def _ic_coin(cv, ox, oy):
    cv.circle(ox + 15, oy + 15, 12, ACCENT)
    cv.circle(ox + 15, oy + 15, 8, PAPER, fill=False)
    cv.text(ox + 12, oy + 11, "$", 1, PAPER, bold=True)


def _ic_bolt(cv, ox, oy):
    cv.poly([(ox + 17, oy + 2), (ox + 9, oy + 16), (ox + 14, oy + 16),
             (ox + 12, oy + 28), (ox + 22, oy + 13), (ox + 16, oy + 13)],
            ACCENT)


def _ic_ballot(cv, ox, oy):
    cv.rect(ox + 5, oy + 8, 20, 16, INK, 2)
    cv.hline(ox + 12, oy + 5, 6, INK, 2)
    cv.line(ox + 10, oy + 17, ox + 14, oy + 21, ACCENT, 2)
    cv.line(ox + 14, oy + 21, ox + 21, oy + 11, ACCENT, 2)


def _ic_flag(cv, ox, oy):
    cv.vline(ox + 6, oy + 3, 24, INK, 2)
    cv.poly([(ox + 8, oy + 3), (ox + 26, oy + 7), (ox + 8, oy + 12)],
            ACCENT)


def _ic_cross(cv, ox, oy):
    cv.fill_rect(ox + 12, oy + 4, 6, 22, ACCENT)
    cv.fill_rect(ox + 4, oy + 11, 22, 6, ACCENT)


def _ic_book(cv, ox, oy):
    cv.poly([(ox + 4, oy + 6), (ox + 14, oy + 4), (ox + 14, oy + 24),
             (ox + 4, oy + 26)], ACCENT)
    cv.poly([(ox + 26, oy + 6), (ox + 16, oy + 4), (ox + 16, oy + 24),
             (ox + 26, oy + 26)], INK)
    cv.hline(ox + 7, oy + 11, 5, PAPER, 1)
    cv.hline(ox + 7, oy + 15, 5, PAPER, 1)
    cv.hline(ox + 18, oy + 11, 5, PAPER, 1)
    cv.hline(ox + 18, oy + 15, 5, PAPER, 1)


def _ic_film(cv, ox, oy):
    cv.rect(ox + 4, oy + 6, 22, 18, INK, 2)
    cv.circle(ox + 11, oy + 15, 3, ACCENT)
    cv.circle(ox + 19, oy + 15, 3, ACCENT)
    cv.line(ox + 11, oy + 15, ox + 19, oy + 15, ACCENT, 1)


def _ic_ball(cv, ox, oy):
    cv.circle(ox + 15, oy + 15, 12, INK, fill=False)
    cv.poly([(ox + 13, oy + 11), (ox + 17, oy + 11), (ox + 19, oy + 15),
             (ox + 16, oy + 18), (ox + 13, oy + 18), (ox + 11, oy + 15)],
            ACCENT)
    cv.line(ox + 15, oy + 3, ox + 15, oy + 11, INK, 1)
    cv.line(ox + 15, oy + 18, ox + 15, oy + 27, INK, 1)
    cv.line(ox + 4, oy + 9, ox + 11, oy + 14, INK, 1)
    cv.line(ox + 19, oy + 15, ox + 26, oy + 20, INK, 1)


def _ic_crown(cv, ox, oy):
    cv.poly([(ox + 4, oy + 20), (ox + 4, oy + 8), (ox + 10, oy + 14),
             (ox + 15, oy + 5), (ox + 20, oy + 14), (ox + 26, oy + 8),
             (ox + 26, oy + 20)], ACCENT)
    cv.hline(ox + 4, oy + 22, 23, INK, 2)


def _ic_satellite(cv, ox, oy):
    cv.fill_rect(ox + 12, oy + 12, 7, 7, ACCENT)
    cv.fill_rect(ox + 3, oy + 13, 7, 5, INK)
    cv.fill_rect(ox + 21, oy + 13, 7, 5, INK)
    cv.line(ox + 15, oy + 12, ox + 20, oy + 5, INK, 1)
    cv.line(ox + 20, oy + 5, ox + 23, oy + 5, INK, 1)
    cv.line(ox + 15, oy + 19, ox + 11, oy + 25, INK, 1)


def _ic_rain(cv, ox, oy):
    cv.circle(ox + 11, oy + 11, 5, ACCENT)
    cv.circle(ox + 18, oy + 10, 6, ACCENT)
    cv.fill_rect(ox + 6, oy + 12, 18, 5, ACCENT)
    cv.vline(ox + 9, oy + 20, 5, INK, 2)
    cv.vline(ox + 15, oy + 21, 5, INK, 2)
    cv.vline(ox + 21, oy + 20, 5, INK, 2)


def _ic_fire(cv, ox, oy):
    cv.poly([(ox + 15, oy + 2), (ox + 21, oy + 10), (ox + 25, oy + 16),
             (ox + 23, oy + 24), (ox + 15, oy + 27), (ox + 7, oy + 24),
             (ox + 5, oy + 16), (ox + 9, oy + 10)], ACCENT)
    cv.poly([(ox + 15, oy + 13), (ox + 19, oy + 18), (ox + 17, oy + 24),
             (ox + 13, oy + 24), (ox + 11, oy + 18)], PAPER)


def _ic_plane(cv, ox, oy):
    cv.line(ox + 3, oy + 15, ox + 27, oy + 15, INK, 2)
    cv.poly([(ox + 12, oy + 15), (ox + 18, oy + 15), (ox + 16, oy + 6),
             (ox + 14, oy + 6)], ACCENT)
    cv.poly([(ox + 12, oy + 15), (ox + 18, oy + 15), (ox + 15, oy + 24),
             (ox + 13, oy + 24)], ACCENT)
    cv.triangle(ox + 24, oy + 13, ox + 28, oy + 13, ox + 24, oy + 17, INK)


def _ic_mic(cv, ox, oy):
    cv.circle(ox + 15, oy + 10, 6, ACCENT)
    cv.hline(ox + 9, oy + 10, 13, PAPER, 1)
    cv.hline(ox + 9, oy + 12, 13, PAPER, 1)
    cv.vline(ox + 15, oy + 16, 5, INK, 2)
    cv.hline(ox + 10, oy + 22, 11, INK, 2)


def _ic_leaf(cv, ox, oy):
    cv.poly([(ox + 6, oy + 24), (ox + 6, oy + 12), (ox + 14, oy + 4),
             (ox + 24, oy + 8), (ox + 24, oy + 20), (ox + 15, oy + 26)],
            ACCENT)
    cv.line(ox + 7, oy + 24, ox + 22, oy + 9, PAPER, 1)


def _ic_ship(cv, ox, oy):
    cv.poly([(ox + 4, oy + 17), (ox + 26, oy + 17), (ox + 22, oy + 25),
             (ox + 8, oy + 25)], INK)
    cv.vline(ox + 15, oy + 4, 13, INK, 2)
    cv.poly([(ox + 17, oy + 4), (ox + 26, oy + 9), (ox + 17, oy + 12)],
            ACCENT)


ICONS = {
    "globe": _ic_globe, "chart": _ic_chart, "trophy": _ic_trophy,
    "flask": _ic_flask, "cloud": _ic_cloud, "scale": _ic_scale,
    "rocket": _ic_rocket, "coin": _ic_coin, "bolt": _ic_bolt,
    "ballot": _ic_ballot, "flag": _ic_flag, "cross": _ic_cross,
    "book": _ic_book, "film": _ic_film, "ball": _ic_ball,
    "crown": _ic_crown, "satellite": _ic_satellite, "rain": _ic_rain,
    "fire": _ic_fire, "plane": _ic_plane, "mic": _ic_mic,
    "leaf": _ic_leaf, "ship": _ic_ship,
}

# ------------------------------------------------------------------ stories
# (icon, headline, summary) -- every story verified as happening or
# first reported on 5 December 2026, as of 16:00 UTC. Sources are
# listed in VERIFICATION.md / README.md.
# v1 corrections are noted in VERIFICATION.md: 5 v1 stories were
# dropped (dated 1-3 Dec, not 5 Dec) and 3 were corrected.
LEADS = [
    ("fire", "FUJIAN TUNNEL FIRE KILLS 26",
     "A truck catches fire in a Fujian highway tunnel and traps "
     "vehicles behind it; 26 people die, most of them bus "
     "passengers. The driver is detained."),
    ("plane", "F-16 DOWN NEAR HORMUZ",
     "A US F-16 goes down near the Strait of Hormuz and its pilot "
     "is rescued by an unmanned drone boat. Trump says the pilot "
     "is in good shape."),
    ("flag", "30 HOSTAGES AT REKO DIQ",
     "Separatist fighters storm Barrick's Reko Diq copper-gold "
     "camp, kill five and seize about 30 hostages, including two "
     "Australians. Troops free 950 people."),
]

STORIES = [
    ("fire", "BLAST HITS LEBANON TROOPS",
     "Grenade attack wounds three soldiers amid Hezbollah protests."),
    ("flag", "8 KILLED IN UKRAINE",
     "Russian attacks kill 8 and injure 59 across Ukraine in a day."),
    ("scale", "BOLTON JAILED 6 MONTHS",
     "Ex-Trump adviser gets 6 months plus a $2.25m fine."),
    ("scale", "FORT HOOD EXECUTION OK",
     "Supreme Court clears way for firing-squad execution at 1pm CT."),
    ("bolt", "TRUMP BACKS NVIDIA CHIEF",
     "President defends Jensen Huang after Congress grilling."),
    ("globe", "VANCE TALKS IRAN WITH GULF",
     "US vice-president meets Qatari and Emirati officials."),
    ("flag", "TRUMP ON IRAN STRIKES",
     "Trump says US is kicking the hell out of Iran."),
    ("flag", "KIM ENDS CHINA STATE VISIT",
     "North Korean leader wraps up trip after talks with Xi."),
    ("flag", "BERLIN SUMMONS RUSSIAN ENVOY",
     "Germany protests drone hit on its Kyiv embassy."),
    ("coin", "SYRIA REFUSES OLD DEBTS",
     "Damascus will not pay Assad-era debts to Russia, Iran."),
    ("mic", "MAMATA APOLOGISES",
     "Bengal CM apologises and warns the opposition alliance."),
    ("ballot", "AMARINDER BACK IN CONGRESS",
     "Ex-Punjab CM returns to party, vows a tough poll fight."),
    ("ballot", "NAIDU WANTS ONE POLL",
     "AP CM urges PM Modi to push one-nation, one-election."),
    ("scale", "WONG APPEALS 10-YEAR TERM",
     "Hong Kong activist challenges his ten-year jail term."),
    ("scale", "DUTERTE SLAMS PERSECUTION",
     "Philippine VP attacks impeachment trial as persecution."),
    ("rain", "RAINS FLOOD GAZA CAMPS",
     "Winter downpours worsen life for displaced families."),
    ("globe", "UN SEEKS $3BN TO FEED 80M",
     "Food agency asks for nearly $3bn to help 80m people."),
    ("fire", "SAROV FIRE KILLS 5",
     "Blaze at Russia's nuclear research site; no radiation risk."),
    ("plane", "CUBA PROTESTS JET OVERFLIGHT",
     "Havana condemns flagrant airspace violation by jet."),
    ("coin", "BITCOIN CRASH TO $41K",
     "Falls 14% on Saturday to $41,400, lowest since Aug 2024."),
    ("book", "CHINA MAKES EVERYTHING",
     "Dec 5 issue warns China's factories could become military might."),
    ("coin", "GOLD JUMPS AS CRYPTO SLIDES",
     "Gold up to $3,783 as investors flee the crypto slide."),
    ("chart", "OIL FALLS ON STOCKPILES",
     "Brent falls to $91.63 as US stockpiles rise a fourth week."),
    ("chart", "INDIA RAISES RATES TO 6%",
     "Central bank lifts repo rate by half a point to tame inflation."),
    ("bolt", "REPORT LINKS NVIDIA PARTNER",
     "CBS ties Nvidia partner VSTECS to Chinese state, military."),
    ("crown", "GUKESH HELD TO DRAW",
     "Game 9 ends in 41-move draw; Sindarov keeps two-point lead."),
    ("ball", "ANDHRA, BARODA IN FINAL",
     "Both win super-league games to reach the T20 final."),
    ("ball", "BANGLADESH SPINNER BANNED",
     "Aliss Al Islam suspended from bowling over illegal action."),
    ("trophy", "NARANG LEADS IOA",
     "Olympic medallist elected IOA president unopposed."),
    ("trophy", "SURUCHI WINS BRONZE",
     "Suruchi Singh takes bronze in 10m air pistol at ISSF final."),
    ("leaf", "FOUR CHEETAH CUBS AT KUNO",
     "Botswana-born cheetah gives birth; India count rises to 66."),
    ("leaf", "FOUR TIGERS FOUND DEAD",
     "Tigress and two cubs among dead at Umred-Pauni sanctuary."),
    ("satellite", "AURORA FILMED FROM SPACE",
     "NASA shares video of northern lights glowing over Earth."),
    ("satellite", "MAYBE EARLIEST RED DOT",
     "Astronomers report a candidate earliest little red dot galaxy."),
    ("mic", "WALTZ IS PRESS SECRETARY",
     "UN envoy Mike Waltz to start as press secretary on Jan 1."),
    ("flag", "PUTIN TO SKIP G20 SUMMIT",
     "Putin to skip Florida G20; Lavrov to lead Russian team."),
    ("chart", "US LOSES 6,000 JOBS",
     "Economy sheds 6,000 jobs in Nov; jobless rate falls to 4.0%."),
    ("ship", "23 DEAD OFF TUNISIA",
     "Boat sinks off Tunisia; 23 dead, including four children."),
    ("flag", "PAPUA RIOTS KILL 62",
     "Police put toll at 62 after two days of riots over self-rule."),
    ("coin", "SAUDI CUTS OIL PRICES",
     "Aramco cuts Arab Light $1, third monthly cut for Asia buyers."),
    ("globe", "INDIA-US TRADE TALKS RESUME",
     "Sitharaman says India-US trade talks have started again."),
    ("plane", "CUBA LEAFLETS OVER HAVANA",
     "Plane drops leaflets over Havana calling for elections."),
    ("scale", "JAPAN BACKS GAY MARRIAGE",
     "Court recognises overseas same-sex marriages."),
    ("scale", "HK MODEL MURDER VERDICT",
     "Ex-husband and in-laws found guilty of model's murder."),
    ("cross", "VATICAN: NUNS WERE ABUSED",
     "Vatican report says many nuns were abused by superiors."),
    ("mic", "LULA CHEERS TRUMP DEFEAT",
     "Lula says he is very happy at Trump and Netanyahu defeats."),
    ("film", "KENNEDY CENTER CLOSURE OK",
     "Judge lets Trump close centre but not demolish it yet."),
    ("cross", "FLU SURGING ACROSS US",
     "Flu cases surge across the US after holiday gatherings."),
    ("chart", "US STOCKS SLIDE $1TN",
     "AI sell-off wipes about $1tn; S&P falls 1.47% on Friday."),
    ("flag", "SAUDIS BLAME HOUTHIS",
     "Riyadh blames Houthis for port attack; missile stopped."),
    ("bolt", "EU BOOSTS AI CYBER DEFENCE",
     "Europe calls for stronger cybersecurity against AI threats."),
    ("flag", "EU WARNS OF WAR CRIMES",
     "EU says recent Russian attacks could amount to war crimes."),
]

# ------------------------------------------------------------------ layout
COLS, ROWS = 5, 11
MARGIN, GUT = 16, 8
PANEL_W = (W - 2 * MARGIN - (COLS - 1) * GUT) // COLS   # 192
PANEL_H = 64
GRID_TOP = 236
LEAD_TOP = 140
LEAD_H = 88
LEAD_W = (W - 2 * MARGIN - 2 * GUT) // 3                # 325
MASTHEAD_BOTTOM = 132
TOTAL = len(LEADS) + len(STORIES)                       # 55


def draw_masthead(cv):
    # Title, then the day in large type, then the as-of line.
    cv.text_centered(12, "THE WORLD IN ONE DAY", 3, INK, bold=True)
    cv.text_centered(44, "SATURDAY 5 DECEMBER 2026", 4, INK, bold=True)
    asof = "AS OF 5 DEC 2026 - 16:00 UTC - %d STORIES" % TOTAL
    cv.text_centered(88, asof, 2, ACCENT, bold=True)
    cv.hline(MARGIN, 116, W - 2 * MARGIN, INK, 3)
    cv.hline(MARGIN, 122, W - 2 * MARGIN, INK, 1)


def draw_panel(cv, px, py, pw, ph, icon, headline, summary, max_sum):
    cv.fill_rect(px, py, pw, ph, PANEL)
    cv.rect(px, py, pw, ph, BORDER, 1)
    cv.fill_rect(px, py, pw, 3, ACCENT)
    # Headline: up to 2 lines, bold, scale 2.
    hl = wrap_text(headline, pw - 16, 2)
    if len(hl) > 2:
        print("OVERFLOW headline needs %d lines: %r" % (len(hl), headline))
        hl = hl[:2]
    y = py + 5 if ph <= 71 else py + 8
    for ln in hl:
        cv.text(px + 8, y, ln, 2, INK, bold=True)
        y += 15
    # Icon at lower left, summary at lower right.
    iy = py + 34 if ph <= 71 else py + 40
    ICONS[icon](cv, px + 8, iy)
    sm = wrap_text(summary, pw - 46 - 8, 1)
    if len(sm) > max_sum:
        print("OVERFLOW summary needs %d lines: %r" % (len(sm), summary))
        sm = sm[:max_sum]
    y = iy + 1 if ph <= 71 else iy
    for ln in sm:
        cv.text(px + 46, y, ln, 1, BODY)
        y += 9


def build_image():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    for idx, (icon, headline, summary) in enumerate(LEADS):
        px = MARGIN + idx * (LEAD_W + GUT)
        draw_panel(cv, px, LEAD_TOP, LEAD_W, LEAD_H,
                   icon, headline, summary, 4)
    for idx, (icon, headline, summary) in enumerate(STORIES):
        col = idx % COLS
        row = idx // COLS
        px = MARGIN + col * (PANEL_W + GUT)
        py = GRID_TOP + row * (PANEL_H + 6)
        draw_panel(cv, px, py, PANEL_W, PANEL_H,
                   icon, headline, summary, 3)
    footer = "SOURCES: REUTERS - AP - AFP - AL JAZEERA - BBC - WSJ - THE HINDU"
    cv.text_centered(1008, footer, 1, RULE)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build_image()
    size = write_png(cv, path)
    print("wrote %s (%d bytes, %d stories)" % (path, size, TOTAL))
    return 0


if __name__ == "__main__":
    sys.exit(main())
