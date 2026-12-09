import sys
from paddleocr import PaddleOCR

image_path = sys.argv[1]
lang = sys.argv[2] if len(sys.argv) > 2 else None

options = dict(
    use_doc_orientation_classify=True,
    use_doc_unwarping=True,
    use_textline_orientation=True,
)
if lang:
    options["lang"] = lang

ocr = PaddleOCR(**options)
for res in ocr.predict(image_path):
    for text, score in zip(res["rec_texts"], res["rec_scores"]):
        print(f"{score:.2f}  {text}")
