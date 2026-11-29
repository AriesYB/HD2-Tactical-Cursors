"""Render the cursor pack and its preview. Requires Pillow."""
from io import BytesIO
from pathlib import Path
import math
import struct
import zipfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT / "package"
YELLOW = "#ffe81f"
AMBER = "#ffb901"
INK = "#10100b"
GLINT = "#fff7a0"
ROLES = [
    ("Arrow", "正常选择", (2, 2)),
    ("Help", "帮助选择", (2, 2)),
    ("AppStarting", "后台运行", (2, 2)),
    ("Wait", "忙碌", (16, 16)),
    ("Crosshair", "精确选择", (16, 16)),
    ("IBeam", "文本选择", (16, 16)),
    ("NWPen", "手写", (3, 28)),
    ("No", "不可用", (16, 16)),
    ("SizeNS", "垂直调整", (16, 16)),
    ("SizeWE", "水平调整", (16, 16)),
    ("SizeNWSE", "对角调整 ↘", (16, 16)),
    ("SizeNESW", "对角调整 ↙", (16, 16)),
    ("SizeAll", "移动", (16, 16)),
    ("UpArrow", "候选选择", (16, 3)),
    ("Hand", "链接选择", (11, 3)),
    ("Pin", "位置选择", (16, 28)),
    ("Person", "人员选择", (16, 16)),
]
ANIMATED = {"Wait", "AppStarting"}
FRAME_COUNT = 12
SLIDER_SIZES = tuple(range(32, 257, 16))
EXTRA_DPI_SIZE = 1280


def render(role, size, frame=0):
    scale = size * 4 / 32
    image = Image.new("RGBA", (size * 4, size * 4))
    draw = ImageDraw.Draw(image)

    def xy(points):
        return [(round(x * scale), round(y * scale)) for x, y in points]

    def poly(points, fill=YELLOW, border=True):
        points = xy(points)
        draw.polygon(points, fill)
        if border:
            draw.line(points + points[:1], fill=INK, width=round(1.8 * scale), joint="curve")

    def line(points, fill=YELLOW, width=1.3, border=False):
        points = xy(points)
        if border:
            draw.line(points, fill=INK, width=round((width + 2.5) * scale), joint="curve")
        draw.line(points, fill=fill, width=round(width * scale), joint="curve")

    def radar(x, y, radius):
        def point(angle, distance):
            angle = math.radians(angle)
            return x + math.cos(angle) * distance, y + math.sin(angle) * distance

        for index in range(FRAME_COUNT):
            age = (frame - index) % FRAME_COUNT
            shade = (GLINT, YELLOW, AMBER, "#be8a12")[min(age, 3)] if age < 4 else "#777149"
            if index == frame:
                line([point(index * 30, 2), point(index * 30, radius - 2)], "#bd8e18", 1, True)
            line([point(index * 30, radius - 2), point(index * 30, radius)], shade, 1.7, True)
        poly([(x, y-1.6), (x+1.6, y), (x, y+1.6), (x-1.6, y)], YELLOW)

    def rotated(points, angle):
        c = math.cos(math.radians(angle))
        s = math.sin(math.radians(angle))
        return [(16 + x*c - y*s, 16 + x*s + y*c) for x, y in points]

    if role in {"Arrow", "Help", "AppStarting"}:
        poly([(2, 2), (22, 16), (22, 18), (14, 18), (18, 25), (17, 28),
              (13, 29), (8, 20), (4, 25), (2, 24)])
        poly([(5, 7), (7, 9), (7, 16), (5, 19)], GLINT, False)
        poly([(10, 20), (12, 19), (16, 26), (14, 27)], AMBER, False)
        if role == "Help":
            poly([(22, 17), (28, 17), (30, 19), (30, 27), (27, 30), (21, 30),
                  (19, 28), (19, 20)], INK)
            line([(22, 21), (23, 20), (26, 20), (27, 21), (27, 22), (24.5, 24), (24.5, 25)])
            line([(24.5, 27), (24.5, 28)], GLINT)
        if role == "AppStarting":
            radar(23.5, 23.5, 5.2)
    elif role == "Wait":
        radar(16, 16, 11.5)
    elif role == "Crosshair":
        for angle in (0, 90, 180, 270):
            poly(rotated([(-2,-13), (2,-13), (2,-8), (0,-6), (-2,-8)], angle))
        line([(16, 15), (16, 17)], GLINT, 1.3, True)
    elif role == "IBeam":
        line([(11, 5), (14, 5), (16, 7), (18, 5), (21, 5)], GLINT, 1.8, True)
        line([(11, 27), (14, 27), (16, 25), (18, 27), (21, 27)], GLINT, 1.8, True)
        line([(16, 7), (16, 25)], YELLOW, 1.7, True)
    elif role == "NWPen":
        poly([(3, 28), (5, 19), (21, 3), (24, 3), (29, 8), (29, 11), (13, 27)], AMBER)
        poly([(7, 20), (20, 7), (25, 12), (12, 25)], YELLOW)
        line([(5, 26), (10, 21)], GLINT, 1.5)
    elif role == "No":
        poly([(11, 4), (21, 4), (28, 11), (28, 21), (21, 28),
              (11, 28), (4, 21), (4, 11)], "#ed694f")
        poly([(12, 8), (20, 8), (24, 12), (24, 20), (20, 24),
              (12, 24), (8, 20), (8, 12)], INK, False)
        line([(9, 9), (23, 23)], "#ed694f", 3.4)
    elif role in {"SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow"}:
        angles = {"SizeNS": (0,180), "SizeWE": (90,270), "SizeNWSE": (135,315),
                  "SizeNESW": (45,225), "SizeAll": (0,90,180,270), "UpArrow": (0,)}
        if role == "SizeAll":
            poly([(16, 11), (21, 16), (16, 21), (11, 16)], AMBER)
        elif role != "UpArrow":
            angle = angles[role][0]
            line(rotated([(0, -8), (0, 8)], angle), GLINT, 2.5, True)
        for angle in angles[role]:
            tip = [(-7,-5), (0,-13), (7,-5), (4,-5), (4,6), (-4,6), (-4,-5)] if role == "UpArrow" else [
                (-5,-7), (0,-13), (5,-7), (2,-7), (2,-3), (-2,-3), (-2,-7)]
            poly(rotated(tip, angle))
    elif role == "Hand":
        poly([(11, 3), (14, 3), (16, 5), (16, 13), (19, 12), (22, 14),
              (25, 14), (28, 17), (28, 23), (24, 29), (13, 29), (6, 20),
              (6, 17), (9, 16), (11, 18)])
        line([(13, 7), (13, 15)], GLINT, 1)
        poly([(13, 25), (25, 25), (23, 28), (15, 28)], AMBER, False)
    elif role == "Pin":
        poly([(11, 4), (21, 4), (26, 9), (26, 16), (16, 28), (6, 16), (6, 9)])
        poly([(13, 8), (19, 8), (22, 11), (22, 15), (19, 18),
              (13, 18), (10, 15), (10, 11)], INK, False)
        poly([(16, 10), (19, 13), (16, 16), (13, 13)], GLINT, False)
    elif role == "Person":
        poly([(12, 5), (20, 5), (23, 8), (23, 13), (20, 17),
              (12, 17), (9, 13), (9, 8)])
        poly([(12, 19), (20, 19), (26, 23), (26, 28), (6, 28), (6, 23)], AMBER)
        poly([(11, 9), (21, 9), (20, 13), (12, 13)], INK, False)
        line([(14, 11), (18, 11)], GLINT, 0.9)

    return image.resize((size, size), Image.Resampling.LANCZOS)


