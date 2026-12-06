"""Мәтіндік лог файлын терминал стиліндегі PNG-ге айналдырады (есепке скриншот ретінде)."""
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]
WIDTH_CHARS = 118
MAX_LINES = 46


def load_font(size):
    for path in FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(src, dst, title):
    raw = open(src, encoding="utf-8", errors="replace").read().expandtabs(4)
    lines = []
    for ln in raw.rstrip("\n").split("\n"):
        lines.extend(textwrap.wrap(ln, WIDTH_CHARS, replace_whitespace=False,
                                   drop_whitespace=False) or [""])
    if len(lines) > MAX_LINES:
        head = lines[: MAX_LINES // 2]
        tail = lines[-(MAX_LINES // 2):]
        lines = head + ["  ... (%d жол қысқартылды) ..." % (len(lines) - len(head) - len(tail))] + tail
    font = load_font(15)
    lh = 20
    w, bar = 1280, 34
    h = bar + 14 + lh * len(lines) + 14
    img = Image.new("RGB", (w, h), (30, 30, 30))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, bar], fill=(50, 50, 52))
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([14 + i * 22, 10, 26 + i * 22, 22], fill=col)
    d.text((100, 8), title, fill=(200, 200, 200), font=load_font(14))
    y = bar + 12
    for ln in lines:
        color = (212, 212, 212)
        if ln.startswith("$ ") or ln.startswith("[") and "] " in ln[:12]:
            color = (156, 220, 254)
        if "ERROR" in ln or "FAIL" in ln or "ҚАТЕ" in ln:
            color = (244, 135, 113)
        elif "PASS" in ln or " passed" in ln or "OK" == ln.strip():
            color = (137, 209, 133)
        d.text((16, y), ln, fill=color, font=font)
        y += lh
    img.save(dst)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "terminal")
