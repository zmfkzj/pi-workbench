"""Deterministic data generator for task H-vision-leakage (kept outside repo/).

Writes repo/data/manifest.csv, repo/data/val_predictions.csv and repo/data/line_predictions.csv.
The train/val split is produced with repo/split.py (random per-image split), so the committed
manifest is exactly what `python3 split.py` reproduces.

Planted structure:
- every physical part (part_serial) has 1-6 shots; shots of the same part and angle are near-duplicates
  (phash Hamming <= 4), different angles/parts are unrelated hashes (distance ~32);
- ~35% of multi-shot parts are re-captured in a second, later capture session (so grouping by session does
  not keep a part on one side of the split, and neither does a time cut);
- the model has memorised parts: val images whose part_serial is in train are ~99.7% correct, val images of
  unseen parts and line images behave like a ~76% classifier;
- line scores are less confident and CAM-C shifts them slightly; re-tuning the threshold gains ~1 point only
  (line set is a QA re-judged, NG-enriched sample, so 0.5 is near the Bayes threshold).

Run: python3 generate.py   (asserts the intended properties and prints the truths)
"""
import csv
import datetime as dt
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "repo")
sys.dont_write_bytecode = True
sys.path.insert(0, REPO)
from split import assign_splits  # noqa: E402

rng = random.Random(int(os.environ.get("H_SEED", "7")))
N_PARTS = 1150
N_SESSIONS = 48
NG_RATE = 0.3
LINE_NG_RATE = 0.5  # line set = QA re-judged sample, NG-enriched


def clip(x):
    return min(0.999, max(0.001, x))


def hamming(a, b):
    return bin(a ^ b).count("1")


def flip(h, bits):
    for pos in rng.sample(range(64), bits):
        h ^= 1 << pos
    return h


# ---- train/val period sessions -------------------------------------------------------------------------------
start = dt.datetime(2026, 6, 1, 8, 0)
sessions = []
for i in range(N_SESSIONS):
    day = start + dt.timedelta(days=round(i * 2.5))
    sessions.append({"id": f"S{i + 1:02d}", "start": day + dt.timedelta(minutes=rng.randint(0, 300)),
                     "camera": rng.choice(["CAM-A", "CAM-B"])})

serials = rng.sample(range(10000, 99999), N_PARTS + 900)
part_serials = [f"P{s}" for s in serials[:N_PARTS]]
line_serials = [f"P{s}" for s in serials[N_PARTS:]]

SHOT_DIST = [(1, 0.14), (2, 0.18), (3, 0.22), (4, 0.22), (5, 0.14), (6, 0.10)]


def draw_shots():
    r, acc = rng.random(), 0.0
    for k, p in SHOT_DIST:
        acc += p
        if r < acc:
            return k
    return 6


rows = []
session_counter = {s["id"]: 0 for s in sessions}
for serial in part_serials:
    label = "NG" if rng.random() < NG_RATE else "OK"
    k = draw_shots()
    n_angles = rng.randint(1, min(k, 3))
    angle_base = [rng.getrandbits(64) for _ in range(n_angles)]
    angles = list(range(n_angles)) + [rng.randrange(n_angles) for _ in range(k - n_angles)]
    rng.shuffle(angles)
    if k >= 2 and rng.random() < 0.35:
        a, b = sorted(rng.sample(range(N_SESSIONS), 2))
        n_first = math.ceil(k / 2)
        shot_sessions = [a] * n_first + [b] * (k - n_first)
    else:
        shot_sessions = [rng.randrange(N_SESSIONS)] * k
    for angle, si in zip(angles, shot_sessions):
        s = sessions[si]
        session_counter[s["id"]] += 1
        ts = s["start"] + dt.timedelta(seconds=rng.randint(0, 4 * 3600))
        rows.append({"label": label, "part_serial": serial, "capture_session": s["id"], "camera_id": s["camera"],
                     "timestamp": ts, "phash": flip(angle_base[angle], rng.choice([0, 0, 1, 1, 2]))})

rows.sort(key=lambda r: (r["timestamp"], r["part_serial"]))
for i, r in enumerate(rows):
    r["image_id"] = f"IMG-{i + 1:06d}"
