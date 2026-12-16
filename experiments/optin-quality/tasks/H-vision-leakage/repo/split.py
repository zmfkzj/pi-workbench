"""Train/val split for the defect classifier (v3 dataset).

Assigns each image in data/manifest.csv to train or val (20% val) and rewrites the
`split` column in place. Run: python3 split.py [--seed 7] [--val-frac 0.2]
"""
import argparse
import csv
import random

MANIFEST = "data/manifest.csv"


def assign_splits(image_ids, val_frac=0.2, seed=7):
    """Returns {image_id: "train" | "val"}: a shuffled per-image split."""
    ids = sorted(image_ids)
    random.Random(seed).shuffle(ids)
    n_val = int(round(len(ids) * val_frac))
    return {image_id: ("val" if i < n_val else "train") for i, image_id in enumerate(ids)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--val-frac", type=float, default=0.2)
    args = parser.parse_args()
    with open(MANIFEST, newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    splits = assign_splits([r["image_id"] for r in rows], args.val_frac, args.seed)
    for r in rows:
        r["split"] = splits[r["image_id"]]
    with open(MANIFEST, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    n_val = sum(1 for r in rows if r["split"] == "val")
    print(f"train={len(rows) - n_val} val={n_val}")


if __name__ == "__main__":
    main()
