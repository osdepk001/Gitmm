"""将 Gitmm.png 转换为打包所需的图标格式。

生成：
  - build/icons/Gitmm.ico       —— PyInstaller exe 图标 + Inno Setup 安装器图标
  - build/icons/Gitmm_large.bmp —— Inno Setup 向导大图（197x283）
  - build/icons/Gitmm_small.bmp —— Inno Setup 向导小图（55x58）
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_PNG = ROOT / "src" / "images" / "Gitmm.png"
OUT_DIR = ROOT / "build" / "icons"


def main() -> None:
    if not SRC_PNG.exists():
        raise SystemExit(f"找不到源图片: {SRC_PNG}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    img = Image.open(SRC_PNG).convert("RGBA")
    print(f"源图片: {SRC_PNG}  尺寸: {img.size}")

    # ---- ICO：多尺寸打包，Windows 自动选择最合适的 ----
    ico_path = OUT_DIR / "Gitmm.ico"
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(ico_path, format="ICO", sizes=ico_sizes)
    print(f"已生成 ICO: {ico_path}")

    # ---- Inno Setup 向导大图（左侧 banner）----
    # Inno Setup 7 推荐 197x283，logo 保持等比例缩放，居中放置
    large_path = OUT_DIR / "Gitmm_large.bmp"
    large = Image.new("RGBA", (197, 283), (255, 255, 255, 255))
    # 保持原图比例，缩小到合适尺寸（不压缩变形）
    logo_size = 120
    scaled = img.resize((logo_size, logo_size), Image.LANCZOS)
    # 居中放置，偏上一些更美观
    offset_x = (197 - logo_size) // 2
    offset_y = 40
    large.paste(scaled, (offset_x, offset_y), scaled)
    large.convert("RGB").save(large_path, format="BMP")
    print(f"已生成向导大图: {large_path}")

    # ---- Inno Setup 向导小图（右上角）----
    small_path = OUT_DIR / "Gitmm_small.bmp"
    small = Image.new("RGBA", (55, 58), (255, 255, 255, 255))
    scaled_s = img.resize((48, 48), Image.LANCZOS)
    offset_s = ((55 - 48) // 2, (58 - 48) // 2)
    small.paste(scaled_s, offset_s, scaled_s if scaled_s.mode == "RGBA" else None)
    small.convert("RGB").save(small_path, format="BMP")
    print(f"已生成向导小图: {small_path}")

    print("\n全部图标生成完成！")


if __name__ == "__main__":
    main()
