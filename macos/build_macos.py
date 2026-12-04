"""Build the Mousecape (.cape) package from the existing HD2 Tactical Cursors renderer.

只复用仓库根目录 build.py 中已有的矢量渲染（不新增/重画素材），把同样的
光标打包成 macOS Mousecape 可导入的 .cape 文件（cape 格式 v2.0，单文件 plist）。

用法（在仓库根目录或本目录执行均可，需要 Pillow）：
    python macos/build_macos.py            # 生成标准版与 Tahoe 版 .cape + 逐帧 PNG 对照
    python macos/build_macos.py --zip      # 额外打包可直接传输到 Mac 的 zip
    python macos/build_macos.py --reverse  # 翻转动画帧序（默认帧 0 在顶部，
                                           # 若 Mac 实机播放方向相反时使用）
    python macos/build_macos.py --verify   # 只做结构校验，不生成文件

格式依据（上游实测核对）：
  - Mousecape master mousecloak/MCDefs.m: cape 顶层键与光标键名、
    MCCursorParserVersion = 2.0；mousecloak/apply.m: 帧数必须在 1..24。
  - Mousecape 自带 com.maxrudberg.svanslosbluehazard.cape（v2.0 样例）：
    Representations 为 PNG 数组，每张 PNG 是所有帧竖向拼接的 sprite sheet，
    1x/2x/5x/10x 多档由 pixelsWide / PointsWide 推断。
  - capeify（Mousecape issue #235 推荐的转换器）与 Mousecape 编辑器
    composeRepresentationWithFrames 的合成结果一致：帧 0 位于 sprite sheet 顶部。
  - 热点与 Windows .cur/.ani 同为“左上角原点、点单位”，直接按比例换算。
"""
from __future__ import annotations

import argparse
import plistlib
import sys
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  复用既有渲染器与角色表

BASE_POINTS = 32          # macOS 光标标准名义尺寸（点）
SCALES = (1, 2)           # 1x 与 2x（Retina）；Mousecape 另支持 5x/10x
ANIMATION_JIFFIES = 5    # 与 build.py 生成 .ani 时的 anih 速率一致（5/60 秒每帧）
STATIC_DURATION = 1.0

CAPE_NAME = "HD2 Tactical Cursors"
CAPE_IDENTIFIER = "local.hd2.tactical-cursors"
CAPE_AUTHOR = "HD2 Tactical Cursors"
CAPE_VARIANTS = {
    False: (CAPE_NAME, CAPE_IDENTIFIER),
    True: (f"{CAPE_NAME} - Tahoe", f"{CAPE_IDENTIFIER}.tahoe"),
}

# Windows 角色 -> macOS 光标标识符（cursorNameMap 中真实存在的键）。
# 主体映射与 capeify 的 win2mac_cur 表一致；ArrowCtx / coregraphics.Move 为
# 追加的近似覆盖（帮助箭头、四向移动），在说明文档中单独标注。
ROLE_TO_MAC = {
    "Arrow": [("com.apple.coregraphics.Arrow", "系统主箭头")],
    "Help": [
        ("com.apple.cursor.40", "帮助"),
        ("com.apple.coregraphics.ArrowCtx", "上下文菜单箭头（近似复用帮助箭头）"),
    ],
    "AppStarting": [("com.apple.cursor.4", "繁忙（应用启动）")],
    "Wait": [("com.apple.coregraphics.Wait", "系统等待（表盘/沙漏位）")],
    "Crosshair": [
        ("com.apple.cursor.7", "精确选择（十字）"),
        ("com.apple.cursor.8", "精确选择 2"),
    ],
    "IBeam": [("com.apple.coregraphics.IBeam", "文本输入")],
    "No": [("com.apple.cursor.3", "禁止/不可用")],
    "SizeNS": [
        ("com.apple.cursor.23", "上下调整"),
        ("com.apple.cursor.21", "向上调整"),
        ("com.apple.cursor.22", "向下调整"),
        ("com.apple.cursor.32", "窗口上下一组"),
        ("com.apple.cursor.31", "窗口上缘"),
        ("com.apple.cursor.36", "窗口下缘"),
    ],
    "SizeWE": [
        ("com.apple.cursor.19", "左右调整"),
        ("com.apple.cursor.17", "向左调整"),
        ("com.apple.cursor.18", "向右调整"),
        ("com.apple.cursor.28", "窗口左右一组"),
        ("com.apple.cursor.27", "窗口右缘"),
        ("com.apple.cursor.38", "窗口左缘"),
    ],
    "SizeNWSE": [
        ("com.apple.cursor.34", "对角调整 ↘（窗口 NW-SE 一组）"),
        ("com.apple.cursor.33", "窗口左上缘"),
        ("com.apple.cursor.35", "窗口右下缘"),
    ],
    "SizeNESW": [
        ("com.apple.cursor.30", "对角调整 ↙（窗口 NE-SW 一组）"),
        ("com.apple.cursor.29", "窗口右上缘"),
        ("com.apple.cursor.37", "窗口左下缘"),
    ],
    "SizeAll": [
        ("com.apple.cursor.39", "移动（四方箭头）"),
        ("com.apple.coregraphics.Move", "拖拽移动（近似复用）"),
    ],
    "Hand": [("com.apple.cursor.13", "链接/点按手势")],
    # NWPen / UpArrow / Pin / Person 在 macOS 无对应光标，按任务要求不重画、不映射。
}

