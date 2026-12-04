#!/usr/bin/env python3
"""Build the 1024x1024 news poster from news.json."""

import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont


WIDTH = HEIGHT = 1024
MARGIN = 48
CONTENT_W = WIDTH - 2 * MARGIN

BG = "#0B1220"
PANEL = "#141F36"
BORDER = "#26355A"
TEXT = "#F5F7FA"
MUTED = "#A9B6CC"
RED = "#E5484D"

ACCENTS = {
    "UKRAINE WAR": "#E5484D",
    "US POLITICS": "#4C9AFF",
    "TECHNOLOGY": "#9E8CFC",
    "CLIMATE": "#3FB68B",
    "MARKETS": "#F5A524",
    "INDIA": "#2DD4BF",
}

BOLD_CANDIDATES = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
REGULAR_CANDIDATES = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def resolve_font(candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[-1]


BOLD_PATH = resolve_font(BOLD_CANDIDATES)
REGULAR_PATH = resolve_font(REGULAR_CANDIDATES)


def rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def mix(color_a, color_b, amount):
    a, b = rgb(color_a), rgb(color_b)
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def font(size, bold=False):
    return ImageFont.truetype(BOLD_PATH if bold else REGULAR_PATH, size)


def wrap_text(draw, text, text_font, max_width):
    words = text.split()
    lines = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if not line or draw.textlength(candidate, font=text_font) <= max_width:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


class TextBlock:
    def __init__(self, text_font, lines, line_step, bbox):
        self.font = text_font
        self.lines = lines
        self.line_step = line_step
        self.bbox = bbox
        self.height = (len(lines) - 1) * line_step + bbox[3] - bbox[1]

    @property
    def width(self):
        return max(self.bbox[2] - self.bbox[0], 0)


def fit_text(draw, text, bold, initial_size, max_width, max_height,
             max_lines, min_size=10):
    for size in range(initial_size, min_size - 1, -1):
        text_font = font(size, bold)
        lines = wrap_text(draw, text, text_font, max_width)
        if len(lines) > max_lines:
            continue
        bbox = text_font.getbbox("Ag")
        line_step = max(bbox[3] + 2, round(size * 1.12))
        block = TextBlock(text_font, lines, line_step, bbox)
        if (len(lines) - 1) * line_step + bbox[3] <= max_height:
            return block
    raise ValueError(f"Text does not fit: {text!r}")


def draw_block(draw, x, y, block, fill):
    for index, line in enumerate(block.lines):
        draw.text((x, y + index * block.line_step), line,
                  font=block.font, fill=fill)


def tracked_width(draw, text, text_font, tracking):
    return sum(draw.textlength(char, font=text_font) for char in text) + tracking * (len(text) - 1)


def draw_tracked(draw, x, y, text, text_font, fill, tracking):
    for char in text:
        draw.text((x, y), char, font=text_font, fill=fill)
        x += draw.textlength(char, font=text_font) + tracking


def draw_panel(draw, box, fill=PANEL, outline=BORDER, radius=10):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def draw_icon(draw, kind, x, y, size, accent):
    s = size

    if kind == "burst":
        center_x, center_y = x + s * 0.57, y + s * 0.38
        outer, inner = s * 0.25, s * 0.105
        points = []
        for index in range(20):
            angle = -math.pi / 2 + index * math.pi / 10
            radius = outer if index % 2 == 0 else inner
            points.append((center_x + math.cos(angle) * radius,
                           center_y + math.sin(angle) * radius))
        draw.polygon(points, fill="#F5A524")
        inner_points = []
        for index in range(20):
            angle = -math.pi / 2 + index * math.pi / 10
            radius = outer * 0.55 if index % 2 == 0 else inner * 0.58
            inner_points.append((center_x + math.cos(angle) * radius,
                                 center_y + math.sin(angle) * radius))
        draw.polygon(inner_points, fill="#FFD166")

        base = y + s * 0.88
        buildings = (
            (0.10, 0.14, 0.34), (0.25, 0.16, 0.50), (0.42, 0.15, 0.42),
            (0.58, 0.16, 0.57), (0.75, 0.15, 0.38),
        )
        for fx, fw, fh in buildings:
            draw.rectangle((x + s * fx, base - s * fh,
                            x + s * (fx + fw), base), fill="#521D26")
            for row in range(2):
                for column in range(2):
                    wx = x + s * (fx + 0.035 + column * 0.065)
                    wy = base - s * (fh - 0.07 - row * 0.105)
                    draw.rectangle((wx, wy, wx + s * 0.028, wy + s * 0.035),
                                   fill="#F5A524")
        draw.line((x + s * 0.07, base, x + s * 0.93, base),
                  fill=accent, width=max(2, round(s * 0.025)))

    elif kind == "document":
        left, top, right, bottom = x + s * 0.22, y + s * 0.15, x + s * 0.78, y + s * 0.84
        fold_x, fold_y = x + s * 0.63, y + s * 0.32
        draw.polygon(((left, top), (fold_x, top), (right, fold_y),
                      (right, bottom), (left, bottom)), fill="#E9EEF8")
        draw.polygon(((fold_x, top), (fold_x, fold_y), (right, fold_y)),
                     fill="#B8C4D9")
        for index in range(3):
            line_y = y + s * (0.47 + index * 0.105)
            draw.rectangle((x + s * 0.31, line_y, x + s * 0.69, line_y + max(2, s * 0.025)),
                           fill=PANEL)
        seal_x, seal_y, radius = x + s * 0.66, y + s * 0.76, s * 0.055
        draw.ellipse((seal_x - radius, seal_y - radius, seal_x + radius, seal_y + radius),
                     fill=accent)

    elif kind == "chip":
        width = max(2, round(s * 0.035))
        draw.rectangle((x + s * 0.27, y + s * 0.27, x + s * 0.73, y + s * 0.73),
                       outline=accent, width=width)
        draw.rectangle((x + s * 0.39, y + s * 0.39, x + s * 0.61, y + s * 0.61),
                       fill=accent)
        for fraction in (0.34, 0.44, 0.56, 0.66):
            offset = y + s * fraction
            draw.line((x + s * 0.13, offset, x + s * 0.27, offset), fill=accent, width=width)
            draw.line((x + s * 0.73, offset, x + s * 0.87, offset), fill=accent, width=width)
            offset = x + s * fraction
            draw.line((offset, y + s * 0.13, offset, y + s * 0.27), fill=accent, width=width)
            draw.line((offset, y + s * 0.73, offset, y + s * 0.87), fill=accent, width=width)

    elif kind == "thermometer":
        tube_left, tube_top = x + s * 0.19, y + s * 0.13
        tube_right, tube_bottom = x + s * 0.31, y + s * 0.66
        draw.rounded_rectangle((tube_left, tube_top, tube_right, tube_bottom),
                               radius=s * 0.06, fill=accent)
        bulb_x, bulb_y, bulb_r = x + s * 0.25, y + s * 0.74, s * 0.12
        draw.ellipse((bulb_x - bulb_r, bulb_y - bulb_r,
                      bulb_x + bulb_r, bulb_y + bulb_r), fill=accent)
        draw.rounded_rectangle((x + s * 0.235, y + s * 0.20, x + s * 0.265, y + s * 0.63),
                               radius=s * 0.015, fill="#D8FFF3")
        for index in range(4):
            tick_y = y + s * (0.24 + index * 0.105)
            draw.line((x + s * 0.33, tick_y, x + s * 0.39, tick_y),
                      fill=accent, width=max(1, round(s * 0.02)))

        sun_x, sun_y, sun_r = x + s * 0.71, y + s * 0.31, s * 0.105
        draw.ellipse((sun_x - sun_r, sun_y - sun_r,
                      sun_x + sun_r, sun_y + sun_r), fill="#F5A524")
        for index in range(8):
            angle = index * math.pi / 4
            draw.line((sun_x + math.cos(angle) * s * 0.15,
                       sun_y + math.sin(angle) * s * 0.15,
                       sun_x + math.cos(angle) * s * 0.23,
                       sun_y + math.sin(angle) * s * 0.23),
                      fill=accent, width=max(2, round(s * 0.025)))

    elif kind == "coin":
        center_x, center_y, radius = x + s * 0.44, y + s * 0.48, s * 0.27
        draw.ellipse((center_x - radius, center_y - radius,
                      center_x + radius, center_y + radius),
                     fill=mix(PANEL, accent, 0.18), outline=accent,
                     width=max(2, round(s * 0.04)))
        letter_font = font(max(10, round(s * 0.34)), True)
        draw.text((center_x, center_y), "B", font=letter_font,
                  fill=accent, anchor="mm")
        arrow_x = x + s * 0.61
        draw.line((arrow_x, y + s * 0.55, arrow_x, y + s * 0.64),
                  fill=RED, width=max(2, round(s * 0.04)))
        draw.polygon(((arrow_x, y + s * 0.685),
                      (arrow_x - s * 0.045, y + s * 0.63),
                      (arrow_x + s * 0.045, y + s * 0.63)), fill=RED)

    elif kind == "dome":
        draw.pieslice((x + s * 0.20, y + s * 0.16, x + s * 0.80, y + s * 0.76),
                      180, 360, fill=accent)
        draw.rectangle((x + s * 0.17, y + s * 0.45, x + s * 0.83, y + s * 0.54),
                       fill=mix(accent, "#FFFFFF", 0.24))
        for fraction in (0.29, 0.46, 0.63):
            draw.rectangle((x + s * fraction, y + s * 0.55,
                            x + s * (fraction + 0.075), y + s * 0.78),
                           fill=accent)
        draw.rectangle((x + s * 0.18, y + s * 0.80, x + s * 0.82, y + s * 0.87),
                       fill=accent)


def icon_tile(draw, x, y, size, accent, kind):
    draw.rounded_rectangle((x, y, x + size, y + size), radius=8,
                           fill=mix(PANEL, accent, 0.18),
                           outline=mix(PANEL, accent, 0.46), width=2)
    inset = size * 0.09
    draw_icon(draw, kind, x + inset, y + inset, size - 2 * inset, accent)


def draw_tag(draw, x, y, text, accent, width, size=21):
    block = fit_text(draw, text, True, size, width, 34, 1, 12)
    draw_block(draw, x, y, block, accent)
    return block


def draw_lead(draw, story):
    x, y, w, h = MARGIN, 163, CONTENT_W, 210
    panel_w = 184
    draw_panel(draw, (x, y, x + panel_w, y + h), fill="#2A1218",
               outline=mix("#2A1218", RED, 0.45), radius=12)
    icon_size = 142
    draw_icon(draw, story["icon"], x + (panel_w - icon_size) / 2,
              y + (h - icon_size) / 2, icon_size, RED)

    text_x = x + panel_w + 12
    text_w = WIDTH - MARGIN - text_x
    accent = ACCENTS[story["tag"]]
    cursor = y + 16
    tag = draw_tag(draw, text_x, cursor, story["tag"], accent, text_w, 24)
    cursor += tag.height + 4
    headline = fit_text(draw, story["headline"], True, 54, text_w, 120, 2)
    draw_block(draw, text_x, cursor, headline, TEXT)
    cursor += headline.height + 5
    remaining = y + h - 16 - cursor
    sub = fit_text(draw, story["sub"], False, 27, text_w, remaining, 2)
    draw_block(draw, text_x, cursor, sub, MUTED)


def draw_grid_story(draw, story, x, y, w, h):
    accent = ACCENTS[story["tag"]]
    draw_panel(draw, (x, y, x + w, y + h), radius=10)
    tile_size = 76
    icon_x, icon_y = x + 12, y + 12
    icon_tile(draw, icon_x, icon_y, tile_size, accent, story["icon"])

    text_x = icon_x + tile_size + 12
    text_w = x + w - 12 - text_x
    cursor = y + 10
    tag = draw_tag(draw, text_x, cursor, story["tag"], accent, text_w, 21)
    cursor += tag.height + 3
    headline = fit_text(draw, story["headline"], True, 34, text_w, 76, 2)
    draw_block(draw, text_x, cursor, headline, TEXT)
    cursor += headline.height + 3
    remaining = y + h - 10 - cursor
    sub = fit_text(draw, story["sub"], False, 23, text_w, remaining, 2)
    draw_block(draw, text_x, cursor, sub, MUTED)


def draw_wide(draw, story):
    x, y, w, h = MARGIN, 749, CONTENT_W, 135
    accent = ACCENTS[story["tag"]]
    draw_panel(draw, (x, y, x + w, y + h), radius=10)
    tile_size = 76
    icon_x, icon_y = x + 12, y + 12
    icon_tile(draw, icon_x, icon_y, tile_size, accent, story["icon"])

    text_x = icon_x + tile_size + 16
    text_w = x + w - 12 - text_x
    cursor = y + 10
    tag = draw_tag(draw, text_x, cursor, story["tag"], accent, text_w, 21)
    cursor += tag.height + 3
    headline = fit_text(draw, story["headline"], True, 34, text_w, 76, 2)
    draw_block(draw, text_x, cursor, headline, TEXT)
    cursor += headline.height + 3
    remaining = y + h - 10 - cursor
    sub = fit_text(draw, story["sub"], False, 24, text_w, remaining, 1)
    draw_block(draw, text_x, cursor, sub, MUTED)


def draw_ticker(draw, ticker):
    x, y, w, h = MARGIN, 894, CONTENT_W, 78
    draw_panel(draw, (x, y, x + w, y + h), radius=10)
    inner_x = x + 12
    label = fit_text(draw, ticker["label"], True, 24, w - 24, 30, 1)
    draw_block(draw, inner_x, y + 8, label, RED)
    items = " • ".join(ticker["items"])
    item_y = y + 8 + label.height + 3
    item_block = fit_text(draw, items, False, 23, w - 24, y + h - 7 - item_y, 2)
    draw_block(draw, inner_x, item_y, item_block, MUTED)


def render(news):
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    kicker_font = font(30, True)
    draw_tracked(draw, MARGIN, 18, news["kicker"], kicker_font, MUTED, 4)

    weekday_font = font(46, True)
    weekday_width = draw.textlength(news["weekday"], font=weekday_font)
    draw.text((WIDTH - MARGIN - weekday_width, 12), news["weekday"],
              font=weekday_font, fill=RED)

    dateline = fit_text(draw, news["dateline"], True, 104, CONTENT_W, 115, 1)
    draw_block(draw, MARGIN, 46, dateline, TEXT)
    draw.rectangle((MARGIN, 148, WIDTH - MARGIN, 151), fill=RED)

    draw_lead(draw, news["lead"])

    gap = 12
    cell_w = (CONTENT_W - gap) // 2
    cell_h = 170
    grid_y = 385
    for index, story in enumerate(news["grid"]):
        column, row = index % 2, index // 2
        cell_x = MARGIN + column * (cell_w + gap)
        cell_y = grid_y + row * (cell_h + gap)
        draw_grid_story(draw, story, cell_x, cell_y, cell_w, cell_h)

    draw_wide(draw, news["wide"])
    draw_ticker(draw, news["ticker"])

    footer = fit_text(draw, news["footer"], False, 20, CONTENT_W, 24, 1, 10)
    draw_block(draw, MARGIN, 982, footer, MUTED)
    return image


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    news_path = os.path.join(base, "news.json")
    output_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(base, "entry.png")
    with open(news_path, "r", encoding="utf-8") as handle:
        news = json.load(handle)
    image = render(news)
    image.save(output_path, format="PNG", optimize=True)


if __name__ == "__main__":
    main()
