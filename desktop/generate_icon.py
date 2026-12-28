"""Generate a crisp multi-size Windows .ico icon for ICTC GEOINT AI Vietnam 2027."""

from pathlib import Path
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def create_icon() -> None:
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Dark slate rounded square background
    margin = 24
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=96,
        fill=(2, 6, 23, 255),
        outline=(34, 211, 238, 255),
        width=14,
    )

    cx, cy = size // 2, size // 2
    # Radar concentric rings
    for r, alpha in [(168, 90), (118, 150), (68, 220)]:
        draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline=(34, 211, 238, alpha),
            width=7,
        )

    # Crosshair lines
    draw.line([cx - 190, cy, cx + 190, cy], fill=(56, 189, 248, 170), width=6)
    draw.line([cx, cy - 190, cx, cy + 190], fill=(56, 189, 248, 170), width=6)

    # Central geo-pin accent (amber/gold star-like diamond for Vietnam GEOINT)
    pin_r = 34
    draw.polygon(
        [(cx, cy - pin_r), (cx + pin_r, cy), (cx, cy + pin_r), (cx - pin_r, cy)],
        fill=(250, 204, 21, 255),
        outline=(255, 255, 255, 255),
    )
    draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(2, 6, 23, 255))

    png_path = OUT_DIR / "icon.png"
    ico_path = OUT_DIR / "icon.ico"
    img.save(png_path, format="PNG")
    img.save(
        ico_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print(f"Generated {ico_path} and {png_path}")


if __name__ == "__main__":
    create_icon()