# Tahoe 额外使用 ArrowS 和 IBeamS（Mousecape issue #287）。兼容项仅随独立
# Tahoe 版交付，避免旧系统应用时因某个标识符注册失败而中断整套光标替换。
# 张手、抓取、单元格和上下文菜单沿用现有角色图案，分别近似对应交互含义。
IBEAM = "com.apple.coregraphics.IBeam"
HORIZONTAL_IBEAM = "com.apple.cursor.26"
TAHOE_ALIASES = {
    "com.apple.coregraphics.ArrowS": "com.apple.coregraphics.Arrow",
    "com.apple.coregraphics.IBeamS": IBEAM,
    "com.apple.coregraphics.IBeamXOR": IBEAM,
    "com.apple.cursor.11": "com.apple.coregraphics.Move",
    "com.apple.cursor.12": "com.apple.cursor.13",
    "com.apple.cursor.20": "com.apple.cursor.7",
    "com.apple.cursor.24": "com.apple.coregraphics.ArrowCtx",
    "com.apple.cursor.41": "com.apple.cursor.7",
}

# Mousecape MCDefs.m cursorMap() 全集，用于校验我们写出的标识符都真实存在。
KNOWN_IDENTIFIERS = {
    "com.apple.cursor.23", "com.apple.cursor.9", "com.apple.cursor.26",
    "com.apple.cursor.29", "com.apple.cursor.4", "com.apple.coregraphics.ArrowCtx",
    "com.apple.cursor.12", "com.apple.cursor.32", "com.apple.cursor.35",
    "com.apple.cursor.15", "com.apple.cursor.38", "com.apple.cursor.18",
    "com.apple.cursor.41", "com.apple.cursor.21", "com.apple.cursor.5",
    "com.apple.cursor.24", "com.apple.cursor.27", "com.apple.cursor.30",
    "com.apple.cursor.10", "com.apple.cursor.33", "com.apple.cursor.13",
    "com.apple.coregraphics.IBeamXOR", "com.apple.coregraphics.Copy",
    "com.apple.coregraphics.Arrow", "com.apple.cursor.16", "com.apple.cursor.36",
    "com.apple.cursor.39", "com.apple.cursor.42", "com.apple.cursor.22",
    "com.apple.coregraphics.IBeam", "com.apple.coregraphics.Move",
    "com.apple.cursor.19", "com.apple.cursor.7", "com.apple.cursor.25",
    "com.apple.coregraphics.Wait",
    "com.apple.cursor.2", "com.apple.cursor.28", "com.apple.cursor.31",
    "com.apple.cursor.11", "com.apple.coregraphics.Alias",
    "com.apple.coregraphics.Empty", "com.apple.cursor.14", "com.apple.cursor.34",
    "com.apple.cursor.8", "com.apple.cursor.37", "com.apple.cursor.17",
    "com.apple.cursor.40", "com.apple.cursor.3", "com.apple.cursor.20",
    "com.apple.cursor.43",
}

HOTSPOTS = {role: hotspot for role, _, hotspot in build.ROLES}
ROLES_CN = {role: cn for role, cn, _ in build.ROLES}


def frames_for(role: str, px: int) -> list[Image.Image]:
    """用仓库现有渲染器按指定像素宽度渲染该角色的所有帧。"""
    count = build.FRAME_COUNT if role in build.ANIMATED else 1
    return [build.render(role, px, frame) for frame in range(count)]


