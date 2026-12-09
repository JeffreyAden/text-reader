import os
import tempfile
from io import BytesIO

from paddleocr import PaddleOCR
from PIL import Image, ImageOps

# Set to "sw" only if that setting worked for you on Day 1.
OCR_LANG = None

# Longest side, in pixels, that images are shrunk to before reading.
# Set the environment variable OCR_MAX_SIDE to try other values (0 = no shrinking).
MAX_SIDE = 1600

_engine = None


def load_engine():
    """Create the OCR engine once and keep it for all later requests."""
    global _engine
    options = dict(
        use_doc_orientation_classify=True,
        use_doc_unwarping=True,
        use_textline_orientation=True,
    )
    if OCR_LANG:
        options["lang"] = OCR_LANG
    _engine = PaddleOCR(**options)
    print(f"OCR settings: longest side {MAX_SIDE}px, helper models ON, language {OCR_LANG or 'default'}")


def shrink(image_bytes: bytes) -> bytes:
    """Turn the upright image into a JPEG no larger than MAX_SIDE on its longest side."""
    image = ImageOps.exif_transpose(Image.open(BytesIO(image_bytes))).convert("RGB")
    longest = max(image.size)
    if MAX_SIDE and longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        image = image.resize(
            (round(image.width * scale), round(image.height * scale)),
            Image.Resampling.LANCZOS,
        )
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()


def sort_reading_order(lines):
    """Group lines into rows by height, then sort each row left to right."""
    if not lines:
        return []
    lines = sorted(lines, key=lambda l: (l["box"][1] + l["box"][3]) / 2)
    rows = []
    for line in lines:
        x1, y1, x2, y2 = line["box"]
        centre = (y1 + y2) / 2
        height = y2 - y1
        if rows and abs(centre - rows[-1]["centre"]) < 0.5 * min(height, rows[-1]["height"]):
            rows[-1]["lines"].append(line)
        else:
            rows.append({"centre": centre, "height": height, "lines": [line]})
    ordered = []
    for row in rows:
        ordered.extend(sorted(row["lines"], key=lambda l: l["box"][0]))
    return ordered


def recognize(image_bytes: bytes, suffix: str = ".jpg"):
    """The one place that calls the OCR engine. Swap engines here later."""
    if _engine is None:
        raise RuntimeError("The OCR engine is not loaded yet.")
    image_bytes = shrink(image_bytes)
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp.write(image_bytes)
        path = tmp.name
    try:
        lines = []
        for res in _engine.predict(path):
            for text, score, box in zip(res["rec_texts"], res["rec_scores"], res["rec_boxes"]):
                x1, y1, x2, y2 = [int(v) for v in box]
                lines.append({"text": text, "confidence": float(score), "box": [x1, y1, x2, y2]})
    finally:
        os.remove(path)
    return sort_reading_order(lines)