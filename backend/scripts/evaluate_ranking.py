"""Evaluate the served top three. Run from backend with python -m scripts.evaluate_ranking."""
from collections import Counter
from random import Random
from statistics import mean, median
from time import perf_counter

from app.ml.preprocessing import graph_tags
from app.ml.recommender import Recommender


# Independently identified editions. These labels are never read by the ranker.
FAMILIES = [
    ["lc:word-break", "lc:word-break-ii"],
    ["lc:house-robber", "lc:house-robber-ii", "lc:house-robber-iii", "lc:house-robber-iv", "lc:house-robber-v"],
    ["lc:course-schedule", "lc:course-schedule-ii", "lc:course-schedule-iii", "lc:course-schedule-iv"],
    ["lc:combination-sum", "lc:combination-sum-ii", "lc:combination-sum-iii", "lc:combination-sum-iv"],
    ["lc:basic-calculator", "lc:basic-calculator-ii", "lc:basic-calculator-iii", "lc:basic-calculator-iv"],
    ["lc:two-sum", "lc:two-sum-ii-input-array-is-sorted", "lc:two-sum-iii-data-structure-design", "lc:two-sum-iv-input-is-a-bst"],
    ["lc:cherry-pickup", "lc:cherry-pickup-ii"],
    ["lc:alternating-groups-i", "lc:alternating-groups-ii", "lc:alternating-groups-iii"],
    *[[f"cf:{contest}/{letter}1", f"cf:{contest}/{letter}2"] for contest, letter in
      [(1152, "F"), (1195, "D"), (1201, "E"), (1203, "D"), (1209, "G"), (1225, "B"), (1249, "C"), (1326, "D")]],
]


def main():
    rec = Recommender.load()
    labels = {pid: set(group) - {pid} for group in FAMILIES for pid in group}
    hits, recalls, times = [], [], []
    for pid, relevant in labels.items():
        target = rec.problems[rec.id_to_idx[pid]]
        start = perf_counter()
        found = {p.id for p in rec.recommend(target, 3)} & relevant
        times.append((perf_counter() - start) * 1000)
        hits.append(bool(found))
        recalls.append(len(found) / len(relevant))
    print(f"Series ({len(labels)} queries): hit@3 {mean(hits):.1%}, recall@3 {mean(recalls):.1%}")

    # Balance platforms. Specific shared tags are a proxy for topical relevance.
    rng = Random(24)
    overlaps, diverse, easier = [], [], []
    for platform in ("codeforces", "leetcode"):
        eligible = [p for p in rec.problems if p.platform == platform and p.id not in labels and graph_tags(p.tags)]
        for target in rng.sample(eligible, 120):
            start = perf_counter()
            rows = rec.recommend(target, 3)
            times.append((perf_counter() - start) * 1000)
            diverse.append(len(Counter(p.platform for p in rows)) == 2)
            for row in rows:
                overlaps.append(bool(set(graph_tags(target.tags)) & set(graph_tags(row.tags))))
                easier.append(row.rating_unified <= target.rating_unified)
    print(f"Catalog (240 queries): shared specific tag {mean(overlaps):.1%}, "
          f"both platforms {mean(diverse):.1%}, at or below target {mean(easier):.1%}")
    print(f"Median ranking latency {median(times):.2f} ms")


if __name__ == "__main__":
    main()