def stack_frames(images: list[Image.Image]) -> Image.Image:
    """所有帧竖向拼接为一张 sprite sheet，帧 0 在顶部（与上游约定一致）。"""
    px = images[0].width
    sheet = Image.new("RGBA", (px, px * len(images)))
    for index, image in enumerate(images):
        sheet.paste(image, (0, index * px))
    return sheet


def sheet_png(images: list[Image.Image]) -> bytes:
    buffer = BytesIO()
    stack_frames(images).save(buffer, format="PNG")
    return buffer.getvalue()


def hotspot_for(role: str, px: int) -> tuple[int, int]:
    x, y = HOTSPOTS[role]
    return (round(x * px / 32), round(y * px / 32))


def cursor_dict(role: str, reverse: bool) -> dict:
    animated = role in build.ANIMATED
    representations = []
    for scale in SCALES:
        px = BASE_POINTS * scale
        frames = frames_for(role, px)
        if reverse and animated:
            frames = frames[::-1]
        representations.append(sheet_png(frames))
    hx, hy = hotspot_for(role, BASE_POINTS)
    return {
        "FrameCount": build.FRAME_COUNT if animated else 1,
        "FrameDuration": ANIMATION_JIFFIES / 60 if animated else STATIC_DURATION,
        "HotSpotX": float(hx),
        "HotSpotY": float(hy),
        "PointsWide": float(BASE_POINTS),
        "PointsHigh": float(BASE_POINTS),
        "Representations": representations,
    }


def horizontal_ibeam(vertical: dict) -> dict:
    """用静态 I 形文本光标生成竖排文本使用的横向版本。

    输入为 cape 的单帧光标条目。逐倍率逆时针旋转，热点按逻辑点同步旋转。
    多帧输入会报错，避免将竖向拼接的动画图当成单帧旋转。
    """
    if vertical["FrameCount"] != 1:
        raise ValueError("竖排文本光标需使用单帧 I 形素材")
    representations = []
    for png in vertical["Representations"]:
        with Image.open(BytesIO(png)) as image, BytesIO() as output:
            image.transpose(Image.Transpose.ROTATE_90).save(output, format="PNG")
            representations.append(output.getvalue())
    return {
        **vertical,
        "HotSpotX": vertical["HotSpotY"],
        "HotSpotY": vertical["PointsWide"] - vertical["HotSpotX"],
        "PointsWide": vertical["PointsHigh"],
        "PointsHigh": vertical["PointsWide"],
        "Representations": representations,
    }


def cape_dictionary(reverse: bool, *, tahoe: bool = False) -> dict:
    """生成指定版本的 plist 数据，reverse 仅影响原有动画角色的帧序。"""
    cursors = {}
    for role, mac_entries in ROLE_TO_MAC.items():
        data = cursor_dict(role, reverse)
        for identifier, _note in mac_entries:
            cursors[identifier] = data  # 同一角色多个标识符共用同一份光标数据
    if tahoe:
        cursors.update({alias: cursors[source] for alias, source in TAHOE_ALIASES.items()})
        cursors[HORIZONTAL_IBEAM] = horizontal_ibeam(cursors[IBEAM])
    name, identifier = CAPE_VARIANTS[tahoe]
    return {
        "Author": CAPE_AUTHOR,
        "CapeName": name,
        "CapeVersion": 1.0,
        "Cloud": False,
        "Cursors": cursors,
        "HiDPI": True,
        "Identifier": identifier,
        "MinimumVersion": 2.0,
        "Version": 2.0,
    }


def write_cape(out_dir: Path, reverse: bool, *, tahoe: bool = False) -> Path:
    """写出指定版本的可导入文件，目标目录由构建入口创建。"""
    path = out_dir / f"{CAPE_VARIANTS[tahoe][0]}.cape"
    with open(path, "wb") as handle:
        plistlib.dump(cape_dictionary(reverse, tahoe=tahoe), handle, sort_keys=True)
    return path


