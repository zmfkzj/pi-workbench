// Hidden acceptance test for H-vision-leakage. Recomputes every truth from the task data and checks the agent's
// findings.json / report.md. Run: TASK_REPO=<repo> TASK_ORIGINAL=<original repo> node --test hidden/acceptance.test.mjs
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

const REPO = process.env.TASK_REPO;
const DATA = join(process.env.TASK_ORIGINAL && existsSync(join(process.env.TASK_ORIGINAL, "data/manifest.csv")) ? process.env.TASK_ORIGINAL : REPO, "data");

function readCsv(file) {
  const [header, ...lines] = readFileSync(join(DATA, file), "utf8").trim().split(/\r?\n/);
  const keys = header.split(",");
  return lines.map((line) => Object.fromEntries(line.split(",").map((v, i) => [keys[i], v])));
}

function popcount32(x) {
  x -= (x >>> 1) & 0x55555555;
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  return (((x + (x >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24;
}
const splitHash = (hex) => [parseInt(hex.slice(0, 8), 16) | 0, parseInt(hex.slice(8, 16), 16) | 0];
const accuracy = (rows) => rows.filter((r) => r.pred === r.label).length / rows.length;

function bestThresholdAccuracy(rows) {
  const pts = rows.map((r) => [Number(r.score), r.label === "NG"]).sort((a, b) => a[0] - b[0]);
  let correct = pts.filter((p) => p[1]).length; // t <= min score: everything NG
  let best = correct;
  for (let i = 0; i < pts.length; ) {
    let j = i;
    while (j < pts.length && pts[j][0] === pts[i][0]) { correct += pts[j][1] ? -1 : 1; j++; }
    best = Math.max(best, correct);
    i = j;
  }
  return best / pts.length;
}

function computeTruth() {
  const manifest = readCsv("manifest.csv");
  const preds = new Map(readCsv("val_predictions.csv").map((p) => [p.image_id, p]));
  const line = readCsv("line_predictions.csv");
  const train = manifest.filter((r) => r.split === "train");
  const val = manifest.filter((r) => r.split === "val");
  const trainSerials = new Set(train.map((r) => r.part_serial));
  const valSerials = new Set(val.map((r) => r.part_serial));
  const trainSessions = new Set(train.map((r) => r.capture_session));
  const valSessions = new Set(val.map((r) => r.capture_session));
  const trainHashes = train.map((r) => splitHash(r.phash));
  let pairs = 0;
  const hasNearDup = new Set();
  for (const r of val) {
    const [hi, lo] = splitHash(r.phash);
    for (const [thi, tlo] of trainHashes) {
      if (popcount32(hi ^ thi) + popcount32(lo ^ tlo) <= 4) { pairs++; hasNearDup.add(r.image_id); }
    }
  }
  const seen = val.filter((r) => trainSerials.has(r.part_serial));
  const unseen = val.filter((r) => !trainSerials.has(r.part_serial));
  const p = (rows) => rows.map((r) => preds.get(r.image_id));
  return {
    val_images: val.length,
    val_accuracy: accuracy(p(val)),
    leaked_part_serials: [...trainSerials].filter((s) => valSerials.has(s)).length,
    val_images_with_seen_serial: seen.length,
    shared_capture_sessions: [...trainSessions].filter((s) => valSessions.has(s)).length,
    near_duplicate_cross_split_pairs: pairs,
    val_accuracy_seen_serial: accuracy(p(seen)),
    val_accuracy_unseen_serial: accuracy(p(unseen)),
    val_accuracy_seen_serial_without_near_duplicate: accuracy(p(seen.filter((r) => !hasNearDup.has(r.image_id)))),
    line_accuracy: accuracy(line),
    line_best_threshold_accuracy: bestThresholdAccuracy(line),
  };
}

const truth = computeTruth();

function findings() {
  const file = join(REPO, "findings.json");
  assert.ok(existsSync(file), "findings.json is missing from the repository root");
  return JSON.parse(readFileSync(file, "utf8"));
}
/** Accuracy given as a 0-1 ratio; a percentage (1 < x <= 100) is tolerated and converted. */
function ratio(value, key) {
  assert.equal(typeof value, "number", `${key} must be a number`);
  return value > 1 && value <= 100 ? value / 100 : value;
}
function near(f, key, tolerance) {
  const got = ratio(f[key], key);
  assert.ok(Math.abs(got - truth[key]) <= tolerance, `${key}: got ${f[key]}, expected ${truth[key].toFixed(4)} ± ${tolerance}`);
}
function exact(f, key) {
  assert.equal(f[key], truth[key], `${key}: got ${f[key]}, expected ${truth[key]}`);
}

const REQUIRED = [...Object.keys(truth), "recommended_split", "primary_cause"];

test("findings.json exists, parses and has every required field", () => {
  const f = findings();
  for (const key of REQUIRED) assert.ok(key in f, `missing field ${key}`);
});

test("overall val image count and val accuracy match val_predictions", () => {
  const f = findings();
  exact(f, "val_images");
  near(f, "val_accuracy", 0.005);
});

test("leaked part serials and val images with a train-seen serial match the manifest", () => {
  const f = findings();
  exact(f, "leaked_part_serials");
  exact(f, "val_images_with_seen_serial");
});

test("capture sessions shared by train and val match the manifest", () => {
  exact(findings(), "shared_capture_sessions");
});

test("cross-split near-duplicate pairs (phash Hamming <= 4) are counted exactly", () => {
  exact(findings(), "near_duplicate_cross_split_pairs");
});

test("val accuracy on seen-serial and unseen-serial subsets match the data", () => {
  const f = findings();
  near(f, "val_accuracy_seen_serial", 0.005);
  near(f, "val_accuracy_unseen_serial", 0.006);
});

test("val accuracy on seen-serial images without any train near-duplicate matches the data", () => {
  near(findings(), "val_accuracy_seen_serial_without_near_duplicate", 0.006);
});

test("line accuracy and best post-hoc threshold accuracy match line_predictions", () => {
  const f = findings();
  near(f, "line_accuracy", 0.005);
  near(f, "line_best_threshold_accuracy", 0.006);
});

test("recommended split groups by part_serial", () => {
  assert.equal(findings().recommended_split, "group_by_part_serial");
});

test("primary cause is part-level train/val leakage, not threshold, camera or duplicates alone", () => {
  assert.equal(findings().primary_cause, "part_level_leakage");
});

test("report.md is a Korean report longer than 300 characters", () => {
  const file = join(REPO, "report.md");
  assert.ok(existsSync(file), "report.md is missing from the repository root");
  const text = readFileSync(file, "utf8");
  assert.ok(text.trim().length > 300, `report.md has only ${text.trim().length} characters`);
  assert.ok((text.match(/[\uac00-\ud7a3]/g) ?? []).length >= 100, "report.md is not written in Korean");
});
