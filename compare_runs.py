import csv
import statistics
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent / "eval"
RANK = {"no": 0, "partly": 1, "yes": 2}
label_a, label_b = sys.argv[1], sys.argv[2]


def load(label):
    with open(EVAL_DIR / f"results-{label}.csv", encoding="utf-8", newline="") as f:
        return {r["image"]: r for r in csv.DictReader(f)}


a, b = load(label_a), load(label_b)
names = [n for n in a if n in b]

print(f"{'image':<30}{label_a:<18}{label_b:<18}change")
improved = regressed = 0
for n in names:
    x, y = a[n], b[n]
    delta = RANK[y["correct"]] - RANK[x["correct"]]
    mark = "better" if delta > 0 else "WORSE" if delta < 0 else ""
    improved += delta > 0
    regressed += delta < 0
    print(f"{n:<30}{x['correct']:<7}{float(x['seconds']):>6.1f}s  {y['correct']:<7}{float(y['seconds']):>6.1f}s  {mark}")

for label, data in ((label_a, a), (label_b, b)):
    rows = [data[n] for n in names]
    yes = sum(r["correct"] == "yes" for r in rows)
    hits = sum(int(r["keys_found"].split("/")[0]) for r in rows)
    total = sum(int(r["keys_found"].split("/")[1]) for r in rows)
    times = [float(r["seconds"]) for r in rows]
    print(
        f"\n{label}: {yes}/{len(rows)} fully correct, {hits}/{total} phrases found, "
        f"median {statistics.median(times):.1f}s, slowest {max(times):.1f}s"
    )

print(f"\n{improved} images better, {regressed} worse, {len(names) - improved - regressed} unchanged")