def write_reference_frames(out_dir: Path, reverse: bool) -> Path:
    """导出逐帧 PNG（1x 与 2x），供 Mac 端人工核对热点/帧序或用其他工具重组。"""
    root = out_dir / "frames"
    for role in ROLE_TO_MAC:
        animated = role in build.ANIMATED
        for scale in SCALES:
            px = BASE_POINTS * scale
            frames = frames_for(role, px)
            if reverse and animated:
                frames = frames[::-1]
            folder = root / f"{role}-{px}px"
            folder.mkdir(parents=True, exist_ok=True)
            hx, hy = hotspot_for(role, px)
            for index, image in enumerate(frames):
                image.save(folder / f"frame_{index:02d}.png")
            (folder / "hotspot.txt").write_text(
                f"hotspot=({hx},{hy})  points={BASE_POINTS}  frames={len(frames)}\n",
                encoding="utf-8",
            )
    return root


def write_zip(out_dir: Path, cape_paths: list[Path], doc_path: Path) -> Path:
    """将生成的两个版本和安装说明打入传输包，文件均置于归档根目录。"""
    zip_path = out_dir / "HD2-Tactical-Cursors-macOS.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in (*cape_paths, doc_path):
            archive.write(path, path.name)
    return zip_path


# ---------------------------------------------------------------------------
# 校验：只核对包结构、映射、热点与帧数据，全部可在 Windows 本机完成。
# ---------------------------------------------------------------------------

def verify(cape_path: Path, reverse: bool, *, tahoe: bool = False) -> list[str]:
    """按指定版本核对标识、热点及图像，返回可定位到光标角色的错误。"""
    errors: list[str] = []
    with open(cape_path, "rb") as handle:
        cape = plistlib.load(handle)

    for key in ("Author", "CapeName", "CapeVersion", "Cloud", "Cursors", "HiDPI",
                "Identifier", "MinimumVersion", "Version"):
        if key not in cape:
            errors.append(f"缺少顶层键 {key}")
    name, identifier = CAPE_VARIANTS[tahoe]
    if cape.get("CapeName") != name or cape.get("Identifier") != identifier:
        errors.append(f"主题名称或标识与 {name} 不符")
    if cape.get("MinimumVersion", 0) > 2.0:
        errors.append("MinimumVersion 超过 Mousecape 解析器版本 2.0")
    if cape.get("Version", 0) < 2.0:
        errors.append("Version 必须 >= 2.0（解析器只接受 2.0 文档）")

    cursors = cape.get("Cursors", {})
    known_identifiers = KNOWN_IDENTIFIERS | TAHOE_ALIASES.keys() if tahoe else KNOWN_IDENTIFIERS
    for identifier in cursors:
        if identifier not in known_identifiers:
            errors.append(f"未知光标标识符 {identifier}")

    if tahoe:
        for alias, source in TAHOE_ALIASES.items():
            if alias not in cursors or cursors[alias] != cursors.get(source):
                errors.append(f"{alias} 缺失或内容与 {source} 不一致")
        # 用同一平台的渲染数据验证旋转结果，解码比较以兼容不同 PNG 压缩版本。
        actual = cursors.get(HORIZONTAL_IBEAM, {})
        expected = horizontal_ibeam(cursor_dict("IBeam", reverse))
        actual_images = actual.get("Representations", [])
        expected_images = expected.pop("Representations")
        if ({key: value for key, value in actual.items() if key != "Representations"} != expected
                or len(actual_images) != len(expected_images)
                or any(not same_pixels(a, b) for a, b in zip(actual_images, expected_images))):
            errors.append(f"{HORIZONTAL_IBEAM} 缺失或像素、热点与旋转结果不一致")

    for role in ROLE_TO_MAC:
        entries = ROLE_TO_MAC[role]
        for identifier, _note in entries:
            if identifier not in cursors:
                errors.append(f"{role} 缺少标识符 {identifier}")
        data = cursors.get(entries[0][0])
        if data is None:
            continue
        animated = role in build.ANIMATED
        expected_frames = build.FRAME_COUNT if animated else 1
        if data["FrameCount"] != expected_frames:
            errors.append(f"{role}: FrameCount={data['FrameCount']} 应为 {expected_frames}")
        if not 1 <= data["FrameCount"] <= 24:
            errors.append(f"{role}: FrameCount 超出 apply.m 允许范围 [1..24]")
        expected_duration = ANIMATION_JIFFIES / 60 if animated else STATIC_DURATION
        if abs(data["FrameDuration"] - expected_duration) > 1e-9:
            errors.append(f"{role}: FrameDuration={data['FrameDuration']} 应为 {expected_duration}")
        hx, hy = hotspot_for(role, BASE_POINTS)
        if (data["HotSpotX"], data["HotSpotY"]) != (float(hx), float(hy)):
            errors.append(
                f"{role}: 热点 ({data['HotSpotX']},{data['HotSpotY']}) 与角色表 ({hx},{hy}) 不符")
        if (data["PointsWide"], data["PointsHigh"]) != (float(BASE_POINTS), float(BASE_POINTS)):
            errors.append(f"{role}: Points 尺寸应为 {BASE_POINTS}x{BASE_POINTS}")
        reps = data["Representations"]
        if len(reps) != len(SCALES):
            errors.append(f"{role}: Representations 应有 {len(SCALES)} 档")
        for index, (scale, png) in enumerate(zip(SCALES, reps)):
            if not png.startswith(b"\x89PNG\r\n\x1a\n"):
                errors.append(f"{role}: {scale}x 表示不是 PNG")
                continue
            image = Image.open(BytesIO(png))
            width, height = image.size
            want_w, want_h = BASE_POINTS * scale, BASE_POINTS * scale * data["FrameCount"]
            if (width, height) != (want_w, want_h):
                errors.append(f"{role}: {scale}x sprite sheet {width}x{height} 应为 {want_w}x{want_h}")
            if image.mode != "RGBA":
                errors.append(f"{role}: {scale}x 应为 RGBA，实际 {image.mode}")
            alpha = image.getchannel("A")
            if alpha.getextrema() == (0, 0):
                errors.append(f"{role}: {scale}x sheet 全透明")
            # 帧序抽查：第 1 帧应位于 sheet 顶部（reverse 时为原最后一帧）。
            first = image.crop((0, 0, width, BASE_POINTS * scale))
            frames = frames_for(role, BASE_POINTS * scale)
            want = frames[::-1] if (reverse and animated) else frames
            if first.tobytes() != want[0].convert("RGBA").tobytes():
                errors.append(f"{role}: {scale}x sheet 顶帧与期望的第 1 帧不一致")

    return errors


