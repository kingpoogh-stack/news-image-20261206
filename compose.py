#!/usr/bin/env python3
"""Draw the 6 December 2026 world-news broadsheet, 1024 x 1024.

Six verified press photos from photos/ are set into a newspaper grid
with headlines and short factual stories, and the finished page is
written to entry.png. Everything is drawn with Pillow; the same
inputs always produce the same bytes. If the PNG would pass the 1 MiB
cap, the page is stored as JPEG bytes instead (the rules allow either
in entry.png).

Layout: masthead, one large lead story (Fort Hood) with the tall
right-hand text column, a two-story middle row, and a three-column
bottom row, so all six photos appear with a caption tying each photo
to its own story.
"""

import io
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 1024
LIMIT = 1048576

PAPER = (248, 246, 240)
BOXFILL = (240, 238, 230)
INK = (20, 20, 20)
GREY = (70, 70, 70)
RED = (140, 20, 20)
FRAME = (30, 30, 30)

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"


def load(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def serif_b(size):
    return load("DejaVuSerif-Bold.ttf", size)


def serif(size):
    return load("DejaVuSerif.ttf", size)


def serif_i(size):
    # No DejaVuSerif-Italic.ttf ships on this machine, so captions use
    # the regular serif cut; grey colour and small size still set them
    # apart from the body text.
    return load("DejaVuSerif.ttf", size)


def sans(size):
    return load("DejaVuSans.ttf", size)


def sans_b(size):
    return load("DejaVuSans-Bold.ttf", size)


def wrap(text, font, width):
    """Greedy word wrap; returns a list of lines that fit `width`."""
    lines, current = [], ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if font.getlength(trial) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def place_photo(page, path, box):
    """Centre-crop the photo to the box ratio, resize, paste, frame."""
    x0, y0, x1, y1 = box
    tw, th = x1 - x0, y1 - y0
    img = Image.open(path).convert("RGB")
    iw, ih = img.size
    if iw / ih > tw / th:  # too wide: trim the sides
        nw = int(ih * tw / th)
        off = (iw - nw) // 2
        img = img.crop((off, 0, off + nw, ih))
    else:  # too tall: trim top and bottom
        nh = int(iw * th / tw)
        off = (ih - nh) // 2
        img = img.crop((0, off, iw, off + nh))
    img = img.resize((tw, th), Image.LANCZOS)
    page.paste(img, (x0, y0))
    ImageDraw.Draw(page).rectangle(
        [x0, y0, x1 - 1, y1 - 1], outline=FRAME, width=1
    )


def draw_lines(draw, x, y, lines, font, fill=INK, leading=None):
    """Draw lines top to bottom; return the y after the last line."""
    step = leading if leading is not None else font.size + 4
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += step
    return y


def caption(draw, x, y, text, width):
    font = serif_i(8)
    return draw_lines(draw, x, y, wrap(text, font, width), font, GREY, 11)


def kicker(draw, x, y, text):
    draw.text((x, y), text, font=sans_b(10), fill=RED)


def headline(draw, x, y, text, size, width):
    font = serif_b(size)
    return draw_lines(
        draw, x, y, wrap(text, font, width), font, INK, size + 5
    )


def story(draw, x, y, text, size, width):
    font = serif(size)
    return draw_lines(
        draw, x, y, wrap(text, font, width), font, INK, size + 4
    )


def build():
    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)

    # ---- masthead ----
    d.rectangle([20, 12, 1004, 88], fill=BOXFILL, outline=INK, width=1)
    title = "THE WORLD TODAY"
    tf = serif_b(40)
    d.text(((W - tf.getlength(title)) / 2, 26), title, font=tf, fill=INK)
    dateline = "SUNDAY, 6 DECEMBER 2026   |   INTERNATIONAL BROADSHEET EDITION"
    df = sans(13)
    d.text(((W - df.getlength(dateline)) / 2, 66), dateline, font=df, fill=INK)
    d.line([(20, 94), (1004, 94)], fill=INK, width=3)
    d.line([(20, 98), (1004, 98)], fill=INK, width=1)

    # ---- lead story: Fort Hood firing squad ----
    place_photo(page, os.path.join(HERE, "photos", "photo1.webp"),
                (20, 106, 664, 436))
    caption(d, 20, 442,
            "Soldiers in ceremonial dress stand at attention at "
            "Fort Hood.", 644)
    kicker(d, 676, 106, "UNITED STATES \u2014 FORT HOOD")
    y = headline(d, 676, 124,
                 "FIRING SQUAD AT FORT HOOD ENDS 65-YEAR PAUSE",
                 23, 328)
    y = story(d, 676, y + 14,
          "The US Army executed former Maj. Nidal Malik Hasan by firing "
          "squad on Saturday at Fort Hood, Texas, the base where he shot "
          "dead 13 people in 2009. It was the first US military execution "
          "since 1961.",
          11, 328)
    # Fact box: the "first since 1961" line, already in the story above,
    # pulled out to fill the tall right column and pin the news value.
    d.line([(676, y + 24), (1004, y + 24)], fill=INK, width=1)
    y = draw_lines(d, 676, y + 34,
                   wrap("FIRST U.S. MILITARY EXECUTION SINCE 1961",
                        serif_b(13), 328),
                   serif_b(13), INK, 18)
    d.line([(676, y + 10), (1004, y + 10)], fill=INK, width=1)
    d.line([(20, 478), (1004, 478)], fill=INK, width=2)

    # ---- row 2, left: tunnel fire in China ----
    place_photo(page, os.path.join(HERE, "photos", "photo2.webp"),
                (20, 490, 502, 620))
    caption(d, 20, 624,
            "Firefighters battle smoke at the tunnel mouth in Fujian.",
            482)
    kicker(d, 20, 648, "CHINA")
    y = headline(d, 20, 664, "TUNNEL FIRE KILLS 26 IN CHINA", 14, 482)
    story(d, 20, y + 6,
          "A truck caught fire in the Jikeng tunnel on the "
          "Shenyang\u2013Haikou expressway in Fujian around 11:50 p.m. on "
          "Friday; 26 people trapped inside were killed, state media "
          "reported on Saturday.",
          10, 482)

    # ---- row 2, right: attack on Pakistan mine ----
    place_photo(page, os.path.join(HERE, "photos", "photo3.webp"),
                (522, 490, 1004, 620))
    caption(d, 522, 624,
            "Security forces guard a mining camp in Balochistan.",
            482)
    kicker(d, 522, 648, "PAKISTAN")
    y = headline(d, 522, 664,
                 "EIGHT KILLED IN ATTACK ON PAKISTAN MINE", 14, 482)
    story(d, 522, y + 6,
          "Separatist militants attacked Barrick's Reko Diq "
          "copper-and-gold mine project in Balochistan, killing eight "
          "people \u2014 one Australian, two South Africans and five "
          "Pakistanis \u2014 and taking dozens hostage. Security forces "
          "said all seven gunmen were killed.",
          10, 482)
    d.line([(20, 772), (1004, 772)], fill=INK, width=2)

    # ---- row 3: three columns ----
    columns = [
        (20, "photos/photo4.webp",
         "An air-defence battery stands ready in the desert outside "
         "Riyadh.",
         "SAUDI ARABIA", "SAUDI COALITION ANSWERS HOUTHI THREAT",
         "The Saudi-led coalition said on Saturday it had launched a "
         "\u201cdecisive military response\u201d to Houthi attacks on Saudi "
         "territory, as the Houthis threatened sites in Riyadh."),
        (352, "photos/photo5.webp",
         "A coast guard ship fires a water cannon at sea.",
         "SOUTH CHINA SEA", "WATER CANNON IN SOUTH CHINA SEA",
         "China's coast guard said it used water cannon against a "
         "Philippine coast guard vessel that approached a Chinese "
         "research ship; Manila said the research vessel had operated "
         "inside the Philippines' exclusive economic zone without "
         "authorisation for nine days."),
        (684, "photos/photo6.webp",
         "A researcher studies encryption code on a monitor.",
         "TECHNOLOGY", "AI LABS WARN INTERNET CODES ARE WEAK",
         "OpenAI and Anthropic said in a joint statement that tests of "
         "unreleased models found weaknesses in the cryptography "
         "underlying internet security, and that they had disclosed the "
         "findings to the US government."),
    ]
    for x, photo, cap, kick, head, text in columns:
        place_photo(page, os.path.join(HERE, photo), (x, 782, x + 320, 872))
        y = caption(d, x, 876, cap, 320)
        kicker(d, x, y + 4, kick)
        y = headline(d, x, y + 20, head, 11, 320)
        story(d, x, y + 2, text, 9, 320)

    # ---- footer ----
    d.line([(20, 1008), (1004, 1008)], fill=INK, width=1)
    footer = "THE WORLD TODAY  \u00b7  SUNDAY, 6 DECEMBER 2026"
    ff = sans(9)
    d.text(((W - ff.getlength(footer)) / 2, 1012), footer, font=ff, fill=GREY)

    return page


def main():
    page = build()
    out_path = os.path.join(HERE, "entry.png")
    buf = io.BytesIO()
    page.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    kind = "PNG"
    if len(data) > LIMIT:  # photographic page: fall back to JPEG bytes
        buf = io.BytesIO()
        page.save(buf, format="JPEG", quality=90)
        data = buf.getvalue()
        kind = "JPEG"
    with open(out_path, "wb") as fh:
        fh.write(data)
    print(f"wrote {out_path}: {kind} {len(data)} bytes, {page.size[0]}x{page.size[1]}")


if __name__ == "__main__":
    main()