def bitmap_payload(image):
    size = image.width
    image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    rgba = image.tobytes("raw", "BGRA")
    stride = ((size + 31) // 32) * 4
    mask = bytearray(stride * size)
    for i, alpha in enumerate(image.getchannel("A").tobytes()):
        if alpha == 0:
            row, col = divmod(i, size)
            mask[row * stride + col // 8] |= 0x80 >> (col % 8)
    dib = struct.pack("<IiiHH6I", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    return dib + rgba + mask


def cursor(role, hotspot, sizes, frame=0, png_only=False):
    header = struct.pack("<3H", 0, 2, len(sizes))
    directory = b""
    images = b""
    for size in sizes:
        image = render(role, size, frame)
        if size >= 96 or png_only:
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            payload = buffer.getvalue()
        else:
            payload = bitmap_payload(image)
        x, y = (round(point * size / 32) for point in hotspot)
        offset = len(header) + 16 * len(sizes) + len(images)
        # Windows reads the actual dimensions from the PNG for an extended-size entry.
        entry_size = size if size < 256 else 0
        directory += struct.pack("<4B2H2I", entry_size, entry_size, 0, 0, x, y, len(payload), offset)
        images += payload
    return header + directory + images


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")


def animation(role, hotspot, sizes):
    header = struct.pack("<9I", 36, FRAME_COUNT, FRAME_COUNT, 0, 0, 0, 0, 5, 1)
    frames = b"".join(chunk(b"icon", cursor(role, hotspot, sizes, frame, png_only=True))
                      for frame in range(FRAME_COUNT))
    return chunk(b"RIFF", b"ACON" + chunk(b"anih", header) + chunk(b"LIST", b"fram" + frames))


def preview():
    width, height = 1200, 860
    image = Image.new("RGBA", (width, height), "#0c0c09")
    d = ImageDraw.Draw(image)
    for x in range(0, width, 28):
        d.line((x, 0, x, height), fill="#171710")
    for y in range(0, height, 28):
        d.line((0, y, width, y), fill="#171710")
    fonts = Path("C:/Windows/Fonts")
    title = ImageFont.truetype(str(fonts / "msyhbd.ttc"), 60)
    label = ImageFont.truetype(str(fonts / "msyh.ttc"), 20)
    mono = ImageFont.truetype(str(fonts / "consola.ttf"), 16)
    small = ImageFont.truetype(str(fonts / "consola.ttf"), 14)
    d.rectangle((52, 40, 1139, 47), "#201d0a")
    for x in range(52, 1110, 19):
        d.polygon([(x,47),(x+8,40),(x+15,40),(x+7,47)], fill=YELLOW)
    d.text((55, 77), "HD2 LOADOUT  /  WINDOWS CURSOR PACK", font=mono, fill=YELLOW)
    d.text((52, 109), "战术终端指针", font=title, fill="#f2eed9")
    d.text((57, 196), "17 种系统状态   /   2 个雷达动画", font=label, fill="#b5b19b")
    for index, shade in enumerate(("#f0ebda", "#343322", "#171711")):
        x = 908 + 80 * index
        d.rectangle((x, 98, x + 70, 169), shade, outline="#55503a")
        image.alpha_composite(render("Arrow", 32), (x+20, 118))
    d.text((908, 187), "32 PX / LIGHT TO DARK", font=small, fill="#aaa588")
    for index, (role, name, _) in enumerate(ROLES):
        row, column = divmod(index, 6)
        x, y = 52 + column * 184, 255 + row * 178
        base = "#1d1c13" if role in ANIMATED else "#15150f"
        d.polygon([(x,y),(x+151,y),(x+170,y+19),(x+170,y+163),(x+13,y+163),
                   (x,y+150)], fill=base, outline="#4c4223" if role in ANIMATED else "#343223")
        if role in ANIMATED:
            d.line((x+1, y+1, x+41, y+1), fill=YELLOW, width=2)
        image.alpha_composite(render(role, 64, 2), (x+53, y+20))
        d.text((x+85, y+97), name, font=label, anchor="mt", fill="#eee9d8")
        d.text((x+85, y+132), role.upper(), font=small, anchor="mt", fill="#b6a96d")
    d.line((53, 806, 1140, 806), fill="#403d28")
    d.text((53, 820), "HD2 LOADOUT  /  TACTICAL CURSORS", font=mono, fill="#b6a96d")
    image.convert("RGB").save(ROOT / "preview.png", optimize=True)


def hd_preview():
    image = Image.new("RGBA", (900, 410), "#0c0c09")
    draw = ImageDraw.Draw(image)
    font_path = "C:/Windows/Fonts/msyhbd.ttc"
    title = ImageFont.truetype(font_path, 30)
    label = ImageFont.truetype(font_path, 18)
    draw.text((40, 26), "最大档  /  256 × 256", font=title, fill="#f2eed9")
    samples = [
        ("旧版 64 px 放大", render("Arrow", 64).resize((256, 256), Image.Resampling.BILINEAR)),
        ("高清版 256 px 原生", render("Arrow", 256)),
        ("雷达动画 256 px 原生", render("Wait", 256, 2)),
    ]
    for index, (caption, sample) in enumerate(samples):
        x = 40 + index * 282
        draw.rectangle((x, 87, x+255, 342), "#1c1c14", outline="#3d3d2a")
        image.alpha_composite(sample, (x, 87))
        draw.text((x, 363), caption, font=label, fill=YELLOW)
    image.convert("RGB").save(ROOT / "preview-hd.png", optimize=True)


def build():
    target = PACKAGE / "Cursors"
    target.mkdir(exist_ok=True)
    extra = target / "ExtraHiDPI"
    extra.mkdir(exist_ok=True)
    for role, _, hotspot in ROLES:
        if role in ANIMATED:
            (target / f"{role}.ani").write_bytes(animation(role, hotspot, (256,)))
            (extra / f"{role}.ani").write_bytes(animation(role, hotspot, (EXTRA_DPI_SIZE,)))
        else:
            (target / f"{role}.cur").write_bytes(cursor(role, hotspot, SLIDER_SIZES))
            (extra / f"{role}.cur").write_bytes(cursor(role, hotspot, (EXTRA_DPI_SIZE,)))
    preview()
    hd_preview()
    package_zip()


def package_zip():
    with zipfile.ZipFile(ROOT / "HD2 Tactical Cursors.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(PACKAGE))
        archive.write(ROOT / "preview.png", "preview.png")
        archive.write(ROOT / "preview-hd.png", "preview-hd.png")


if __name__ == "__main__":
    build()