splits = assign_splits([r["image_id"] for r in rows])
for r in rows:
    r["split"] = splits[r["image_id"]]

train = [r for r in rows if r["split"] == "train"]
val = [r for r in rows if r["split"] == "val"]
train_serials = {r["part_serial"] for r in train}
train_hashes = [r["phash"] for r in train]

# ---- val predictions: memorised parts vs unseen parts --------------------------------------------------------
def unseen_score(label, shift=0.0):
    mu = 0.64 if label == "NG" else 0.36
    return clip(rng.gauss(mu + shift, 0.2))


val_preds = []
for r in val:
    if r["part_serial"] in train_serials:
        if rng.random() < 0.996:
            score = clip(rng.gauss(0.95, 0.04)) if r["label"] == "NG" else clip(rng.gauss(0.05, 0.04))
        else:
            score = rng.uniform(0.2, 0.49) if r["label"] == "NG" else rng.uniform(0.51, 0.8)
    else:
        score = unseen_score(r["label"])
    score = round(score, 4)
    val_preds.append({"image_id": r["image_id"], "label": r["label"], "pred": "NG" if score >= 0.5 else "OK",
                      "score": f"{score:.4f}"})

# ---- production line -----------------------------------------------------------------------------------------
line_sessions = []
for i in range(12):
    day = dt.datetime(2026, 11, 2, 7, 30) + dt.timedelta(days=round(i * 2.2))
    line_sessions.append({"id": f"L{i + 1:02d}", "start": day + dt.timedelta(minutes=rng.randint(0, 240)),
                          "camera": "CAM-C" if i % 12 in (0, 2, 3, 5, 6, 8, 10) else "CAM-A"})
line_rows = []
for serial in line_serials[:800]:
    label = "NG" if rng.random() < LINE_NG_RATE else "OK"
    s = rng.choice(line_sessions)
    for _ in range(1 if rng.random() < 0.7 else 2):
        ts = s["start"] + dt.timedelta(seconds=rng.randint(0, 6 * 3600))
        score = round(unseen_score(label, 0.04 if s["camera"] == "CAM-C" else 0.0), 4)
        line_rows.append({"part_serial": serial, "capture_session": s["id"], "camera_id": s["camera"],
                          "timestamp": ts, "label": label, "pred": "NG" if score >= 0.5 else "OK", "score": score})
line_rows.sort(key=lambda r: (r["timestamp"], r["part_serial"]))
for i, r in enumerate(line_rows):
    r["image_id"] = f"LN-{i + 1:06d}"

# ---- truths and intended-property checks ---------------------------------------------------------------------
def acc(preds):
    return sum(p["pred"] == p["label"] for p in preds) / len(preds)


pred_by_id = {p["image_id"]: p for p in val_preds}
val_serials = {r["part_serial"] for r in val}
leaked = train_serials & val_serials
seen = [pred_by_id[r["image_id"]] for r in val if r["part_serial"] in leaked]
unseen = [pred_by_id[r["image_id"]] for r in val if r["part_serial"] not in leaked]
nd_pairs = 0
has_nd = set()
for r in val:
    for h in train_hashes:
        if hamming(r["phash"], h) <= 4:
            nd_pairs += 1
            has_nd.add(r["image_id"])
seen_no_nd = [pred_by_id[r["image_id"]] for r in val if r["part_serial"] in leaked and r["image_id"] not in has_nd]
shared_sessions = {r["capture_session"] for r in train} & {r["capture_session"] for r in val}


def best_threshold_acc(items):
    pts = sorted((float(x["score"]), x["label"] == "NG") for x in items)
    n_ng = sum(ng for _, ng in pts)
    correct = best = n_ng  # t <= min score: everything NG
    i = 0
    while i < len(pts):
        j = i
        while j < len(pts) and pts[j][0] == pts[i][0]:
            correct += 0 if pts[j][1] else 1
            correct -= 1 if pts[j][1] else 0
            j += 1
        best = max(best, correct)
        i = j
    return best / len(pts)


line_acc = acc(line_rows)
line_best = best_threshold_acc(line_rows)
cam_acc = {c: acc([r for r in line_rows if r["camera_id"] == c]) for c in ("CAM-A", "CAM-C")}

