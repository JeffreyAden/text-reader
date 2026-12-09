"""Send every image in eval/ to the app and score it against eval/expected.csv.

Run with the backend running:   python run_eval.py LABEL
"""
import csv
import mimetypes
import re
import statistics
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import requests

API_URL = "http://127.0.0.1:8000/read"
EVAL_DIR = Path(__file__).resolve().parent / "eval"
MATCH_RATIO = 0.85
IMAGE_TYPES = {".jpg", ".jpeg", ".png"}
LADDER_ORDER = [
    "original", "size75", "size50", "size35", "size25",
    "blur1", "blur2", "blur4", "dark60", "dark40", "dark25",
    "rot10", "rot20", "rot30", "rot45", "cut30",
]


def normalize(text):
    return re.sub(r"[^\w]+", " ", text.casefold()).strip()


def key_found(key, lines):
    key = normalize(key)
    texts = [normalize(line["text"]) for line in lines]
    if key in " ".join(texts):
        return True
    pairs = [f"{a} {b}" for a, b in zip(texts, texts[1:])]
    return any(
        SequenceMatcher(None, key, candidate).ratio() >= MATCH_RATIO
        for candidate in texts + pairs
    )


def load_expected():
    expected = {}
    with open(EVAL_DIR / "expected.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            keys = [k.strip() for k in row["keys"].split("|") if k.strip()]
            if keys:
                expected[Path(row["image"]).stem] = {
                    "scenario": row["scenario"],
                    "language": row["language"],
                    "keys": keys,
                }
    return expected


def find_images():
    items = []
    for path in sorted((EVAL_DIR / "images").glob("*")):
        if path.suffix.lower() in IMAGE_TYPES:
            items.append((path, path.stem, "original"))
    for path in sorted((EVAL_DIR / "variants").glob("*/*.jpg")):
        base = path.parent.name
        items.append((path, base, path.stem[len(base) + 1:]))
    return items


def read_image(path):
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    with open(path, "rb") as f:
        response = requests.post(
            API_URL, files={"file": (path.name, f, mime)}, timeout=120
        )
    response.raise_for_status()
    return response.json()


def summarize(title, rows, key, order=None):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    names = list(groups)
    if order:
        names.sort(key=lambda n: order.index(n) if n in order else len(order))
    print(f"\n{title}")
    for name in names:
        c = Counter(r["correct"] for r in groups[name])
        print(
            f"  {name:<14} yes {c['yes']:>3}  partly {c['partly']:>3}  "
            f"no {c['no']:>3}  (n={len(groups[name])})"
        )


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "run"
    expected = load_expected()
    rows = []

    for path, base, condition in find_images():
        info = expected.get(base)
        if info is None:
            print(f"skipped {path.name}: no keys for '{base}' in expected.csv")
            continue
        try:
            data = read_image(path)
        except Exception as error:
            print(f"ERROR {path.name}: {error}")
            continue

        lines = data["lines"]
        missing = [k for k in info["keys"] if not key_found(k, lines)]
        total = len(info["keys"])
        hits = total - len(missing)
        rows.append({
            "image": path.name,
            "base": base,
            "scenario": info["scenario"],
            "language": info["language"],
            "condition": condition,
            "keys_found": f"{hits}/{total}",
            "correct": "yes" if hits == total else "partly" if hits else "no",
            "seconds": data["seconds"],
            "lines": len(lines),
            "lowest_conf": round(min((l["confidence"] for l in lines), default=0), 3),
            "missing": " | ".join(missing),
            "read": " / ".join(l["text"] for l in lines)[:300],
        })
        print(f"{path.name:<34} {condition:<10} {hits}/{total}  {data['seconds']}s")
        if missing and condition == "original":
            print(f"      missing: {' | '.join(missing)}")

    if not rows:
        print("Nothing was scored. Check eval/images, eval/expected.csv and that the backend is running.")
        return

    out_path = EVAL_DIR / f"results-{label}.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    originals = [r for r in rows if r["condition"] == "original"]
    summarize("Real images, by scenario", originals, "scenario")
    summarize("Real images, by language", originals, "language")
    summarize("Every image, by condition (the ladder)", rows, "condition", LADDER_ORDER)

    times = [r["seconds"] for r in rows]
    print(f"\nSeconds: median {statistics.median(times):.1f}, slowest {max(times):.1f}")

    good = [r["lowest_conf"] for r in rows if r["correct"] == "yes"]
    bad = [r["lowest_conf"] for r in rows if r["correct"] != "yes"]
    print("\nWould an 'uncertain' warning fire? (uses each image's lowest line confidence)")
    for t in (0.85, 0.90, 0.95, 0.98):
        print(
            f"  below {t:.2f}: warns on {sum(c < t for c in bad)}/{len(bad)} "
            f"failed images and on {sum(c < t for c in good)}/{len(good)} correct images"
        )
    print(f"\nSaved: {out_path}")


main()