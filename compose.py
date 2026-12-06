#!/usr/bin/env python3
"""Render THE WORLD TODAY — Sunday 6 December 2026 broadsheet front page.

One self-contained Pillow script: builds a 1024x1024 front page from the six
press photos in photos/ and the day's six stories, then writes entry.png
next to this file (PNG, or JPEG bytes if the PNG would exceed 1 MiB).
"""

from __future__ import annotations

import io
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PHOTOS = HERE / "photos"
OUT = HERE / "entry.png"

PAGE = 1024
MARGIN = 20
SPAN = PAGE - 2 * MARGIN          # 984 usable width
CREAM = (248, 246, 240)
INK = (12, 12, 10)
RULE = (20, 20, 18)
RED = (139, 26, 26)
GREY = (70, 68, 64)
LIMIT = 1_048_576

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


class Typeface:
    """Small font cache keyed by (family, size)."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

    def get(self, family: str, size: int) -> ImageFont.FreeTypeFont:
        key = (family, size)
        if key not in self._cache:
            self._cache[key] = ImageFont.truetype(str(FONT_DIR / family), size)
        return self._cache[key]

    def serif_b(self, size: int):
        return self.get("DejaVuSerif-Bold.ttf", size)

    def serif(self, size: int):
        return self.get("DejaVuSerif.ttf", size)

    def sans_b(self, size: int):
        return self.get("DejaVuSans-Bold.ttf", size)

    def sans(self, size: int):
        return self.get("DejaVuSans.ttf", size)


TYPE = Typeface()


def split_lines(text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    """Greedy word wrap measured with the real font."""
    lines: list[str] = []
    for chunk in text.split("\n"):
        words = chunk.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            trial = current + " " + word
            if font.getlength(trial) <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def draw_para(
    canvas: ImageDraw.ImageDraw,
    x: int,
    y: int,
    width: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    leading: int,
    fill=INK,
) -> int:
    """Draw wrapped paragraph; return the y just below the last line."""
    for line in split_lines(text, font, width):
        canvas.text((x, y), line, font=font, fill=fill)
        y += leading
    return y


def cover_crop(photo: Image.Image, w: int, h: int) -> Image.Image:
    """Centre-crop to the target aspect, then LANCZOS-resize to w x h."""
    want = w / h
    have = photo.width / photo.height
    if have > want:  # too wide: trim sides
        cut = int(photo.width - photo.height * want)
        box = (cut // 2, 0, photo.width - (cut - cut // 2), photo.height)
    else:  # too tall: trim top/bottom
        cut = int(photo.height - photo.width / want)
        box = (0, cut // 2, photo.width, photo.height - (cut - cut // 2))
    return photo.crop(box).resize((w, h), Image.LANCZOS)


def place_photo(
    sheet: Image.Image,
    canvas: ImageDraw.ImageDraw,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
) -> None:
    with Image.open(PHOTOS / name) as shot:
        framed = cover_crop(shot.convert("RGB"), w, h)
    sheet.paste(framed, (x, y))
    canvas.rectangle([x, y, x + w - 1, y + h - 1], outline=RULE, width=1)


def caption_line(canvas, x, y, width, text):
    return draw_para(canvas, x, y, width, text, TYPE.serif(11), 14, fill=GREY)


def kicker_headline_body(canvas, x, y, width, kicker, headline, body,
                         head_size, head_lead, body_size, body_lead):
    canvas.text((x, y), kicker, font=TYPE.sans_b(12), fill=RED)
    y += 18
    y = draw_para(canvas, x, y, width, headline,
                  TYPE.serif_b(head_size), head_lead)
    y += 4
    y = draw_para(canvas, x, y, width, body,
                  TYPE.serif(body_size), body_lead)
    return y


def build() -> Image.Image:
    sheet = Image.new("RGB", (PAGE, PAGE), CREAM)
    canvas = ImageDraw.Draw(sheet)

    # ---- Masthead -------------------------------------------------------
    canvas.rectangle([MARGIN, 16, PAGE - MARGIN - 1, 90], outline=RULE, width=1)
    title = "THE WORLD TODAY"
    tfont = TYPE.serif_b(46)
    canvas.text(((PAGE - tfont.getlength(title)) / 2, 20), title,
                font=tfont, fill=INK)
    dateline = "SUNDAY, 6 DECEMBER 2026   |   INTERNATIONAL BROADSHEET EDITION"
    dfont = TYPE.sans_b(12)
    canvas.text(((PAGE - dfont.getlength(dateline)) / 2, 70), dateline,
                font=dfont, fill=INK)
    canvas.rectangle([MARGIN, 94, PAGE - MARGIN - 1, 96], fill=RULE)
    canvas.line([MARGIN, 100, PAGE - MARGIN, 100], fill=RULE, width=1)

    # ---- Lead story -----------------------------------------------------
    lead_y = 106
    lead_photo_w, lead_photo_h = 635, 290
    place_photo(sheet, canvas, "photo1.webp", MARGIN, lead_y,
                lead_photo_w, lead_photo_h)
    caption_line(canvas, MARGIN, lead_y + lead_photo_h + 5, lead_photo_w,
                 "Soldiers in ceremonial dress stand at attention at Fort Hood.")

    rx = MARGIN + lead_photo_w + 17   # 672
    rw = PAGE - MARGIN - rx           # 332
    y = lead_y
    canvas.text((rx, y), "UNITED STATES — FORT HOOD",
                font=TYPE.sans_b(12), fill=RED)
    y += 18
    y = draw_para(canvas, rx, y, rw,
                  "FIRING SQUAD AT FORT HOOD ENDS 65-YEAR PAUSE",
                  TYPE.serif_b(30), 36)
    y += 6
    y = draw_para(canvas, rx, y, rw,
                  "The US Army executed former Maj. Nidal Malik Hasan by "
                  "firing squad on Saturday at Fort Hood, Texas, the base "
                  "where he shot dead 13 people in 2009. It was the first "
                  "US military execution since 1961.",
                  TYPE.serif(15), 20)
    y += 10
    canvas.line([rx, y, PAGE - MARGIN, y], fill=RULE, width=1)
    y += 8
    y = draw_para(canvas, rx, y, rw,
                  "FIRST U.S. MILITARY EXECUTION SINCE 1961",
                  TYPE.serif_b(16), 21)
    y += 8
    canvas.line([rx, y, PAGE - MARGIN, y], fill=RULE, width=1)

    # ---- Divider --------------------------------------------------------
    canvas.line([MARGIN, 430, PAGE - MARGIN, 430], fill=RULE, width=2)

    # ---- Row 2: two stories ---------------------------------------------
    col_w = (SPAN - 16) // 2         # 484
    row2_y = 442
    row2_photo_h = 120

    place_photo(sheet, canvas, "photo2.webp", MARGIN, row2_y,
                col_w, row2_photo_h)
    y = caption_line(canvas, MARGIN, row2_y + row2_photo_h + 5, col_w,
                     "Firefighters battle smoke at the tunnel mouth in Fujian.")
    kicker_headline_body(
        canvas, MARGIN, y + 4, col_w,
        "CHINA", "TUNNEL FIRE KILLS 26 IN CHINA",
        "A truck caught fire in the Jikeng tunnel on the Shenyang–Haikou "
        "expressway in Fujian around 11:50 p.m. on Friday; 26 people "
        "trapped inside were killed, state media reported on Saturday.",
        19, 22, 14, 17)

    x2 = MARGIN + col_w + 16
    place_photo(sheet, canvas, "photo3.webp", x2, row2_y,
                col_w, row2_photo_h)
    y = caption_line(canvas, x2, row2_y + row2_photo_h + 5, col_w,
                     "Security forces guard a mining camp in Balochistan.")
    kicker_headline_body(
        canvas, x2, y + 4, col_w,
        "PAKISTAN", "EIGHT KILLED IN ATTACK ON PAKISTAN MINE",
        "Separatist militants attacked Barrick’s Reko Diq copper-and-gold "
        "mine project in Balochistan, killing eight people — one "
        "Australian, two South Africans and five Pakistanis — and taking "
        "dozens hostage. Security forces said all seven gunmen were killed.",
        19, 22, 14, 17)

    # ---- Divider --------------------------------------------------------
    canvas.line([MARGIN, 730, PAGE - MARGIN, 730], fill=RULE, width=2)

    # ---- Row 3: three stories -------------------------------------------
    col3_w = (SPAN - 2 * 14) // 3     # 318
    row3_y = 742
    row3_photo_h = 84
    stories = [
        ("photo4.webp",
         "An air-defence battery stands ready in the desert outside Riyadh.",
         "SAUDI ARABIA", "SAUDI COALITION ANSWERS HOUTHI THREAT",
         "The Saudi-led coalition said on Saturday it had launched a "
         "“decisive military response” to Houthi attacks on Saudi "
         "territory, as the Houthis threatened sites in Riyadh."),
        ("photo5.webp",
         "A coast guard ship fires a water cannon at sea.",
         "SOUTH CHINA SEA", "WATER CANNON IN SOUTH CHINA SEA",
         "China’s coast guard said it used water cannon against a "
         "Philippine coast guard vessel that approached a Chinese "
         "research ship; Manila said the research vessel had operated "
         "inside the Philippines’ exclusive economic zone without "
         "authorisation for nine days."),
        ("photo6.webp",
         "A researcher studies encryption code on a monitor.",
         "TECHNOLOGY", "AI LABS WARN INTERNET CODES ARE WEAK",
         "OpenAI and Anthropic said in a joint statement that tests of "
         "unreleased models found weaknesses in the cryptography "
         "underlying internet security, and that they had disclosed the "
         "findings to the US government."),
    ]
    for i, (photo, cap, kick, head, body) in enumerate(stories):
        x = MARGIN + i * (col3_w + 14)
        place_photo(sheet, canvas, photo, x, row3_y, col3_w, row3_photo_h)
        y = caption_line(canvas, x, row3_y + row3_photo_h + 5, col3_w, cap)
        kicker_headline_body(canvas, x, y + 4, col3_w,
                             kick, head, body, 14, 17, 12, 13)

    # ---- Footer ---------------------------------------------------------
    canvas.line([MARGIN, 990, PAGE - MARGIN, 990], fill=RULE, width=1)
    foot = "THE WORLD TODAY  ·  SUNDAY, 6 DECEMBER 2026"
    ffont = TYPE.sans(11)
    canvas.text(((PAGE - ffont.getlength(foot)) / 2, 998), foot,
                font=ffont, fill=GREY)

    return sheet


def main() -> None:
    page = build()
    buf = io.BytesIO()
    page.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    if len(data) > LIMIT:
        buf = io.BytesIO()
        page.save(buf, format="JPEG", quality=88, optimize=True)
        data = buf.getvalue()
        print(f"PNG too large, saved JPEG bytes: {len(data)}")
    OUT.write_bytes(data)
    print(f"wrote {OUT} {len(data)} bytes {page.size[0]}x{page.size[1]}")


if __name__ == "__main__":
    main()
