"""Мәтіндік лог файлын Ubuntu (GNOME Terminal) стиліндегі PNG-ге айналдырады.

Іске қосу: python ci/term.py <лог.txt> <сурет.png> [тақырып]
Командалар "$ " белгісімен басталатын жолдар промптқа айналады:
kutumova@ubuntu:~/devops-sozh15-autoservice$ <команда>
(промпттағы пайдаланушы аты — kutumova).
"""
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]
BOLD_FONTS = [f.replace("Mono.ttf", "Mono-Bold.ttf").replace("Mono-Regular", "Mono-Bold")
              for f in FONTS]
WIDTH_CHARS = 118
MAX_LINES = 46
USER, PATH = "kutumova@ubuntu", "~/devops-sozh15-autoservice"

BG = (48, 10, 36)          # Ubuntu "aubergine"
BAR = (60, 59, 55)
FG = (238, 238, 236)
GREEN = (138, 226, 52)
BLUE = (114, 159, 207)
RED = (239, 41, 41)
DIM = (186, 189, 182)


def font(paths, size):
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(src, dst, title=None):
    raw = open(src, encoding="utf-8", errors="replace").read().expandtabs(4)
    raw = raw.replace("/home/runner/work/devops-sozh15-autoservice/devops-sozh15-autoservice", "/home/kutumova/devops-sozh15-autoservice").replace("runner@", "kutumova@")
    lines = []
    for ln in raw.rstrip("\n").split("\n"):
        if ln.startswith("$ "):
            lines.append(ln)  # промпт жолын бөлмейміз
            continue
        lines.extend(textwrap.wrap(ln, WIDTH_CHARS, replace_whitespace=False,
                                   drop_whitespace=False) or [""])
    if len(lines) > MAX_LINES:
        head, tail = lines[: MAX_LINES // 2], lines[-(MAX_LINES // 2):]
        skipped = len(lines) - len(head) - len(tail)
        lines = head + ["  ... (%d жол қысқартылды) ..." % skipped] + tail

    f, fb = font(FONTS, 15), font(BOLD_FONTS, 15)
    lh, w, bar = 20, 1280, 36
    h = bar + 14 + lh * len(lines) + 14
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)

    # Ubuntu терезесінің тақырып жолағы
    d.rectangle([0, 0, w, bar], fill=BAR)
    ttl = "%s: %s" % (USER, PATH)
    d.text((w / 2, 9), ttl, fill=(223, 219, 210), font=font(FONTS, 14), anchor="ma")
    for i, (cx, col) in enumerate(((w - 84, (110, 108, 104)), (w - 54, (110, 108, 104)),
                                   (w - 24, (233, 84, 32)))):
        d.ellipse([cx - 11, 7, cx + 11, 29], fill=col)
    d.line([w - 90, 24, w - 78, 24], fill=(235, 235, 235), width=2)             # _
    d.rectangle([w - 60, 14, w - 48, 24], outline=(235, 235, 235), width=2)     # □
    d.line([w - 29, 13, w - 19, 23], fill=(255, 255, 255), width=2)             # x
    d.line([w - 29, 23, w - 19, 13], fill=(255, 255, 255), width=2)

    y = bar + 12
    for ln in lines:
        x = 16
        if ln.startswith("$ "):
            d.text((x, y), USER, fill=GREEN, font=fb)
            x += d.textlength(USER, font=fb)
            d.text((x, y), ":", fill=FG, font=f)
            x += d.textlength(":", font=f)
            d.text((x, y), PATH, fill=BLUE, font=fb)
            x += d.textlength(PATH, font=fb)
            d.text((x, y), "$ ", fill=FG, font=f)
            x += d.textlength("$ ", font=f)
            d.text((x, y), ln[2:], fill=FG, font=f)
        else:
            color = FG
            if "ERROR" in ln or "FAIL" in ln or "ҚАТЕ" in ln:
                color = RED
            elif "PASS" in ln or " passed" in ln or "PASSED" in ln:
                color = GREEN
            elif ln.lstrip().startswith("#") or ln.startswith("["):
                color = DIM if ln.lstrip().startswith("#") else FG
            d.text((x, y), ln, fill=color, font=f)
        y += lh
    # промпт курсоры
    d.text((16, y - 4), "", fill=FG, font=f)
    img.save(dst)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