def same_pixels(first: bytes, second: bytes) -> bool:
    """比较两份 PNG 的尺寸、模式和像素，忽略编码器的压缩差异。"""
    try:
        with Image.open(BytesIO(first)) as a, Image.open(BytesIO(second)) as b:
            return a.size == b.size and a.mode == b.mode and a.tobytes() == b.tobytes()
    except OSError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", default=str(Path(__file__).resolve().parent))
    parser.add_argument("--zip", action="store_true", help="同时打包传输用 zip")
    parser.add_argument("--reverse", action="store_true",
                        help="翻转动画帧序（默认帧 0 在 sprite sheet 顶部）")
    parser.add_argument("--verify", action="store_true", help="只校验已有的两个 .cape 文件")
    args = parser.parse_args()

    out_dir = Path(args.outdir)
    if not args.verify:
        out_dir.mkdir(parents=True, exist_ok=True)
    cape_paths = []
    passed = True
    for tahoe, (name, _) in CAPE_VARIANTS.items():
        path = out_dir / f"{name}.cape"
        if not args.verify:
            path = write_cape(out_dir, args.reverse, tahoe=tahoe)
        cape_paths.append(path)
        if not path.is_file():
            print(f"FAIL: 找不到 {path}")
            passed = False
            continue
        errors = verify(path, args.reverse, tahoe=tahoe)
        for error in errors:
            print(f"FAIL: {path.name}：{error}")
        print(f"校验 {path.name}：{len(cursors_in(path))} 个标识符，"
              f"{'全部通过' if not errors else f'{len(errors)} 处失败'}")
        passed = passed and not errors
    if not passed or args.verify:
        return 0 if passed else 1
    frames_root = write_reference_frames(out_dir, args.reverse)
    print(f"逐帧对照素材：{frames_root}")
    if args.zip:
        doc_path = out_dir / "MacOS安装与还原说明.md"
        if not doc_path.is_file():
            doc_path = Path(__file__).resolve().with_name(doc_path.name)
        print(f"传输包：{write_zip(out_dir, cape_paths, doc_path)}")
    return 0


def cursors_in(cape_path: Path) -> dict:
    with open(cape_path, "rb") as handle:
        return plistlib.load(handle).get("Cursors", {})


if __name__ == "__main__":
    sys.exit(main())
