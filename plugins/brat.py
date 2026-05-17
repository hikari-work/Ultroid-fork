# Ultroid - UserBot
# Copyright (C) 2021-2026 TeamUltroid
#
# This file is a part of < https://github.com/hikari-work/Ultroid-fork/ >
# PLease read the GNU Affero General Public License in
# <https://www.github.com/TeamUltroid/Ultroid/blob/main/LICENSE/>.

import io
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import eor, get_help, ultroid_cmd

__doc__ = get_help("help_brat")

FONT_PATH = "resources/fonts/arial_narrow.ttf"
CANVAS = 512
PADDING = 28
PADDING_Y = 12
BLUR_RADIUS = 3.5
MIN_FONT = 14
MAX_FONT = 360


def _wrap(draw, words, font, max_width):
    lines, line = [], []
    for w in words:
        trial = (" ".join(line + [w])) if line else w
        if draw.textlength(trial, font=font) <= max_width:
            line.append(w)
        else:
            if line:
                lines.append(line)
            line = [w]
    if line:
        lines.append(line)
    return lines


def _fits(draw, text, font, box_w, box_h):
    words = text.split()
    if not words:
        return False, []
    for w in words:
        if draw.textlength(w, font=font) > box_w:
            return False, []
    lines = _wrap(draw, words, font, box_w)
    ascent, descent = font.getmetrics()
    line_h = int((ascent + descent) * 0.95)
    total_h = line_h * len(lines)
    return total_h <= box_h, lines


def _best_fit(text, box_w, box_h):
    probe = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(probe)
    lo, hi, best, best_lines = MIN_FONT, MAX_FONT, MIN_FONT, []
    while lo <= hi:
        mid = (lo + hi) // 2
        font = ImageFont.truetype(FONT_PATH, mid)
        ok, lines = _fits(draw, text, font, box_w, box_h)
        if ok:
            best, best_lines = mid, lines
            lo = mid + 1
        else:
            hi = mid - 1
    return best, best_lines


def _draw_justified_line(draw, words, font, x, y, width):
    if len(words) == 1:
        draw.text((x, y), words[0], font=font, fill="black")
        return
    word_widths = [draw.textlength(w, font=font) for w in words]
    total_word_w = sum(word_widths)
    gaps = len(words) - 1
    space = (width - total_word_w) / gaps
    cx = x
    for i, w in enumerate(words):
        draw.text((cx, y), w, font=font, fill="black")
        cx += word_widths[i] + space


def render_brat(text: str) -> bytes:
    text = text.strip() or "brat"
    box_w = CANVAS - 2 * PADDING
    box_h = CANVAS - 2 * PADDING_Y

    size, lines = _best_fit(text, box_w, box_h)
    font = ImageFont.truetype(FONT_PATH, size)

    img = Image.new("RGB", (CANVAS, CANVAS), "white")
    draw = ImageDraw.Draw(img)

    ascent, descent = font.getmetrics()
    line_h = int((ascent + descent) * 0.95)
    total_h = line_h * len(lines)
    y = PADDING_Y + (box_h - total_h) // 2

    for words in lines:
        _draw_justified_line(draw, words, font, PADDING, y, box_w)
        y += line_h

    img = img.filter(ImageFilter.GaussianBlur(radius=BLUR_RADIUS))

    buf = io.BytesIO()
    buf.name = "brat.webp"
    img.save(buf, format="WEBP", quality=95, method=6)
    buf.seek(0)
    return buf


@ultroid_cmd(pattern="brat( (.*)|$)")
async def _(e):
    arg = e.pattern_match.group(1).strip()
    reply = await e.get_reply_message()
    text = arg or (reply.message if reply and reply.message else "")
    if not text:
        return await eor(e, "`Give me text. Usage: .brat <text>`", time=5)
    if not os.path.exists(FONT_PATH):
        return await eor(e, "`Font file missing: resources/fonts/arial_narrow.ttf`", time=5)
    msg = await e.eor("`Generating brat sticker...`")
    try:
        buf = render_brat(text)
        await e.client.send_file(
            e.chat_id,
            buf,
            force_document=False,
            reply_to=reply.id if reply else None,
        )
        await msg.delete()
    except Exception as err:
        await msg.edit(f"`Error: {err}`")