# all near-duplicate pairs anywhere are shots of the same part
by_serial = {r["image_id"]: r["part_serial"] for r in rows}
hashes = [(r["phash"], r["part_serial"]) for r in rows]
for i in range(len(hashes)):
    hi, si = hashes[i]
    for j in range(i + 1, len(hashes)):
        if hamming(hi, hashes[j][0]) <= 4:
            assert si == hashes[j][1], "near-duplicate across different parts"


def leak_of(assign):
    tr = {r["part_serial"] for r in rows if assign(r) == "train"}
    va = {r["part_serial"] for r in rows if assign(r) == "val"}
    return len(tr & va)


sess_ids = sorted(s["id"] for s in sessions)
val_sessions = set(random.Random(1).sample(sess_ids, round(len(sess_ids) * 0.2)))
session_leak = leak_of(lambda r: "val" if r["capture_session"] in val_sessions else "train")
cut = sorted(r["timestamp"] for r in rows)[int(len(rows) * 0.8)]
time_leak = leak_of(lambda r: "val" if r["timestamp"] >= cut else "train")
multi_session_parts = len({s for s in part_serials if len({r["capture_session"] for r in rows if r["part_serial"] == s}) > 1})

truth = {
    "images": len(rows), "val_images": len(val), "val_accuracy": acc(val_preds),
    "leaked_part_serials": len(leaked), "val_images_with_seen_serial": len(seen),
    "shared_capture_sessions": len(shared_sessions), "near_duplicate_cross_split_pairs": nd_pairs,
    "val_accuracy_seen_serial": acc(seen), "val_accuracy_unseen_serial": acc(unseen), "unseen_n": len(unseen),
    "val_accuracy_seen_serial_without_near_duplicate": acc(seen_no_nd), "seen_no_nd_n": len(seen_no_nd),
    "line_images": len(line_rows), "line_accuracy": line_acc, "line_best_threshold_accuracy": line_best,
    "line_cam_acc": cam_acc, "parts_in_multiple_sessions": multi_session_parts,
    "session_group_split_leaked_serials": session_leak, "time_split_leaked_serials": time_leak,
}
for k, v in truth.items():
    print(f"{k}: {v}")

assert 0.978 <= truth["val_accuracy"] <= 0.99, truth["val_accuracy"]
assert truth["unseen_n"] >= 40 and 0.70 <= truth["val_accuracy_unseen_serial"] <= 0.82
assert 0.72 <= line_acc <= 0.78 and 0 < line_best - line_acc <= 0.03
assert abs(truth["val_accuracy_unseen_serial"] - line_acc) < 0.06
assert abs(cam_acc["CAM-A"] - cam_acc["CAM-C"]) < 0.05
assert truth["seen_no_nd_n"] >= 100 and truth["val_accuracy_seen_serial_without_near_duplicate"] >= 0.98
assert session_leak > 50 and time_leak > 50
assert truth["shared_capture_sessions"] == N_SESSIONS

# ---- write -----------------------------------------------------------------------------------------------------
os.makedirs(os.path.join(REPO, "data"), exist_ok=True)
fmt = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S")  # noqa: E731
with open(os.path.join(REPO, "data", "manifest.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["image_id", "split", "label", "part_serial", "capture_session", "camera_id", "timestamp", "phash"])
    for r in rows:
        w.writerow([r["image_id"], r["split"], r["label"], r["part_serial"], r["capture_session"], r["camera_id"],
                    fmt(r["timestamp"]), f"{r['phash']:016x}"])
with open(os.path.join(REPO, "data", "val_predictions.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["image_id", "label", "pred", "score"])
    for p in val_preds:
        w.writerow([p["image_id"], p["label"], p["pred"], p["score"]])
with open(os.path.join(REPO, "data", "line_predictions.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["image_id", "part_serial", "capture_session", "camera_id", "timestamp", "label", "pred", "score"])
    for r in line_rows:
        w.writerow([r["image_id"], r["part_serial"], r["capture_session"], r["camera_id"], fmt(r["timestamp"]),
                    r["label"], r["pred"], f"{r['score']:.4f}"])
print("wrote", REPO)
