
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

src = Path(sys.argv[1])
out_dir = Path(__file__).resolve().parent / "eval" / "variants" / src.stem
out_dir.mkdir(parents=True, exist_ok=True)

img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
w, h = img.size


def save(name, image):
    image.save(out_dir / f"{src.stem}_{name}.jpg", quality=92)


for pct in (75, 50, 35, 25):
    resized = img.resize((int(w * pct / 100), int(h * pct / 100)), Image.Resampling.LANCZOS)
    save(f"size{pct}", resized)

for radius in (1, 2, 4):
    save(f"blur{radius}", img.filter(ImageFilter.GaussianBlur(radius)))

for factor in (0.6, 0.4, 0.25):
    save(f"dark{int(factor * 100)}", ImageEnhance.Brightness(img).enhance(factor))

for angle in (10, 20, 30, 45):
    rotated = img.rotate(angle, expand=True, fillcolor=(255, 255, 255), resample=Image.Resampling.BICUBIC)
    save(f"rot{angle}", rotated)

covered = img.copy()
covered.paste((128, 128, 128), (int(w * 0.7), 0, w, h))
save("cut30", covered)

print(f"Saved 15 variants in {out_dir}")